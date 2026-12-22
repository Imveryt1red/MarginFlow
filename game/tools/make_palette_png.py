#!/usr/bin/env python3
"""Собирает palette.png из приложенного JSON: строка = семейство, квадрат 8x8 = цвет.

Цвета переносятся один в один, ничего не добавляется и не меняется.
Запуск: python3 tools/make_palette_png.py
"""
import json
import pathlib

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
CELL = 8

data = json.loads((ROOT / "palette/palette_source.json").read_text(encoding="utf-8"))
families = data["families"]
width = max(len(f["colors"]) for f in families)
img = Image.new("RGBA", (width * CELL, len(families) * CELL), (0, 0, 0, 0))
for row, family in enumerate(families):
    for col, color in enumerate(family["colors"]):
        img.paste((*color["rgb"], 255), (col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
img.save(ROOT / "palette/palette.png")
print("palette.png:", img.size, "цветов:", sum(len(f["colors"]) for f in families))
