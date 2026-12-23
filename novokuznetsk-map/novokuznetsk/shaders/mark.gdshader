shader_type spatial;
render_mode cull_back;
// Дорожная разметка: тонкие полосы чуть выше асфальта, истёртые шумом.
uniform sampler2DArray albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float wetness : hint_range(0.0, 1.0) = 0.0;
varying vec2 p;

// Compatibility отдаёт цвета текстур в sRGB и в нём же ждёт ALBEDO и EMISSION, остальные рендереры считают в линейном виде.
vec3 enc(vec3 c, bool srgb) { return srgb ? max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416667)) - 0.055, vec3(0.0)) : c; }

void vertex() {
	p = VERTEX.xz;
	vec4 v = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	v.xyz *= 0.9985;                                  // чуть ближе к камере, чтобы не мерцала вдали
	POSITION = PROJECTION_MATRIX * v;
}

void fragment() {
	float g = texture(albedo_tex, vec3(p * 0.4, 1.0)).a, m = texture(albedo_tex, vec3(p / 31.25, 5.0)).a;
	float worn = smoothstep(0.62, 0.95, g * 0.55 + m * 0.35 + COLOR.a * 0.35);
	ALBEDO = enc(mix(COLOR.rgb * COLOR.rgb * 0.92, vec3(0.055), worn * 0.8), OUTPUT_IS_SRGB);
	ROUGHNESS = mix(0.7, 0.2, wetness);
}
