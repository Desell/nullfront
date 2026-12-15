@tool
class_name ShipWindow
extends Resource
## A viewport in a ShipSpace wall. The pane shows the exterior universe.
## Data (ADR 0004): read-only at runtime, the same on every peer. GDD §3.

## Wall the window is in.
@export var side: ShipSpace.Side = ShipSpace.Side.NORTH
## Centre of the window along the wall, as a world x (north/south walls) or
## z (west/east walls), in metres.
@export var center := 0.0
## Width of the pane, in metres.
@export_range(0.1, 10.0, 0.05, "or_greater", "suffix:m") var width := 1.5
## Height of the sill above the floor, in metres.
@export_range(0.0, 10.0, 0.05, "or_greater", "suffix:m") var sill := 1.0
## Height of the pane, in metres.
@export_range(0.1, 10.0, 0.05, "or_greater", "suffix:m") var height := 1.2
