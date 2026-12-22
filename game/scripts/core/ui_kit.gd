class_name UiKit
extends RefCounted
## Общие средства рисования интерфейса: шрифт, перенос строк, рамки, полоски.

const FONT: Font = preload("res://assets/font/polustanok.ttf")
const FONT_SIZE := 10
## Высота заглавной буквы: нужна, чтобы ставить текст по верхнему краю.
const CAP := 7

## Сюда попадает текст, который не поместился. Тест экранов требует, чтобы список был пуст.
static var overflows: PackedStringArray = []

static var _boxes: Dictionary = {}
static var _icons: Dictionary = {}


static func width(text: String) -> int:
	return ceili(FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE).x)


## Пишет строку; pos — левый верхний угол заглавных букв. max_width только проверяется.
static func text(on: CanvasItem, pos: Vector2, value: String, color: Color, max_width := 0) -> int:
	var w := width(value)
	if max_width > 0 and w > max_width:
		var message := "«%s»: ширина %d из %d" % [value, w, max_width]
		if not overflows.has(message):
			overflows.append(message)
			push_warning("Текст не помещается: " + message)
	var base := Vector2(roundf(pos.x), roundf(pos.y) + CAP)
	on.draw_string(FONT, base + Vector2.ONE, value, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, Pal.SHADOW)
	on.draw_string(FONT, base, value, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, color)
	return w


static func text_right(on: CanvasItem, right: float, y: float, value: String, color: Color) -> int:
	return text(on, Vector2(right - width(value), y), value, color)


static func text_center(on: CanvasItem, center: float, y: float, value: String, color: Color, max_width := 0) -> int:
	return text(on, Vector2(floorf(center - width(value) / 2.0), y), value, color, max_width)


## Делит текст на строки не шире limit пикселей, перенос только по пробелам.
static func wrap(value: String, limit: int) -> PackedStringArray:
	var lines: PackedStringArray = []
	var line := ""
	for word in value.split(" ", false):
		var candidate := word if line.is_empty() else line + " " + word
		if width(candidate) <= limit or line.is_empty():
			line = candidate
		else:
			lines.append(line)
			line = word
	if not line.is_empty():
		lines.append(line)
	return lines


## Рамка из assets/ui/<name>.png, которая тянется без искажения углов.
static func box(name: String) -> StyleBoxTexture:
	if not _boxes.has(name):
		var style := StyleBoxTexture.new()
		style.texture = load("res://assets/ui/%s.png" % name)
		style.set_texture_margin_all(7.0)
		if name.begins_with("button"):
			style.texture_margin_bottom = 8.0
		_boxes[name] = style
	return _boxes[name]


## Иконка 16x16. Кеш обязателен: текстура должна жить дольше, чем вызов _draw.
static func icon(name: String) -> Texture2D:
	if not _icons.has(name):
		_icons[name] = load("res://assets/icons/%s.png" % name)
	return _icons[name]


## Полоска: colors = [блик, основной, тень]. Рисуется целыми пикселями.
static func bar(on: CanvasItem, rect: Rect2, ratio: float, colors: Array[Color]) -> void:
	on.draw_rect(rect, Pal.SHADOW)
	var inner := rect.grow(-1.0)
	on.draw_rect(inner, Pal.BAR_BACK[1])
	on.draw_rect(Rect2(inner.position, Vector2(inner.size.x, 1)), Pal.BAR_BACK[0])
	var fill := clampf(roundf(inner.size.x * ratio), 0.0, inner.size.x)
	if ratio > 0.0:
		fill = maxf(fill, 1.0)
	if fill > 0.0:
		on.draw_rect(Rect2(inner.position, Vector2(fill, inner.size.y)), colors[1])
		on.draw_rect(Rect2(inner.position, Vector2(fill, 2)), colors[0])
		on.draw_rect(Rect2(inner.position + Vector2(0, inner.size.y - 2), Vector2(fill, 2)), colors[2])
	# деления по четвертям, чтобы значение читалось на глаз
	for i in range(1, 4):
		var x := roundf(inner.position.x + inner.size.x * i / 4.0)
		on.draw_rect(Rect2(x, inner.end.y - 2, 1, 2), Pal.SHADOW)
