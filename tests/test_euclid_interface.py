from ep_tools import EuclidInterface
import pytest


def _sample_surfaces():
    return [
        {
            "name": "ZoneA-Wall-1",
            "surface_type": "Wall",
            "outside_boundary_condition": "Outdoors",
            "construction_name": "WallConstruction",
            "vertices": [(0, 0, 0), (5, 0, 0), (5, 0, 3), (0, 0, 3)],
        }
    ]


def test_euclid_zone_to_idf_objects_includes_geometry_and_loads():
    interface = EuclidInterface()
    objects = interface.euclid_zone_to_idf_objects(
        zone_name="ZoneA",
        surfaces=_sample_surfaces(),
        internal_loads={
            "people_per_area": 0.1,
            "lighting_w_per_m2": 8.0,
            "equipment_w_per_m2": 12.0,
        },
    )

    assert objects["ZONE"][0]["Name"] == "ZoneA"
    assert objects["BUILDINGSURFACE:DETAILED"][0]["Zone_Name"] == "ZoneA"
    assert objects["PEOPLE"][0]["People_per_Zone_Floor_Area"] == 0.1
    assert objects["LIGHTS"][0]["Watts_per_Zone_Floor_Area"] == 8.0
    assert objects["ELECTRICEQUIPMENT"][0]["Watts_per_Zone_Floor_Area"] == 12.0


def test_idf_objects_to_euclid_zone_round_trip():
    interface = EuclidInterface()
    objects = interface.euclid_zone_to_idf_objects(
        zone_name="ZoneA",
        surfaces=_sample_surfaces(),
        internal_loads={"people_per_area": 0.1, "lighting_w_per_m2": 8.0},
    )
    euclid_zone = interface.idf_objects_to_euclid_zone(zone_name="ZoneA", objects=objects)

    assert euclid_zone["zone_name"] == "ZoneA"
    assert euclid_zone["surfaces"][0]["vertices"][0] == (0, 0, 0)
    assert euclid_zone["internal_loads"]["people_per_area"] == 0.1
    assert euclid_zone["internal_loads"]["lighting_w_per_m2"] == 8.0


def test_apply_to_idf_writes_objects_to_eppy_like_instance():
    class FakeIDF:
        def __init__(self):
            self.idfobjects = {}

        def newidfobject(self, object_type, **kwargs):
            self.idfobjects.setdefault(object_type, []).append(kwargs)

    idf = FakeIDF()
    interface = EuclidInterface(idf=idf)
    interface.apply_to_idf(
        zone_name="ZoneA",
        surfaces=_sample_surfaces(),
        internal_loads={"equipment_w_per_m2": 12.0},
    )

    assert len(idf.idfobjects["ZONE"]) == 1
    assert len(idf.idfobjects["BUILDINGSURFACE:DETAILED"]) == 1
    assert idf.idfobjects["ELECTRICEQUIPMENT"][0]["Zone_or_ZoneList_Name"] == "ZoneA"


def test_read_from_idf_requires_idf_instance():
    interface = EuclidInterface()

    with pytest.raises(ValueError):
        interface.read_from_idf("ZoneA")


def test_read_from_idf_reads_geometry_and_loads():
    class FakeIDF:
        def __init__(self):
            self.idfobjects = {
                "BUILDINGSURFACE:DETAILED": [
                    {
                        "Name": "ZoneA-Wall-1",
                        "Zone_Name": "ZoneA",
                        "Surface_Type": "Wall",
                        "Outside_Boundary_Condition": "Outdoors",
                        "Construction_Name": "WallConstruction",
                        "Vertex_1_Xcoordinate": 0,
                        "Vertex_1_Ycoordinate": 0,
                        "Vertex_1_Zcoordinate": 0,
                        "Vertex_2_Xcoordinate": 1,
                        "Vertex_2_Ycoordinate": 0,
                        "Vertex_2_Zcoordinate": 0,
                        "Vertex_3_Xcoordinate": 1,
                        "Vertex_3_Ycoordinate": 0,
                        "Vertex_3_Zcoordinate": 1,
                        "Vertex_4_Xcoordinate": 0,
                        "Vertex_4_Ycoordinate": 0,
                        "Vertex_4_Zcoordinate": 1,
                    }
                ],
                "PEOPLE": [
                    {
                        "Zone_or_ZoneList_Name": "ZoneA",
                        "People_per_Zone_Floor_Area": 0.2,
                    }
                ],
                "LIGHTS": [],
                "ELECTRICEQUIPMENT": [
                    {
                        "Zone_or_ZoneList_Name": "ZoneA",
                        "Watts_per_Zone_Floor_Area": 10.0,
                    }
                ],
            }

    interface = EuclidInterface(idf=FakeIDF())
    zone = interface.read_from_idf("ZoneA")

    assert zone["zone_name"] == "ZoneA"
    assert zone["surfaces"][0]["vertices"][3] == (0, 0, 1)
    assert zone["internal_loads"]["people_per_area"] == 0.2
    assert zone["internal_loads"]["equipment_w_per_m2"] == 10.0


def test_idf_objects_to_euclid_zone_skips_none_load_entries():
    interface = EuclidInterface()
    objects = {
        "BUILDINGSURFACE:DETAILED": [],
        "PEOPLE": [
            {"Zone_or_ZoneList_Name": "ZoneA", "People_per_Zone_Floor_Area": None},
            {"Zone_or_ZoneList_Name": "ZoneA", "People_per_Zone_Floor_Area": 0.12},
        ],
    }

    zone = interface.idf_objects_to_euclid_zone("ZoneA", objects)
    assert zone["internal_loads"]["people_per_area"] == 0.12


def test_idf_objects_to_euclid_zone_parses_lowercase_vertex_keys():
    interface = EuclidInterface()
    objects = {
        "BUILDINGSURFACE:DETAILED": [
            {
                "Zone_Name": "ZoneA",
                "vertex_1_xcoordinate": 0,
                "vertex_1_ycoordinate": 0,
                "vertex_1_zcoordinate": 0,
                "vertex_2_xcoordinate": 1,
                "vertex_2_ycoordinate": 0,
                "vertex_2_zcoordinate": 0,
            }
        ]
    }
    zone = interface.idf_objects_to_euclid_zone("ZoneA", objects)

    assert zone["surfaces"][0]["vertices"] == [(0, 0, 0), (1, 0, 0)]
