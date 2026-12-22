"""Маленькая библиотека пиксельной графики. Рисует только цветами палитры.

Цвет задаётся строкой "<буква семейства><номер>", например "N20" или "U32".
Свет всегда слева сверху: его считает shade() по форме каждой части,
поэтому он не ломается, когда персонаж развёрнут или лежит.
"""
import json
import math
import pathlib

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
LETTERS = "NEMBRAKIULX"  # природа, земля, металл, строения, радиация, аномалии, кровь, предметы, интерфейс, свет, неон

_data = json.loads((ROOT / "palette/palette.json").read_text(encoding="utf-8"))
COLORS = []
INDEX = {}
for _letter, _family in zip(LETTERS, _data.values()):
    for _i, _color in enumerate(_family, 1):
        INDEX[f"{_letter}{_i}"] = len(COLORS)
        COLORS.append(tuple(bytes.fromhex(_color)))
RGB = np.array(COLORS, dtype=np.uint8)
NONE = -1
OUTLINE = "U32"  # единый цвет контура всех спрайтов


def c(name):
    return NONE if name is None else INDEX[name]


def ramp(letter, first, last, steps):
    """Ряд оттенков одного семейства от светлого к тёмному."""
    return [f"{letter}{round(first + (last - first) * i / (steps - 1))}" for i in range(steps)]


# --- маски -------------------------------------------------------------

def m_empty(w, h):
    return np.zeros((h, w), bool)


def m_ellipse(w, h, cx, cy, rx, ry):
    y, x = np.mgrid[0:h, 0:w]
    return ((x - cx) / max(rx, 0.1)) ** 2 + ((y - cy) / max(ry, 0.1)) ** 2 <= 1.0


def m_poly(w, h, pts):
    y, x = np.mgrid[0:h, 0:w]
    inside = np.zeros((h, w), bool)
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        if y0 == y1:
            continue
        cond = (y0 > y) != (y1 > y)
        cross = x < (x1 - x0) * (y - y0) / (y1 - y0) + x0
        inside ^= cond & cross
    return inside


def m_line(w, h, x0, y0, x1, y1, t0=1.0, t1=None):
    """Толстая линия: t0 и t1 — толщина в начале и в конце."""
    t1 = t0 if t1 is None else t1
    m = m_empty(w, h)
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    y, x = np.mgrid[0:h, 0:w]
    for i in range(n + 1):
        k = i / n
        px, py, t = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, t0 + (t1 - t0) * k
        if t <= 1.2:
            ix, iy = int(math.floor(px + 0.5)), int(math.floor(py + 0.5))
            if 0 <= ix < w and 0 <= iy < h:
                m[iy, ix] = True
        else:
            r = t / 2
            m |= (x - px) ** 2 + (y - py) ** 2 <= r * r
    return m


def m_path(w, h, pts, t0=1.0, t1=None):
    t1 = t0 if t1 is None else t1
    m = m_empty(w, h)
    n = len(pts) - 1
    for i in range(n):
        a, b = t0 + (t1 - t0) * i / n, t0 + (t1 - t0) * (i + 1) / n
        m |= m_line(w, h, *pts[i], *pts[i + 1], a, b)
    return m


def shift(m, dx, dy, fill=False):
    out = np.full_like(m, fill)
    h, w = m.shape
    xs, xd = (0, dx) if dx >= 0 else (-dx, 0)
    ys, yd = (0, dy) if dy >= 0 else (-dy, 0)
    cw, ch = w - abs(dx), h - abs(dy)
    if cw > 0 and ch > 0:
        out[yd:yd + ch, xd:xd + cw] = m[ys:ys + ch, xs:xs + cw]
    return out


def inflate(mask, cap=99):
    """Высота объёма над маской: чем дальше от края, тем выше."""
    p = np.pad(mask, 1)
    height = np.zeros(p.shape, float)
    cur = p.copy()
    step = 0
    while cur.any() and step < cap:
        height[cur] += 1
        nxt = cur & shift(cur, 1, 0) & shift(cur, -1, 0) & shift(cur, 0, 1) & shift(cur, 0, -1)
        if step % 2:
            nxt &= shift(cur, 1, 1) & shift(cur, -1, -1) & shift(cur, 1, -1) & shift(cur, -1, 1)
        cur = nxt
        step += 1
    return np.sqrt(height)


def shade_values(mask, cap=99, depth=1.0):
    """Освещённость 0..1 (1 — светло), свет слева сверху."""
    hgt = inflate(mask, cap)
    k = np.pad(hgt, 1, mode="edge")
    smooth = (k[1:-1, 1:-1] * 4 + k[:-2, 1:-1] + k[2:, 1:-1] + k[1:-1, :-2] + k[1:-1, 2:]) / 8
    g = np.pad(smooth, 1, mode="edge")
    gx = (g[1:-1, 2:] - g[1:-1, :-2]) / 2 * depth
    gy = (g[2:, 1:-1] - g[:-2, 1:-1]) / 2 * depth
    nz = 0.55
    ln = np.sqrt(gx ** 2 + gy ** 2 + nz ** 2)
    lx, ly, lz = 0.50, 0.66, 0.56
    v = (gx * lx + gy * ly + nz * lz) / ln
    v = np.clip((v + 0.35) / 1.35, 0, 1)
    return v[1:-1, 1:-1]


# --- холст -------------------------------------------------------------

class Cv:
    def __init__(self, w, h, fill=None):
        self.w, self.h = w, h
        self.a = np.full((h, w), c(fill), np.int32)

    def copy(self):
        n = Cv(self.w, self.h)
        n.a = self.a.copy()
        return n

    def px(self, x, y, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[int(y), int(x)] = c(col)

    def rect(self, x, y, w, h, col):
        x0, y0 = max(0, int(x)), max(0, int(y))
        self.a[y0:max(y0, int(y + h)), x0:max(x0, int(x + w))] = c(col)

    def mask(self, m, col):
        self.a[m] = c(col)

    def line(self, x0, y0, x1, y1, col, t0=1.0, t1=None):
        self.mask(m_line(self.w, self.h, x0, y0, x1, y1, t0, t1), col)

    def poly(self, pts, col):
        self.mask(m_poly(self.w, self.h, pts), col)

    def ellipse(self, cx, cy, rx, ry, col):
        self.mask(m_ellipse(self.w, self.h, cx, cy, rx, ry), col)

    def shade(self, m, colors, bias=0.0, cap=99, depth=1.0, noise=None, form=None):
        """Закрашивает маску рядом оттенков по свету слева сверху.

        form — форма целиком, если маска лишь её часть: тогда швы и ремни не ломают объём.
        """
        v = shade_values(m if form is None else form, cap, depth)
        if noise is not None:
            v = v + noise
        n = len(colors)
        idx = np.clip(np.floor((1 - v) * n + bias), 0, n - 1).astype(int)
        table = np.array([c(x) for x in colors])
        self.a[m] = table[idx][m]

    def stamp(self, rows, x, y, key):
        for r, row in enumerate(rows):
            for q, ch in enumerate(row):
                if ch in key and key[ch] is not None:
                    self.px(x + q, y + r, key[ch])

    def blit(self, other, x, y):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + other.w), min(self.h, y + other.h)
        if x1 <= x0 or y1 <= y0:
            return
        src = other.a[y0 - y:y1 - y, x0 - x:x1 - x]
        dst = self.a[y0:y1, x0:x1]
        dst[src != NONE] = src[src != NONE]

    def outline(self, col=OUTLINE):
        """Контур в 1 пиксель вокруг силуэта."""
        solid = self.a != NONE
        ring = (shift(solid, 1, 0) | shift(solid, -1, 0) | shift(solid, 0, 1) | shift(solid, 0, -1)) & ~solid
        self.a[ring] = c(col)
        return self

    def rgba(self):
        out = np.zeros((self.h, self.w, 4), np.uint8)
        solid = self.a != NONE
        out[solid, :3] = RGB[self.a[solid]]
        out[solid, 3] = 255
        return Image.fromarray(out, "RGBA")

    def save(self, path):
        path = ROOT / path
        path.parent.mkdir(parents=True, exist_ok=True)
        self.rgba().save(path)


def strip(frames):
    """Склеивает кадры в горизонтальную полосу."""
    w, h = frames[0].w, frames[0].h
    out = Cv(w * len(frames), h)
    for i, f in enumerate(frames):
        out.blit(f, i * w, 0)
    return out


# --- части тела с пересчётом света --------------------------------------

class Part:
    def __init__(self, mask, colors, bias=0.0, cap=99, depth=1.0, fixed=None, noise=None, form=None):
        self.mask, self.colors, self.bias, self.cap, self.depth = mask, colors, bias, cap, depth
        self.fixed = fixed  # массив индексов цветов, которые не освещаются (глаза, стёкла)
        self.noise = noise
        self.form = form


class Figure:
    """Набор частей. render() отражает/кладёт фигуру и только потом считает свет."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.parts = []

    def add(self, mask, colors, bias=0.0, cap=99, depth=1.0, noise=None, form=None):
        self.parts.append(Part(mask, colors, bias, cap, depth, noise=noise, form=form))

    def dot(self, x, y, col):
        self.dots([(x, y)], col)

    def dots(self, pts, col):
        a = np.full((self.h, self.w), NONE, np.int32)
        for x, y in pts:
            if 0 <= x < self.w and 0 <= y < self.h:
                a[int(y), int(x)] = c(col)
        self.parts.append(Part(None, None, fixed=a))

    def fixed_mask(self, mask, col):
        a = np.full((self.h, self.w), NONE, np.int32)
        a[mask] = c(col)
        self.parts.append(Part(None, None, fixed=a))

    def stamp(self, rows, x, y, key, lean=0, whole=False):
        """ASCII-штамп: буква -> (ряд оттенков, сдвиг) или строка-цвет без освещения.

        whole — освещать весь штамп как одно тело, а не каждую букву отдельно.
        """
        height = len(rows)
        form = None
        if whole:
            form = m_empty(self.w, self.h)
            for r, row in enumerate(rows):
                dx = int(round(lean * (1 - r / max(1, height - 1))))
                for q, v in enumerate(row):
                    if v in key and 0 <= x + q + dx < self.w and 0 <= y + r < self.h:
                        form[y + r, x + q + dx] = True
        for ch in dict.fromkeys("".join(rows)):
            if ch not in key:
                continue
            m = m_empty(self.w, self.h)
            for r, row in enumerate(rows):
                dx = int(round(lean * (1 - r / max(1, height - 1))))
                for q, v in enumerate(row):
                    if v == ch and 0 <= x + q + dx < self.w and 0 <= y + r < self.h:
                        m[y + r, x + q + dx] = True
            val = key[ch]
            if isinstance(val, str):
                self.fixed_mask(m, val)
            else:
                self.add(m, val[0], val[1] if len(val) > 1 else 0.0, form=form)

    def render(self, flip=False, lie=False, drop=0, outline=True, tint=None):
        cv = Cv(self.w, self.h)

        def tr(a):
            if lie:
                a = a.T
            if flip:
                a = a[:, ::-1]
            return a

        for p in self.parts:
            if p.fixed is not None:
                f = tr(p.fixed)
                cv.a[f != NONE] = f[f != NONE]
            else:
                cv.shade(tr(p.mask), p.colors, p.bias, p.cap, p.depth,
                         None if p.noise is None else tr(p.noise),
                         None if p.form is None else tr(p.form))
        if drop:
            cv.a = shift(cv.a, 0, drop, NONE)
        if tint is not None:
            cv.a[cv.a != NONE] = c(tint)
        if outline:
            cv.outline()
        return cv


def make_noise(w, h, seed, amount=0.12, cell=1):
    rng = np.random.default_rng(seed)
    n = rng.uniform(-amount, amount, (h // cell + 1, w // cell + 1))
    return np.repeat(np.repeat(n, cell, 0), cell, 1)[:h, :w]
