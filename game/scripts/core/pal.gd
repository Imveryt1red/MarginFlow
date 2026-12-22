class_name Pal
extends RefCounted
## Смысловые имена цветов. Все значения берутся из palette/palette.tres.

const SOURCE: GamePalette = preload("res://palette/palette.tres")

static var TEXT := pick("ui", 1)
static var TEXT_SOFT := pick("ui", 6)
static var TEXT_OLD := pick("ui", 11)
static var TEXT_OFF := pick("ui", 16)
static var SHADOW := pick("ui", 32)
static var BACK := pick("ui", 32)
static var ACCENT := pick("light", 5)
static var GOOD := pick("nature", 7)
static var BAD := pick("blood", 4)
static var WARN := pick("light", 10)
static var INFO := pick("anomaly", 17)

static var HEALTH := pick_all("blood", [5, 9, 14])
static var STAMINA := pick_all("neon", [11, 13, 15])
static var RADIATION := pick_all("radiation", [4, 9, 14])
static var HUNGER := pick_all("light", [11, 16, 18])
static var PROGRESS := pick_all("anomaly", [18, 19, 21])
static var BAR_BACK := pick_all("ui", [30, 28, 26])


static func pick(family: String, number: int) -> Color:
	return SOURCE.get_color(family, number)


static func pick_all(family: String, numbers: Array[int]) -> Array[Color]:
	var out: Array[Color] = []
	for number in numbers:
		out.append(pick(family, number))
	return out


## Цвет для подписи об изменении: хорошее, плохое, внимание или просто сведения.
static func tone(name: String) -> Color:
	match name:
		"good": return GOOD
		"bad": return BAD
		"warn": return WARN
		_: return INFO
