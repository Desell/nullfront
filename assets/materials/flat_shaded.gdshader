// Nullfront flat-shaded material (GDD Appendix A: faceted low poly).
//
// Normals are rebuilt per pixel from screen-space derivatives of the
// view-space position, so every triangle lights as one hard facet no matter
// how the mesh normals were exported. Use it through the palette materials in
// assets/materials/palette/ rather than directly.
//
// Known limit: very thin sliver triangles can show speckled edge pixels,
// since derivatives are taken across 2x2 pixel quads. Fine for chunky
// hard-surface props; keep it in mind for M9's storm and debris meshes.
shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

uniform vec4 albedo : source_color = vec4(0.42, 0.43, 0.44, 1.0);
uniform float roughness : hint_range(0.0, 1.0) = 0.7;
uniform float metallic : hint_range(0.0, 1.0) = 0.3;
uniform float emission_energy : hint_range(0.0, 16.0) = 0.0;

void fragment() {
	NORMAL = normalize(cross(dFdy(VERTEX), dFdx(VERTEX)));
	ALBEDO = albedo.rgb;
	ROUGHNESS = roughness;
	METALLIC = metallic;
	EMISSION = albedo.rgb * emission_energy;
}
