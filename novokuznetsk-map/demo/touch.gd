extends Control
## Управление на экране телефона. Кнопки нажимают те же клавиши, которые понимает демо,
## а палец мимо кнопок поворачивает камеру.

signal looked(by: Vector2)

## Верхний ряд. KEY_NONE - следующее место на карте.
const ROW := [[KEY_NONE, "Место"], [KEY_C, "Вид"], [KEY_M, "Карта"], [KEY_T, "Время"], [KEY_G, "Дождь"], [KEY_P, "Графика"], [KEY_R, "Поднять"], [KEY_F1, "О карте"]]

var driving := true: set = _set_driving      # открыта страница поверх экрана - педали и камера не отвечают
var _buttons: Array[Dictionary] = []
var _fingers := {}                           # номер пальца -> нажатая педаль или стрелка, KEY_NONE - камера
var _place := 0
var _off := StyleBoxFlat.new()
var _on := StyleBoxFlat.new()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_off.bg_color = Color(0.04, 0.05, 0.07, 0.42)
	_on.bg_color = Color(1.0, 0.86, 0.2, 0.55)
	for s: StyleBoxFlat in [_off, _on]:
		s.set_corner_radius_all(14)
		s.set_border_width_all(2)
		s.border_color = Color(1, 1, 1, 0.45)
	resized.connect(_layout)
	_layout()


func _layout() -> void:
	var b := 116.0
	var y := size.y - b - 20.0
	_buttons = [
		{key = KEY_A, text = "", rect = Rect2(20, y, b, b), turn = -1.0},
		{key = KEY_D, text = "", rect = Rect2(20 + b + 14, y, b, b), turn = 1.0},
		{key = KEY_S, text = "Тормоз", rect = Rect2(size.x - 2 * b - 34, y, b, b)},
		{key = KEY_W, text = "Газ", rect = Rect2(size.x - b - 20, y - 36, b, b + 36)}]
	for i in ROW.size():
		_buttons.append({key = ROW[i][0], text = ROW[i][1], tap = true, rect = Rect2(size.x - 15 - (ROW.size() - i) * 81, 10, 76, 42)})
	queue_redraw()


func _input(e: InputEvent) -> void:
	if e is InputEventScreenTouch:
		var b := _at(e.position)
		if not e.pressed:
			_hold(e.index, KEY_NONE)
			_fingers.erase(e.index)
		elif b.has("tap"): _tap(b.key)
		elif driving: _hold(e.index, b.get("key", KEY_NONE))
	elif e is InputEventScreenDrag and _fingers.has(e.index):
		if _fingers[e.index] == KEY_NONE: looked.emit(e.relative)
		else:                                    # палец может съехать с одной стрелки или педали на соседнюю
			var b := _at(e.position)
			if b and not b.has("tap"): _hold(e.index, b.key)


func _at(p: Vector2) -> Dictionary:
	for b in _buttons:
		if b.rect.grow(0.0 if b.has("tap") else 8.0).has_point(p - global_position): return b
	return {}


func _hold(finger: int, key: Key) -> void:
	var old: Key = _fingers.get(finger, KEY_NONE)
	_fingers[finger] = key
	if old == key: return
	if old != KEY_NONE and not _fingers.values().has(old): _send(old, false)
	if key != KEY_NONE: _send(key, true)
	queue_redraw()


func _tap(key: Key) -> void:
	if key == KEY_NONE:
		_place = (_place + 1) % 9
		key = (KEY_1 + _place) as Key
	_send(key, true)
	_send(key, false)


func _send(key: Key, pressed: bool) -> void:
	var e := InputEventKey.new()
	e.keycode = key
	e.physical_keycode = key
	e.pressed = pressed
	Input.parse_input_event(e)


func _set_driving(on: bool) -> void:
	driving = on
	if not on: _release()


func _release() -> void:
	for f: int in _fingers.keys(): _hold(f, KEY_NONE)
	_fingers.clear()


## Свернули программу или ответили на звонок: газ не должен остаться нажатым.
func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_APPLICATION_PAUSED: _release()


func _draw() -> void:
	var font := get_theme_default_font()
	for b in _buttons:
		var r: Rect2 = b.rect
		var c := r.get_center()
		draw_style_box(_on if b.key != KEY_NONE and _fingers.values().has(b.key) else _off, r)
		if b.has("turn"):
			var s: float = b.turn
			draw_colored_polygon(PackedVector2Array([c + Vector2(24 * s, 0), c + Vector2(-16 * s, -26), c + Vector2(-16 * s, 26)]), Color(1, 1, 1, 0.9))
		else: draw_string(font, Vector2(r.position.x, c.y + 5), b.text, HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 14 if b.has("tap") else 20, Color(1, 1, 1, 0.95))
