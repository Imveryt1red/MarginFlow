class_name StatsPanel
extends Control
## Характеристики, 270x64: четыре полоски и три счётчика.

const COLUMN := [5, 138]
const ROW := [4, 23]
const COLUMN_WIDTH := 127

var _stats: Dictionary = {}


func set_stats(stats: Dictionary) -> void:
	_stats = stats
	queue_redraw()


func _draw() -> void:
	draw_style_box(UiKit.box("panel"), Rect2(Vector2.ZERO, size))
	if _stats.is_empty():
		return
	_draw_bar(0, 0, "health", Pal.HEALTH)
	_draw_bar(1, 0, "stamina", Pal.STAMINA)
	_draw_bar(0, 1, "radiation", Pal.RADIATION)
	_draw_bar(1, 1, "hunger", Pal.HUNGER)
	_draw_counter(5, 92, "money", str(_stats["money"]))
	_draw_counter(100, 70, "ammo", str(_stats["ammo"]))
	_draw_counter(173, 92, "day", "День %d" % _stats["day"])


func _draw_bar(column: int, row: int, key: String, colors: Array[Color]) -> void:
	var at := Vector2(COLUMN[column], ROW[row])
	var value: int = _stats[key]
	var limit: int = _stats.get(key + "_max", 100)
	draw_texture(UiKit.icon("stat_" + key), at)
	var label := "%d/%d" % [value, limit]
	var bar := Rect2(at + Vector2(19, 3), Vector2(COLUMN_WIDTH - 19 - 37, 11))
	UiKit.bar(self, bar, float(value) / limit, colors)
	UiKit.text(self, Vector2(bar.end.x + 3, at.y + 5), label, Pal.TEXT, 36)


func _draw_counter(x: float, w: float, key: String, label: String) -> void:
	draw_style_box(UiKit.box("inset"), Rect2(x, 42, w, 18))
	draw_texture(UiKit.icon("stat_" + key), Vector2(x + 2, 43))
	UiKit.text(self, Vector2(x + 22, 48), label, Pal.TEXT, int(w) - 26)
