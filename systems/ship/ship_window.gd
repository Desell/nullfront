@tool
class_name ShipWindow
extends Resource
## A viewport in a ShipSpace wall. The pane shows the exterior universe.
## Data (ADR 0004): read-only at runtime, the same on every peer.

@export var side: ShipSpace.Side = ShipSpace.Side.NORTH
## Centre of the window along the wall, as a world x (north/south walls) or
## z (west/east walls), in metres.
@export var center := 0.0
## Width, height of the sill above the floor, and pane height, in metres.
@export var width := 1.5
@export var sill := 1.0
@export var height := 1.2
