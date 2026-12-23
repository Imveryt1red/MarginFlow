shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
// Дальний план: рельеф с кронами (COLOR.a = 0), стены с сеткой окон (0.33), крыши (0.67).
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float night : hint_range(0.0, 1.0) = 0.0;
uniform float lit_windows : hint_range(0.0, 1.0) = 0.45;
uniform vec3 season : source_color = vec3(1.0);
varying flat float kind;
varying flat float seed;

// Compatibility отдаёт цвета текстур в sRGB и в нём же ждёт ALBEDO и EMISSION, остальные рендереры считают в линейном виде.
vec3 lin(vec3 c, bool srgb) { return srgb ? c * (c * (c * 0.305306 + 0.682171) + 0.012523) : c; }
vec3 enc(vec3 c, bool srgb) { return srgb ? max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416667)) - 0.055, vec3(0.0)) : c; }

void vertex() {
	kind = COLOR.a;
	seed = floor(dot(VERTEX.xz, vec2(0.13, 0.29)));
}

void fragment() {
	ROUGHNESS = 0.9;
	SPECULAR = 0.2;
	if (kind < 0.2) {
		vec4 c = texture(atlas, UV);
		ALBEDO = enc(lin(c.rgb, OUTPUT_IS_SRGB) * mix(vec3(1.0), lin(season, OUTPUT_IS_SRGB), c.a), OUTPUT_IS_SRGB);
		ROUGHNESS = mix(0.12, 0.95, c.a);
		SPECULAR = mix(0.6, 0.15, c.a);
	} else {
		vec3 c = COLOR.rgb * COLOR.rgb;
		if (kind < 0.5) {
			vec2 f = fract(UV2), w = fwidth(UV2);
			float a = smoothstep(0.26, 0.26 + w.x, f.x) * (1.0 - smoothstep(0.74 - w.x, 0.74, f.x)) * smoothstep(0.30, 0.30 + w.y, f.y) * (1.0 - smoothstep(0.82 - w.y, 0.82, f.y));
			float k = clamp(1.6 - max(w.x, w.y) * 1.6, 0.0, 1.0);
			a = mix(0.24, a, k) * step(0.0, UV2.y);
			vec2 cell = floor(UV2);
			float h = fract(sin(dot(cell, vec2(12.9898, 78.233)) + seed) * 43758.5453);
			c = mix(c, vec3(0.05, 0.065, 0.08), a * 0.8);
			EMISSION = enc(mix(vec3(1.0, 0.72, 0.42), vec3(0.95, 0.92, 0.80), step(0.6, fract(h * 37.0))) * a * night * mix(lit_windows, step(h, lit_windows), k) * 1.1, OUTPUT_IS_SRGB);
		}
		ALBEDO = enc(c, OUTPUT_IS_SRGB);
	}
}
