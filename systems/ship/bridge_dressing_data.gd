class_name BridgeDressingData
extends Resource
## The bridge's props (data/ship/bridge_props.tres).

## Every placed prop.
@export var props: Array[BridgeProp] = []


## The prop with this id, or null.
func find(id: StringName) -> BridgeProp:
	for p: BridgeProp in props:
		if p.id == id:
			return p
	return null
