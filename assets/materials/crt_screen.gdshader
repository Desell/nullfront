// Shared CRT look for every diegetic 3D screen on the bridge (the pilot
// console's glass panels): dark glass, green line work in one of a few
// patterns, static scanlines and a soft edge falloff. Panels are thin boxes
// whose local X runs across and local Y up, so the pattern is drawn from the
// vertex position and the panel size, no UVs needed.
//
// Colours come from the palette (Palette "screen_green"), set by the script
// that applies the material (systems/ship/pilot_console.gd), never here.
shader_type spatial;
render_mode unshaded, cull_back, depth_draw_opaque;

// 0 plain (text overlay), 1 radar rings, 2 round gauge, 3 bars, 4 trace, 5 text lines.
uniform int pattern = 0;
uniform vec2 panel_size = vec2(0.3, 0.2);
uniform vec4 ink : source_color = vec4(0.23, 0.82, 0.44, 1.0);
uniform vec4 glass : source_color = vec4(0.01, 0.06, 0.03, 1.0);
uniform float brightness : hint_range(0.0, 4.0) = 1.4;
uniform float scan_step : hint_range(0.001, 0.02) = 0.004;
uniform float seed = 0.0;

varying vec2 local_xy;

float line(float d, float width) {
	return 1.0 - smoothstep(width * 0.5, width * 0.5 + 0.004 / max(panel_size.y, 0.05), abs(d));
}

void vertex() {
	local_xy = VERTEX.xy;
}

void fragment() {
	vec2 p = local_xy / panel_size.y; // height-normalised, y up, -0.5..0.5
	vec2 q = local_xy / panel_size + 0.5; // 0..1
	float lit = 0.0;
	if (pattern == 1) {
		float r = length(p);
		lit = max(line(fract(r * 4.0 + 0.0) - 0.5 + 0.5 - 0.5, 0.05) * step(r, 0.46), 0.0);
		lit = max(lit, line(p.x, 0.02) * step(abs(p.y), 0.46));
		lit = max(lit, line(p.y, 0.02) * step(abs(p.x), 0.46));
		float a = atan(p.y, p.x);
		lit = max(lit, step(r, 0.45) * smoothstep(0.5, 0.0, mod(a - TIME * 0.8 + seed, 6.2832)) * 0.6);
		lit = max(lit, step(length(p - vec2(0.12 + seed * 0.02, 0.1)), 0.018));
	} else if (pattern == 2) {
		float r = length(p);
		lit = line(r - 0.4, 0.03);
		float tick = step(0.82, fract(atan(p.y, p.x) * 8.0 / 6.2832 * 3.0)) * step(0.3, r) * step(r, 0.4);
		lit = max(lit, tick);
		lit = max(lit, line(p.x * 0.7 + p.y * 0.7, 0.03) * step(r, 0.33) * step(0.0, p.y));
	} else if (pattern == 3) {
		float col = floor(q.x * 9.0);
		float h = 0.25 + 0.6 * fract(sin(col * 12.9898 + seed) * 43758.5);
		lit = step(q.y, h) * step(0.18, fract(q.x * 9.0)) * step(0.1, q.y);
		lit = max(lit, line(q.y - 0.06, 0.03));
	} else if (pattern == 4) {
		float y = 0.5 + 0.28 * sin(q.x * 14.0 + seed) * sin(q.x * 3.0 + 1.0) + 0.08 * sin(q.x * 40.0);
		lit = line(q.y - y, 0.06);
		lit = max(lit, 0.35 * step(0.92, fract(q.x * 6.0)) + 0.35 * step(0.9, fract(q.y * 4.0)));
	} else if (pattern == 5) {
		float row = floor(q.y * 7.0);
		float len = 0.35 + 0.6 * fract(sin(row * 78.233 + seed) * 43758.5);
		lit = step(0.35, fract(q.y * 7.0)) * step(q.x, len) * step(0.06, q.x) * step(fract(q.x * 23.0), 0.7);
	}
	float border = 1.0 - smoothstep(0.0, 0.03, min(min(q.x, 1.0 - q.x), min(q.y, 1.0 - q.y)));
	lit = clamp(max(lit, border * 0.7), 0.0, 1.0);
	float scan = 0.82 + 0.18 * step(0.5, fract(local_xy.y / scan_step));
	float edge = 0.75 + 0.25 * (1.0 - length(q - 0.5) * 1.2);
	vec3 col = mix(glass.rgb, ink.rgb * brightness, lit) * scan * edge;
	ALBEDO = col;
}
