class_name PowerCircuit
extends Resource
## One ship power circuit, fed through a breaker in Engineering.
## Content lives in data/ship/circuits/*.tres.
## Data (ADR 0004): read-only at runtime, the same on every peer. GDD §3.

## Stable content id, e.g. &"lights_galley" (ADR 0004).
@export var id: StringName
## Name shown on the breaker's prompt.
@export var display_name := ""
## What the circuit feeds (designer notes).
@export_multiline var description := ""
## Breaker position when the ship starts.
@export var starts_on := true
