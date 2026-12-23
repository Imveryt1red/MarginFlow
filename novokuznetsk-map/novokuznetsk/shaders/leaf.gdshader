shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, depth_prepass_alpha;
// Деревья и кусты: карточки листвы и ствол из одного атласа. COLOR - затенение внутри кроны, COLOR.a - качание на ветру.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float wind : hint_range(0.0, 3.0) = 1.0;
uniform vec3 season : source_color = vec3(1.0);
varying float shade;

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
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALBEDO = mix(vec3(dot(c.rgb, vec3(0.3, 0.6, 0.1))), c.rgb, 0.82) * COLOR.rgb * shade * season * vec3(0.76, 0.80, 0.78);
	if (!FRONT_FACING) { NORMAL = -NORMAL; }
	NORMAL = normalize(mix(NORMAL, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz, 0.25));
	ROUGHNESS = 0.85;
	SPECULAR = 0.2;
	BACKLIGHT = c.rgb * 0.16;
}
