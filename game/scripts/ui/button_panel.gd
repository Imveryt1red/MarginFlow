class_name ButtonPanel
extends Control
## Сетка кнопок 2x2, 270x104. Клавиши 1–4 нажимают их по порядку чтения.

signal pressed(id: String)
signal denied(reason: String)

const KEYS := {
	KEY_1: 0, KEY_2: 1, KEY_3: 2, KEY_4: 3,
	KEY_KP_1: 0, KEY_KP_2: 1, KEY_KP_3: 2, KEY_KP_4: 3,
}

@onready var _buttons: Array[PixelButton] = [$Button1, $Button2, $Button3, $Button4]


func _ready() -> void:
	for button in _buttons:
		button.pressed.connect(pressed.emit)
		button.denied.connect(denied.emit)


func set_buttons(list: Array) -> void:
	for i in _buttons.size():
		_buttons[i].setup(list[i])


func _unhandled_key_input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if key == null or key.echo or not KEYS.has(key.physical_keycode):
		return
	var button := _buttons[KEYS[key.physical_keycode]]
	if key.pressed:
		button.press()
	else:
		button.release()
	get_viewport().set_input_as_handled()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Pal.BACK)
