// Ship viewport glass. Shows the exterior universe, which is rendered by
// ExteriorView in its own world from a camera that mirrors the player's.
// Sampling at SCREEN_UV lines the two renders up pixel for pixel, so the
// interior never moves while space slides past outside.
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, fog_disabled;

uniform sampler2D exterior : source_color, filter_linear, repeat_disable;
uniform vec4 tint : source_color = vec4(0.18, 0.77, 0.71, 1.0);
uniform float tint_amount : hint_range(0.0, 1.0) = 0.05;

void fragment() {
	vec3 outside = texture(exterior, SCREEN_UV).rgb;
	ALBEDO = mix(outside, tint.rgb, tint_amount);
}
