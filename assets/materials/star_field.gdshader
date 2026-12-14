// Near star field / space dust around the exterior camera.
// Each instance's position wraps inside a box centred on the camera, so a
// few thousand faceted points stream past forever without being moved on the
// CPU. Points shrink to nothing near the box edge so the wrap never pops, and
// stretch along the ship's velocity into short streaks at cruise speed.
shader_type spatial;
render_mode unshaded, world_vertex_coords, shadows_disabled, fog_disabled;

uniform float box_size = 600.0;
uniform vec3 velocity = vec3(0.0); // ship velocity in the universe, m/s
uniform float streak_seconds = 0.03;
uniform vec4 color : source_color = vec4(0.91, 0.93, 0.95, 1.0);
uniform float energy = 2.5;

void vertex() {
	vec3 origin = MODEL_MATRIX[3].xyz;
	vec3 cam = CAMERA_POSITION_WORLD;
	float half_box = 0.5 * box_size;
	vec3 rel = mod(origin - cam + half_box, box_size) - half_box;
	float edge = max(max(abs(rel.x), abs(rel.y)), abs(rel.z)) / half_box;
	vec3 local = (VERTEX - origin) * (1.0 - smoothstep(0.7, 1.0, edge));
	float speed = length(velocity);
	if (speed > 0.01) {
		vec3 dir = velocity / speed;
		local += dir * dot(local, dir) * speed * streak_seconds;
	}
	VERTEX = cam + rel + local;
}

void fragment() {
	ALBEDO = color.rgb * energy;
}
