extends Node
## ТЕСТОВОЕ переключение экранов для части 1. Правил игры здесь нет.
##
## Кнопки ведут туда же, куда поведут в игре. Кроме того, экраны листаются
## стрелками влево/вправо или касанием левого/правого края картинки.

## По этому кругу «Исследовать» показывает события.
const EVENTS: Array[String] = [
	"kolyuchnik", "fire", "detector", "marauder", "electric", "topyanik", "gravity", "deserter", "acid", "molchun",
]
const PLACES: Array[String] = ["forest", "village", "factory", "swamp"]
const EDGE := 60.0

var current := ""
var _event := 0
var _place := 0
var _back := "base"
var _slot := 3
var _moves := 4

@onready var _main: Main = get_parent()


func _ready() -> void:
	await _main.ready
	_main.action.connect(_on_action)
	open("base")
	_main.journal.add("Тест: стрелки или край картинки меняют экран.", "", "warn")
	if OS.get_cmdline_user_args().has("--check-screens"):
		add_child(preload("res://scripts/demo/screen_check.gd").new())


func open(id: String) -> void:
	var screen: Dictionary = DemoScreens.SCREENS[id]
	current = id
	if screen["state"] != "list":
		_back = id
	if id in PLACES:
		_place = PLACES.find(id)
	if id == "detector":
		_slot = screen["data"]["slot"]
		_moves = screen["data"]["moves"]
	var stats := DemoScreens.STATS.duplicate()
	stats.merge(screen.get("stats", {}), true)
	_main.stats.set_stats(stats)
	_main.show_state(screen["state"], screen["data"], screen.get("blocked", {}), screen.get("scene", ""))
	_main.journal.clear()
	for line: Array in screen["log"]:
		_main.journal.add(line[0], line[1], line[2])


func step(delta: int) -> void:
	var order := DemoScreens.ORDER
	open(order[posmod(order.find(current) + delta, order.size())])


func _unhandled_input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if key != null and key.pressed and not key.echo:
		if key.physical_keycode == KEY_RIGHT:
			step(1)
		elif key.physical_keycode == KEY_LEFT:
			step(-1)
	var click := event as InputEventMouseButton
	if click != null and click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
		var at := click.position - _main.frame.position
		if at.y < 240.0:
			if at.x < EDGE:
				step(-1)
			elif at.x > 270.0 - EDGE:
				step(1)


func _on_action(id: String) -> void:
	match id:
		"explore":
			var place := current
			_main.view.react(id)
			await get_tree().create_timer(1.0).timeout
			if current == place:
				open(EVENTS[_event])
				_event = (_event + 1) % EVENTS.size()
		"detector", "inventory", "trade", "talk":
			open(id)
		"leave":
			open("base")
		"travel", "retreat", "flee", "stow":
			open(PLACES[_place])
		"close":
			open(_back)
		"left", "right":
			_search(-1 if id == "left" else 1)
		"take":
			_main.journal.add("Вы сжали пустоту: артефакт не здесь.", "Тест", "warn")
		"rest":
			_main.journal.add("Вы выспались в вагоне.", "Выносливость +40", "good")
		_:
			_main.view.react(id)
			_say(id)


## Сила сигнала для показа: артефакт условно лежит на пятой метке.
func _search(delta: int) -> void:
	var slots: int = DemoScreens.SCREENS["detector"]["data"]["slots"]
	var target := clampi(_slot + delta, 0, slots - 1)
	if target == _slot:
		_main.journal.add("Дальше не пройти.", "", "warn")
		return
	_slot = target
	_moves = maxi(0, _moves - 1)
	var level := maxi(0, 4 - absi(_slot - 4))
	_main.view.show_search(_slot, level, _moves)
	_main.journal.add("Вы прислушались к щелчкам.", "Ходов осталось %d" % _moves, "warn")


func _say(id: String) -> void:
	match id:
		"attack": _main.journal.add("Выстрел попал в цель.", "Враг −12", "good")
		"defend": _main.journal.add("Вы закрылись, удар почти не прошёл.", "Здоровье −2", "warn")
		"medkit": _main.journal.add("Вы перевязали рану.", "Здоровье +35", "good")
		"bolt": _main.journal.add("Болт отклонился влево. Справа безопасно.", "Болты −1", "warn")
		"bypass": _main.journal.add("Вы обошли аномалию стороной.", "Выносливость −15", "bad")
		"risk": _main.journal.add("Вас задело.", "Здоровье −18", "bad")
