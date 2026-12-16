class_name AnomalyData
extends Resource
## One generated anomaly of a StarSystem: something the long-range scanner
## can investigate (GDD §2 Phase 1). What anomalies are is not designed yet,
## so M2 gives them only an id and a position.
##
## Owner: built by StarSystemGenerator from the system's seed; read-only
## afterwards and identical on every peer that uses the same seed.

## Id within its system (`&"anomaly_1"`).
@export var id: StringName
## Position in universe space, in metres (the ship arrives at the origin).
@export var position := Vector3.ZERO
