#!/usr/bin/env python3
"""Проверяет, что в игре нет посторонних цветов.

1. Каждый пиксель каждого PNG проекта либо полностью прозрачный, либо его цвет есть
   в palette/palette.png. Полупрозрачность запрещена: она смешивает цвета.
2. В коде нет цветов, заданных вручную: только через палитру (src/core/pal.ts).
   В index.html цвет фона записан числом, поэтому там он сверяется с палитрой.

Запуск: python3 tools/check_palette.py [папка или файл ...]
Код выхода 1, если что-то найдено.
"""
import pathlib
import re
import sys

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKIP_DIRS = {"node_modules", "builds"}
CODE = {".ts", ".mjs", ".js", ".css", ".html"}
COLOR_LITERAL = re.compile(r"(?:#|\b0x)([0-9a-fA-F]{6})\b|#[0-9a-fA-F]{3}\b|\b(?:rgb|hsl)a?\(")


def palette_codes():
    img = np.array(Image.open(ROOT / "palette/palette.png").convert("RGBA")).reshape(-1, 4)
    img = img[img[:, 3] == 255]
    return set(pack(img[:, :3]).tolist())


def pack(rgb):
    rgb = rgb.astype(np.int64)
    return rgb[:, 0] << 16 | rgb[:, 1] << 8 | rgb[:, 2]


def check_png(path, allowed):
    px = np.array(Image.open(path).convert("RGBA")).reshape(-1, 4)
    soft = int(((px[:, 3] != 0) & (px[:, 3] != 255)).sum())
    codes, counts = np.unique(pack(px[px[:, 3] > 0][:, :3]), return_counts=True)
    alien = [(int(k), int(n)) for k, n in zip(codes, counts) if int(k) not in allowed]
    return soft, alien


def files(suffixes, roots):
    for root in roots:
        for path in ([root] if root.is_file() else sorted(root.rglob("*"))):
            if path.suffix in suffixes and not SKIP_DIRS & set(path.parts):
                yield path


def main():
    roots = [pathlib.Path(a).resolve() for a in sys.argv[1:]] or [ROOT]
    allowed = palette_codes()
    bad = checked = 0
    for path in files({".png"}, roots):
        checked += 1
        soft, alien = check_png(path, allowed)
        if soft or alien:
            bad += 1
            print("ПЛОХО", path.relative_to(ROOT) if path.is_relative_to(ROOT) else path)
            if soft:
                print("   полупрозрачных пикселей:", soft)
            for code, count in alien[:5]:
                print(f"   чужой цвет #{code:06X}: {count} пикс.")
            if len(alien) > 5:
                print("   ... и ещё цветов:", len(alien) - 5)
    code_bad = scripts = 0
    for path in files(CODE, roots):
        rel = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)
        scripts += 1
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for found in COLOR_LITERAL.finditer(line):
                if path.suffix == ".html" and found[1] and int(found[1], 16) in allowed:
                    continue
                code_bad += 1
                print(f"ПЛОХО {rel}:{i}: цвет задан вручную: {line.strip()}")
    print(f"Цветов в палитре: {len(allowed)}. PNG проверено: {checked}, с ошибками: {bad}. "
          f"Файлов кода проверено: {scripts}, строк с ошибками: {code_bad}.")
    sys.exit(1 if bad or code_bad else 0)


if __name__ == "__main__":
    main()
