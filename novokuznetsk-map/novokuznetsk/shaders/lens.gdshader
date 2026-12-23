shader_type spatial;
render_mode cull_back;
// Стекло секции светофора: energy = 0 - погашена, 1 - горит.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float energy = 0.0;

// Compatibility отдаёт цвета текстур в sRGB и в нём же ждёт ALBEDO и EMISSION, остальные рендереры считают в линейном виде.
vec3 lin(vec3 c, bool srgb) { return srgb ? c * (c * (c * 0.305306 + 0.682171) + 0.012523) : c; }
vec3 enc(vec3 c, bool srgb) { return srgb ? max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416667)) - 0.055, vec3(0.0)) : c; }

void fragment() {
	vec3 c = lin(texture(atlas, UV).rgb, OUTPUT_IS_SRGB);
	ALBEDO = enc(c * 0.10 + 0.012, OUTPUT_IS_SRGB);
	ROUGHNESS = 0.35;
	EMISSION = enc(c * energy, OUTPUT_IS_SRGB);
}
