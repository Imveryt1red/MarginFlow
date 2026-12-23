shader_type spatial;
render_mode cull_back;
// Вывески, таблички с адресами, дорожные знаки. COLOR.a - насколько ярко светится ночью.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float night : hint_range(0.0, 1.0) = 0.0;

// Compatibility отдаёт цвета текстур в sRGB и в нём же ждёт ALBEDO и EMISSION, остальные рендереры считают в линейном виде.
vec3 lin(vec3 c, bool srgb) { return srgb ? c * (c * (c * 0.305306 + 0.682171) + 0.012523) : c; }
vec3 enc(vec3 c, bool srgb) { return srgb ? max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416667)) - 0.055, vec3(0.0)) : c; }

void vertex() {
	vec4 v = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	v.xyz *= 0.9995;
	POSITION = PROJECTION_MATRIX * v;
}

void fragment() {
	vec4 c = texture(atlas, UV);
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	c.rgb = lin(c.rgb, OUTPUT_IS_SRGB) * COLOR.rgb;
	ALBEDO = enc(c.rgb, OUTPUT_IS_SRGB);
	EMISSION = enc(c.rgb * COLOR.a * night * 1.4, OUTPUT_IS_SRGB);
	ROUGHNESS = 0.5;
}
