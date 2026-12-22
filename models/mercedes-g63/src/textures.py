"""Small generated images: carbon weave, instrument cluster, media screen, clock."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from matplotlib import font_manager as fm

F = lambda s, b=False: ImageFont.truetype(fm.findfont(fm.FontProperties(family='DejaVu Sans', weight='bold' if b else 'normal')), s)


def carbon(p):
    n = 64; a = np.zeros((n, n, 3)); y, x = np.mgrid[:n, :n]; c = n // 4
    tow = ((x // c) - (y // c)) % 4 < 2; f = np.where(tow, (y % c) / c, (x % c) / c); v = .10 + .16 * np.sin(math.pi * f) * np.where(tow, 1, .55)
    Image.fromarray((np.repeat(v[..., None], 3, 2) * 255).astype('uint8')).resize((128, 128), Image.LANCZOS).save(p)


def dial(d, cx, cy, r, top, step, unit, needle, red=None):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(150, 160, 175), width=5); d.ellipse((cx - r + 12, cy - r + 12, cx + r - 12, cy + r - 12), outline=(60, 66, 78), width=2)
    A = lambda v: math.radians(140 + 260 * v / top)
    k = 0
    while k <= top + 1e-6:
        a = A(k); big = abs(k / step - round(k / step)) < 1e-6; col = (235, 60, 50) if red and k >= red else (235, 238, 245)
        r0 = r - (34 if big else 22); d.line((cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + (r - 10) * math.cos(a), cy + (r - 10) * math.sin(a)), fill=col, width=4 if big else 2)
        if big: d.text((cx + (r - 58) * math.cos(a), cy + (r - 58) * math.sin(a)), f'{k:g}', font=F(24, True), fill=col, anchor='mm')
        k += step / 5 if step > 5 else step / 4
    a = A(needle); d.line((cx + 60 * math.cos(a), cy + 60 * math.sin(a), cx + (r - 30) * math.cos(a), cy + (r - 30) * math.sin(a)), fill=(240, 50, 40), width=7)
    d.ellipse((cx - 62, cy - 62, cx + 62, cy + 62), outline=(120, 128, 142), width=3); d.text((cx, cy + r * .62), unit, font=F(20), fill=(170, 178, 192), anchor='mm')


def dials(p):
    im = Image.new('RGB', (1024, 384), (5, 6, 9)); d = ImageDraw.Draw(im)
    dial(d, 205, 196, 172, 330, 30, 'km/h', 0); d.text((205, 196), '0', font=F(46, True), fill='white', anchor='mm')
    dial(d, 819, 196, 172, 8, 1, 'x1000 rpm', .7, 6.8); d.text((819, 196), 'P', font=F(50, True), fill='white', anchor='mm')
    d.rounded_rectangle((398, 60, 626, 330), 18, fill=(12, 15, 22), outline=(48, 56, 72), width=2); d.text((512, 100), 'AMG', font=F(38, True), fill=(235, 238, 245), anchor='mm')
    for i, (k, v) in enumerate((('Oil', '92 °C'), ('Trans.', '78 °C'), ('Boost', '0.0 bar'), ('Range', '540 km'))):
        y = 156 + i * 42; d.text((418, y), k, font=F(20), fill=(150, 158, 172), anchor='lm'); d.text((606, y), v, font=F(20, True), fill='white', anchor='rm')
    d.text((512, 30), '10:09', font=F(22), fill=(200, 206, 216), anchor='mm'); d.text((512, 356), '+18 °C', font=F(20), fill=(200, 206, 216), anchor='mm'); im.save(p)


def screen(p):
    im = Image.new('RGB', (1024, 384), (7, 9, 14)); d = ImageDraw.Draw(im)
    for x in range(1024): d.line((x, 0, x, 383), fill=(8 + x // 90, 10 + x // 60, 18 + x // 26))
    d.text((40, 34), 'COMAND', font=F(24, True), fill=(225, 230, 238), anchor='lm'); d.text((984, 34), '10:09', font=F(24), fill=(225, 230, 238), anchor='rm'); d.line((30, 62, 994, 62), fill=(60, 72, 96), width=2)
    for i, t in enumerate(('Navigation', 'Radio', 'Media', 'Phone', 'Vehicle')):
        cx = 122 + i * 195; on = i == 0; d.rounded_rectangle((cx - 84, 98, cx + 84, 300), 16, fill=(28, 62, 118) if on else (16, 21, 32), outline=(120, 170, 240) if on else (44, 54, 74), width=3 if on else 2); c = (240, 244, 250) if on else (165, 176, 196)
        if i == 0: d.polygon([(cx, 142), (cx + 32, 214), (cx, 198), (cx - 32, 214)], fill=c)
        if i == 1: [d.arc((cx - k, 180 - k, cx + k, 180 + k), 215, 325, fill=c, width=6) for k in (18, 34, 50)]; d.ellipse((cx - 7, 173, cx + 7, 187), fill=c)
        if i == 2: d.polygon([(cx - 22, 144), (cx + 34, 178), (cx - 22, 212)], fill=c)
        if i == 3: d.rounded_rectangle((cx - 22, 138, cx + 22, 216), 8, outline=c, width=5); d.line((cx - 8, 204, cx + 8, 204), fill=c, width=4)
        if i == 4: d.rounded_rectangle((cx - 40, 172, cx + 40, 204), 6, outline=c, width=5); d.line((cx - 30, 172, cx - 22, 146, cx + 30, 146, cx + 34, 172), fill=c, width=5); [d.ellipse((cx + s * 22 - 10, 196, cx + s * 22 + 10, 216), fill=c) for s in (-1, 1)]
        d.text((cx, 262), t, font=F(23, on), fill=c, anchor='mm')
    d.text((40, 344), '22.0 °C', font=F(22), fill=(170, 182, 204), anchor='lm'); d.text((984, 344), '22.0 °C', font=F(22), fill=(170, 182, 204), anchor='rm'); im.save(p)


def clock(p):
    im = Image.new('RGB', (256, 256), (10, 10, 12)); d = ImageDraw.Draw(im)
    for k in range(60):
        a = math.radians(k * 6); r0 = 92 if k % 5 == 0 else 106; d.line((128 + r0 * math.sin(a), 128 - r0 * math.cos(a), 128 + 114 * math.sin(a), 128 - 114 * math.cos(a)), fill=(235, 235, 235), width=6 if k % 15 == 0 else 3)
    for a, r, w in ((304.5, 62, 10), (54, 92, 7)): t = math.radians(a); d.line((128, 128, 128 + r * math.sin(t), 128 - r * math.cos(t)), fill=(250, 250, 250), width=w)
    d.ellipse((120, 120, 136, 136), fill=(250, 250, 250)); d.text((128, 176), 'AMG', font=F(20, True), fill=(200, 200, 200), anchor='mm'); im.save(p)


def make(out):
    r = {}
    for f in (carbon, dials, screen, clock): r[f.__name__] = f'{out}/{f.__name__}.png'; f(r[f.__name__])
    return r
