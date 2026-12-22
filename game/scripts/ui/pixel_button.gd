class_name PixelButton
extends Control
## Кнопка с тремя видами: обычная, нажатая, недоступная. Работает от касания, мыши и клавиш.

signal pressed(id: String)
signal denied(reason: String)

const PRESS_SHIFT := 3

@export var number := 1

var id := ""
var caption := ""
var icon_name := ""
## Почему кнопка недоступна. Пустая строка — кнопка работает.
var reason := ""

var _held := false


func setup(data: Dictionary) -> void:
	id = data["id"]
	caption = data["text"]
	icon_name = data["icon"]
	reason = data.get("reason", "")
	_held = false
	queue_redraw()


func is_enabled() -> bool:
	return reason.is_empty()


func press() -> void:
	if id.is_empty() or _held:
		return
	_held = true
	queue_redraw()


func release(inside := true) -> void:
	if not _held:
		return
	_held = false
	queue_redraw()
	if not inside:
		return
	if is_enabled():
		pressed.emit(id)
	else:
		denied.emit(reason)


func _gui_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click == null or click.button_index != MOUSE_BUTTON_LEFT:
		return
	if click.pressed:
		press()
	else:
		release(Rect2(Vector2.ZERO, size).has_point(click.position))
	accept_event()


func _draw() -> void:
	if id.is_empty():
		return
	var enabled := is_enabled()
	var down := _held and enabled
	var look := "button_disabled"
	if enabled:
		look = "button_pressed" if down else "button_normal"
	draw_style_box(UiKit.box(look), Rect2(Vector2.ZERO, size))
	var shift := PRESS_SHIFT if down else 0
	var color := Pal.TEXT if enabled else Pal.TEXT_OFF
	if down:
		color = Pal.ACCENT
	# знак и подпись стоят по центру вместе
	var content := 16 + 5 + UiKit.width(caption)
	var x := maxf(8.0, floorf((size.x - content) / 2.0))
	var middle := floorf((size.y - 5.0) / 2.0) + shift
	var icon := icon_name if enabled else icon_name + "_off"
	draw_texture(UiKit.icon(icon), Vector2(x, middle - 8))
	UiKit.text(self, Vector2(x + 21, middle - 3), caption, color, int(size.x - x) - 21 - 6)
	UiKit.text(self, Vector2(size.x - 10, 5 + shift), str(number), Pal.TEXT_OLD if enabled else Pal.TEXT_OFF)
