# data/

Game content as Godot `Resource` files (`.tres`): items, biomes, planets,
merits/flaws and ship modules. Content is data, not code, so it can be added
without code changes (see docs/PLAN.md, Ground Rules).

* `ship/ship_layout.tres`: the ship interior (rooms, corridors, windows,
  hatches). `ShipGreybox` builds the walls from it, so change the ship here.
* `ship/circuits/*.tres`: power circuits; each Engineering breaker feeds one.
* `star_systems/generation_rules.tres`: every range a star system is
  generated from (planet count, orbits, countdown, landing windows,
  anomalies). `StarSystemGenerator` builds a system from it and a seed.
* `biomes/*.tres`: planet biomes (GDD §3: ocean, ice, desert, volcanic) and
  their placeholder planet material.
