"""Euclid-style bidirectional helpers for EnergyPlus geometry and loads."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

try:  # pragma: no cover - optional runtime dependency
    from eppy.modeleditor import IDF  # type: ignore
except Exception:  # pragma: no cover - tests run without eppy installed
    IDF = Any  # type: ignore


class EuclidInterface:
    """Bidirectional geometry/load adapter for EnergyPlus via eppy."""

    def __init__(self, idf: IDF | None = None) -> None:
        self.idf = idf

    def euclid_zone_to_idf_objects(
        self,
        zone_name: str,
        surfaces: list[dict[str, Any]],
        internal_loads: dict[str, float] | None = None,
    ) -> dict[str, list[dict[str, Any]]]:
        objects: dict[str, list[dict[str, Any]]] = defaultdict(list)
        objects["ZONE"].append({"Name": zone_name})
        objects["BUILDINGSURFACE:DETAILED"].extend(
            self._surfaces_to_idf(zone_name=zone_name, surfaces=surfaces)
        )
        for object_type, rows in self._loads_to_idf(
            zone_name=zone_name, internal_loads=internal_loads
        ).items():
            objects[object_type].extend(rows)
        return dict(objects)

    def idf_objects_to_euclid_zone(
        self, zone_name: str, objects: dict[str, list[dict[str, Any]]]
    ) -> dict[str, Any]:
        surfaces: list[dict[str, Any]] = []
        for surface in objects.get("BUILDINGSURFACE:DETAILED", []):
            if surface.get("Zone_Name") == zone_name:
                surfaces.append(self._idf_surface_to_euclid(surface))

        loads = self._idf_to_loads(zone_name=zone_name, objects=objects)
        return {"zone_name": zone_name, "surfaces": surfaces, "internal_loads": loads}

    def apply_to_idf(
        self,
        zone_name: str,
        surfaces: list[dict[str, Any]],
        internal_loads: dict[str, float] | None = None,
    ) -> None:
        if self.idf is None:
            raise ValueError("An eppy IDF instance is required for apply_to_idf")

        objects = self.euclid_zone_to_idf_objects(
            zone_name=zone_name, surfaces=surfaces, internal_loads=internal_loads
        )
        for object_type, rows in objects.items():
            for row in rows:
                self.idf.newidfobject(object_type, **row)

    def read_from_idf(self, zone_name: str) -> dict[str, Any]:
        if self.idf is None:
            raise ValueError("An eppy IDF instance is required for read_from_idf")

        objects: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for object_type in ("BUILDINGSURFACE:DETAILED", "PEOPLE", "LIGHTS", "ELECTRICEQUIPMENT"):
            for obj in self.idf.idfobjects.get(object_type, []):
                as_dict = dict(obj) if isinstance(obj, dict) else vars(obj)
                zone_field = (
                    "Zone_Name" if object_type == "BUILDINGSURFACE:DETAILED" else "Zone_or_ZoneList_Name"
                )
                if as_dict.get(zone_field) != zone_name:
                    continue
                objects[object_type].append(as_dict)
        return self.idf_objects_to_euclid_zone(zone_name=zone_name, objects=dict(objects))

    @staticmethod
    def _surfaces_to_idf(zone_name: str, surfaces: list[dict[str, Any]]) -> list[dict[str, Any]]:
        converted = []
        for index, surface in enumerate(surfaces, start=1):
            vertices = surface.get("vertices", [])
            idf_surface: dict[str, Any] = {
                "Name": surface.get("name", f"{zone_name}-Surface-{index}"),
                "Surface_Type": surface.get("surface_type", "Wall"),
                "Zone_Name": zone_name,
                "Outside_Boundary_Condition": surface.get(
                    "outside_boundary_condition", "Outdoors"
                ),
                "Construction_Name": surface.get("construction_name", "DefaultConstruction"),
                "Number_of_Vertices": len(vertices),
            }
            for v_index, vertex in enumerate(vertices, start=1):
                idf_surface[f"Vertex_{v_index}_Xcoordinate"] = vertex[0]
                idf_surface[f"Vertex_{v_index}_Ycoordinate"] = vertex[1]
                idf_surface[f"Vertex_{v_index}_Zcoordinate"] = vertex[2]
            converted.append(idf_surface)
        return converted

    @staticmethod
    def _loads_to_idf(
        zone_name: str, internal_loads: dict[str, float] | None
    ) -> dict[str, list[dict[str, Any]]]:
        loads = internal_loads or {}
        objects: dict[str, list[dict[str, Any]]] = defaultdict(list)

        if "people_per_area" in loads:
            objects["PEOPLE"].append(
                {
                    "Name": f"{zone_name}-People",
                    "Zone_or_ZoneList_Name": zone_name,
                    "Number_of_People_Schedule_Name": "Always On",
                    "Number_of_People_Calculation_Method": "People/Area",
                    "People_per_Zone_Floor_Area": loads["people_per_area"],
                }
            )
        if "lighting_w_per_m2" in loads:
            objects["LIGHTS"].append(
                {
                    "Name": f"{zone_name}-Lights",
                    "Zone_or_ZoneList_Name": zone_name,
                    "Schedule_Name": "Always On",
                    "Design_Level_Calculation_Method": "Watts/Area",
                    "Watts_per_Zone_Floor_Area": loads["lighting_w_per_m2"],
                }
            )
        if "equipment_w_per_m2" in loads:
            objects["ELECTRICEQUIPMENT"].append(
                {
                    "Name": f"{zone_name}-Equipment",
                    "Zone_or_ZoneList_Name": zone_name,
                    "Schedule_Name": "Always On",
                    "Design_Level_Calculation_Method": "Watts/Area",
                    "Watts_per_Zone_Floor_Area": loads["equipment_w_per_m2"],
                }
            )
        return dict(objects)

    @staticmethod
    def _idf_surface_to_euclid(surface: dict[str, Any]) -> dict[str, Any]:
        grouped: dict[int, dict[str, Any]] = defaultdict(dict)
        for key, value in surface.items():
            normalized_key = str(key)
            if not normalized_key.lower().startswith("vertex_"):
                continue
            parts = normalized_key.split("_", 2)
            if len(parts) != 3:
                continue
            _, idx, axis = parts
            if not idx.isdigit():
                continue
            grouped[int(idx)][axis.lower()] = value
        vertices = [
            (item.get("xcoordinate"), item.get("ycoordinate"), item.get("zcoordinate"))
            for _, item in sorted(grouped.items())
        ]
        return {
            "name": surface.get("Name"),
            "surface_type": surface.get("Surface_Type", "Wall"),
            "outside_boundary_condition": surface.get("Outside_Boundary_Condition", "Outdoors"),
            "construction_name": surface.get("Construction_Name", "DefaultConstruction"),
            "vertices": vertices,
        }

    @staticmethod
    def _idf_to_loads(zone_name: str, objects: dict[str, list[dict[str, Any]]]) -> dict[str, float]:
        loads: dict[str, float] = {}
        for people in objects.get("PEOPLE", []):
            if people.get("Zone_or_ZoneList_Name") == zone_name:
                value = people.get("People_per_Zone_Floor_Area")
                if value is not None:
                    loads["people_per_area"] = float(value)
                    break
        for lights in objects.get("LIGHTS", []):
            if lights.get("Zone_or_ZoneList_Name") == zone_name:
                value = lights.get("Watts_per_Zone_Floor_Area")
                if value is not None:
                    loads["lighting_w_per_m2"] = float(value)
                    break
        for equipment in objects.get("ELECTRICEQUIPMENT", []):
            if equipment.get("Zone_or_ZoneList_Name") == zone_name:
                value = equipment.get("Watts_per_Zone_Floor_Area")
                if value is not None:
                    loads["equipment_w_per_m2"] = float(value)
                    break
        return loads
