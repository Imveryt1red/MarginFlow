extends GameView
## Локация: фон, герой и табличка с названием и разведанностью.

const LEFT := 78.0
const RIGHT := 200.0

@onready var _background: TextureRect = $Background
@onready var _hero: Actor = $Hero
@onready var _plate: ViewPlate = $Plate


func setup(data: Dictionary) -> void:
	_background.texture = load("res://assets/backgrounds/%s.png" % data["background"])
	_hero.position = Vector2(LEFT, GROUND)
	var progress: int = data["progress"]
	_plate.show_info({
		"title": data["title"], "right": "Разведано %d%%" % progress, "ratio": progress / 100.0,
	})


func react(action: String) -> void:
	if action == "explore":
		var target := _hero.position.x + 44.0
		if target > RIGHT:
			_hero.position.x = LEFT - 40.0
			target = LEFT
		_hero.walk_to(target, 0.9)
