class_name StripSprite
extends Sprite2D
## Анимация из горизонтальной полосы кадров. Точка привязки — середина нижнего края.

signal finished

@export var strip: Texture2D
@export var frame_size := Vector2i(32, 32)
@export var fps := 8.0
@export var loop := true

var _time := 0.0
var _running := true


func _ready() -> void:
	if strip != null:
		show_strip(strip, frame_size, fps, loop)


func show_strip(tex: Texture2D, size: Vector2i, speed: float, looped := true) -> void:
	texture = tex
	frame_size = size
	fps = speed
	loop = looped
	centered = false
	offset = Vector2(-size.x / 2.0, -size.y)
	hframes = maxi(1, tex.get_width() / size.x)
	frame = 0
	_time = 0.0
	_running = true


func _process(delta: float) -> void:
	if not _running or texture == null:
		return
	_time += delta
	var index := int(_time * fps)
	if loop:
		frame = index % hframes
	elif index >= hframes:
		_running = false
		frame = hframes - 1
		finished.emit()
	else:
		frame = index
