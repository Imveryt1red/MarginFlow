shader_type spatial;
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Пятно света под фонарём. Вблизи его сменяет настоящий источник света, если они включены (everywhere = 0).
uniform float night : hint_range(0.0, 1.0) = 0.0;
uniform float everywhere : hint_range(0.0, 1.0) = 0.0;
varying float fade;

// Compatibility отдаёт цвета текстур в sRGB и в нём же ждёт ALBEDO и EMISSION, остальные рендереры считают в линейном виде.
vec3 enc(vec3 c, bool srgb) { return srgb ? max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416667)) - 0.055, vec3(0.0)) : c; }

void vertex() {
	vec4 v = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	float d = length(v.xyz);
	fade = max(everywhere, clamp(length((MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz) / 85.0 - 1.0, 0.0, 1.0));
	v.xyz *= 1.0 - min(0.9 / d, 0.1);               // чуть ближе к камере, чтобы не тонуть в земле
	POSITION = PROJECTION_MATRIX * v;
}

void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	float r = clamp(1.0 - dot(q, q), 0.0, 1.0);
	// Там, где настоящих источников нет вовсе, пятна видны и вблизи: они слабее, чтобы сквозь свет был виден асфальт.
	ALBEDO = enc(vec3(1.0, 0.64, 0.29) * r * r * mix(0.20, 0.09, everywhere) * night * fade, OUTPUT_IS_SRGB);
}
