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
P — графика: полная / средняя / быстрая
F11 — во весь экран
F1 — убрать подсказку
Esc — выход"""
const CREDITS := "Карта: © участники OpenStreetMap (ODbL), Copernicus DEM, ESA WorldCover, Meta и WRI. Подробнее в файле ATTRIBUTION"
const QUALITY: Array[String] = ["полная", "средняя", "быстрая"]
const EXIT := "Ещё раз Esc — выход"

var hour := 13.0
var view := 0
var fly := false
var quality := 0
var _yaw := 0.0
var _pitch := -0.22
var _mouse := 0.0
var _places: Array = []
var _fines := 0
var _note := ""
var _note_time := 0.0
var _hud := {}


func _ready() -> void:
	_places = map.places()
	map.viewer = car
	_make_hud()
	set_hour(hour)
	go_to(0)
	lights.watch(car)
	lights.red_light_passed.connect(func(_n, i):
		_fines += 1
		_say("Проезд на красный: " + i.name))


func go_to(i: int) -> void:
	if i < 0 or i >= _places.size(): return
	map.ensure_loaded(_places[i].transform.origin, 200.0)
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


## Графика: 0 - полная, 1 - средняя, 2 - быстрая, для слабых видеокарт.
func set_quality(q: int) -> void:
	quality = q
	map.detail = [1.0, 0.7, 0.45][q]
	map.load_radius = [620.0, 500.0, 380.0][q]
	map.lamp_lights = [18, 8, 0][q]
	sun.shadow_enabled = q < 2
	sun.directional_shadow_max_distance = [260.0, 130.0, 130.0][q]
	RenderingServer.directional_shadow_atlas_set_size([4096, 2048, 2048][q], true)
	env.glow_enabled = q < 2
	get_viewport().msaa_3d = Viewport.MSAA_2X if q == 0 else Viewport.MSAA_DISABLED
	get_viewport().scaling_3d_scale = 0.7 if q == 2 else 1.0
	_say("Графика: " + QUALITY[q])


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
		_yaw -= e.relative.x * 0.005
		_pitch = clampf(_pitch - e.relative.y * 0.004, -1.45, 0.9)
		_mouse = 2.0
	if not (e is InputEventKey and e.pressed and not e.echo): return
	var k: int = e.physical_keycode
	if k >= KEY_1 and k <= KEY_9: go_to(k - KEY_1)
	match k:
		KEY_R: car.place(Transform3D(Basis(Vector3.UP, car.global_rotation.y), car.global_position))
		KEY_C: view = (view + 1) % 3
		KEY_T: set_hour(HOURS[(HOURS.find(HOURS.reduce(func(m, h): return h if absf(h - hour) < absf(m - hour) else m)) + 1) % HOURS.size()])
		KEY_G: map.wetness = 0.0 if map.wetness > 0.5 else 1.0
		KEY_M:
			_hud.big.visible = not _hud.big.visible
			_hud.names.visible = _hud.big.visible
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
	_hud.speed = _label(root, 46, Control.PRESET_BOTTOM_LEFT, Vector2(26, -22))
	_hud.street = _label(root, 21, Control.PRESET_BOTTOM_LEFT, Vector2(28, -86))
	_hud.light = _label(root, 21, Control.PRESET_CENTER_TOP, Vector2(0, 18), HORIZONTAL_ALIGNMENT_CENTER)
	_hud.note = _label(root, 26, Control.PRESET_CENTER_TOP, Vector2(0, 56), HORIZONTAL_ALIGNMENT_CENTER)
	_hud.help = _label(root, 15, Control.PRESET_TOP_LEFT, Vector2(16, 12))
	_plate(_hud.help, 10, 0.5)
	_hud.help.text = HELP
	_hud.credits = _label(root, 13, Control.PRESET_CENTER_BOTTOM, Vector2(0, -10), HORIZONTAL_ALIGNMENT_CENTER)
	_hud.credits.text = CREDITS
	_hud.fps = _label(root, 15, Control.PRESET_TOP_RIGHT, Vector2(-16, 12), HORIZONTAL_ALIGNMENT_RIGHT)
	_hud.mini = _make_map(root, Vector2(210, 210), 900.0)
	_hud.mini.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_KEEP_SIZE, 20)
	_hud.big = _make_map(root, Vector2(620, 620), 12000.0)
	_hud.big.set_anchors_and_offsets_preset(Control.PRESET_CENTER, Control.PRESET_MODE_KEEP_SIZE)
	_hud.big.visible = false
	_hud.names = _label(root, 17, Control.PRESET_CENTER, Vector2(322, 0))
	_hud.names.grow_vertical = Control.GROW_DIRECTION_BOTH
	_hud.names.visible = false
	_plate(_hud.names, 12, 0.6)
	_hud.names.text = "\n".join(range(_places.size()).map(func(i): return "%d — %s" % [i + 1, _places[i].name]))
	var taken: Array[Rect2] = []
	for i in _places.size():
		var p := _on_map(_places[i].transform.origin, Vector3.ZERO, 12000.0, 620.0)
		var dot := ColorRect.new()
		dot.color = Color(1, 0.86, 0.2)
		dot.size = Vector2(5, 5)
		dot.position = p - dot.size * 0.5
		_hud.big.add_child(dot)
		var r := Rect2(p, Vector2(19, 21))
		for o: Vector2 in [Vector2(5, -10), Vector2(-24, -10), Vector2(-9, -26), Vector2(-9, 5), Vector2(27, -10), Vector2(-46, -10)]:      # соседние номера не должны закрывать друг друга
			r.position = p + o
			if not taken.any(func(t): return t.intersects(r)): break
		taken.append(r)
		var l := Label.new()
		l.text = str(i + 1)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.add_theme_font_size_override("font_size", 15)
		_plate(l, 0, 0.8)
		l.position = r.position
		l.custom_minimum_size = r.size
		_hud.big.add_child(l)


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
	_hud.note.text = _note if _note_time > 0.0 else ""
	_hud.fps.text = "Кадров/с: %d\nГрафика: %s" % [Engine.get_frames_per_second(), QUALITY[quality]]
	for m: Control in [_hud.mini, _hud.big]:
		var span: float = m.get_meta("span")
		var c: Vector3 = car.global_position if m == _hud.mini else Vector3.ZERO
		var t: Control = m.get_child(0)
		t.position = _on_map(Vector3(-8000, 0, -9500), c, span, m.size.x)
		var a: Node2D = m.get_child(1)
		a.position = _on_map(car.global_position, c, span, m.size.x)
		a.rotation = -car.global_rotation.y
