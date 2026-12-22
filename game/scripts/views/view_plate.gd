class_name ViewPlate
extends Control
## Табличка вверху сцены: заголовок, число справа, полоска и пояснение.

var _info: Dictionary = {}


## Ключи: title, right, ratio (0..1), colors, note, note_tone.
func show_info(info: Dictionary) -> void:
	_info = info
	size.y = 20 + (11 if info.has("ratio") else 0) + (12 if info.has("note") else 0)
	queue_redraw()


func _draw() -> void:
	if _info.is_empty():
		return
	draw_style_box(UiKit.box("plate"), Rect2(Vector2.ZERO, size))
	var right_width := 0
	if _info.has("right"):
		right_width = UiKit.text_right(self, size.x - 8, 7, _info["right"], Pal.TEXT) + 8
	UiKit.text(self, Vector2(8, 7), _info["title"], Pal.ACCENT, int(size.x) - 16 - right_width)
	var y := 18
	if _info.has("ratio"):
		var colors: Array[Color] = _info.get("colors", Pal.PROGRESS)
		UiKit.bar(self, Rect2(7, y, size.x - 14, 8), _info["ratio"], colors)
		y += 11
	if _info.has("note"):
		var color := Pal.tone(_info["note_tone"]) if _info.has("note_tone") else Pal.TEXT_SOFT
		UiKit.text(self, Vector2(8, y + 1), _info["note"], color, int(size.x) - 16)
