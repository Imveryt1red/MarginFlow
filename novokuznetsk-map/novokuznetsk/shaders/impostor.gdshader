shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_disabled;
// Дальние деревья: две скрещённые карточки, порода - в INSTANCE_CUSTOM.x.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 season : source_color = vec3(1.0);
varying float shade;

// Compatibility отдаёт цвета текстур в sRGB и в нём же ждёт ALBEDO и EMISSION, остальные рендереры считают в линейном виде.
vec3 lin(vec3 c, bool srgb) { return srgb ? c * (c * (c * 0.305306 + 0.682171) + 0.012523) : c; }
vec3 enc(vec3 c, bool srgb) { return srgb ? max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416667)) - 0.055, vec3(0.0)) : c; }

void vertex() {
	float cell = INSTANCE_CUSTOM.x * 2.0 + COLOR.r;
	UV = (vec2(mod(cell, 4.0), floor(cell / 4.0)) + mix(vec2(0.006), vec2(0.994), UV)) / 4.0;
	vec3 o = MODEL_MATRIX[3].xyz;
	shade = 0.86 + 0.26 * fract(sin(dot(floor(o.xz * 2.0), vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	vec4 c = texture(atlas, UV);
	c.rgb = lin(c.rgb, OUTPUT_IS_SRGB);
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.38;
	ALBEDO = enc(mix(vec3(dot(c.rgb, vec3(0.3, 0.6, 0.1))), c.rgb, 0.82) * shade * lin(season, OUTPUT_IS_SRGB) * vec3(0.76, 0.80, 0.78), OUTPUT_IS_SRGB);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz * 0.8 + VIEW * 0.45);
	ROUGHNESS = 1.0;
}
