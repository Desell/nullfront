// Screen-space ink outline for the concept-art look (docs/art/STYLE_BAY.md).
//
// A full-screen quad that draws dark lines where the scene's depth has a
// silhouette or a crease. On a flat surface 1/depth is linear in screen space,
// so its second difference is zero there and spikes only at edges. No mesh
// data is needed, so any model gets the same line weight and the look can be
// swapped or turned off in one place.
shader_type spatial;
render_mode unshaded, depth_test_disabled, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec4 ink : source_color = vec4(0.04, 0.05, 0.07, 1.0);
uniform float thickness_px : hint_range(0.5, 4.0) = 1.8;
uniform float sensitivity : hint_range(0.1, 40.0) = 16.0;
uniform float max_alpha : hint_range(0.0, 1.0) = 0.9;

float inv_depth(vec2 uv, mat4 inv_proj) {
	float d = texture(depth_tex, uv).x;
	vec4 v = inv_proj * vec4(uv * 2.0 - 1.0, d, 1.0);
	return -v.w / v.z; // 1 / view-space distance
}

void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}

void fragment() {
	vec2 px = thickness_px / vec2(textureSize(depth_tex, 0));
	float c = inv_depth(SCREEN_UV, INV_PROJECTION_MATRIX);
	float l = inv_depth(SCREEN_UV - vec2(px.x, 0.0), INV_PROJECTION_MATRIX);
	float r = inv_depth(SCREEN_UV + vec2(px.x, 0.0), INV_PROJECTION_MATRIX);
	float u = inv_depth(SCREEN_UV - vec2(0.0, px.y), INV_PROJECTION_MATRIX);
	float d = inv_depth(SCREEN_UV + vec2(0.0, px.y), INV_PROJECTION_MATRIX);
	float lap = max(abs(l + r - 2.0 * c), abs(u + d - 2.0 * c)) / max(c, 1e-5);
	float edge = smoothstep(0.0, 1.0, lap * sensitivity * 20.0 - 0.15);
	ALBEDO = ink.rgb;
	ALPHA = edge * max_alpha;
}
