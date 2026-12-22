class_name GameView
extends Control
## Общая основа экранов верхней половины (270x240).

## Линия земли: на ней стоят ступни героя и врагов.
const GROUND := 206


## Заполняет экран данными.
func setup(_data: Dictionary) -> void:
	pass


## Зрительный ответ на кнопку. Правил игры здесь нет.
func react(_action: String) -> void:
	pass


## Одноразовый эффект из assets/fx.
func spawn_fx(name: String, at: Vector2, frame: Vector2i, fps := 14.0) -> void:
	var fx := StripSprite.new()
	add_child(fx)
	fx.position = at.round()
	fx.show_strip(load("res://assets/fx/%s.png" % name), frame, fps, false)
	fx.finished.connect(fx.queue_free)
