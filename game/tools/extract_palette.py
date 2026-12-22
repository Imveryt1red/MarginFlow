#!/usr/bin/env python3
"""Извлекает цвета из palette/palette.png в один файл ресурсов palette/palette.tres.

Игра берёт цвета только из этого ресурса (см. palette/game_palette.gd).
Запуск: python3 tools/extract_palette.py
"""
import pathlib

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
CELL = 8
# Порядок строк в palette.png.
FAMILIES = ["nature", "earth", "metal", "building", "radiation", "anomaly",
            "blood", "item", "ui", "light", "neon"]

img = Image.open(ROOT / "palette/palette.png").convert("RGBA")
lines = []
total = 0
for row, name in enumerate(FAMILIES):
    values = []
    for col in range(img.width // CELL):
        r, g, b, a = img.getpixel((col * CELL + CELL // 2, row * CELL + CELL // 2))
        if a == 0:
            break
        values.append(f'"{r:02x}{g:02x}{b:02x}"')
    total += len(values)
    lines.append(f'"{name}": PackedStringArray({", ".join(values)})')

text = (
    '[gd_resource type="Resource" script_class="GamePalette" load_steps=2 format=3]\n\n'
    '[ext_resource type="Script" path="res://palette/game_palette.gd" id="1"]\n\n'
    "[resource]\n"
    'script = ExtResource("1")\n'
    "families = {\n" + ",\n".join(lines) + "\n}\n"
)
(ROOT / "palette/palette.tres").write_text(text, encoding="utf-8")
print("palette.tres: семейств", len(FAMILIES), "цветов", total)
