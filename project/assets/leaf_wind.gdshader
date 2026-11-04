// 叶片随风：顶点按高度 + 世界坐标相位摆动，单片叶子再叠一层高频抖动。
// 只给树/灌木的叶片材质用；树干不套这个着色器。
shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform vec4 leaf_color : source_color = vec4(0.24, 0.42, 0.17, 1.0);
uniform float wind_strength : hint_range(0.0, 0.4) = 0.07;
uniform float wind_speed : hint_range(0.0, 4.0) = 1.15;
uniform vec2 wind_dir = vec2(0.85, 0.53);
uniform float height_norm = 5.0;

void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h = clamp(VERTEX.y / height_norm, 0.0, 1.0);
	float t = TIME * wind_speed;
	// 低频整枝摆动（同一棵树相位一致）
	float sway = sin(t * 0.9 + wp.x * 0.16 + wp.z * 0.13) * 0.65
			+ sin(t * 0.53 + wp.z * 0.08 + 1.7) * 0.35;
	// 单片叶子的抖动：世界坐标做高频相位，叶子之间不同步
	float n = sin(t * 3.3 + wp.x * 4.1 + wp.y * 3.7 + wp.z * 2.9)
			+ 0.5 * sin(t * 5.7 - wp.x * 7.3 + wp.z * 6.1);
	float amp = wind_strength * (0.20 + 0.80 * h);
	VERTEX.x += (wind_dir.x * sway * 1.6 + n * 0.45) * amp;
	VERTEX.z += (wind_dir.y * sway * 1.6 + n * 0.40) * amp;
	VERTEX.y += n * 0.05 * amp;
}

void fragment() {
	ALBEDO = leaf_color.rgb * COLOR.rgb;
	ROUGHNESS = 0.88;
	SPECULAR = 0.25;
	METALLIC = 0.0;
}
