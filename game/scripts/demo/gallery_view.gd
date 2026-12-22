extends GameView
## Тестовый экран: все анимации одного персонажа сразу. В игру не войдёт.

const SPOTS: Array[Vector2i] = [Vector2i(48, 116), Vector2i(135, 116), Vector2i(222, 116), Vector2i(92, 206), Vector2i(178, 206)]
const NAMES := {"idle": "покой", "walk": "ходьба", "attack": "атака", "hurt": "урон", "death": "смерть"}
const ACTOR := preload("res://scenes/actor.tscn")

var _cast: Array = []
var _index := 0
var _actors: Array[Actor] = []


func setup(data: Dictionary) -> void:
	_cast = data["cast"]
	_index = 0
	for spot in SPOTS:
		var actor: Actor = ACTOR.instantiate()
		actor.position = spot
		add_child(actor)
		_actors.append(actor)
	_show()


func react(action: String) -> void:
	match action:
		"next": _index = (_index + 1) % _cast.size()
		"prev": _index = (_index - 1 + _cast.size()) % _cast.size()
	_show()


func _show() -> void:
	for i in _actors.size():
		_actors[i].actor_id = _cast[_index][0]
		_actors[i].play(Actor.ANIMS[i], "")
		_actors[i].loop = true
	queue_redraw()


func _draw() -> void:
	draw_style_box(UiKit.box("window"), Rect2(Vector2.ZERO, size))
	UiKit.text(self, Vector2(14, 14), "Анимации: " + str(_cast[_index][1]), Pal.ACCENT, 200)
	UiKit.text_right(self, 256, 14, "%d/%d" % [_index + 1, _cast.size()], Pal.TEXT_OLD)
	for i in SPOTS.size():
		draw_rect(Rect2(SPOTS[i].x - 34, SPOTS[i].y - 1, 68, 1), Pal.pick("ui", 18))
		var label := "%s, %d к." % [NAMES[Actor.ANIMS[i]], _actors[i].hframes]
		UiKit.text_center(self, SPOTS[i].x, SPOTS[i].y + 6, label, Pal.TEXT_SOFT, 84)
