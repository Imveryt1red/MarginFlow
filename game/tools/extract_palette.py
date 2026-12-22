#!/usr/bin/env python3
"""Извлекает цвета из palette/palette.png в один файл ресурсов palette/palette.json.

Игра берёт цвета только из этого ресурса (см. src/core/pal.ts).
Запуск: python3 tools/extract_palette.py
"""
import json
import pathlib

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
CELL = 8
# Порядок строк в palette.png.
FAMILIES = ["nature", "earth", "metal", "building", "radiation", "anomaly",
            "blood", "item", "ui", "light", "neon"]

img = Image.open(ROOT / "palette/palette.png").convert("RGBA")
families = {}
for row, name in enumerate(FAMILIES):
    values = []
    for col in range(img.width // CELL):
        r, g, b, a = img.getpixel((col * CELL + CELL // 2, row * CELL + CELL // 2))
        if a == 0:
            break
        values.append(f"{r:02x}{g:02x}{b:02x}")
    families[name] = values

body = ",\n".join(f'  "{name}": {json.dumps(values)}' for name, values in families.items())
(ROOT / "palette/palette.json").write_text("{\n" + body + "\n}\n", encoding="utf-8")
print("palette.json: семейств", len(families), "цветов", sum(map(len, families.values())))
