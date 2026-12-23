shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
// Дома и всё твёрдое: материал стены (массив mat_*) плюс проёмы (массив open_*) в сетке фасада.
// COLOR - окраска и загрязнение, UV - номер ячейки (шаг окон, этаж), UV2 - метры,
// CUSTOM0.x = материал (5 бит), проём (6), зерно случайности (8), флаги (1 - светится само, 2 - один и тот же проём, 4 - без ночного света, 8 - швы панелей, 16 - позолота).

uniform sampler2DArray mat_a : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray mat_n : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray open_a : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2DArray open_n : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float night : hint_range(0.0, 1.0) = 0.0;
uniform float lit_windows : hint_range(0.0, 1.0) = 0.45;
uniform float wetness : hint_range(0.0, 1.0) = 0.0;

varying flat vec4 id;
varying vec3 wn;

const float SIZE[28] = float[](3.0, 3.0, 3.0, 2.08, 2.08, 1.6, 1.76, 1.6, 1.6, 4.0, 2.4, 1.6, 2.4, 1.6, 1.6, 2.0, 1.82, 1.75, 2.4, 3.0, 3.0, 2.0, 2.0, 3.0, 1.2, 1.2, 3.0, 2.0);
const float VARS[64] = float[](1.0, 7.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 4.0, 1.0, 1.0, 1.0, 2.0, 1.0, 2.0, 1.0, 6.0, 1.0, 1.0, 1.0, 1.0, 1.0, 2.0, 1.0, 4.0, 1.0, 1.0, 1.0, 1.0, 3.0, 1.0, 1.0,
	2.0, 1.0, 4.0, 1.0, 1.0, 1.0, 3.0, 1.0, 1.0, 2.0, 1.0, 3.0, 1.0, 1.0, 1.0, 2.0, 1.0, 2.0, 1.0, 1.0, 3.0, 1.0, 1.0, 1.0, 1.0, 1.0, 2.0, 1.0, 2.0, 1.0, 1.0, 1.0);

float hash(vec3 q) {
	q = fract(q * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yxz + 33.33);
	return fract((q.x + q.y) * q.z);
}

// Compatibility отдаёт цвета текстур в sRGB и в нём же ждёт ALBEDO и EMISSION, остальные рендереры считают в линейном виде.
vec3 lin(vec3 c, bool srgb) { return srgb ? c * (c * (c * 0.305306 + 0.682171) + 0.012523) : c; }
vec3 enc(vec3 c, bool srgb) { return srgb ? max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416667)) - 0.055, vec3(0.0)) : c; }

void vertex() {
	int k = int(CUSTOM0.x);
	id = vec4(float(k & 31), float((k >> 5) & 63), float((k >> 11) & 255), float(k >> 19));
	wn = NORMAL;
}

void fragment() {
	int m = int(id.x), fl = int(id.w);
	vec2 uv = UV2 / SIZE[m];
	vec4 a = texture(mat_a, vec3(uv.x, -uv.y, id.x)), n = texture(mat_n, vec3(uv.x, -uv.y, id.x));
	float high = smoothstep(0.03, 0.14, min(length(dFdx(UV2)), length(dFdy(UV2))));      // издалека повтор плитки виден сеткой, там хватает среднего цвета
	if (high > 0.0) { a.rgb = mix(a.rgb, textureLod(mat_a, vec3(0.5, 0.5, id.x), 10.0).rgb, high * 0.85); }
	a.rgb = lin(a.rgb, OUTPUT_IS_SRGB);
	float macro = texture(mat_a, vec3(UV2 / 23.0, 2.0)).a * 0.6 + texture(mat_a, vec3(UV2 / 9.0, 1.0)).a * 0.4;
	vec3 tint = COLOR.rgb * COLOR.rgb;
	vec3 c = a.rgb * tint * (1.0 - COLOR.a * 0.40 * smoothstep(0.35, 0.85, macro));
	float rough = n.b, ao = n.a, metal = 0.0;
	vec2 nn = n.rg * 2.0 - 1.0;
	vec3 emis = vec3(0.0);
	if ((fl & 1) != 0) { emis = c * (0.25 + night * 3.0); }
	if ((fl & 16) != 0) { metal = 0.92; rough = 0.24; ao = 1.0; }       // позолота
	if ((fl & 8) != 0) {                                  // швы между панелями
		vec2 f = fract(UV), w = fwidth(UV) * vec2(3.2, 2.8), d = min(f, 1.0 - f) * vec2(3.2, 2.8);
		vec2 j = (1.0 - smoothstep(vec2(0.010), vec2(0.022) + w * 1.2, d)) * clamp(0.05 / (w + 0.02), 0.0, 1.0);
		c *= 1.0 - 0.45 * max(j.x, j.y);
	}
	if (id.y > 0.5) {
		vec2 cell = floor(UV), f = fract(UV), dx = dFdx(UV), dy = dFdy(UV);
		float h = hash(vec3(cell + 7.0, id.z + 3.0)), h2 = hash(vec3(cell.yx + 19.0, id.z + 11.0));
		float k = (fl & 2) != 0 ? mod(id.z, VARS[int(id.y)]) : floor(h * VARS[int(id.y)] * 0.9999);
		vec3 q = vec3(f.x, 1.0 - f.y, id.y + k);
		vec4 o = textureGrad(open_a, q, vec2(dx.x, -dx.y), vec2(dy.x, -dy.y)), on = textureGrad(open_n, q, vec2(dx.x, -dx.y), vec2(dy.x, -dy.y));
		vec3 oc = lin(o.rgb, OUTPUT_IS_SRGB);
		if (id.y > 59.5 && id.y < 61.5) { oc *= tint; }
		c = mix(c, oc, o.a);
		rough = mix(rough, on.b, o.a);
		nn = mix(nn, on.rg * 2.0 - 1.0, o.a);
		ao = mix(ao, 1.0, o.a);
		float glass = smoothstep(0.30, 0.12, on.b) * o.a;
		metal = glass * 0.25;
		if ((fl & 4) == 0) {
			float lit = step(h2, lit_windows) * night;
			vec3 lamp = mix(vec3(1.0, 0.72, 0.42), vec3(0.95, 0.92, 0.80), step(0.6, fract(h2 * 37.0)));
			emis += lamp * on.a * o.a * lit * glass * (0.5 + 0.9 * fract(h2 * 91.0)) * 1.6;
		}
	}
	NORMAL_MAP = vec3(nn * 0.5 + 0.5, 1.0);
	NORMAL_MAP_DEPTH = 1.0;
	ALBEDO = enc(c, OUTPUT_IS_SRGB);
	ROUGHNESS = mix(rough, 0.25, wetness * step(0.5, wn.y));
	METALLIC = metal;
	SPECULAR = 0.45;
	AO = ao;
	AO_LIGHT_AFFECT = 0.35;
	EMISSION = enc(emis, OUTPUT_IS_SRGB);
}
