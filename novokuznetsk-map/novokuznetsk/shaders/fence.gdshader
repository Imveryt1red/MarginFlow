shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Заборы: панель на слой массива, номер слоя - в COLOR.a, окраска - в COLOR.rgb.
uniform sampler2DArray panels : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
varying flat float layer;

void vertex() { layer = floor(COLOR.a * 255.0 + 0.5); }

void fragment() {
	vec4 c = texture(panels, vec3(UV, layer));
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.4;
	ALBEDO = c.rgb * COLOR.rgb * COLOR.rgb;
	if (!FRONT_FACING) { NORMAL = -NORMAL; }
	ROUGHNESS = 0.8;
	SPECULAR = 0.3;
}
