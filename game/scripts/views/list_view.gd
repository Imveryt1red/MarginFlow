extends GameView
## Список: торговля, инвентарь, разговор. Строки листаются кнопками.

const ROW_HEIGHT := 19
const HEADER := 47
const FOOTER := 56
const MARGIN := 8

var _data: Dictionary = {}
var _index := 0

@onready var _portrait: Actor = $Portrait/Actor


## Ключи: title, subtitle, portrait, right, intro, rows.
## Строка: icon, name, right, right_icon, info (описание), change, tone.
func setup(data: Dictionary) -> void:
	_data = data
	_index = data.get("selected", 0)
	_portrait.setup(data["portrait"])
	queue_redraw()


func selected() -> Dictionary:
	return _data["rows"][_index]


func react(action: String) -> void:
	var count: int = _data["rows"].size()
	match action:
		"next":
			_index = (_index + 1) % count
		"prev":
			_index = (_index - 1 + count) % count
	queue_redraw()


func _draw() -> void:
	draw_style_box(UiKit.box("window"), Rect2(Vector2.ZERO, size))
	if _data.is_empty():
		return
	var rows: Array = _data["rows"]
	var y := _draw_header(rows.size())
	var bottom := int(size.y) - FOOTER - MARGIN
	var visible_rows := mini((bottom - y) / ROW_HEIGHT, rows.size())
	var first := clampi(_index - visible_rows / 2, 0, rows.size() - visible_rows)
	for i in visible_rows:
		_draw_row(rows[first + i], y + i * ROW_HEIGHT, first + i == _index)
	_draw_footer(rows[_index], bottom)


func _draw_header(count: int) -> int:
	draw_style_box(UiKit.box("inset"), Rect2(MARGIN, 7, 38, 38))
	var x := MARGIN + 44
	var right := size.x - 14
	var number := "%d/%d" % [_index + 1, count]
	UiKit.text_right(self, right, 13, number, Pal.TEXT_OLD)
	UiKit.text(self, Vector2(x, 13), _data["title"], Pal.ACCENT, int(right) - x - UiKit.width(number) - 6)
	var limit := int(right) - x
	if _data.has("right"):
		var w := UiKit.text_right(self, right, 30, _data["right"], Pal.TEXT)
		draw_texture(UiKit.icon("stat_money"), Vector2(right - w - 19, 25))
		limit -= w + 24
	UiKit.text(self, Vector2(x, 30), _data["subtitle"], Pal.TEXT_SOFT, limit)
	var y := HEADER + 3
	if _data.has("intro"):
		for line in UiKit.wrap(_data["intro"], int(size.x) - MARGIN * 2 - 8):
			UiKit.text(self, Vector2(MARGIN + 4, y + 3), line, Pal.TEXT)
			y += 12
		y += 6
	return y


func _draw_row(row: Dictionary, y: int, active: bool) -> void:
	var rect := Rect2(MARGIN, y, size.x - MARGIN * 2, ROW_HEIGHT - 1)
	draw_style_box(UiKit.box("row_selected" if active else "inset"), rect)
	var x := rect.position.x + 5
	if row.has("icon"):
		draw_texture(UiKit.icon(row["icon"]), Vector2(x, y + 1))
		x += 21
	var right := rect.end.x - 7
	if row.has("right"):
		right -= UiKit.text_right(self, right, y + 6, row["right"], Pal.TEXT if active else Pal.TEXT_SOFT)
		if row.has("right_icon"):
			right -= 18
			draw_texture(UiKit.icon(row["right_icon"]), Vector2(right, y + 1))
		right -= 5
	UiKit.text(self, Vector2(x, y + 6), row["name"], Pal.TEXT if active else Pal.TEXT_SOFT, int(right - x))


func _draw_footer(row: Dictionary, y: int) -> void:
	var rect := Rect2(MARGIN, y + 2, size.x - MARGIN * 2, FOOTER)
	draw_style_box(UiKit.box("inset"), rect)
	var line_y := y + 9
	var limit := int(rect.size.x) - 14
	for line in UiKit.wrap(row["info"], limit):
		UiKit.text(self, Vector2(MARGIN + 7, line_y), line, Pal.TEXT_SOFT, limit)
		line_y += 12
	if row.has("change"):
		var x := MARGIN + 7
		for part: Array in row["change"]:
			x += UiKit.text(self, Vector2(x, line_y), part[0], Pal.tone(part[1]), MARGIN + 7 + limit - x) + 8
	if line_y + UiKit.CAP + 2 > rect.end.y:
		UiKit.overflows.append("Описание не помещается: " + row["name"])
