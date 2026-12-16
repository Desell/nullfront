class_name PaintedLook
extends RefCounted
## The hand-painted look for ship interior models (paint blotches, dirt, edge wear).
## One place to swap or retire the look: `apply` puts the painted shader on every
## surface of a model, keeping the palette colour, roughness, metallic and emission
## of the material it replaces. See docs/art/STYLE_BAY.md.

const PAINTED := preload("res://assets/materials/painted_flat.gdshader")
const PARAMS: Array[String] = ["albedo", "roughness", "metallic", "emission_energy"]


## Applies the painted look to `node` and everything under it. `on = false` removes it.
static func apply(node: Node, on: bool = true) -> void:
	for child: Node in node.get_children():
		apply(child, on)
	var mi := node as MeshInstance3D
	if mi == null or mi.mesh == null or mi.material_override != null:
		return  # no mesh, or a mesh with its own material (windows)
	for s: int in mi.mesh.get_surface_count():
		if not on:
			mi.set_surface_override_material(s, null)
			continue
		var base := mi.mesh.surface_get_material(s) as ShaderMaterial
		if base == null:
			continue
		var m := ShaderMaterial.new()
		m.shader = PAINTED
		for p: String in PARAMS:
			m.set_shader_parameter(p, base.get_shader_parameter(p))
		mi.set_surface_override_material(s, m)
