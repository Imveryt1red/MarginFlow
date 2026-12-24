extends Node3D
## Демонстрация карты: поездка на машине, облёт камерой, время суток, дождь.

@onready var map: Node3D = $Novokuznetsk
@onready var lights: Node3D = $Novokuznetsk/TrafficLights
@onready var car: VehicleBody3D = $Car
@onready var cam: Camera3D = $Camera
@onready var sun: DirectionalLight3D = $Sun
@onready var env: Environment = $World.environment

const HOURS: Array[float] = [13.0, 18.6, 21.0, 0.5, 7.2]
const HELP := """WASD, стрелки — ехать
Пробел — ручник
R — поставить на колёса
C — вид камеры
1–9 — места на карте
M — карта района
T — время суток
G — дождь
L — светофоры: обычный режим / жёлтый мигающий
F — свободная камера
P — графика: от полной до самой быстрой
F11 — во весь экран
F1 — убрать подсказку
Esc — выход"""
const CREDITS := "Карта: © участники OpenStreetMap (ODbL), Copernicus DEM, ESA WorldCover, Meta и WRI. Подробнее в файле ATTRIBUTION"
const QUALITY: Array[String] = ["полная", "средняя", "быстрая", "самая быстрая"]
const EXIT := "Ещё раз Esc — выход"
const EXIT_PHONE := "Ещё раз «Назад» — выход"

var hour := 13.0
var view := 0
var fly := false
var quality := 0
var phone := false
var _yaw := 0.0
var _pitch := -0.22
var _mouse := 0.0
var _places: Array = []
var _fines := 0
var _note := ""
var _note_time := 0.0
var _hud := {}
var _blob: MeshInstance3D


func _ready() -> void:
	phone = OS.has_feature("mobile") or "--phone" in OS.get_cmdline_user_args()      # ключ - чтобы увидеть вид для телефона на компьютере
	_places = map.places()
	map.viewer = car
	if phone:
		get_window().content_scale_factor = 1.9
		get_tree().quit_on_go_back = false
	_make_hud()
	if phone: set_quality(3)
	if RenderingServer.get_rendering_device() == null:      # Compatibility: как и солнце, фары там светят слишком ярко
		for l: Light3D in [$Car/HeadL, $Car/HeadR]: l.light_energy *= 0.8
	set_hour(hour)
	go_to(0)
	lights.watch(car)
	lights.red_light_passed.connect(func(_n, i):
		_fines += 1
		_say("Проезд на красный: " + i.name))


func go_to(i: int) -> void:
	if i < 0 or i >= _places.size(): return
	map.ensure_loaded(_places[i].transform.origin, 70.0 if phone else 200.0)
	car.place(_places[i].transform)
	_yaw = 0.0
	_say(_places[i].name)
	_follow(1.0)


## Время суток в часах: положение солнца, небо, фонари и окна.
func set_hour(h: float) -> void:
	hour = fposmod(h, 24.0)
	var a := (hour - 13.4) / 24.0 * TAU                      # полдень по солнцу в Новокузнецке около 13:10
	var up := sin(deg_to_rad(53.8)) * sin(deg_to_rad(15.0)) + cos(deg_to_rad(53.8)) * cos(deg_to_rad(15.0)) * cos(a)
	var east := -cos(deg_to_rad(15.0)) * sin(a)
	var north := cos(deg_to_rad(53.8)) * sin(deg_to_rad(15.0)) - sin(deg_to_rad(53.8)) * cos(deg_to_rad(15.0)) * cos(a)
	var dir := Vector3(east, up, -north)
	var day := smoothstep(-0.10, 0.18, up)
	var low := smoothstep(0.42, 0.04, up)
	sun.look_at_from_position(Vector3.ZERO, -Vector3(dir.x, maxf(up, 0.05), dir.z))
	sun.light_energy = 1.45 * smoothstep(-0.02, 0.16, up) + 0.26 * (1.0 - day)
	# Compatibility складывает солнце с тенями и свет неба уже в sRGB: от полной яркости светлые стены выгорают
	if RenderingServer.get_rendering_device() == null: sun.light_energy *= 0.35
	sun.light_color = Color(1.0, 0.95, 0.87).lerp(Color(1.0, 0.62, 0.34), low * day) if up > -0.05 else Color(0.55, 0.65, 0.95)
	var sky: ProceduralSkyMaterial = env.sky.sky_material
	sky.sky_top_color = Color(0.045, 0.060, 0.115).lerp(Color(0.27, 0.44, 0.72), day)
	sky.sky_horizon_color = Color(0.200, 0.165, 0.150).lerp(Color(0.70, 0.78, 0.86).lerp(Color(0.95, 0.66, 0.46), low * 0.8), day)
	sky.ground_horizon_color = sky.sky_horizon_color
	sky.ground_bottom_color = Color(0.01, 0.01, 0.012).lerp(Color(0.26, 0.27, 0.24), day)
	env.ambient_light_energy = lerpf(2.8, 0.62, day)
	env.ambient_light_color = Color(0.150, 0.170, 0.250).lerp(Color(0.86, 0.85, 0.82), day)
	env.fog_light_color = sky.sky_horizon_color
	map.night = 1.0 - smoothstep(-0.06, 0.12, up)
	$Car/HeadL.visible = map.night > 0.3
	$Car/HeadR.visible = map.night > 0.3


## Графика: 0 - полная, 1 - средняя, 2 - быстрая, для слабых видеокарт, 3 - самая быстрая, для телефона.
func set_quality(q: int) -> void:
	quality = q
	map.detail = [1.0, 0.7, 0.45, 0.3][q]
	map.load_radius = [620.0, 500.0, 380.0, 260.0][q]
	map.collision_radius = [170.0, 170.0, 130.0, 100.0][q]
	map.lamp_lights = [18, 8, 0, 0][q]
	sun.shadow_enabled = q < 2
	sun.directional_shadow_max_distance = 260.0 if q == 0 else 130.0
	RenderingServer.directional_shadow_atlas_set_size(4096 if q == 0 else 2048, true)
	if q >= 2 and _blob == null: _make_blob()
	if _blob: _blob.visible = q >= 2
	env.glow_enabled = q < 2
	env.fog_density = 0.0005 if q == 3 else 0.00016      # дымка скрывает более близкий край видимости
	cam.far = 3500.0 if q == 3 else 9000.0
	get_viewport().msaa_3d = Viewport.MSAA_2X if q == 0 else Viewport.MSAA_DISABLED
	get_viewport().scaling_3d_scale = 1.0 if q < 2 else clampf((800.0 if q == 2 else 640.0) / get_window().size.y, 0.4, 1.0)
	_say("Графика: " + QUALITY[q])


## Мягкое пятно под машиной вместо тени, когда тени выключены.
func _make_blob() -> void:
	var g := GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(0.5, 0.0)
	g.gradient = Gradient.new()
	g.gradient.offsets = PackedFloat32Array([0.0, 0.6, 1.0])
	g.gradient.colors = PackedColorArray([Color(0, 0, 0, 0.75), Color(0, 0, 0, 0.5), Color(0, 0, 0, 0)])
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_texture = g
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-1.25, 0, -2.6), Vector3(1.25, 0, -2.6), Vector3(1.25, 0, 2.6), Vector3(-1.25, 0, 2.6)])
	a[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	a[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	mesh.surface_set_material(0, m)
	_blob = MeshInstance3D.new()
	_blob.mesh = mesh
	_blob.position.y = 0.1
	_blob.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	car.add_child(_blob)


func set_fly(on: bool) -> void:
	fly = on
	map.viewer = null if fly else car
	map.add_focus(car)
	car.controls = not fly
	car.throttle = 0.0
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if fly else Input.MOUSE_MODE_VISIBLE
	if fly:
		_yaw = cam.global_rotation.y
		_pitch = cam.global_rotation.x
	else: _yaw = 0.0


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and (e.button_mask & MOUSE_BUTTON_MASK_RIGHT or fly):
		_look(e.relative)
	if not (e is InputEventKey and e.pressed and not e.echo): return
	var k: int = e.physical_keycode
	if k >= KEY_1 and k <= KEY_9: go_to(k - KEY_1)
	match k:
		KEY_R: car.place(Transform3D(Basis(Vector3.UP, car.global_rotation.y), car.global_position))
		KEY_C: view = (view + 1) % 3
		KEY_T: set_hour(HOURS[(HOURS.find(HOURS.reduce(func(m, h): return h if absf(h - hour) < absf(m - hour) else m)) + 1) % HOURS.size()])
		KEY_G: map.wetness = 0.0 if map.wetness > 0.5 else 1.0
		KEY_M: _show_map(not _hud.big.visible)
		KEY_F1 when phone: _show_about(not _hud.about.visible)
		KEY_F1:
			_hud.help.visible = not _hud.help.visible
			_hud.credits.visible = _hud.help.visible
		KEY_L:
			var blink: bool = lights.state(0, "A") == lights.State.YELLOW_BLINK
			lights.set_mode(lights.Mode.AUTO if blink else lights.Mode.YELLOW_BLINK)
		KEY_F: set_fly(not fly)
		KEY_P: set_quality((quality + 1) % QUALITY.size())
		KEY_F11:
			var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_MAXIMIZED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)
		KEY_ESCAPE:
			if fly: set_fly(false)
			elif _note == EXIT and _note_time > 0.0: get_tree().quit()
			else: _say(EXIT)


## Кнопка «Назад» на телефоне: закрывает карту или страницу, а из поездки выходит со второго нажатия.
func _notification(what: int) -> void:
	if what != NOTIFICATION_WM_GO_BACK_REQUEST or not phone: return
	if _hud.about.visible: _show_about(false)
	elif _hud.big.visible: _show_map(false)
	elif _note == EXIT_PHONE and _note_time > 0.0: get_tree().quit()
	else: _say(EXIT_PHONE)


func _show_map(on: bool) -> void:
	_hud.big.visible = on
	_hud.names.visible = on
	if phone: _hud.mini.visible = not on
	if phone and on: _show_about(false)


func _show_about(on: bool) -> void:
	_hud.about.visible = on
	_hud.touch.driving = not on
	if on: _show_map(false)
	var l: Label = _hud.about.get_child(0)
	if l.text or not on: return
	var about := FileAccess.get_file_as_string("res://novokuznetsk/ATTRIBUTION.md")
	l.text = "Источники данных карты\n\n" + about.substr(maxi(about.find("- ©"), 0)) + "\n\nGodot Engine\n\n" + Engine.get_license_text()
	l.text += "\n\nВ составе Godot Engine:\n"
	for c: Dictionary in Engine.get_copyright_info():
		for part: Dictionary in c.parts: l.text += "\n%s: © %s. %s" % [c.name, "; ".join(part.copyright), part.license]


func _look(by: Vector2) -> void:
	_yaw -= by.x * 0.005
	_pitch = clampf(_pitch - by.y * 0.004, -1.45, 0.9)
	_mouse = 2.0


func _process(delta: float) -> void:
	_mouse -= delta
	if fly: _fly(delta)
	else: _follow(delta)
	_note_time -= delta
	_update_hud()


func _follow(delta: float) -> void:
	var t := car.global_transform
	if _mouse < 0.0 and car.speed_kmh() > 8.0:
		_yaw = lerp_angle(_yaw, 0.0, minf(delta * 2.0, 1.0))
		_pitch = lerpf(_pitch, -0.20, minf(delta * 2.0, 1.0))
	var back := Basis(Vector3.UP, t.basis.get_euler().y + _yaw + (PI if car.forward_speed() < -3.0 and _mouse < 0.0 else 0.0)) * Basis(Vector3.RIGHT, _pitch)
	match view:
		0, 2:
			var r := 6.2 if view == 0 else 15.0
			var goal := t.origin + Vector3.UP * (1.35 if view == 0 else 3.0) + back.z * r
			var q := PhysicsRayQueryParameters3D.create(t.origin + Vector3.UP * 1.4, goal, 1, [car.get_rid()])
			var hit := get_world_3d().direct_space_state.intersect_ray(q)
			if hit: goal = hit.position + (t.origin + Vector3.UP * 1.4 - hit.position).normalized() * 0.3
			var k := 1.0 - exp(-delta * 9.0) if delta < 0.5 else 1.0
			cam.global_position = cam.global_position.lerp(goal, k)
			cam.look_at(t.origin + Vector3.UP * 1.25)
			cam.fov = lerpf(cam.fov, 62.0 + clampf(car.speed_kmh() * 0.09, 0.0, 12.0), minf(delta * 3.0, 1.0))
		1:
			cam.global_transform = t * Transform3D(Basis(Vector3.UP, _yaw), Vector3(-0.34, 1.18, 0.05))
			cam.fov = 70.0


func _fly(delta: float) -> void:
	cam.global_basis = Basis(Vector3.UP, _yaw) * Basis(Vector3.RIGHT, _pitch)
	var d := Vector3.ZERO
	for p in [[KEY_W, Vector3.FORWARD], [KEY_S, Vector3.BACK], [KEY_A, Vector3.LEFT], [KEY_D, Vector3.RIGHT], [KEY_E, Vector3.UP], [KEY_Q, Vector3.DOWN]]:
		if Input.is_physical_key_pressed(p[0]): d += p[1]
	cam.global_position += cam.global_basis * d * delta * (120.0 if Input.is_physical_key_pressed(KEY_SHIFT) else 28.0)


# ------------------------------------------------------------------ экранные подсказки

func _say(s: String) -> void:
	_note = s
	_note_time = 4.0


func _label(parent: Control, size: int, preset: int, pos: Vector2, align := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := Label.new()
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.75))
	l.add_theme_constant_override("outline_size", 5)
	l.horizontal_alignment = align
	parent.add_child(l)
	l.set_anchors_and_offsets_preset(preset, Control.PRESET_MODE_MINSIZE, 0)
	l.grow_horizontal = {HORIZONTAL_ALIGNMENT_CENTER: Control.GROW_DIRECTION_BOTH, HORIZONTAL_ALIGNMENT_RIGHT: Control.GROW_DIRECTION_BEGIN}.get(align, Control.GROW_DIRECTION_END)
	l.grow_vertical = Control.GROW_DIRECTION_BEGIN if pos.y < 0 else Control.GROW_DIRECTION_END
	l.position += pos
	return l


## Тёмная подложка, чтобы надпись читалась и на светлой стене.
func _plate(l: Label, pad: int, alpha: float) -> void:
	var b := StyleBoxFlat.new()
	b.bg_color = Color(0.04, 0.05, 0.07, alpha)
	b.set_corner_radius_all(5)
	b.set_content_margin_all(pad)
	l.add_theme_stylebox_override("normal", b)


func _make_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(root)
	var side := 380.0 if phone else 620.0          # сторона большой карты
	if phone:
		_hud.speed = _label(root, 38, Control.PRESET_TOP_LEFT, Vector2(20, 2))
		_hud.street = _label(root, 16, Control.PRESET_TOP_LEFT, Vector2(21, 56))
		_hud.fps = _label(root, 13, Control.PRESET_TOP_LEFT, Vector2(21, 82))
		_hud.light = _label(root, 19, Control.PRESET_CENTER_TOP, Vector2(0, 62), HORIZONTAL_ALIGNMENT_CENTER)
		_hud.note = _label(root, 21, Control.PRESET_CENTER_TOP, Vector2(0, 92), HORIZONTAL_ALIGNMENT_CENTER)
		_hud.credits = _label(root, 10, Control.PRESET_CENTER_BOTTOM, Vector2(0, -6), HORIZONTAL_ALIGNMENT_CENTER)
		_hud.credits.text = "Карта: © участники OpenStreetMap (ODbL),\nCopernicus DEM, ESA WorldCover, Meta и WRI"
		_hud.mini = _make_map(root, Vector2(126, 126), 700.0)
		_hud.mini.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_KEEP_SIZE, 20)
		_hud.mini.position.y = 64.0
	else:
		_hud.speed = _label(root, 46, Control.PRESET_BOTTOM_LEFT, Vector2(26, -22))
		_hud.street = _label(root, 21, Control.PRESET_BOTTOM_LEFT, Vector2(28, -86))
		_hud.fps = _label(root, 15, Control.PRESET_TOP_RIGHT, Vector2(-16, 12), HORIZONTAL_ALIGNMENT_RIGHT)
		_hud.light = _label(root, 21, Control.PRESET_CENTER_TOP, Vector2(0, 18), HORIZONTAL_ALIGNMENT_CENTER)
		_hud.note = _label(root, 26, Control.PRESET_CENTER_TOP, Vector2(0, 56), HORIZONTAL_ALIGNMENT_CENTER)
		_hud.credits = _label(root, 13, Control.PRESET_CENTER_BOTTOM, Vector2(0, -10), HORIZONTAL_ALIGNMENT_CENTER)
		_hud.credits.text = CREDITS
		_hud.mini = _make_map(root, Vector2(210, 210), 900.0)
		_hud.mini.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_KEEP_SIZE, 20)
	_hud.help = _label(root, 15, Control.PRESET_TOP_LEFT, Vector2(16, 12))
	_plate(_hud.help, 10, 0.5)
	_hud.help.text = HELP
	_hud.help.visible = not phone
	_hud.big = _make_map(root, Vector2(side, side), 12000.0)
	_hud.big.set_anchors_and_offsets_preset(Control.PRESET_CENTER, Control.PRESET_MODE_KEEP_SIZE)
	_hud.big.visible = false
	_hud.names = _label(root, 13 if phone else 17, Control.PRESET_CENTER, Vector2(side * 0.5 + 12, 58 if phone else 0))
	_hud.names.grow_vertical = Control.GROW_DIRECTION_BEGIN if phone else Control.GROW_DIRECTION_BOTH      # на телефоне внизу педали
	_hud.names.visible = false
	_plate(_hud.names, 12, 0.6)
	_hud.names.text = "\n".join(range(_places.size()).map(func(i): return "%d — %s" % [i + 1, _places[i].name]))
	if phone: _make_touch(root)
	var taken: Array[Rect2] = []
	for i in _places.size():
		var p := _on_map(_places[i].transform.origin, Vector3.ZERO, 12000.0, side)
		var dot := ColorRect.new()
		dot.color = Color(1, 0.86, 0.2)
		dot.size = Vector2(5, 5)
		dot.position = p - dot.size * 0.5
		_hud.big.add_child(dot)
		var r := Rect2(p, Vector2(19, 21))
		for o: Vector2 in [Vector2(5, -10), Vector2(-24, -10), Vector2(-9, -26), Vector2(-9, 5), Vector2(27, -10), Vector2(-46, -10)]:      # соседние номера не должны закрывать друг друга
			r.position = p + o
			if Rect2(0, 0, side, side).encloses(r) and not taken.any(func(t): return t.intersects(r)): break
		taken.append(r)
		var l := Label.new()
		l.text = str(i + 1)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.add_theme_font_size_override("font_size", 15)
		_plate(l, 0, 0.8)
		l.position = r.position
		l.custom_minimum_size = r.size
		_hud.big.add_child(l)


## Телефон: кнопки на экране, отступы от выреза и страница с источниками данных.
func _make_touch(root: Control) -> void:
	var t: Control = load("res://demo/touch.gd").new()
	t.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(t)
	t.looked.connect(func(by): _look(by * 1.3))
	_hud.touch = t
	var fit := func() -> void:
		var w := get_window().size
		var safe := DisplayServer.get_display_safe_area() if OS.has_feature("mobile") else Rect2i(Vector2i.ZERO, w)
		var k := get_viewport().get_visible_rect().size.x / maxf(w.x, 1.0)
		root.offset_left = clampf(safe.position.x * k, 0.0, 80.0)
		root.offset_right = -clampf((w.x - safe.end.x) * k, 0.0, 80.0)
		var wide: float = _hud.big.size.x + 12.0 + _hud.names.size.x      # карта со списком мест: на коротком экране сдвигается влево
		_hud.big.position.x = clampf((root.size.x - _hud.big.size.x) * 0.5, 0.0, maxf(root.size.x - wide - 6.0, 0.0))
		_hud.names.position.x = _hud.big.position.x + _hud.big.size.x + 12.0
	get_window().size_changed.connect(fit)
	fit.call_deferred()
	var box := ScrollContainer.new()
	root.add_child(box)
	box.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 60)
	box.visible = false
	var l := Label.new()
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	l.add_theme_font_size_override("font_size", 13)
	_plate(l, 14, 0.88)
	box.add_child(l)
	_hud.about = box


func _make_map(root: Control, size: Vector2, span: float) -> Control:
	var c := Panel.new()
	c.custom_minimum_size = size
	c.size = size
	c.clip_contents = true
	var water := StyleBoxFlat.new()              # вода в этой текстуре прозрачная, её цвет даёт подложка
	water.bg_color = Color(0.33, 0.50, 0.62)
	c.add_theme_stylebox_override("panel", water)
	root.add_child(c)
	var t := TextureRect.new()
	t.texture = load("res://novokuznetsk/textures/far.webp")
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.size = Vector2(16500, 19000) / span * size.x
	t.modulate = Color(1.7, 1.7, 1.7)
	c.add_child(t)
	var a := Polygon2D.new()
	a.polygon = PackedVector2Array([Vector2(0, -9), Vector2(6, 7), Vector2(0, 3), Vector2(-6, 7)])
	a.color = Color(1, 0.86, 0.2)
	c.add_child(a)
	c.set_meta("span", span)
	return c


func _on_map(p: Vector3, center: Vector3, span: float, px: float) -> Vector2:
	return Vector2(p.x - center.x, p.z - center.z) / span * px + Vector2(px, px) * 0.5


func _update_hud() -> void:
	_hud.speed.text = "%d км/ч" % roundi(car.speed_kmh())
	var s: Dictionary = map.street_at(car.global_position)
	_hud.street.text = ("%s   ·   не больше %d" % [s.name if s.name else "дорога без названия", s.speed_limit]) if s else ""
	_hud.speed.modulate = Color(1, 0.5, 0.4) if s and car.speed_kmh() > s.speed_limit + 5 else Color.WHITE
	var g: Dictionary = lights.signal_for(car.global_position, -car.global_transform.basis.z)
	_hud.light.text = ("Светофор %d м: %s, ещё %d с" % [roundi(g.distance), g.state_name, ceili(g.time_left)] if is_finite(g.time_left) else "Светофор: " + g.state_name) if g else ""
	_hud.note.text = _note if _note_time > 0.0 and not (phone and _hud.big.visible) else ""
	_hud.fps.text = "Кадров/с: %d\nГрафика: %s" % [Engine.get_frames_per_second(), QUALITY[quality]]
	for m: Control in [_hud.mini, _hud.big]:
		var span: float = m.get_meta("span")
		var c: Vector3 = car.global_position if m == _hud.mini else Vector3.ZERO
		var t: Control = m.get_child(0)
		t.position = _on_map(Vector3(-8000, 0, -9500), c, span, m.size.x)
		var a: Node2D = m.get_child(1)
		a.position = _on_map(car.global_position, c, span, m.size.x)
		a.rotation = -car.global_rotation.y
