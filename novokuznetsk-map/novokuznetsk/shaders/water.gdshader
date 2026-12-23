shader_type spatial;
render_mode cull_back, specular_schlick_ggx;
// Томь и пруды.
uniform sampler2D waves : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 deep : source_color = vec3(0.105, 0.150, 0.125);
uniform vec3 shallow : source_color = vec3(0.240, 0.265, 0.190);
uniform float speed = 0.35;
varying vec3 w;

void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec2 q = mod(w.xz, 4000.0);
	vec2 a = texture(waves, q / 7.0 + vec2(TIME * 0.021, TIME * 0.013) * speed * 3.0).xy + texture(waves, q / 17.0 - vec2(TIME * 0.011, -TIME * 0.009) * speed * 3.0).xy + texture(waves, q / 61.0).xy - 1.5;
	float d = length(VERTEX);
	vec3 n = normalize(vec3(a.x * 0.55, 1.0, a.y * 0.55) * vec3(1.0 / (1.0 + d * 0.012), 1.0, 1.0 / (1.0 + d * 0.012)));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	ALBEDO = mix(shallow, deep, clamp(f + 0.35, 0.0, 1.0));
	ROUGHNESS = 0.06 + clamp(d * 0.0004, 0.0, 0.16);
	SPECULAR = 0.6;
	METALLIC = 0.0;
}
