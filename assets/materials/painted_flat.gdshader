// Flat-shaded palette look plus a hand-painted feel (docs/art/STYLE_BAY.md).
//
// Same hard facets as flat_shaded.gdshader, with world-space paint variation:
// soft blotchy value noise, a dirt gradient toward the floor and faint
// brush streaks. It needs no UVs, so every palette model gets it unchanged.
shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

uniform vec4 albedo : source_color = vec4(0.42, 0.43, 0.44, 1.0);
uniform float roughness : hint_range(0.0, 1.0) = 0.7;
uniform float metallic : hint_range(0.0, 1.0) = 0.3;
uniform float emission_energy : hint_range(0.0, 16.0) = 0.0;
uniform float paint_strength : hint_range(0.0, 0.5) = 0.16;
uniform float dirt_height = 0.7;
uniform float dirt_strength : hint_range(0.0, 1.0) = 0.35;
uniform float grime_strength : hint_range(0.0, 1.0) = 0.4;
uniform float wear_strength : hint_range(0.0, 1.0) = 0.9;
uniform float edge_highlight : hint_range(0.0, 1.0) = 0.0;

varying vec3 world_pos;

float hash(vec3 p) {
	p = fract(p * 0.3183099 + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float vnoise(vec3 x) {
	vec3 i = floor(x);
	vec3 f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y),
		f.z);
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	NORMAL = normalize(cross(dFdy(VERTEX), dFdx(VERTEX)));
	float blotch = vnoise(world_pos * 2.3) * 0.6 + vnoise(world_pos * 7.0) * 0.4;
	float streak = vnoise(vec3(world_pos.x * 22.0, world_pos.y * 1.5, world_pos.z * 22.0));
	float paint = (blotch - 0.5) * 2.0 * paint_strength + (streak - 0.5) * paint_strength * 0.5;
	float dirt = (1.0 - smoothstep(0.0, dirt_height, world_pos.y)) * dirt_strength;
	// Grime: vertical stains that run down walls plus scuffs, tinted warm-brown.
	float drip = smoothstep(0.55, 0.85, vnoise(vec3(world_pos.x * 5.0, world_pos.y * 0.7, world_pos.z * 5.0)));
	float scuff = smoothstep(0.62, 0.9, vnoise(world_pos * 9.0));
	float grime = clamp(drip * 0.8 + scuff * 0.5, 0.0, 1.0) * grime_strength;
	vec3 col = albedo.rgb * (1.0 + paint) * (1.0 - dirt * 0.5);
	col = mix(col, col * vec3(0.55, 0.5, 0.42), grime);
	// Large-scale warm/cool drift so flat panels are never one colour.
	col *= mix(vec3(0.94, 1.0, 1.03), vec3(1.05, 1.0, 0.93), vnoise(world_pos * 0.9));
	// Edge wear: bevel faces (vertex colour red, from Blender) chip to bright metal and rust.
	float chip = smoothstep(0.3, 0.6, vnoise(world_pos * 13.0));
	// Bevel faces always catch the light a little, so edges read as in the Blender renders.
	col *= 1.0 + COLOR.r * edge_highlight;
	float wear = COLOR.r * chip * wear_strength;
	vec3 rust = vec3(0.6, 0.33, 0.14);
	col = mix(col, mix(col * 1.4 + 0.04, rust, step(0.55, vnoise(world_pos * 21.0))), wear);
	if (emission_energy > 0.0) {
		col = albedo.rgb;
	}
	ALBEDO = col;
	ROUGHNESS = roughness;
	METALLIC = metallic;
	EMISSION = albedo.rgb * emission_energy;
}
