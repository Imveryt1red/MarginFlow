shader_type spatial;
render_mode cull_back;
// Стекло секции светофора: energy = 0 - погашена, 1 - горит.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float energy = 0.0;

void fragment() {
	vec3 c = texture(atlas, UV).rgb;
	ALBEDO = c * 0.10 + 0.012;
	ROUGHNESS = 0.35;
	EMISSION = c * energy;
}
