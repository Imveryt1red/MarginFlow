shader_type spatial;
render_mode cull_back, diffuse_burley, specular_disabled;
// Провода и решётки опор. Вдали они тоньше пикселя и рассыпались бы на точки, поэтому прут не бывает
// тоньше пикселя, а вместо этого становится прозрачнее. COLOR.a - радиус прута, 255 = 255 мм.
varying float cover;

// Compatibility ждёт ALBEDO в sRGB, остальные рендереры считают в линейном виде.
vec3 enc(vec3 c, bool srgb) { return srgb ? max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416667)) - 0.055, vec3(0.0)) : c; }

void vertex() {
	float depth = mix(max(-(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).z, 0.05), 1.0, PROJECTION_MATRIX[3][3]);
	float pixel = 2.0 * depth / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	float r = COLOR.a * 0.255;
	float shown = max(r, pixel * 0.7);
	VERTEX += NORMAL * (shown - r);
	cover = pow(r / shown, 0.6);
}

void fragment() {
	ALBEDO = enc(COLOR.rgb * COLOR.rgb, OUTPUT_IS_SRGB);
	ALPHA = cover;
	ROUGHNESS = 0.9;
}
