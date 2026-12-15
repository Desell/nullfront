class_name PowerCircuit
extends Resource
## One ship power circuit, fed through a breaker in Engineering.
## Content lives in data/ship/circuits/*.tres.
## Data (ADR 0004): read-only at runtime, the same on every peer.

@export var id: StringName
@export var display_name := ""
@export_multiline var description := ""
@export var starts_on := true
