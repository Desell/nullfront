# Clear arrival and the first star map readout (proposal)

* **Date:** 2026-12-16
* **By:** Claude, open for review (QA playtest of main 15eff9c; first part of #72)

The ship no longer arrives inside the placeholder asteroid field: in the playtest, flying straight ahead wrecked the hull within 15 seconds. Proposed, not designed: the field sits off the starboard bow (centre 2.4 km to starboard and 2.6 km ahead, 1.4 km radius), nothing within 1.2 km of the arrival point, and no rock within 500 m of the straight line from the arrival point to the star, any planet or any anomaly, so every body can be flown to directly. The three "something to bump into" rocks moved to the field's near edge. Tuning data in `scenes/exterior/universe.tscn` / `AsteroidField`.

The bridge star map shows the current system top-down (up = the way the ship faced on arrival): star, orbits, planets numbered and told apart by shape, anomalies, and the ship; beside it the distance from the ship to the surface of the star and of each planet, updated four times a second, and the anomaly count. Everything is drawn as unscanned (outlines, no biome names), because scans (#74) are what reveal a planet's biome. Selecting a destination, time and fuel costs, the storm and the jump are still #72's remaining work.
