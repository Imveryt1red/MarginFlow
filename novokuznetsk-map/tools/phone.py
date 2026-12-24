"""Облегчённая копия проекта для телефона с Android: python phone.py <новая папка>  (нужны pillow и zstandard)

В копии текстуры повторяющихся поверхностей вдвое меньше, участки карты упакованы плотнее (содержимое то же),
включён импорт текстур для телефонов и готов пресет сборки APK. Сам проект не меняется.
"""
import glob
import os
import shutil
import struct
import sys
from concurrent.futures import ProcessPoolExecutor

import zstandard
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HALF = ("ground_a", "ground_n", "mat_a", "mat_n", "open_a", "open_n")
# Наборы текстур сжимаются в ASTC. С ETC2 у драйверов на основе ANGLE (часть новых телефонов, эмулятор) уровни
# 2 x 2 и 1 x 1 остаются пустыми, и дальние стены чернеют.
ASTC = ("ground_a", "mat_a", "open_a", "fence")

PRESET = """[preset.0]

name="Android"
platform="Android"
runnable=true
export_filter="all_resources"
include_filter="novokuznetsk/ATTRIBUTION.md"
exclude_filter="icons/*"
export_path=""

[preset.0.options]

gradle_build/use_gradle_build=false
architectures/armeabi-v7a=false
architectures/arm64-v8a=true
architectures/x86=false
architectures/x86_64=false
version/code=1
version/name="1.0"
package/unique_name="com.example.novokuznetsk"
package/name="Новокузнецк 1:1"
package/signed=true
package/app_category=2
launcher_icons/main_192x192="res://icons/main.png"
launcher_icons/adaptive_foreground_432x432="res://icons/fg.png"
launcher_icons/adaptive_background_432x432="res://icons/bg.png"
screen/immersive_mode=true
user_data_backup/allow=false
"""


def unpack(b: bytes) -> bytes:
    """Сжатый ресурс Godot (RSCC): zstd блоками по 4 КБ."""
    mode, size, total = struct.unpack("<III", b[4:16])
    assert b[:4] == b"RSCC" and mode == 2
    n = total // size + 1
    lens = struct.unpack(f"<{n}I", b[16:16 + 4 * n])
    d, at, out = zstandard.ZstdDecompressor(), 16 + 4 * n, []
    for i, k in enumerate(lens):
        if total > i * size: out.append(d.decompress(b[at:at + k], max_output_size=size))
        at += k
    r = b"".join(out)
    assert len(r) == total and b[at:] == b"RSCC"
    return r


def repack(job: tuple[str, str]) -> tuple[int, int]:
    """То же содержимое одним большим блоком: файл меньше примерно на четверть."""
    src, dst = job
    b = open(src, "rb").read()
    r = unpack(b)
    c = zstandard.ZstdCompressor(level=19).compress(r)
    p = b"RSCC" + struct.pack("<IIII", 2, len(r) + 1, len(r), len(c)) + c + b"RSCC"
    assert unpack(p) == r
    open(dst, "wb").write(p)
    return len(b), len(p)


def icons(out: str) -> None:
    n = 1296
    bg = Image.new("RGB", (n, n), (58, 104, 150))
    d = ImageDraw.Draw(bg)
    d.rectangle((0, 760, n, n), fill=(86, 122, 66))
    d.polygon([(500, 760), (796, 760), (1230, n), (66, n)], fill=(62, 63, 66))
    fg = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(fg)
    d.rounded_rectangle((500, 270, 796, 1020), 84, fill=(24, 25, 28, 255), outline=(235, 235, 235, 255), width=15)
    for y, c in ((398, (232, 52, 44)), (645, (250, 190, 40)), (892, (52, 200, 92))):
        d.ellipse((562, y - 86, 734, y + 86), fill=c + (255,))
    full = bg.copy()
    full.paste(fg, (0, 0), fg)
    os.makedirs(out, exist_ok=True)
    bg.resize((432, 432), Image.LANCZOS).save(out + "/bg.png")
    fg.resize((432, 432), Image.LANCZOS).save(out + "/fg.png")
    full.crop((216, 216, 1080, 1080)).resize((192, 192), Image.LANCZOS).save(out + "/main.png")


def main(out: str) -> None:
    m = out + "/novokuznetsk"
    if os.path.exists(out): sys.exit("Папка уже есть: " + out)
    shutil.copytree(ROOT + "/demo", out + "/demo")
    shutil.copytree(ROOT + "/novokuznetsk", m, ignore=lambda d, f: [x for x in f if x.endswith((".scn", ".res")) and os.path.basename(d) in ("chunks", "far", "data")])
    for n in HALF:
        f = f"{m}/textures/{n}.webp"
        im = Image.open(f)
        Image.merge(im.mode, [b.reduce(2) for b in im.split()]).save(f, lossless=True, exact=True)
    for n in ASTC:
        f = f"{m}/textures/{n}.webp.import"
        s = open(f, encoding="utf-8").read()
        assert "compress/high_quality=false" in s
        open(f, "w", encoding="utf-8").write(s.replace("compress/high_quality=false", "compress/high_quality=true"))
    s = open(ROOT + "/project.godot", encoding="utf-8").read()
    s = s.replace("import_etc2_astc=false", "import_etc2_astc=true").replace("config/features=", 'config/icon="res://icons/main.png"\nconfig/features=')
    assert "import_etc2_astc=true" in s
    open(out + "/project.godot", "w", encoding="utf-8").write(s)
    open(out + "/export_presets.cfg", "w", encoding="utf-8").write(PRESET)
    icons(out + "/icons")
    files = [f for d in ("chunks/*.scn", "far/*.scn", "data/*.res") for f in sorted(glob.glob(f"{ROOT}/novokuznetsk/{d}"))]
    with ProcessPoolExecutor() as ex:
        done = list(ex.map(repack, [(f, m + f[len(ROOT + "/novokuznetsk"):]) for f in files], chunksize=4))
    print(f"{len(done)} файлов карты: {sum(a for a, _ in done) / 1e6:.0f} МБ -> {sum(b for _, b in done) / 1e6:.0f} МБ")


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
