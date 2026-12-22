extends GameView
## Аномалия: герой слева, аномалия справа. Болт летит по дуге.

const HERO_X := 62.0
const ANOMALY_X := 190.0

@onready var _background: TextureRect = $Background
@onready var _anomaly: StripSprite = $Anomaly
@onready var _hero: Actor = $Hero
@onready var _bolt: StripSprite = $Bolt
@onready var _plate: ViewPlate = $Plate


func setup(data: Dictionary) -> void:
	_background.texture = load("res://assets/backgrounds/%s.png" % data["background"])
	_anomaly.show_strip(load("res://assets/anomalies/%s.png" % data["anomaly"]), Vector2i(64, 64), 9.0)
	_anomaly.position = Vector2(ANOMALY_X, GROUND + 4)
	_hero.position = Vector2(HERO_X, GROUND)
	_bolt.visible = false
	_plate.show_info({"title": data["title"], "right": data["kind"], "note": data["note"]})


func react(action: String) -> void:
	match action:
		"bolt":
			_throw_bolt()
		"bypass":
			_hero.walk_to(HERO_X + 30.0 if _hero.position.x < HERO_X + 10.0 else HERO_X, 0.7)
		"risk":
			_hero.play("hurt")
			spawn_fx("hit", _hero.position + Vector2(0, -2), Vector2i(32, 32))


func _throw_bolt() -> void:
	if _bolt.visible:
		return
	_bolt.visible = true
	var from := _hero.position + Vector2(10, -16)
	var to := Vector2(ANOMALY_X - 18, GROUND - 4)
	var tween := create_tween()
	tween.tween_method(func(k: float) -> void:
		var point := from.lerp(to, k)
		point.y -= sin(k * PI) * 46.0
		_bolt.position = point.round(), 0.0, 1.0, 0.7)
	tween.tween_callback(func() -> void:
		_bolt.visible = false
		spawn_fx("hit", to + Vector2(0, 14), Vector2i(32, 32)))
