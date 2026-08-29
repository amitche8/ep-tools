# ep-tools
Tools for EnergyPlus

## Euclid-style bidirectional interface (Python)

This repository now includes a lightweight Python adapter for Rhino/Euclid-style
geometry and internal load assignment using EnergyPlus object structures
compatible with eppy workflows:

- `EuclidInterface.euclid_zone_to_idf_objects(...)` converts zone geometry and
  internal loads into EnergyPlus-style object dictionaries.
- `EuclidInterface.idf_objects_to_euclid_zone(...)` converts EnergyPlus objects
  back into Euclid-style geometry/load data.
- `EuclidInterface.apply_to_idf(...)` writes generated objects to an eppy `IDF`
  instance via `newidfobject`.
- `EuclidInterface.read_from_idf(...)` reads a zone's geometry and loads from an
  eppy `IDF` instance into Euclid-style data.
