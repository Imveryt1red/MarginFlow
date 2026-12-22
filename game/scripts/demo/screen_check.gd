extends Node
## Автопроверка экранов: godot --path . -- --check-screens [--out=папка]
## Открывает каждый экран, листает списки, проверяет кнопки и вмещаемость текста,
## сохраняет скриншоты 270x480. Код выхода 1, если найдены ошибки.

var _errors: PackedStringArray = []
var _out := ""

@onready var _demo: Node = get_parent()
@onready var _main: Main = _demo.get_parent()


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.trim_prefix("--out=")
	await _check_all()
	for text in UiKit.overflows:
		_errors.append("Не помещается: " + text)
	for text in _errors:
		printerr("ОШИБКА: ", text)
	print("Экранов: %d. Ошибок: %d. Окно %s, холст %s." % [
		DemoScreens.ORDER.size(), _errors.size(), get_window().size, _main.size])
	get_tree().quit(1 if not _errors.is_empty() else 0)


func _check_all() -> void:
	var number := 0
	for id in DemoScreens.ORDER:
		number += 1
		_demo.open(id)
		await _wait(0.45 if id == "detector" else 0.3)  # детектор снимаем в момент вспышки
		_shoot("%02d_%s" % [number, id])
		await _check_buttons(id)
		if DemoScreens.SCREENS[id]["state"] == "list":
			_demo.open(id)
			var data: Dictionary = DemoScreens.SCREENS[id]["data"]
			for i in (data["rows"] if data.has("rows") else data["cast"]).size():
				_main.view.react("next")
				await _wait(0.05)
	await _check_every_button()
	await _check_input()


## Нажимает каждую доступную кнопку каждого экрана: сбои скриптов видны в выводе Godot.
func _check_every_button() -> void:
	for id in DemoScreens.ORDER:
		for i in 4:
			_demo.open(id)
			await _wait(0.03)
			var button: PixelButton = _main.buttons.get_child(i)
			if button.is_enabled():
				button.press()
				button.release()
				await _wait(0.03)
	for shot: Array in [["deserter", 0, 0.3, "21_attack"], ["kolyuchnik", 1, 0.35, "22_defend"], ["electric", 0, 0.4, "23_bolt"]]:
		_demo.open(shot[0])
		await _wait(0.1)
		var button: PixelButton = _main.buttons.get_child(shot[1])
		button.press()
		button.release()
		await _wait(shot[2])
		_shoot(shot[3])
	await _wait(0.6)


## На экране ровно 4 кнопки; недоступная объясняет причину и не срабатывает.
func _check_buttons(id: String) -> void:
	var shown := 0
	for button: PixelButton in _main.buttons.get_children():
		shown += 1 if not button.id.is_empty() else 0
		if button.is_enabled():
			continue
		var before := _last_text()
		button.press()
		button.release()
		await _wait(0.05)
		if _last_text() == before or _demo.current != id:
			_errors.append("%s: «%s» не объясняет, почему недоступна" % [id, button.caption])
	if shown != 4:
		_errors.append("%s: кнопок %d вместо 4" % [id, shown])


## Касание, мышь и клавиши 1–4 должны нажимать кнопки.
func _check_input() -> void:
	_demo.open("forest")  # «В путь» ведёт в последнюю открытую локацию
	_demo.open("base")
	await _wait(0.1)
	await _key(KEY_1)
	_expect("trade", "клавиша 1")
	await _key(KEY_4)
	_expect("base", "клавиша 4")
	var button: PixelButton = _main.buttons.get_child(3)
	var at := button.get_global_rect().get_center()
	await _tap(at, false)
	_expect("forest", "мышь")
	await _tap(at, true)
	_expect("base", "касание")
	# палец ушёл с кнопки — нажатия быть не должно
	await _tap(at, true, Vector2(at.x, at.y - 120))
	_expect("base", "отмена касания")
	_demo.open("forest")
	await _wait(0.1)
	button.press()
	await _wait(0.1)
	_shoot("20_button_pressed")
	button.release(false)


func _expect(id: String, what: String) -> void:
	if _demo.current != id:
		_errors.append("%s: открыт экран %s вместо %s" % [what, _demo.current, id])


func _key(code: Key) -> void:
	for down in [true, false]:
		var event := InputEventKey.new()
		event.physical_keycode = code
		event.keycode = code
		event.pressed = down
		Input.parse_input_event(event)
		await _wait(0.05)


## at и release_at — точки в координатах игры, их переводим в пиксели окна.
func _tap(at: Vector2, touch: bool, release_at := Vector2.INF) -> void:
	var to_window := get_tree().root.get_screen_transform()
	for down in [true, false]:
		var point := to_window * (at if down or release_at == Vector2.INF else release_at)
		if touch:
			var finger := InputEventScreenTouch.new()
			finger.position = point
			finger.pressed = down
			Input.parse_input_event(finger)
		else:
			var click := InputEventMouseButton.new()
			click.button_index = MOUSE_BUTTON_LEFT
			click.position = point
			click.global_position = point
			click.pressed = down
			Input.parse_input_event(click)
		await _wait(0.05)


func _last_text() -> String:
	return _main.journal.last_text()


func _shoot(name: String) -> void:
	if _out.is_empty():
		return
	var image := get_viewport().get_texture().get_image()
	image.save_png(_out.path_join(name + ".png"))


func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds).timeout
