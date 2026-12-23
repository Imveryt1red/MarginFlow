shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Заборы: панель на слой массива, номер слоя - в COLOR.a, окраска - в COLOR.rgb.
uniform sampler2DArray panels : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
varying flat float layer;

// Compatibility отдаёт цвета текстур в sRGB и в нём же ждёт ALBEDO и EMISSION, остальные рендереры считают в линейном виде.
vec3 lin(vec3 c, bool srgb) { return srgb ? c * (c * (c * 0.305306 + 0.682171) + 0.012523) : c; }
vec3 enc(vec3 c, bool srgb) { return srgb ? max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416667)) - 0.055, vec3(0.0)) : c; }

void vertex() { layer = floor(COLOR.a * 255.0 + 0.5); }

void fragment() {
	vec4 c = texture(panels, vec3(UV, layer));
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.4;
	ALBEDO = enc(lin(c.rgb, OUTPUT_IS_SRGB) * COLOR.rgb * COLOR.rgb, OUTPUT_IS_SRGB);
	if (!FRONT_FACING) { NORMAL = -NORMAL; }
	ROUGHNESS = 0.8;
	SPECULAR = 0.3;
}
