shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_disabled, depth_prepass_alpha;
// Деревья и кусты: карточки листвы и ствол из одного атласа. COLOR - затенение внутри кроны, COLOR.a - качание на ветру.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float wind : hint_range(0.0, 3.0) = 1.0;
uniform vec3 season : source_color = vec3(1.0);
varying float shade;

// Compatibility отдаёт цвета текстур в sRGB и в нём же ждёт ALBEDO и EMISSION, остальные рендереры считают в линейном виде.
vec3 lin(vec3 c, bool srgb) { return srgb ? c * (c * (c * 0.305306 + 0.682171) + 0.012523) : c; }
vec3 enc(vec3 c, bool srgb) { return srgb ? max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416667)) - 0.055, vec3(0.0)) : c; }

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float h = fract(sin(dot(floor(o.xz * 2.0), vec2(12.9898, 78.233))) * 43758.5453);
	float t = TIME * (0.8 + 0.3 * h) + h * 31.0 + o.x * 0.05;
	float k = COLOR.a * COLOR.a * wind;
	VERTEX.x += (sin(t) * 0.09 + sin(t * 2.7 + VERTEX.y) * 0.035) * k;
	VERTEX.z += (cos(t * 0.83) * 0.07 + sin(t * 3.1 + VERTEX.x * 1.3) * 0.035) * k;
	shade = 0.86 + 0.26 * h;
}

void fragment() {
	vec4 c = texture(atlas, UV);
	c.rgb = lin(c.rgb, OUTPUT_IS_SRGB);
	if (UV.y < 0.5) {                                 // карточка листвы, повёрнутая ребром, превращается в полосы - прячем её
		vec3 g = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
		c.a *= smoothstep(0.06, 0.30, abs(PROJECTION_MATRIX[3][3] > 0.5 ? g.z : dot(g, VIEW)));
	}
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALBEDO = enc(mix(vec3(dot(c.rgb, vec3(0.3, 0.6, 0.1))), c.rgb, 0.82) * COLOR.rgb * shade * lin(season, OUTPUT_IS_SRGB) * vec3(0.76, 0.80, 0.78), OUTPUT_IS_SRGB);
	if (!FRONT_FACING) { NORMAL = -NORMAL; }
	NORMAL = normalize(mix(NORMAL, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz, 0.25));
	ROUGHNESS = 0.85;
	BACKLIGHT = c.rgb * vec3(0.30, 0.32, 0.14);        // лист просвечивает, а не блестит
}
