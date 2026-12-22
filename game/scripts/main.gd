class_name Main
extends Control
## Корень игры: держит кадр 270x480 по центру экрана и показывает экраны состояний.

signal action(id: String)

const FRAME := Vector2(270, 480)
const VIEWS := {
	"location": "res://scenes/views/location_view.tscn",
	"detector": "res://scenes/views/detector_view.tscn",
	"anomaly": "res://scenes/views/anomaly_view.tscn",
	"combat": "res://scenes/views/combat_view.tscn",
	"base": "res://scenes/views/base_view.tscn",
	"list": "res://scenes/views/list_view.tscn",
}

var view: GameView

@onready var frame: Control = $Frame
@onready var stats: StatsPanel = $Frame/Stats
@onready var journal: LogPanel = $Frame/Log
@onready var buttons: ButtonPanel = $Frame/Buttons
@onready var _host: Control = $Frame/ViewHost


func _ready() -> void:
	RenderingServer.set_default_clear_color(Pal.BACK)
	resized.connect(_center_frame)
	_center_frame()
	buttons.pressed.connect(action.emit)
	buttons.denied.connect(func(reason: String) -> void: journal.add(reason, "", "warn"))


## Меняет верхнюю половину и набор кнопок. scene заменяет стандартный экран состояния.
func show_state(state: String, data: Dictionary, blocked := {}, scene := "") -> void:
	if view != null:
		view.queue_free()
	view = (load(VIEWS[state] if scene.is_empty() else scene) as PackedScene).instantiate()
	_host.add_child(view)
	view.setup(data)
	buttons.set_buttons(ButtonSets.build(state, blocked))


func _center_frame() -> void:
	frame.position = ((size - FRAME) / 2.0).floor().max(Vector2.ZERO)
