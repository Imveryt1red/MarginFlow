"""Фоны 270x240: лес, деревня, завод, болото, база.

Плоские цветовые пятна с чёткими краями, без градиентов. Герои стоят на y = 200,
поэтому полоса земли за ними спокойная и чуть темнее персонажей.
"""
import json
import math

import numpy as np
from PIL import Image

from px import ROOT, Cv, c, m_ellipse, m_empty, m_line, m_path, m_poly, make_noise, ramp

W, H = 270, 240
WALK = 200


def hills(seed, base, amp, rough=1.0):
    """Ломаная линия горизонта: высота для каждого x."""
    rng = np.random.default_rng(seed)
    x = np.arange(W)
    y = np.full(W, float(base))
    for k in range(1, 6):
        y += np.sin(x / W * math.tau * k * rng.uniform(0.6, 1.4) + rng.uniform(0, 6)) * amp / k * rough
    return np.round(y).astype(int)


def fill_below(cv, line, col, bottom=H):
    ys = np.mgrid[0:H, 0:W][0]
    cv.mask((ys >= line[None, :]) & (ys < bottom), col)


def clouds(cv, seed, y, count, col, size=(16, 34), flat=0.42, x_range=(0, W)):
    """Облачная гряда: гроздь эллипсов с ровным низом."""
    rng = np.random.default_rng(seed)
    m = m_empty(W, H)
    for _ in range(count):
        cx, r = rng.uniform(*x_range), rng.uniform(*size)
        cy = y + rng.uniform(-5, 5)
        m |= m_ellipse(W, H, cx, cy, r, r * flat) & (np.mgrid[0:H, 0:W][0] <= y + 5)
    cv.mask(m, col)
    return m


def lightning(cv, x, y, bottom, seed, bolt, forks=2, width=3.0):
    """Молния с ответвлениями: ломаная сверху вниз."""
    rng = np.random.default_rng(seed)
    pts = [(x, y)]
    while pts[-1][1] < bottom:
        px_, py = pts[-1]
        pts.append((px_ + rng.choice([-8, -5, -3, 4, 6, 8]), py + rng.uniform(6, 12)))
    for col, t in ((bolt[2], width), (bolt[1], width * 0.6)):
        cv.mask(m_path(W, H, pts, t, 1), col)
    for q in range(1, min(len(pts) - 1, forks * 2), 2):
        a, side = pts[q], (1 if q % 4 == 1 else -1)
        br = [a, (a[0] + side * 7, a[1] + 5), (a[0] + side * 10, a[1] + 12), (a[0] + side * 17, a[1] + 16)]
        cv.mask(m_path(W, H, br, 1), bolt[2])
    cv.mask(m_path(W, H, pts, 1), bolt[0])


def storm(cv, x, y, r, dark, mid, light, bolt=("U1", "A17", "A13"), reach=60, seed=1):
    """Застывшая гроза: рваная туча и молнии, которые не гаснут."""
    rng = np.random.default_rng(seed)
    lightning(cv, x + r * 0.05, y + r * 0.2, y + reach, seed, bolt, 2)
    lightning(cv, x - r * 0.62, y + r * 0.15, y + reach * 0.62, seed + 1, bolt, 1, 1.8)
    lightning(cv, x + r * 0.66, y + r * 0.1, y + reach * 0.5, seed + 2, bolt, 1, 1.8)
    puffs = []
    for i in range(15):
        k = rng.uniform(-1, 1)
        size = r * (0.44 - 0.2 * abs(k)) * rng.uniform(0.75, 1.15)
        puffs.append((x + k * r * 1.15, y - (1 - abs(k)) * r * rng.uniform(0.0, 0.42), size))
    puffs.sort(key=lambda q: q[1])
    body = m_ellipse(W, H, x, y + r * 0.08, r * 0.95, r * 0.24)
    for cx, cy, size in puffs:
        body |= m_ellipse(W, H, cx, cy, size * 1.25, size * 0.8)
    cv.mask(body, mid)
    for cx, cy, size in puffs:  # освещённые макушки клубов
        cap = m_ellipse(W, H, cx, cy, size * 1.25, size * 0.8) & ~m_ellipse(W, H, cx + size * 0.2, cy + size * 0.24, size * 1.2, size * 0.76)
        cv.mask(cap & body, light)
    ys = np.mgrid[0:H, 0:W][0]
    low = np.array([y + r * 0.02 + 3 * math.sin(q * 0.21 + seed) + 2 * math.sin(q * 0.53) for q in range(W)])
    cv.mask(body & (ys > low[None, :]), dark)
    for _ in range(9):  # лохмотья снизу
        cx = x + rng.uniform(-0.8, 0.8) * r
        cv.mask(m_ellipse(W, H, cx, y + r * 0.26, r * rng.uniform(0.1, 0.22), r * rng.uniform(0.06, 0.13)), dark)


def pine(cv, x, base, h, w, cols, rng, trunk=None):
    """Ель: ярусы лап, левый край светлее."""
    light, mid, dark = cols
    if trunk:
        cv.rect(x - 1, base - 5, 3, 6, trunk)
    top = base - h
    tier = max(5, h // 7)
    for i in range(h - 3):
        y = top + i
        k = i / h
        inner = (i % tier) / tier
        half = w * (0.12 + 0.88 * k) * (0.55 + 0.45 * inner) + rng.uniform(-0.8, 0.8)
        a, b = int(round(x - half)), int(round(x + half))
        cv.rect(a, y, b - a + 1, 1, mid)
        if light:
            cv.rect(a, y, max(1, int((b - a) * 0.28)), 1, light if inner < 0.75 else mid)
        cv.rect(int(x + half * 0.35), y, max(1, b - int(x + half * 0.35) + 1), 1, dark)
        if inner > 0.8:
            cv.rect(int(x - half * 0.4), y, int(half), 1, dark)
    if h > 6:
        cv.rect(x, top - 2, 1, 3, mid)


def bare_tree(cv, x, base, h, cols, seed, lean=0.0, thick=6):
    """Сухое дерево с ветками, рекурсивно."""
    rng = np.random.default_rng(seed)
    m = m_empty(W, H)

    def grow(x0, y0, ang, ln, t, depth):
        nonlocal m
        x1, y1 = x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln
        m |= m_line(W, H, x0, y0, x1, y1, t, max(1, t * 0.7))
        if depth == 0:
            return
        for s in (-1, 1):
            if rng.random() < 0.88:
                grow(x1, y1, ang + s * rng.uniform(0.3, 0.75), ln * rng.uniform(0.58, 0.78), max(1, t * 0.62), depth - 1)

    grow(x, base, -math.pi / 2 + lean, h * 0.42, thick, 4)
    m |= m_poly(W, H, [(x - thick, base + 2), (x - thick * 0.4, base - 8), (x + thick * 0.4, base - 8), (x + thick + 1, base + 2)])
    cv.shade(m, cols)


def trunk_near(cv, x, w, cols, seed, bottom=212):
    """Толстый ближний ствол с корой."""
    rng = np.random.default_rng(seed)
    m = m_empty(W, H)
    for y in range(0, bottom):
        flare = max(0, y - (bottom - 22)) ** 1.5 * 0.09
        wob = math.sin(y * 0.05 + seed) * 1.5
        a, b = int(x - w / 2 - flare + wob), int(x + w / 2 + flare * 0.8 + wob)
        m[y, max(0, a):min(W, max(0, b))] = True
    cv.shade(m, cols, noise=None)
    for _ in range(int(w * 9)):
        px_, py = int(x + rng.uniform(-w / 2 + 1, w / 2 - 2)), int(rng.uniform(0, bottom - 8))
        ln = int(rng.uniform(4, 12))
        col = cols[-1] if rng.random() < 0.6 else cols[max(0, len(cols) - 3)]
        for q in range(ln):
            if 0 <= px_ < W and py + q < H and m[min(H - 1, py + q), px_]:
                cv.px(px_, py + q, col)


def texture(cv, y0, y1, cols, seed, density=0.02, length=(2, 6), only=None):
    """Мелкие горизонтальные штрихи, чтобы земля не была пустой."""
    rng = np.random.default_rng(seed)
    allowed = {c(k) for k in only} if only else None
    for _ in range(int((y1 - y0) * W * density)):
        y = int(rng.uniform(y0, y1))
        x = int(rng.uniform(0, W))
        ln = int(rng.uniform(*length) * (0.6 + (y - y0) / max(1, y1 - y0)))
        col = cols[int(rng.integers(len(cols)))]
        for q in range(ln):
            if x + q < W and (allowed is None or cv.a[y, x + q] in allowed):
                cv.px(x + q, y, col)


def tuft(cv, x, y, h, cols, rng, blades=5):
    for i in range(blades):
        dx = (i - blades / 2) * 1.3
        hh = h * rng.uniform(0.6, 1.0)
        cv.mask(m_path(W, H, [(x + dx * 0.4, y), (x + dx * 0.8, y - hh * 0.6), (x + dx * 1.7, y - hh)], 1),
                cols[0] if i < blades / 2 - 0.5 else cols[int(rng.integers(1, len(cols)))])


def rock(cv, x, y, rx, ry, cols, seed=0):
    m = m_ellipse(W, H, x, y, rx, ry) & (np.mgrid[0:H, 0:W][0] <= y + ry * 0.55)
    m |= m_poly(W, H, [(x - rx * 0.8, y + ry * 0.5), (x - rx * 0.3, y - ry * 1.05), (x + rx * 0.5, y - ry * 0.8), (x + rx * 0.9, y + ry * 0.5)])
    cv.shade(m, cols, cap=5)


FONT = json.loads((ROOT / "assets/font/polustanok.json").read_text(encoding="utf-8"))
FONT_SHEET = np.array(Image.open(ROOT / "assets/font/polustanok.png"))[:, :, 3] > 0


def text(cv, x, y, s, col):
    """Надпись игровым шрифтом, y — верх заглавных букв."""
    for ch in s:
        gx, gy, w, h, top, step = FONT[ch]
        for dy, dx in np.argwhere(FONT_SHEET[gy:gy + h, gx:gx + w]):
            cv.px(x + dx, y + top + dy, col)
        x += step


def plank_wall(cv, m, light, mid, dark, step=5):
    """Бревенчатая стена: каждое бревно светлее сверху."""
    ys = np.mgrid[0:H, 0:W][0]
    top = np.argwhere(m)[:, 0].min()
    k = (ys - top) % step
    cv.mask(m, mid)
    cv.mask(m & (k == 0), light)
    cv.mask(m & (k == step - 1), dark)


def window(cv, x, y, w, h, frame, glass, boards=None, lit=False):
    cv.rect(x - 2, y - 2, w + 4, h + 4, frame[1])
    cv.rect(x - 2, y - 2, w + 3, 1, frame[0])
    cv.rect(x - 2, y - 2, 1, h + 3, frame[0])
    cv.rect(x, y, w, h, glass)
    cv.rect(x + w // 2, y, 1, h, frame[1])
    cv.rect(x, y + h // 2, w, 1, frame[1])
    if not lit:
        cv.rect(x + 1, y + 1, 2, 1, "U18")
    if boards:
        cv.line(x - 2, y + 2, x + w + 1, y + h - 3, boards[0], 2.4)
        cv.line(x - 2, y + h - 2, x + w + 1, y + 3, boards[1], 2.4)


# --- лес -------------------------------------------------------------------

def forest():
    cv = Cv(W, H, "L29")
    rng = np.random.default_rng(5)
    cv.rect(0, 46, W, 200, "L27")
    cv.rect(0, 78, W, 200, "L25")
    cv.rect(0, 104, W, 200, "L24")
    clouds(cv, 2, 46, 14, "L27")
    clouds(cv, 3, 78, 14, "L25")
    clouds(cv, 4, 104, 16, "L24")
    storm(cv, 172, 66, 44, "I38", "I36", "L30", reach=56, seed=4)
    # дальние ели
    for x in range(-4, W + 8, 7):
        h = int(rng.uniform(26, 50))
        pine(cv, x, 150, h, h * 0.24, (None, "I27", "I27"), rng)
    cv.rect(0, 146, W, 100, "I27")
    for x in range(-6, W + 12, 12):
        h = int(rng.uniform(44, 74))
        pine(cv, x + int(rng.uniform(-3, 3)), 164, h, h * 0.24, ("N34", "N36", "N38"), rng, "E27")
    fill_below(cv, hills(8, 158, 3), "N38")
    for x, h in ((66, 104), (98, 84), (206, 92), (232, 116), (150, 70)):
        pine(cv, x, 174, h, h * 0.23, ("N26", "N30", "N36"), rng, "E25")
    # земля
    fill_below(cv, hills(9, 169, 3), "N34")
    texture(cv, 172, 240, ["N32", "N36", "N36", "N31"], 3, 0.02)
    fill_below(cv, hills(12, 187, 2), "E23", 214)
    line = hills(14, 211, 2)
    fill_below(cv, line, "N34")
    for x in range(0, W, 3):
        y0, y1 = hills(12, 187, 2)[x], line[x]
        cv.rect(x, y0 - int(rng.uniform(0, 3)), 2, 3, "N34")
        cv.rect(x, y0 + 2, 3, 1, "E27")
        cv.rect(x, y1 - int(rng.uniform(0, 3)), 2, 3, "N34")
    texture(cv, 189, 213, ["E21", "E25", "E25", "E20"], 7, 0.035, only=["E23"])
    # поваленное дерево и камни
    cv.shade(m_line(W, H, 128, 180, 186, 174, 9, 7), ramp("E", 15, 28, 5), cap=4)
    cv.shade(m_ellipse(W, H, 127, 180, 3.4, 5), ramp("E", 6, 14, 3))
    cv.ellipse(127, 180, 1.4, 2.2, "E16")
    cv.shade(m_line(W, H, 160, 174, 168, 162, 3, 1.5), ramp("E", 17, 27, 3))
    for x, r in ((140, 7), (152, 6), (172, 6)):
        cv.shade(m_ellipse(W, H, x, 172, r, 2.4), ramp("N", 18, 32, 3))
    rock(cv, 218, 182, 10, 7, ramp("M", 12, 26, 5))
    rock(cv, 230, 185, 6, 4, ramp("M", 14, 27, 4))
    # ближние стволы по краям
    trunk_near(cv, 14, 24, ramp("E", 17, 30, 6), 3)
    trunk_near(cv, 257, 20, ramp("E", 19, 31, 6), 8)
    for x0, y0, w, h in ((0, 0, 60, 22), (28, 0, 46, 16), (212, 0, 60, 24), (190, 0, 40, 13)):
        m = m_empty(W, H)
        r2 = np.random.default_rng(x0 + 7)
        for _ in range(26):
            m |= m_ellipse(W, H, x0 + r2.uniform(0, w), y0 + r2.uniform(-4, h * 0.8), r2.uniform(5, 9), r2.uniform(3, 5))
        cv.shade(m, ramp("N", 27, 44, 5), cap=4, noise=make_noise(W, H, x0 + 3, 0.22))
    # знак и грибы
    cv.rect(47, 156, 3, 36, "M20")
    cv.rect(47, 156, 1, 36, "M14")
    cv.shade(m_poly(W, H, [(48, 138), (60, 160), (36, 160)]), ["L9", "L11", "L13", "L17"], cap=2)
    cv.poly([(48, 144), (55, 157), (41, 157)], "L6")
    cv.rect(47, 147, 3, 5, "U31")
    cv.rect(47, 153, 3, 2, "U31")
    for x, y in ((30, 208), (36, 211), (240, 206), (106, 183)):
        cv.rect(x, y, 2, 4, "B6")
        cv.shade(m_ellipse(W, H, x + 0.5, y - 1, 4, 2.6), ["K6", "K10", "K14", "K17"])
        cv.px(x - 1, y - 2, "U1")
    # трава на переднем плане
    for x in range(-2, W, 6):
        tuft(cv, x + rng.uniform(-2, 2), 236 + rng.uniform(-3, 8), rng.uniform(9, 20), ("N30", "N38", "N42"), rng, 6)
    for _ in range(26):
        tuft(cv, rng.uniform(0, W), rng.uniform(174, 188), rng.uniform(4, 8), ("N27", "N31", "N36"), rng, 4)
    return cv


# --- деревня -----------------------------------------------------------------

def izba(cv, x, base, w, h, logs, roof, sag=5, frame=("A14", "A21"), seed=1, holes=True):
    """Деревенский дом: сруб, резные наличники, просевшая крыша."""
    rng = np.random.default_rng(seed)
    wall = m_poly(W, H, [(x, base - h), (x + w, base - h), (x + w - 1, base), (x + 1, base)])
    plank_wall(cv, wall, *logs, step=6)
    for y in range(base - h, base, 6):  # торцы брёвен по углам
        for ex in (x - 2, x + w - 2):
            cv.rect(ex, y, 5, 5, logs[1])
            cv.rect(ex, y, 5, 1, logs[0])
            cv.rect(ex, y + 4, 5, 1, logs[2])
    ys, xs = np.mgrid[0:H, 0:W]
    shadow = wall & (ys < base - h + 6)
    cv.mask(shadow, logs[2])
    # крыша
    ridge = base - h - int(h * 0.62)
    over = 9
    pts = [(x - over, base - h + 3), (x + 12, ridge), (x + w * 0.5, ridge + sag), (x + w - 10, ridge + 1),
           (x + w + over, base - h + 3)]
    m = m_poly(W, H, pts)
    cv.mask(m, roof[1])
    for i in range(int(x - over), int(x + w + over), 5):
        k = (i - x) / w
        top_x = x + 12 + (w - 22) * np.clip((i - x + over) / (w + 2 * over), 0, 1)
        l = m_line(W, H, top_x, ridge, i, base - h + 3, 1)
        cv.mask(l & m, roof[2])
        cv.mask(np.roll(l, 1, 1) & m, roof[0])
    cv.mask(m & (ys >= base - h + 1), roof[2])
    if holes:
        for _ in range(3):
            hx, hy = x + rng.uniform(0.25, 0.8) * w, ridge + rng.uniform(0.35, 0.7) * h * 0.62
            hole = m_poly(W, H, [(hx - 7, hy - 3), (hx + 2, hy - 5), (hx + 8, hy + 1), (hx + 1, hy + 6), (hx - 6, hy + 3)]) & m
            cv.mask(hole, "U31")
            cv.mask(m_line(W, H, hx - 6, hy + 3, hx + 6, hy - 3, 1) & hole, roof[2])
    n = max(1, (w - 16) // 26)
    for i in range(n):
        wx = int(x + 10 + i * (w - 20) / n + 3)
        window(cv, wx, base - h + 14, 11, 13, frame, "U30", (logs[0], logs[1]) if (i + seed) % 2 else None)
        cv.poly([(wx - 3, base - h + 11), (wx + 5.5, base - h + 6), (wx + 14, base - h + 11)], frame[0])
        cv.rect(wx - 3, base - h + 29, 17, 2, frame[0])


def fence(cv, x0, x1, base, cols, seed, h=15):
    rng = np.random.default_rng(seed)
    cv.rect(x0, base - h + 4, x1 - x0, 2, cols[1])
    cv.rect(x0, base - 5, x1 - x0, 2, cols[2])
    x = x0
    while x < x1:
        if rng.random() > 0.16:
            hh = h - int(rng.uniform(0, 4))
            tilt = int(rng.uniform(-1.6, 1.8))
            for i in range(hh):
                xx = x + int(round(tilt * i / hh))
                cv.rect(xx, base - i, 4, 1, cols[1])
                cv.px(xx, base - i, cols[0])
                cv.px(xx + 3, base - i, cols[2])
            cv.rect(x + tilt + 1, base - hh, 2, 1, cols[0])
        x += 6


def village():
    cv = Cv(W, H, "B20")
    rng = np.random.default_rng(11)
    cv.rect(0, 40, W, 200, "B16")
    cv.rect(0, 74, W, 200, "B12")
    cv.rect(0, 100, W, 200, "B8")
    clouds(cv, 21, 40, 14, "B16")
    clouds(cv, 22, 74, 15, "B12")
    clouds(cv, 23, 100, 16, "B8")
    storm(cv, 150, 60, 40, "B32", "B28", "B24", bolt=("L1", "L5", "L10"), reach=50, seed=9)
    fill_below(cv, hills(31, 134, 6), "B18")
    for x in range(0, W, 5):
        h = int(rng.uniform(5, 13))
        cv.poly([(x - 4, 140), (x, 137 - h), (x + 5, 140)], "B20")
    fill_below(cv, hills(33, 146, 4), "I17")
    # дальний дом и церковь без креста — просто колокольня
    cv.rect(142, 104, 14, 44, "B24")
    cv.rect(142, 104, 4, 44, "B20")
    cv.poly([(139, 105), (149, 84), (159, 105)], "B30")
    cv.poly([(139, 105), (149, 84), (149, 105)], "B26")
    cv.rect(147, 112, 4, 8, "B40")
    izba(cv, 162, 150, 30, 16, ("B22", "B26", "B31"), ("B28", "B32", "B36"), sag=2, frame=("B14", "B24"), seed=5, holes=False)
    # столб с проводами
    for y0, y1 in ((93, 106), (99, 114)):
        cv.mask(m_path(W, H, [(228, y0), (250, y0 + 9), (270, y1 - 7)], 1), "E30")
        cv.mask(m_path(W, H, [(228, y0), (190, y0 + 16), (140, y0 + 19), (100, y0 + 12)], 1), "E30")
    cv.shade(m_line(W, H, 232, 178, 227, 86, 4), ramp("E", 16, 28, 4))
    cv.line(216, 93, 240, 91, "E22", 2.4)
    cv.line(217, 99, 239, 97, "E25", 2.4)
    for x in (217, 224, 232, 239):
        cv.rect(x, 89 if x > 224 else 90, 2, 3, "U6")
    # земля
    fill_below(cv, hills(35, 162, 3), "I18")
    texture(cv, 164, 240, ["I16", "I20", "E18"], 5, 0.025)
    # главный дом
    izba(cv, 14, 178, 84, 44, ("E15", "E19", "E25"), ("M15", "M19", "M24"), sag=7, seed=2)
    cv.shade(m_poly(W, H, [(70, 90), (80, 90), (80, 116), (70, 118)]), ramp("K", 13, 22, 4), cap=2)
    for y in range(93, 114, 4):
        cv.rect(70, y, 10, 1, "K21")
    cv.rect(69, 88, 12, 3, "B34")
    # правый дом, обрушенный
    izba(cv, 186, 176, 60, 34, ("E19", "E22", "E27"), ("E16", "E21", "E26"), sag=13, frame=("N18", "N30"), seed=3)
    cv.poly([(224, 176), (228, 158), (238, 150), (248, 140), (256, 140), (256, 177)], "I18")
    for a, b in (((226, 174), (250, 152)), ((236, 176), (246, 146)), ((222, 172), (240, 168))):
        cv.shade(m_line(W, H, *a, *b, 3.4), ramp("E", 14, 26, 3))
    # журавль у колодца
    cv.shade(m_line(W, H, 134, 176, 136, 128, 4), ramp("E", 15, 27, 4))
    cv.shade(m_line(W, H, 112, 148, 160, 110, 2.4), ramp("E", 13, 25, 3))
    cv.rect(110, 146, 7, 7, "M18")
    cv.line(159, 111, 159, 158, "E28")
    cv.rect(156, 156, 7, 6, "M16")
    cv.rect(156, 156, 2, 6, "M10")
    well = m_poly(W, H, [(148, 164), (174, 164), (172, 180), (150, 180)])
    plank_wall(cv, well, "E14", "E18", "E24", 4)
    cv.rect(147, 163, 28, 2, "E12")
    fence(cv, 98, 134, 182, ("E12", "E17", "E24"), 4)
    fence(cv, 176, 216, 183, ("E13", "E18", "E25"), 9)
    # дорога
    a, b = hills(41, 188, 2), hills(43, 214, 2)
    fill_below(cv, a, "E17", 216)
    fill_below(cv, b, "I19")
    texture(cv, 188, 216, ["E15", "E19", "E19", "E14"], 8, 0.035, only=["E17"])
    for x in range(0, W, 3):
        cv.rect(x, a[x] - int(rng.uniform(0, 3)), 2, 3, "I18")
        cv.rect(x, b[x] - int(rng.uniform(0, 3)), 2, 3, "I19")
    for y0 in (195, 207):
        for x in range(0, W, 2):
            y = y0 + int(round(math.sin(x * 0.03) * 1.4))
            if rng.random() < 0.8:
                cv.rect(x, y, 2, 1, "E20")
    # колесо и ведро
    cv.shade(m_ellipse(W, H, 116, 184, 7, 7) & ~m_ellipse(W, H, 116, 184, 4, 4), ramp("U", 20, 30, 4))
    for x in range(-2, W, 7):
        tuft(cv, x + rng.uniform(-2, 2), 238 + rng.uniform(-3, 6), rng.uniform(9, 19), ("E10", "E17", "E24"), rng, 6)
    for _ in range(30):
        tuft(cv, rng.uniform(0, W), rng.uniform(176, 189), rng.uniform(4, 9), ("E11", "I15", "E19"), rng, 4)
    return cv


# --- завод -----------------------------------------------------------------

def smokestack(cv, x, base, h, w0, w1, cols, bands=True):
    m = m_poly(W, H, [(x - w1, base - h), (x + w1, base - h), (x + w0, base), (x - w0, base)])
    cv.shade(m, cols)
    ys = np.mgrid[0:H, 0:W][0]
    if bands:
        for i, off in enumerate((4, 18, 32)):
            b = m & (ys >= base - h + off) & (ys < base - h + off + 7)
            cv.shade(b, ["K11", "K14", "K17", "K20"])
    cv.rect(x - w1 - 1, base - h - 1, w1 * 2 + 2, 3, cols[-1])


def factory():
    cv = Cv(W, H, "M20")
    rng = np.random.default_rng(17)
    cv.rect(0, 34, W, 200, "M17")
    cv.rect(0, 66, W, 200, "B18")
    cv.rect(0, 96, W, 200, "L19")
    cv.rect(0, 118, W, 200, "L17")
    clouds(cv, 41, 34, 14, "M17")
    clouds(cv, 42, 66, 16, "B18")
    clouds(cv, 43, 96, 16, "L19")
    clouds(cv, 44, 118, 14, "L17", (10, 24))
    storm(cv, 200, 56, 42, "M28", "M25", "M22", bolt=("L1", "L6", "K6"), reach=50, seed=12)
    # дальний силуэт цехов
    for x, w, h in ((0, 40, 34), (36, 22, 48), (58, 30, 26), (120, 36, 40), (156, 26, 30), (182, 44, 44), (226, 50, 32)):
        cv.rect(x, 150 - h, w, h, "B30")
        if w > 28:
            for q in range(x, x + w, 9):
                cv.poly([(q, 150 - h), (q + 9, 150 - h - 6), (q + 9, 150 - h)], "B30")
    cv.rect(0, 150, W, 26, "B32")
    for x in range(0, W, 13):
        cv.rect(x, 146 + (x * 7) % 5, 9, 8, "B32")
    smokestack(cv, 108, 152, 122, 9, 6, ramp("B", 24, 36, 4))
    smokestack(cv, 134, 152, 98, 8, 5, ramp("B", 26, 38, 4))
    # решётчатая мачта
    for a, b in (((250, 150), (256, 62)), ((268, 150), (260, 62))):
        cv.line(*a, *b, "M26", 1.6)
    for y in range(66, 150, 12):
        k = (y - 62) / 88
        cv.line(256 - 6 * k, y, 260 + 8 * k, y + 8, "M26")
        cv.line(260 + 8 * k, y, 256 - 6 * k, y + 8, "M26")
    # цех
    hall = m_poly(W, H, [(4, 98), (96, 98), (96, 176), (4, 176)])
    cv.shade(hall, ramp("B", 23, 34, 4), cap=4)
    ys, xs = np.mgrid[0:H, 0:W]
    cv.mask(hall & (((xs - 4) % 23) < 3), "B21")
    cv.mask(hall & (((xs - 4) % 23) == 3), "B36")
    cv.rect(0, 93, 100, 6, "B34")
    cv.rect(0, 93, 100, 1, "B22")
    for col in range(4):
        for row in range(2):
            wx, wy = 9 + col * 23, 106 + row * 26
            cv.rect(wx, wy, 16, 20, "B39")
            for i in range(4):
                for j in range(5):
                    r = rng.random()
                    pane = "U29" if r < 0.45 else ("L17" if r < 0.6 else "M23")
                    cv.rect(wx + i * 4 + 1, wy + j * 4 + 1, 3, 3, pane)
    cv.rect(34, 150, 24, 26, "U30")
    cv.rect(33, 149, 26, 2, "L16")
    for y in range(152, 168, 3):
        cv.rect(35, y, 22, 1, "M24")
    text(cv, 62, 162, "ЦЕХ 9", "L10")
    # ржавая цистерна на опорах
    for x in (172, 190, 210, 226):
        cv.shade(m_line(W, H, x, 150, x, 178, 3), ramp("M", 16, 27, 3))
    cv.line(172, 176, 190, 152, "M22")
    cv.line(210, 176, 226, 152, "M22")
    tank = m_ellipse(W, H, 170, 134, 9, 19) | m_ellipse(W, H, 229, 134, 9, 19) | m_poly(W, H, [(170, 115), (229, 115), (229, 153), (170, 153)])
    cv.shade(tank, ["L18", "E12", "E15", "E18", "E21", "E25"], depth=1.2)
    for x in (184, 200, 216):
        cv.mask(tank & (xs == x), "E24")
        cv.mask(tank & (xs == x + 1), "L19")
    for x, y, ln in ((178, 128, 14), (194, 122, 22), (209, 136, 12), (224, 126, 18)):
        cv.rect(x, y, 2, ln, "E24")
        cv.rect(x, y, 1, ln // 2, "L18")
    cv.shade(m_poly(W, H, [(200, 122), (211, 141), (189, 141)]), ["L8", "L10", "L12"], cap=2)
    cv.rect(199, 128, 3, 6, "U31")
    cv.rect(199, 136, 3, 2, "U31")
    # трубы
    for y, t, cols in ((108, 7, ramp("M", 13, 25, 4)), (118, 5, ramp("N", 28, 40, 4))):
        cv.shade(m_path(W, H, [(96, y), (150, y), (150, y + 24), (164, y + 24)], t), cols)
        for x in (112, 132):
            cv.rect(x, y - t // 2 - 1, 3, t + 2, cols[-1])
            cv.rect(x, y - t // 2 - 1, 1, t + 2, cols[0])
    cv.shade(m_ellipse(W, H, 141, 108, 6, 6) & ~m_ellipse(W, H, 141, 108, 3.4, 3.4), ["K8", "K12", "K16"])
    # двор
    fill_below(cv, np.full(W, 176), "M24")
    texture(cv, 178, 240, ["M22", "M26", "M26", "B32"], 9, 0.022)
    for y in (188, 212):
        cv.rect(0, y, W, 1, "M27")
        cv.rect(0, y + 1, W, 1, "M21")
    for x in range(20, W + 40, 54):
        cv.line(x, 177, x - 14, 212, "M27")
        cv.line(x - 14, 213, x - 30, 240, "M27")
    # рельсы на переднем плане
    for x in range(-6, W, 14):
        cv.shade(m_poly(W, H, [(x, 220), (x + 8, 220), (x + 5, 238), (x - 4, 238)]), ramp("E", 20, 30, 3), cap=2)
    for y in (221, 232):
        cv.rect(0, y, W, 1, "M9")
        cv.rect(0, y + 1, W, 2, "M17")
        cv.rect(0, y + 3, W, 1, "M29")
    # лужи с химией, бочки, арматура
    for x, y, r in ((150, 205, 20), (56, 208, 13)):
        cv.ellipse(x, y, r + 1.4, 4, "M28")
        cv.ellipse(x, y, r, 3, "A22")
        cv.rect(x - r // 2, y - 1, r // 2, 1, "A20")
    for x, y, fam in ((236, 184, ("L", 13, 19)), (249, 186, ("A", 14, 23)), (243, 172, ("K", 10, 19))):
        m = m_poly(W, H, [(x - 6, y - 14), (x + 6, y - 14), (x + 6, y), (x - 6, y)]) | m_ellipse(W, H, x, y, 5.6, 2)
        cv.shade(m, ramp(*fam, 4), depth=1.2)
        cv.shade(m_ellipse(W, H, x, y - 14, 5.8, 2), ramp(*fam, 4)[:2] or ["M9"])
        cv.rect(x - 6, y - 9, 12, 1, ramp(*fam, 4)[-1])
        cv.rect(x - 6, y - 4, 12, 1, ramp(*fam, 4)[-1])
    m = m_poly(W, H, [(96, 178), (104, 168), (118, 166), (130, 172), (138, 179)])
    cv.shade(m, ramp("B", 22, 36, 5), cap=4, noise=make_noise(W, H, 4, 0.3, 2))
    for a, b in (((110, 168), (106, 154)), ((118, 167), (124, 152)), ((124, 170), (132, 160))):
        cv.line(*a, *b, "L18")
    for _ in range(16):
        tuft(cv, rng.uniform(0, W), rng.uniform(178, 184), rng.uniform(3, 7), ("I16", "N33", "N38"), rng, 4)
    return cv


# --- болото -----------------------------------------------------------------

def swamp():
    cv = Cv(W, H, "I23")
    rng = np.random.default_rng(23)
    cv.rect(0, 36, W, 200, "I20")
    cv.rect(0, 68, W, 200, "I17")
    cv.rect(0, 96, W, 200, "I14")
    clouds(cv, 51, 36, 14, "I20")
    clouds(cv, 52, 68, 14, "I17")
    clouds(cv, 53, 96, 16, "I14")
    storm(cv, 146, 58, 44, "N44", "N41", "I25", bolt=("N1", "R4", "N14"), reach=62, seed=22)
    cv.ellipse(52, 66, 13, 13, "I11")
    cv.ellipse(51, 65, 11, 11, "I8")
    clouds(cv, 57, 74, 5, "I17", (12, 22), 0.3, (36, 76))
    # дальний лес в дымке
    for x in range(-4, W, 6):
        h = int(rng.uniform(12, 34))
        cv.poly([(x - 4, 140), (x, 136 - h), (x + 5, 140)], "I21")
    cv.rect(0, 134, W, 12, "I21")
    for i, (x, h, lean) in enumerate(((22, 60, 0.05), (96, 46, -0.1), (118, 60, 0.08), (176, 50, 0.1), (250, 62, -0.05))):
        bare_tree(cv, x, 148, h, ["N41"], 60 + i, lean, 3)
    # вода
    fill_below(cv, np.full(W, 142), "N37")
    for y in range(143, 232):
        if rng.random() < 0.75:
            for _ in range(3):
                x, ln = rng.uniform(-10, W), rng.uniform(8, 44)
                cv.rect(x, y, ln, 1, "N34" if rng.random() < 0.55 else "N40")
    for x, w in ((46, 14), (134, 5)):  # отражения светила и молнии
        for y in range(146, 178, 3):
            cv.rect(x - w / 2 + rng.uniform(-3, 3), y, w * rng.uniform(0.5, 1), 1, "I12" if w > 8 else "N8")
    # затонувший автобус
    bus = m_poly(W, H, [(168, 138), (173, 126), (236, 118), (243, 124), (247, 160), (170, 168)])
    cv.shade(bus, ["L11", "L14", "L18", "E15", "E19", "E24"], cap=5, noise=make_noise(W, H, 6, 0.18, 2))
    for i in range(5):
        x, y = 178 + i * 12, 131 - i * 1.4
        cv.poly([(x, y), (x + 9, y - 1), (x + 9.6, y + 11), (x + 0.6, y + 12)], "U29")
        cv.line(x + 2, y + 8, x + 6, y + 2, "U22")
    cv.line(171, 151, 246, 143, "K13", 2.4)
    cv.line(171, 153, 246, 145, "K17", 1)
    m = m_empty(W, H)
    m[159:176, 160:256] = True
    cv.mask(m & bus, "N38")
    for x in range(162, 254, 5):
        cv.rect(x + rng.uniform(-1, 1), 158 - (x - 162) * 0.02 + rng.uniform(0, 2), 5, 1, "N30")
    # кочки
    for x, y, rx in ((30, 172, 40), (120, 164, 22), (228, 182, 40), (150, 184, 14)):
        cv.shade(m_ellipse(W, H, x, y, rx, 6), ramp("N", 28, 44, 5), cap=4, noise=make_noise(W, H, x, 0.25, 1))
        cv.rect(x - rx * 0.8, y + 5, rx * 1.6, 1, "N31")
    bare_tree(cv, 26, 170, 104, ramp("E", 18, 31, 5), 77, 0.06, 9)
    bare_tree(cv, 252, 180, 88, ramp("E", 20, 31, 5), 83, -0.1, 8)
    for x, y, ln in ((44, 84, 18), (58, 92, 14), (14, 96, 20), (238, 118, 16)):  # мох на ветках
        for q in range(4):
            cv.rect(x + q * 2, y, 1, ln - abs(q - 1) * 4, "N24" if q % 2 else "N29")
    # мостки
    for x in (18, 74, 132, 190, 246):
        cv.shade(m_line(W, H, x, 204, x, 224, 4), ramp("E", 18, 30, 3))
        cv.rect(x - 5, 223, 11, 1, "N30")
    x = -3
    while x < W:
        w = int(rng.uniform(9, 13))
        dy = int(rng.uniform(-1, 1.6))
        if not (92 < x < 100 or 214 < x < 222):
            t = rng.uniform(-1, 1)
            col = ramp("E", 13 + int(t * 2), 24, 4)
            cv.poly([(x + 3, 192 + dy), (x + w + 2, 192 + dy), (x + w - 1, 207 + dy), (x, 207 + dy)], col[1])
            cv.line(x + 3, 192 + dy, x + w + 1, 192 + dy, col[0])
            cv.rect(x, 206 + dy, w - 1, 3, col[3])
            cv.line(x + w + 1, 193 + dy, x + w - 2, 206 + dy, col[2])
            for _ in range(2):
                cv.rect(x + rng.uniform(2, w - 4), 195 + dy + rng.uniform(0, 9), 3, 1, col[2])
        x += w
    # светящиеся споры, кувшинки, камыш
    for _ in range(12):
        x, y = int(rng.uniform(0, W)), int(rng.uniform(146, 186))
        cv.rect(x, y, 2, 1, "R6")
        cv.px(x, y + 1, "R14")
    for x, y in ((62, 182), (74, 185), (110, 178), (200, 186), (98, 222), (160, 226), (214, 220)):
        cv.shade(m_ellipse(W, H, x, y, 6, 2.2), ramp("N", 18, 30, 3))
        cv.rect(x + 1, y, 5, 1, "N37")
    for x0, n, y in ((2, 9, 232), (56, 5, 238), (112, 6, 240), (178, 7, 238), (244, 9, 232)):
        for i in range(n):
            x = x0 + i * 3 + rng.uniform(-1, 1)
            h = rng.uniform(22, 44)
            bend = rng.uniform(-4, 4)
            cv.mask(m_path(W, H, [(x, y + 6), (x + bend * 0.4, y - h * 0.6), (x + bend, y - h)], 1), "N32" if i % 2 else "N40")
            if i % 3 != 2:
                cv.shade(m_line(W, H, x + bend, y - h, x + bend, y - h + 6, 2.6), ramp("E", 14, 25, 3))
    return cv


# --- база --------------------------------------------------------------------

def lamp(cv, x, y):
    cv.rect(x, y, 3, 1, "U20")
    cv.rect(x, y + 1, 3, 3, "L4")
    cv.px(x + 1, y + 2, "L1")
    cv.px(x + 2, y + 3, "L9")


def base():
    cv = Cv(W, H, "I38")
    rng = np.random.default_rng(31)
    cv.rect(0, 44, W, 200, "I36")
    cv.rect(0, 80, W, 200, "I34")
    cv.rect(0, 108, W, 200, "L29")
    clouds(cv, 61, 44, 12, "I36")
    clouds(cv, 62, 80, 14, "I34")
    clouds(cv, 63, 108, 15, "L29")
    for _ in range(46):
        x, y = int(rng.uniform(0, W)), int(rng.uniform(2, 74))
        cv.px(x, y, ["U3", "U8", "L3"][int(rng.integers(3))])
    storm(cv, 224, 62, 24, "I40", "I39", "I37", reach=54, seed=7)
    for x in range(-4, W, 8):
        h = int(rng.uniform(16, 34))
        pine(cv, x, 146, h, h * 0.25, (None, "N44", "N44"), rng)
    cv.rect(0, 142, W, 100, "N45")
    # здание полустанка
    wall = m_poly(W, H, [(84, 106), (178, 106), (178, 172), (84, 172)])
    cv.shade(wall, ramp("B", 21, 30, 3), cap=3)
    ys, xs = np.mgrid[0:H, 0:W]
    for y in range(110, 170, 5):
        for x in range(84 + (y // 5 % 2) * 5, 178, 10):
            if rng.random() < 0.8:
                cv.rect(x, y, 1, 4, "B28")
        cv.rect(84, y + 4, 94, 1, "B28")
    cv.rect(84, 106, 94, 4, "B33")
    cv.rect(84, 164, 94, 8, "M20")
    cv.rect(84, 164, 94, 1, "M14")
    roof = m_poly(W, H, [(76, 107), (92, 82), (170, 82), (186, 107)])
    cv.mask(roof, "K18")
    cv.mask(roof & ((xs + ys // 3) % 6 == 0), "K21")
    for y in range(86, 107, 5):
        cv.mask(roof & (ys == y), "K21")
    cv.mask(roof & (ys == 82), "K14")
    cv.mask(roof & (ys >= 105), "B40")
    # фронтон с часами
    cv.shade(m_poly(W, H, [(118, 96), (131, 74), (144, 96), (144, 106), (118, 106)]), ramp("B", 18, 28, 3), cap=3)
    cv.line(116, 97, 131, 72, "K17", 2.4)
    cv.line(131, 72, 146, 97, "K20", 2.4)
    cv.ellipse(131, 92, 7, 7, "B40")
    cv.ellipse(131, 92, 5.6, 5.6, "L3")
    cv.line(131, 92, 131, 88, "U31")
    cv.line(131, 92, 134, 93, "U31")
    # вывеска, окна, дверь
    cv.rect(104, 116, 54, 13, "U31")
    cv.rect(105, 117, 52, 11, "A23")
    cv.rect(105, 117, 52, 1, "A21")
    text(cv, 109, 119, "ТИХАЯ-1", "L3")
    for x in (90, 161):
        window(cv, x, 118, 11, 18, ("B14", "B34"), "L8", lit=True)
        cv.rect(x + 1, 119, 4, 7, "L4")
        cv.rect(x + 5, 118, 1, 18, "B34")
        cv.rect(x, 127, 11, 1, "B34")
    cv.rect(120, 132, 22, 40, "B38")
    cv.rect(122, 134, 18, 38, "L11")
    cv.rect(122, 134, 8, 38, "E20")
    cv.rect(123, 136, 6, 14, "E17")
    cv.rect(123, 153, 6, 16, "E17")
    cv.rect(132, 134, 8, 14, "L7")
    cv.rect(127, 151, 2, 2, "L5")
    # вагон торговца
    body = m_poly(W, H, [(-2, 112), (72, 112), (74, 116), (74, 166), (-2, 166)])
    cv.shade(body, ramp("N", 24, 38, 4), cap=4)
    cv.shade(m_poly(W, H, [(-2, 112), (0, 104), (68, 104), (75, 113)]), ramp("M", 14, 26, 4), cap=4)
    cv.rect(0, 146, 74, 3, "L10")
    cv.rect(0, 149, 74, 1, "L16")
    for x in range(2, 74, 6):
        cv.rect(x, 151, 1, 14, "N37")
    for x in (3, 58):
        window(cv, x, 122, 11, 14, ("N22", "N40"), "L9", lit=True)
        cv.rect(x + 1, 123, 4, 5, "L4")
    cv.rect(22, 118, 30, 30, "U31")  # прилавок
    cv.rect(24, 120, 26, 24, "L15")
    cv.rect(24, 120, 26, 8, "L9")
    for x, col in ((26, "K10"), (31, "A14"), (35, "N14"), (40, "L4"), (45, "M8")):
        cv.rect(x, 131, 3, 5, col)
        cv.rect(x + 2, 131, 1, 5, "U30")
    cv.rect(24, 136, 26, 1, "E22")
    cv.shade(m_poly(W, H, [(19, 118), (55, 118), (60, 128), (14, 128)]), ["K9", "K11", "K14"], cap=2)
    for x in range(16, 58, 12):
        cv.poly([(x + 2, 118), (x + 8, 118), (x + 8, 128), (x, 128)], "U3")
    cv.rect(14, 127, 46, 2, "K18")
    cv.rect(19, 146, 36, 4, "E14")
    cv.rect(19, 149, 36, 1, "E22")
    text(cv, 20, 104, "ТОВАР", "L4")
    cv.rect(0, 166, 76, 4, "U28")
    for x in (10, 22, 52, 64):
        cv.shade(m_ellipse(W, H, x, 171, 5, 5), ramp("M", 12, 26, 4))
        cv.ellipse(x, 171, 1.6, 1.6, "M6")
    # палатка медика
    tent = m_poly(W, H, [(186, 172), (198, 122), (250, 116), (268, 172)])
    cv.shade(tent, ramp("U", 4, 19, 5), cap=6)
    cv.poly([(196, 172), (206, 132), (220, 172)], "U28")
    cv.poly([(200, 172), (207, 140), (216, 172)], "L14")
    cv.line(206, 131, 221, 172, "U6", 2)
    cv.line(198, 122, 250, 116, "U3", 2)
    cv.rect(236, 132, 6, 18, "N20")
    cv.rect(230, 138, 18, 6, "N20")
    cv.rect(236, 132, 1, 18, "N14")
    cv.rect(230, 138, 18, 1, "N14")
    # земля, гравий, рельсы
    fill_below(cv, np.full(W, 172), "E27")
    texture(cv, 173, 240, ["E25", "E29", "E29", "B34"], 3, 0.04, (1, 4))
    for x, w in ((84, 96), (14, 50), (196, 26)):  # свет из дверей и окон
        cv.rect(x + 8, 173, w - 16, 2, "E21")
        cv.rect(x + 14, 176, w - 30, 1, "E23")
    for x in range(-6, W, 15):
        cv.shade(m_poly(W, H, [(x, 216), (x + 8, 216), (x + 5, 236), (x - 4, 236)]), ramp("E", 19, 29, 3), cap=2)
    for y in (217, 230):
        cv.rect(0, y, W, 1, "M8")
        cv.rect(0, y + 1, W, 2, "M18")
        cv.rect(0, y + 3, W, 1, "U31")
    # гирлянда
    prev = None
    for x in range(66, 200):
        y = 106 + 4 * abs(math.sin((x - 66) / 26 * math.pi))
        if prev is not None:
            cv.line(x - 1, prev, x, y, "U30")
        prev = y
        if x % 13 == 1:
            lamp(cv, x - 1, int(y) + 1)
    # мешки с песком, ящики
    for x, y in ((232, 184), (245, 185), (258, 184), (238, 178), (252, 178)):
        cv.shade(m_ellipse(W, H, x, y, 7.4, 3.6), ramp("I", 6, 20, 4))
    for x, y, s in ((4, 172, 14), (76, 160, 13), (78, 174, 14)):
        cv.shade(m_poly(W, H, [(x, y), (x + s, y), (x + s, y + s), (x, y + s)]), ramp("E", 13, 25, 4), cap=2)
        cv.rect(x + 1, y + s // 2, s - 2, 1, "E26")
        cv.line(x + 2, y + s - 2, x + s - 2, y + 2, "E22")
    return cv


SCENES = dict(forest=forest, village=village, factory=factory, swamp=swamp, base=base)


def build():
    for name, fn in SCENES.items():
        cv = fn()
        assert (cv.a >= 0).all(), name
        cv.save(f"assets/backgrounds/{name}.png")


if __name__ == "__main__":
    build()
