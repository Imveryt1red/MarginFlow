extends GameView
## Поиск артефакта: метки на земле, герой и крупный детектор.
## Чем ближе артефакт, тем выше уровень и чаще мигание.

const FIRST_X := 27
const STEP := 36
const DEVICE_SIZE := Vector2i(48, 64)
## Период мигания в секундах для уровней 0..4.
const BLINK: Array[float] = [0.0, 1.1, 0.7, 0.4, 0.2]
const NOTES: Array[String] = ["Тишина", "Слабый сигнал", "Сигнал есть", "Сильный сигнал", "Артефакт под ногами!"]

var _slot := 0
var _level := 0
var _moves := 0
var _time := 0.0
var _markers: Array[Sprite2D] = []

@onready var _background: TextureRect = $Background
@onready var _ground: Node2D = $Markers
@onready var _hero: Actor = $Hero
@onready var _device: Sprite2D = $Device
@onready var _signal: StripSprite = $Signal
@onready var _plate: ViewPlate = $Plate


func setup(data: Dictionary) -> void:
	_background.texture = load("res://assets/backgrounds/%s.png" % data["background"])
	for child in _ground.get_children():
		child.queue_free()
	_markers.clear()
	for i in int(data["slots"]):
		var marker := Sprite2D.new()
		marker.position = Vector2(FIRST_X + i * STEP, GROUND - 1)
		_ground.add_child(marker)
		_markers.append(marker)
	show_search(data["slot"], data["level"], data["moves"], true)


## slot — где герой, level — сила сигнала 0..4, moves — сколько ходов осталось.
func show_search(slot: int, level: int, moves: int, instantly := false) -> void:
	_slot = slot
	_level = level
	_moves = moves
	_time = 0.0
	var x := float(FIRST_X + slot * STEP)
	if instantly:
		_hero.position = Vector2(x, GROUND)
	else:
		_hero.walk_to(x, 0.35)
	for i in _markers.size():
		var kind := "idle"
		if i == slot:
			kind = "hot" if level == 4 else "here"
		_markers[i].texture = load("res://assets/ui/marker_%s.png" % kind)
	_plate.show_info({
		"title": "Поиск артефакта", "right": "Ходов: %d" % moves,
		"note": NOTES[level], "note_tone": ["info", "info", "warn", "warn", "good"][level],
	})


func _process(delta: float) -> void:
	_time += delta
	var lit := _level > 0 and fmod(_time, BLINK[_level]) < BLINK[_level] * 0.6
	_device.frame = _level if lit else 0
	_signal.visible = lit
	_signal.position = Vector2(_hero.position.x + 1, GROUND - 32)
