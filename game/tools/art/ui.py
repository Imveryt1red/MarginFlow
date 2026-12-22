"""Рамки, кнопки, метки, большой детектор и эффекты."""
import math

from px import NONE, Cv, Figure, m_ellipse, m_line, m_path, m_poly, ramp, shift, strip


def frame(size, outer, light, dark, fill, inner=None, rivets=None):
    """Рамка для NinePatch: контур, фаска (светлая сверху-слева) и заливка."""
    cv = Cv(size, size, outer)
    cv.rect(1, 1, size - 2, size - 2, dark)
    cv.rect(1, 1, size - 3, size - 3, light)
    cv.rect(2, 2, size - 4, size - 4, inner or fill)
    cv.rect(3, 3, size - 6, size - 6, fill)
    for x, y in ((0, 0), (size - 1, 0), (0, size - 1), (size - 1, size - 1)):
        cv.px(x, y, None)
    for x, y in ((1, 1), (size - 2, 1), (1, size - 2), (size - 2, size - 2)):
        cv.px(x, y, outer)
    if rivets:
        for x, y in ((4, 4), (size - 6, 4), (4, size - 6), (size - 6, size - 6)):
            cv.rect(x, y, 2, 2, rivets[1])
            cv.px(x, y, rivets[0])
    return cv


def button(light, face, low, side, outer="U32", down=0, accent=None):
    """Кнопка 24x28 с толстым нижним краем; у нажатой край спрятан."""
    w, h = 24, 28
    cv = Cv(w, h)
    top = down
    cv.rect(0, top, w, h - top, outer)
    cv.rect(1, top + 1, w - 2, h - top - 2, side)
    face_h = h - 2 - 4
    cv.rect(1, top + 1, w - 2, face_h - (0 if not down else 0), low)
    cv.rect(1, top + 1, w - 3, face_h - 1, light)
    cv.rect(2, top + 2, w - 4, face_h - 2, face)
    if accent:
        cv.rect(2, top + 2, 2, face_h - 2, accent)
    for x in (0, w - 1):
        cv.px(x, top, None)
        cv.px(x, h - 1, None)
        cv.px(x + (1 if x == 0 else -1), top + 1, outer)
        cv.px(x + (1 if x == 0 else -1), h - 2, outer)
    return cv


def detector(level):
    """Детектор крупно, 48x64. level 0..4 — сила сигнала."""
    cv = Cv(48, 64)
    body = ramp("M", 7, 24, 5)
    cv.shade(m_line(48, 64, 36, 16, 36, 4, 3), ramp("M", 4, 20, 3))
    cv.shade(m_ellipse(48, 64, 36, 4, 2.6, 2.6), ["K5", "K10", "K15"] if level else ramp("M", 8, 22, 3))
    m = m_poly(48, 64, [(7, 15), (41, 15), (43, 18), (43, 50), (38, 62), (10, 62), (5, 50), (5, 18)])
    cv.shade(m, body, cap=3)
    cv.rect(9, 19, 30, 21, "U32")
    cv.rect(10, 20, 28, 19, "R24" if level else "N47")
    # сетка экрана
    for x in range(14, 38, 6):
        cv.rect(x, 20, 1, 19, "R22" if level else "N44")
    cv.rect(10, 29, 28, 1, "R22" if level else "N44")
    amp = [0, 2, 4, 6, 8][level]
    prev = None
    for x in range(10, 38):
        k = (x - 10) / 27
        y = 29 - int(round(math.sin(k * math.tau * (1 + level * 0.8)) * amp * math.sin(k * math.pi)))
        cv.px(x, y, "R1" if level > 2 else "R7" if level else "N26")
        if prev is not None:
            for q in range(min(prev, y) + 1, max(prev, y)):
                cv.px(x, q, "R9")
        prev = y
    cv.rect(10, 20, 6, 1, "U13")
    cv.px(10, 21, "U13")
    # лампы
    for i in range(4):
        on = i < level
        col = ["N12", "N12", "L9", "K8"][i] if on else "U28"
        cv.rect(10 + i * 7, 43, 6, 4, "U32")
        cv.rect(11 + i * 7, 44, 4, 2, col)
        if on:
            cv.px(11 + i * 7, 44, ["N2", "N2", "L2", "K1"][i])
    cv.shade(m_ellipse(48, 64, 15, 54, 3.6, 3.6), ["L10", "L14", "L18"])
    cv.rect(15, 51, 1, 3, "U32")
    for y in (51, 54, 57):
        cv.rect(25, y, 11, 1, "U30")
    cv.stamp(["ttttt"], 21, 16, {"t": "L12"})
    return cv.outline()


def marker(kind):
    """Метка позиции на земле, 16x10."""
    cv = Cv(16, 10)
    cols = {"idle": ("U14", "U20"), "here": ("L6", "L13"), "hot": ("R3", "R9"), "far": ("U20", "U25")}[kind]
    ring = m_ellipse(16, 10, 7.5, 5, 6.4, 3.4) & ~m_ellipse(16, 10, 7.5, 5, 4.4, 1.7)
    cv.mask(ring, cols[1])
    cv.mask(ring & m_poly(16, 10, [(0, 0), (16, 0), (0, 9)]), cols[0])
    if kind in ("here", "hot"):
        cv.mask(m_ellipse(16, 10, 7.5, 5, 4.4, 1.7), cols[0])
    return cv.outline()


def campfire(i):
    cv = Cv(24, 32)
    t = i / 4 * math.tau
    for a, b in (((4, 28), (18, 24)), ((19, 28), (6, 24))):
        cv.shade(m_line(24, 32, *a, *b, 3.4), ramp("E", 12, 28, 4))
    for h, w, col in ((18, 6.5, "K10"), (14, 5, "L15"), (10, 3.6, "L9"), (5, 2.2, "L1")):
        for j in range(h):
            k = j / h
            half = w * (1 - k) ** 0.8
            cx = 11.5 + math.sin(k * 5 + t) * 2 * k
            cv.rect(round(cx - half), 25 - j, max(1, round(half * 2)), 1, col)
    cv.px(8 + i * 2, 5 - i % 3, "L10")
    cv.px(15 - i * 2, 3 + i, "L13")
    for x in (3, 8, 14, 19):
        cv.shade(m_ellipse(24, 32, x, 29, 2.4, 1.8), ramp("M", 9, 24, 3))
    return cv.outline()


def hit(i):
    cv = Cv(32, 32)
    r = [5, 11, 14, 15][i]
    inner = [0, 3, 8, 12][i]
    for k in range(8):
        a = k * math.tau / 8 + 0.2
        ln = r * (1 if k % 2 == 0 else 0.7)
        p0 = (16 + math.cos(a) * inner * (ln / r), 16 + math.sin(a) * inner * (ln / r))
        p1 = (16 + math.cos(a) * ln, 16 + math.sin(a) * ln)
        cv.mask(m_line(32, 32, *p0, *p1, [4, 3.4, 2.2, 1][i], 1), ["L2", "L4", "L9", "L14"][i])
    if i < 2:
        cv.ellipse(16, 16, 4 - i, 4 - i, "U1")
    return cv.outline("K13")


def shield(i):
    cv = Cv(32, 32)
    m = m_ellipse(32, 32, 8, 16, 14, 14.5) & ~m_ellipse(32, 32, 5, 16, 13.5 - (i == 1), 14.5) & m_poly(32, 32, [(8, 16), (32, -8), (32, 40)])
    cv.mask(m, ["A15", "A18", "A15", "A12"][i])
    if i == 1:
        cv.mask(m & shift(~m, -1, 0), "U1")
    return cv


def signal(i):
    """Волны сигнала над героем, 16x16."""
    cv = Cv(16, 16)
    for k in range(i + 1):
        r = 3 + k * 3
        ring = m_ellipse(16, 16, 7.5, 14, r, r) & ~m_ellipse(16, 16, 7.5, 14, r - 1.3, r - 1.3)
        ring &= m_poly(16, 16, [(7.5, 14), (-6, 0), (21, 0)])
        cv.mask(ring, ["R4", "R7", "R10"][k])
    cv.rect(7, 13, 2, 2, "R1")
    return cv.outline()


def bolt_spin(i):
    f = Figure(10, 10)
    a = i / 4 * math.pi
    dx, dy = math.cos(a) * 3, math.sin(a) * 3
    f.add(m_line(10, 10, 4.5 - dx, 4.5 - dy, 4.5 + dx, 4.5 + dy, 2), ramp("M", 3, 18, 3))
    f.add(m_ellipse(10, 10, 4.5 - dx, 4.5 - dy, 2, 2), ramp("M", 2, 16, 3))
    return f.render()


def sparkle(i):
    """Мерцание артефакта, 24x24."""
    cv = Cv(24, 24)
    pts = [(4, 6), (19, 4), (20, 17), (5, 19)]
    for k, (x, y) in enumerate(pts):
        s = (i + k) % 4
        if s == 3:
            continue
        for d in range(-s, s + 1):
            cv.px(x + d, y, "R1" if d == 0 else "R5")
            cv.px(x, y + d, "R1" if d == 0 else "R5")
    return cv


def shadow(w, h):
    """Тень под ногами: шахматка из тёмного цвета, без полупрозрачности."""
    cv = Cv(w, h)
    m = m_ellipse(w, h, (w - 1) / 2, (h - 1) / 2, w / 2, h / 2)
    for y in range(h):
        for x in range(w):
            if m[y, x] and (x + y) % 2 == 0:
                cv.px(x, y, "U32")
    return cv


def app_icon():
    """Значок приложения 128x128: глаз прибора на грозовом небе (рисунок 32x32, x4)."""
    cv = Cv(32, 32, "U29")
    cv.ellipse(16, 15, 14, 12, "I36")
    cv.ellipse(16, 14, 11, 9, "I33")
    cv.mask(m_path(32, 32, [(19, 0), (14, 9), (19, 12), (13, 24)], 3.4), "A13")
    cv.mask(m_path(32, 32, [(19, 0), (14, 9), (19, 12), (13, 24)], 1.6), "L2")
    cv.poly([(0, 24), (9, 21), (20, 23), (32, 20), (32, 32), (0, 32)], "N44")
    cv.poly([(0, 27), (12, 25), (32, 27), (32, 32), (0, 32)], "U32")
    out = Cv(128, 128)
    out.a = cv.a.repeat(4, 0).repeat(4, 1)
    return out


def build():
    d = "assets/ui/"
    frame(24, "U32", "U17", "U28", "U26", "U25", ("U10", "U21")).save(d + "panel.png")
    frame(24, "U32", "U30", "U20", "U30", "U31").save(d + "inset.png")
    frame(24, "U32", "E12", "E24", "U29", "U28", ("L8", "L16")).save(d + "window.png")
    frame(24, "U32", "L10", "L16", "U23", "U22").save(d + "row_selected.png")
    frame(24, "U32", "U20", "U29", "U30", "U30").save(d + "plate.png")
    button("U12", "U19", "U25", "U27", accent="L13").save(d + "button_normal.png")
    button("L9", "U23", "L15", "U28", down=3, accent="L5").save(d + "button_pressed.png")
    button("U24", "U27", "U29", "U30", accent="U24").save(d + "button_disabled.png")
    strip([detector(i) for i in range(5)]).save(d + "detector.png")
    for k in ("idle", "here", "hot", "far"):
        marker(k).save(f"{d}marker_{k}.png")
    f = "assets/fx/"
    strip([campfire(i) for i in range(4)]).save(f + "campfire.png")
    strip([hit(i) for i in range(4)]).save(f + "hit.png")
    strip([shield(i) for i in range(4)]).save(f + "shield.png")
    strip([signal(i) for i in range(3)]).save(f + "signal.png")
    strip([bolt_spin(i) for i in range(4)]).save(f + "bolt.png")
    strip([sparkle(i) for i in range(4)]).save(f + "sparkle.png")
    shadow(28, 7).save(f + "shadow_small.png")
    shadow(46, 9).save(f + "shadow_big.png")
    app_icon().save("assets/ui/app_icon.png")


if __name__ == "__main__":
    build()
