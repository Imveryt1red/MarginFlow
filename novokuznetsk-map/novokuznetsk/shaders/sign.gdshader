shader_type spatial;
render_mode cull_back;
// Вывески, таблички с адресами, дорожные знаки. COLOR.a - насколько ярко светится ночью.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float night : hint_range(0.0, 1.0) = 0.0;

void vertex() {
	vec4 v = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	v.xyz *= 0.9995;
	POSITION = PROJECTION_MATRIX * v;
}

void fragment() {
	vec4 c = texture(atlas, UV);
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALBEDO = c.rgb * COLOR.rgb;
	EMISSION = c.rgb * COLOR.rgb * COLOR.a * night * 1.4;
	ROUGHNESS = 0.5;
}
