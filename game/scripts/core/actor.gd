class_name Actor
extends StripSprite
## Персонаж или мутант с анимациями idle, walk, attack, hurt, death.

const FPS := {"idle": 4.0, "walk": 9.0, "attack": 7.0, "hurt": 8.0, "death": 6.0}
const ANIMS: Array[String] = ["idle", "walk", "attack", "hurt", "death"]

@export var actor_id := ""

var anim := ""
var _then := ""
var _walk: Tween

@onready var _shadow: Sprite2D = $Shadow


func _ready() -> void:
	finished.connect(_on_finished)
	if not actor_id.is_empty():
		setup(actor_id)


func setup(id: String) -> void:
	actor_id = id
	play("idle")


## Проигрывает анимацию. Одноразовые после конца переходят в then (пусто — замереть).
func play(name: String, then := "idle") -> void:
	anim = name
	_then = then
	var tex: Texture2D = load(_path(name))
	var side := tex.get_height()
	show_strip(tex, Vector2i(side, side), FPS[name], name in ["idle", "walk"])
	_shadow.texture = load("res://assets/fx/shadow_%s.png" % ("small" if side <= 32 else "big"))


## Перемещение целыми пикселями, чтобы спрайт не дрожал.
func walk_to(x: float, seconds: float) -> void:
	if _walk != null:
		_walk.kill()
	play("walk")
	_walk = create_tween()
	_walk.tween_method(func(v: float) -> void: position.x = roundf(v), position.x, x, seconds)
	_walk.tween_callback(play.bind("idle"))


func _path(name: String) -> String:
	for folder: String in ["characters", "mutants"]:
		var path := "res://assets/%s/%s_%s.png" % [folder, actor_id, name]
		if ResourceLoader.exists(path):
			return path
	push_error("Нет анимации %s у %s" % [name, actor_id])
	return ""


func _on_finished() -> void:
	if not _then.is_empty():
		play(_then)
