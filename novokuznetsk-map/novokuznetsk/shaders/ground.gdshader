shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
// Земля и дороги. Один материал на все покрытия: номер покрытия лежит в COLOR.a,
// COLOR.r - расстояние до края покрытия (или голая земля), COLOR.g - износ (или лес), COLOR.b - яркость.

uniform sampler2DArray albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray normal_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float wetness : hint_range(0.0, 1.0) = 0.0;
uniform vec3 grass_tint : source_color = vec3(1.0);
uniform float normal_strength : hint_range(0.0, 2.0) = 1.0;

varying vec2 p;
varying vec3 wn;
varying flat int kind;

void vertex() {
	// вертикальные грани (бордюр, подпорная стенка) раскладываются по длине и высоте
	p = abs(NORMAL.y) > 0.4 ? VERTEX.xz : vec2(dot(VERTEX.xz, normalize(vec2(-NORMAL.z, NORMAL.x) + 1e-5)), -VERTEX.y);
	wn = NORMAL;
	kind = int(COLOR.a * 255.0 + 0.5);
}

// asphalt, gravel, dirt, ballast, kerb, walk, path, plaza, concrete, pitch, sand, ground
const float LAYER[12] = float[](0.0, 2.0, 3.0, 7.0, 8.0, 11.0, 3.0, 9.0, 8.0, 4.0, 10.0, 4.0);
const float TILE[12] = float[](5.0, 4.0, 4.0, 2.0, 2.5, 4.0, 4.0, 2.0, 5.0, 4.0, 4.0, 4.0);

// Compatibility отдаёт цвета текстур в sRGB и в нём же ждёт ALBEDO и EMISSION, остальные рендереры считают в линейном виде.
vec3 lin(vec3 c, bool srgb) { return srgb ? c * (c * (c * 0.305306 + 0.682171) + 0.012523) : c; }
vec3 enc(vec3 c, bool srgb) { return srgb ? max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416667)) - 0.055, vec3(0.0)) : c; }

void fetch(bool srgb, float layer, vec2 uv, vec2 dx, vec2 dy, float w, inout vec4 a, inout vec4 n) {
	if (w > 0.004) {
		vec4 c = textureGrad(albedo_tex, vec3(uv, layer), dx, dy);
		a += vec4(lin(c.rgb, srgb), c.a) * w;
		n += textureGrad(normal_tex, vec3(uv, layer), dx, dy) * w;
	}
}

// трава: два по-разному повёрнутых образца прячут повтор рисунка
void lawn(bool srgb, vec2 q, vec2 dx, vec2 dy, float w, float macro, inout vec4 a, inout vec4 n) {
	if (w <= 0.004) { return; }
	const mat2 R = mat2(vec2(0.108, 0.071), vec2(-0.071, 0.108));
	float k = smoothstep(0.35, 0.65, macro);
	vec4 g = vec4(0.0), m = vec4(0.0);
	fetch(srgb, 4.0, q * 0.25, dx * 0.25, dy * 0.25, 1.0 - k * 0.7, g, m);
	fetch(srgb, 4.0, R * q, R * dx, R * dy, k * 0.7, g, m);
	float high = smoothstep(0.03, 0.14, min(length(dx), length(dy)));      // с высоты повтор плитки виден сеткой, там хватает среднего цвета
	if (high > 0.0) { g.rgb = mix(g.rgb, lin(textureLod(albedo_tex, vec3(0.5, 0.5, 4.0), 10.0).rgb, srgb), high); }
	g.rgb = mix(vec3(dot(g.rgb, vec3(0.3, 0.6, 0.1))), g.rgb, 0.66) * mix(vec3(0.62, 0.62, 0.66), vec3(1.02, 0.88, 0.90), macro) * lin(grass_tint, srgb);
	a += g * w;
	n += m * w;
}

void fragment() {
	bool srgb = OUTPUT_IS_SRGB;
	float t = 1.0 / TILE[kind];
	vec2 uv = p * t;
	vec2 dx = dFdx(p), dy = dFdy(p);
	float macro = texture(albedo_tex, vec3(p / 62.5, 1.0)).a * 0.6 + texture(albedo_tex, vec3(p / 25.0, 5.0)).a * 0.4;
	float fine = textureGrad(albedo_tex, vec3(p * 0.25, 3.0), dx * 0.25, dy * 0.25).a;
	vec4 a = vec4(0.0), n = vec4(0.0);
	float gloss = 0.35;                                 // трава, земля и щебень против солнца не блестят
	if (kind == 11) {
		gloss = 0.10;
		float bare = 0.86 * smoothstep(0.55, 1.12, COLOR.r + (fine - 0.5) * 0.7 + (macro - 0.5) * 0.45);
		float wood = 0.85 * smoothstep(0.30, 1.05, COLOR.g + (macro - 0.5) * 0.9 + (fine - 0.5) * 0.4) * (1.0 - bare);
		fetch(srgb, 6.0, p * 0.25, dx * 0.25, dy * 0.25, bare * 0.25, a, n);
		fetch(srgb, 3.0, p * 0.25, dx * 0.25, dy * 0.25, bare * 0.75, a, n);
		fetch(srgb, 5.0, p * 0.25, dx * 0.25, dy * 0.25, wood, a, n);
		a.rgb = mix(vec3(dot(a.rgb, vec3(0.3, 0.6, 0.1))), a.rgb, 0.72) * mix(vec3(0.72, 0.70, 0.72), vec3(1.52, 1.50, 1.50), bare);
		lawn(srgb, p, dx, dy, 1.0 - bare - wood, macro, a, n);
		a.rgb *= mix(0.78, 1.22, COLOR.b);
	} else if (kind == 0) {
		float old = smoothstep(0.10, 0.90, COLOR.g + (macro - 0.5) * 0.35);
		fetch(srgb, 0.0, uv, dx * t, dy * t, 1.0 - old, a, n);
		fetch(srgb, 1.0, uv, dx * t, dy * t, old, a, n);
		float dust = 1.0 - smoothstep(0.0, 0.42, COLOR.r + (fine - 0.5) * 0.25);
		a.rgb = mix(vec3(dot(a.rgb, vec3(0.33))), a.rgb, 0.45) * 1.55 + 0.022;
		a.rgb = mix(a.rgb, vec3(0.20, 0.18, 0.15), dust * 0.5);
		a.rgb = mix(a.rgb, vec3(0.128, 0.125, 0.120), 0.35) * (0.90 + 0.20 * macro);
	} else {
		float soft = (kind == 1 || kind == 2 || kind == 6 || kind == 10) ? 1.0 - smoothstep(0.02, 0.30, COLOR.r + (fine - 0.5) * 0.30) : 0.0;
		fetch(srgb, LAYER[kind], uv, dx * t, dy * t, 1.0 - soft, a, n);
		if (kind == 1 || kind == 2 || kind == 3 || kind == 6 || kind == 10) { gloss = 0.12; }
		if (kind == 2 || kind == 6) { a.rgb = mix(vec3(dot(a.rgb, vec3(0.3, 0.6, 0.1))), a.rgb, 0.55) * vec3(1.10, 1.08, 1.06); }      // суглинок серо-бурый, а не рыжий
		a.rgb *= 0.84 + 0.32 * macro;
		lawn(srgb, p, dx, dy, soft, macro, a, n);
		if (kind == 4) { a.rgb *= 0.86; }
		if (kind == 9) { a.rgb *= vec3(0.80, 0.98, 0.78); }
	}
	float up = smoothstep(0.5, 0.8, wn.y);
	vec2 nn = (n.rg * 2.0 - 1.0) * normal_strength * up;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(wn + vec3(nn.x, 0.0, -nn.y)), 0.0)).xyz);
	ALBEDO = enc(a.rgb * mix(1.0, 0.62, wetness), srgb);
	ROUGHNESS = mix(n.b, 0.18, wetness * up);
	SPECULAR = mix(gloss, 0.45, wetness * up);
	AO = n.a;
	AO_LIGHT_AFFECT = 0.4;
}
