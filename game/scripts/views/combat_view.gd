extends GameView
## Бой: герой слева, враг справа, табличка врага сверху.

const HERO_X := 74.0
const ENEMY_X := 190.0

var _busy := false

@onready var _background: TextureRect = $Background
@onready var _enemy: Actor = $Enemy
@onready var _hero: Actor = $Hero
@onready var _alert: Sprite2D = $Alert
@onready var _plate: ViewPlate = $Plate


func setup(data: Dictionary) -> void:
	_background.texture = load("res://assets/backgrounds/%s.png" % data["background"])
	_hero.position = Vector2(HERO_X, GROUND)
	_enemy.setup(data["enemy"])
	_enemy.position = Vector2(ENEMY_X, GROUND)
	_alert.position = Vector2(ENEMY_X, GROUND - _enemy.frame_size.y - 10)
	_alert.visible = data.get("warning", false)
	var health: int = data["health"]
	var limit: int = data["health_max"]
	_plate.show_info({
		"title": data["title"], "right": "%d/%d" % [health, limit], "ratio": float(health) / limit,
		"colors": Pal.HEALTH, "note": data["trait"],
	})


func react(action: String) -> void:
	if _busy:
		return
	match action:
		"attack":
			await _strike(_hero, _enemy, false)
		"defend":
			await _strike(_enemy, _hero, true)
		"medkit":
			spawn_fx("sparkle", _hero.position + Vector2(0, -4), Vector2i(24, 24), 7.0)


func _strike(attacker: Actor, target: Actor, blocked: bool) -> void:
	_busy = true
	attacker.play("attack")
	await get_tree().create_timer(0.25).timeout
	var chest := target.position + Vector2(0, -mini(target.frame_size.y / 2, 26) + 16)
	if blocked:
		spawn_fx("shield", target.position + Vector2(10, 0), Vector2i(32, 32), 9.0)
	else:
		target.play("hurt")
		spawn_fx("hit", chest, Vector2i(32, 32))
	await get_tree().create_timer(0.35).timeout
	_busy = false
