class_name LogPanel
extends Control
## Уведомления, 270x72: последние 4 строки, самая новая запись выделена.

const MAX_LINES := 4
const LINE_HEIGHT := 16
const PADDING := 4
const TEXT_X := 13
const TEXT_WIDTH := 270 - TEXT_X - 9
const KEEP := 30

## Запись: text — что произошло, change — что изменилось, tone — good/bad/warn/info.
var _entries: Array[Dictionary] = []
var _flash := 0.0


func add(text: String, change := "", tone := "info") -> void:
	_entries.append({"text": text, "change": change, "tone": tone})
	if _entries.size() > KEEP:
		_entries.pop_front()
	_flash = 0.5
	queue_redraw()


func clear() -> void:
	_entries.clear()
	queue_redraw()


func last_text() -> String:
	return "" if _entries.is_empty() else str(_entries.size()) + str(_entries[-1]["text"])


func _process(delta: float) -> void:
	if _flash > 0.0:
		_flash = maxf(0.0, _flash - delta)
		queue_redraw()


## Разбивает запись на строки; change стоит в конце текста или на своей строке.
func _lines_of(entry: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for part in UiKit.wrap(entry["text"], TEXT_WIDTH):
		out.append({"text": part, "change": ""})
	var change: String = entry["change"]
	if change.is_empty():
		return out
	if out.is_empty() or UiKit.width(out[-1]["text"]) + 6 + UiKit.width(change) > TEXT_WIDTH:
		out.append({"text": "", "change": change})
	else:
		out[-1]["change"] = change
	return out


func _draw() -> void:
	draw_style_box(UiKit.box("inset"), Rect2(Vector2.ZERO, size))
	if _entries.is_empty():
		return
	var rows: Array[Dictionary] = []
	for i in range(_entries.size() - 1, -1, -1):
		var lines := _lines_of(_entries[i])
		lines.reverse()
		for line in lines:
			line["age"] = _entries.size() - 1 - i
			line["tone"] = _entries[i]["tone"]
			rows.append(line)
		if rows.size() >= MAX_LINES:
			break
	rows = rows.slice(0, MAX_LINES)
	rows.reverse()
	var fresh := 0
	for row in rows:
		if row["age"] == 0:
			fresh += 1
	var top := PADDING + (rows.size() - fresh) * LINE_HEIGHT
	var strip := Rect2(4, top, size.x - 8, fresh * LINE_HEIGHT)
	var bright := fmod(_flash, 0.25) > 0.125
	draw_rect(strip, Pal.pick("ui", 23 if bright else 26))
	draw_rect(Rect2(strip.position, Vector2(3, strip.size.y)), Pal.ACCENT)
	for i in rows.size():
		_draw_row(rows[i], PADDING + i * LINE_HEIGHT + 5)


func _draw_row(row: Dictionary, y: float) -> void:
	var color := Pal.TEXT
	if row["age"] == 1:
		color = Pal.TEXT_SOFT
	elif row["age"] > 1:
		color = Pal.TEXT_OLD
	var x := float(TEXT_X)
	if not (row["text"] as String).is_empty():
		x += UiKit.text(self, Vector2(x, y), row["text"], color, TEXT_WIDTH) + 6
	if not (row["change"] as String).is_empty():
		UiKit.text(self, Vector2(x, y), row["change"], Pal.tone(row["tone"]), TEXT_X + TEXT_WIDTH - int(x))
