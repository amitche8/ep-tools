from ep_tools import EuclidInterface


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
