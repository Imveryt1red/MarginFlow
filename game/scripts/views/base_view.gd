extends GameView
## База: полустанок с торговцем, медиком и проводником у костра.

@onready var _hero: Actor = $Hero


func setup(_data: Dictionary) -> void:
	_hero.play("idle")
