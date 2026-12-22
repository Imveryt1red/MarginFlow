class_name GamePalette
extends Resource
## Единственный источник цветов в игре. Данные лежат в palette.tres,
## который создаёт tools/extract_palette.py из palette.png.

## Семейство -> цвета от светлого к тёмному, в виде "rrggbb".
@export var families: Dictionary = {}


## Цвет семейства по номеру из палитры (нумерация с 1, как в palette_source.json).
func get_color(family: String, number: int) -> Color:
	var list: PackedStringArray = families[family]
	return Color.html(list[number - 1])
