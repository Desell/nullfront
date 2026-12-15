class_name Biome
extends Resource
## One planetary biome (GDD §2 Phase 2, §3 Planetary Scale): ocean, ice,
## desert or volcanic. M2 only needs its id, name and the placeholder look of
## a planet seen from orbit; Landing Zones (M3) add their own data later.
##
## Owner: data (ADR 0004), read-only at runtime and the same on every peer.

## Content id, unique among biomes (`&"ice"`).
@export var id: StringName
## Name shown on screens (star map, planner).
@export var display_name := ""
## Flat-shaded palette material for the planet's placeholder sphere
## (GDD Appendix A; never the void purples, which belong to The Nothing).
@export var planet_material: Material
