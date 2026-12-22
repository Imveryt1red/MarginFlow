"""Аномалии 64x64, по 6 кадров: огненная, электрическая, гравитационная, кислотная."""
import math

import numpy as np

from px import NONE, Cv, m_ellipse, m_empty, m_line, m_path, m_poly, ramp, strip

S = 64
N = 6


def flame(cv, x, base, h, w, phase, cols):
    """Язык пламени: сужается кверху и изгибается."""
    m = m_empty(S, S)
    for i in range(h):
        k = i / h
        half = w * (1 - k) ** 0.8 * (0.75 + 0.25 * math.sin(k * 5 + phase))
        cx = x + math.sin(k * 4.5 + phase) * 3.2 * k
        y = base - i
        for q in range(int(round(cx - half)), int(round(cx + half)) + 1):
            if 0 <= q < S and 0 <= y < S:
                m[y, q] = True
    cv.mask(m, cols)


def fire(i):
    """«Горнило»: раскалённая воронка в земле и ровный столб огня."""
    cv = Cv(S, S)
    t = i / N * math.tau
    cv.shade(m_ellipse(S, S, 32, 55, 25, 7), ramp("B", 26, 44, 4))
    cv.ellipse(32, 54, 20, 4.6, "K18")
    cv.ellipse(32, 54, 17, 3.6, "K10")
    cv.ellipse(32, 54, 13, 2.6, "L15")
    for a in range(0, 360, 40):
        x, y = 32 + math.cos(math.radians(a + 10)) * 22, 55 + math.sin(math.radians(a + 10)) * 6
        cv.shade(m_ellipse(S, S, x, y, 2.6, 2), ramp("B", 20, 44, 4))
    for x, h, w, ph in ((20, 22, 5, 0.4), (44, 24, 5, 2.1), (26, 34, 6, 3.6), (38, 32, 6, 5.0), (32, 46, 8, 1.2)):
        h2 = h + int(3 * math.sin(t + ph))
        flame(cv, x, 54, h2, w, t + ph, "K10")
        flame(cv, x, 54, int(h2 * 0.8), w * 0.76, t + ph, "L15")
        flame(cv, x, 54, int(h2 * 0.58), w * 0.52, t + ph, "L9")
        flame(cv, x, 54, int(h2 * 0.32), w * 0.32, t + ph, "L1")
    # раскалённые камни висят вокруг столба: это аномалия, а не костёр
    for k in range(4):
        a = t + k * math.tau / 4
        x, y = 32 + math.cos(a) * 25, 30 + math.sin(a) * 6 + (k % 2) * 6
        if math.sin(a) > -0.75:
            cv.shade(m_ellipse(S, S, x, y, 3.6, 3), ["L6", "L13", "K11", "K16", "K20"], depth=1.3)
    for k in range(7):
        y = 40 - ((i * 7 + k * 13) % 40)
        x = 32 + math.sin(k * 2.3 + t) * (8 + k * 1.6)
        cv.px(int(x), int(y), ["L5", "L11", "K6"][k % 3])
    return cv.outline()


def bolt_path(rng, a, b, jag, n=5):
    pts = [a]
    for k in range(1, n):
        q = k / n
        pts.append((a[0] + (b[0] - a[0]) * q + rng.uniform(-jag, jag), a[1] + (b[1] - a[1]) * q + rng.uniform(-jag, jag)))
    return pts + [b]


def electric(i):
    """«Трескун»: клубок разрядов, вокруг которого висят камни и железки."""
    rng = np.random.default_rng(70 + i)
    cv = Cv(S, S)
    t = i / N * math.tau
    cv.shade(m_ellipse(S, S, 32, 58, 20, 4), ramp("M", 20, 31, 4))
    cx, cy = 32, 30
    arcs = Cv(S, S)
    for k in range(6):
        a = k / 6 * math.tau + rng.uniform(-0.4, 0.4)
        r = rng.uniform(20, 27)
        end = (cx + math.cos(a) * r, cy + math.sin(a) * r)
        if math.sin(a) > 0.4:
            end = (cx + math.cos(a) * 14, 57)
        pts = bolt_path(rng, (cx, cy), end, 4)
        arcs.mask(m_path(S, S, pts, 3), "A12")
        arcs.mask(m_path(S, S, pts, 2 if k % 2 else 1), "A17")
        if k % 2:
            arcs.mask(m_path(S, S, pts, 1), "U1")
    cv.blit(arcs, 0, 0)
    r = 8 + (i % 2)
    cv.ellipse(cx, cy, r + 2, r + 2, "A12")
    cv.ellipse(cx, cy, r, r, "A15")
    cv.ellipse(cx - 1, cy - 1, r - 2.5, r - 2.5, "A18")
    cv.ellipse(cx - 2, cy - 2, r - 5, r - 5, "U1")
    for k, (rx, size) in enumerate(((24, 3.4), (22, 2.6), (26, 3), (20, 2.2))):
        a = t + k * math.tau / 4
        x, y = cx + math.cos(a) * rx, cy + 6 + math.sin(a) * 7
        if math.sin(a) >= -0.2 or abs(math.cos(a)) > 0.5:
            cv.shade(m_ellipse(S, S, x, y, size, size * 0.8), ramp("M", 8, 26, 4))
    return cv.outline()


def gravity(i):
    """«Провал»: чёрная воронка в воздухе, предметы затягивает по спирали."""
    cv = Cv(S, S)
    t = i / N * math.tau
    cx, cy = 32, 32
    y, x = np.mgrid[0:S, 0:S]
    dx, dy = x - cx, (y - cy) * 1.12
    r = np.sqrt(dx ** 2 + dy ** 2)
    ang = np.arctan2(dy, dx)
    swirl = (ang * 3 / math.tau + r * 0.085 + i / N) % 1.0
    ring = (r < 27) & (r > 9)
    cv.mask(ring & (swirl < 0.16) & (r < 26), "A9")
    cv.mask(ring & (swirl >= 0.16) & (swirl < 0.34) & (r < 23), "A12")
    cv.mask(ring & (swirl >= 0.34) & (swirl < 0.52) & (r < 19), "I32")
    cv.mask(ring & (swirl >= 0.52) & (r < 15), "I36")
    cv.mask(r <= 12.5, "A8")
    cv.mask(r <= 11.2, "U31")
    cv.mask((r <= 11.2) & (r > 9.6) & (dx + dy > 3), "A11")
    bits = [("E", 8, 24), ("N", 18, 36), ("M", 6, 24), ("B", 10, 34), ("E", 12, 28)]
    for k, (fam, a, b) in enumerate(bits):
        q = ((i / N) + k / len(bits)) % 1.0
        rad = 29 - q * 17
        an = k * 2.4 + q * 4.2
        px, py = cx + math.cos(an) * rad, cy + math.sin(an) * rad * 0.9
        size = 3.2 - q * 1.6
        cv.shade(m_poly(S, S, [(px - size, py), (px, py - size), (px + size, py + 0.5), (px + 0.5, py + size)])
                 | m_ellipse(S, S, px, py, size * 0.8, size * 0.8), ramp(fam, a, b, 4))
    # вырванная земля под воронкой
    cv.shade(m_ellipse(S, S, 32, 60, 18, 3), ramp("E", 20, 30, 4))
    cv.ellipse(32, 60, 12, 1.4, "E31")
    for k in range(4):
        h = (i * 3 + k * 5) % 16
        cv.rect(22 + k * 6, 57 - h, 2, 2, ["E14", "E18", "E22", "E12"][k])
    return cv.outline()


def acid(i):
    """«Едкий ключ»: кипящий кислотный источник с пузырями и брызгами."""
    cv = Cv(S, S)
    t = i / N * math.tau
    cv.shade(m_ellipse(S, S, 32, 51, 28, 11), ramp("N", 28, 45, 5))
    for a in range(0, 360, 30):
        x, y = 32 + math.cos(math.radians(a)) * 26, 51 + math.sin(math.radians(a)) * 9.5
        cv.shade(m_ellipse(S, S, x, y, 3.4, 2.4), ramp("N", 26, 44, 4))
    cv.ellipse(32, 51, 23, 7.6, "R17")
    cv.ellipse(32, 51, 21, 6.4, "R12")
    cv.ellipse(31, 50, 17, 4.6, "R8")
    for k in range(5):
        w = 5 + (k * 3 + i) % 4
        x = 16 + (k * 9 + i * 2) % 30
        cv.rect(x, 47 + (k * 2) % 7, w, 1, "R3")
    # столб кипящей жижи
    h = [14, 20, 25, 27, 22, 16][i]
    m = m_empty(S, S)
    for q in range(h):
        k = q / h
        half = 6.5 * (1 - k * 0.55) + math.sin(k * 7 + t) * 1.1
        m[50 - q, int(32 - half):int(32 + half) + 1] = True
    m |= m_ellipse(S, S, 32, 50 - h, 7, 4.5)
    cv.shade(m, ["R1", "R3", "R7", "R11", "R15"], depth=1.3)
    for k in range(6):
        a = -math.pi / 2 + (k - 2.5) * 0.42
        q = ((i + k * 2) % N) / N
        x = 32 + math.cos(a) * q * 34
        y = 50 - h + math.sin(a) * q * 26 + q * q * 34
        if y < 52:
            cv.shade(m_ellipse(S, S, x, y, 2.4 - q, 2.4 - q), ["R1", "R5", "R10"])
    for k in range(4):
        q = ((i + k * 3) % N) / N
        x, r = [15, 47, 22, 42][k], 1 + q * 3
        yy = 51 + [0, 1, 3, -2][k]
        cv.shade(m_ellipse(S, S, x, yy - r, r, r), ["R1", "R4", "R9", "R14"])
    # испарения
    for k in range(4):
        q = ((i + k * 1.7) % N) / N
        x = 14 + k * 12 + math.sin(t + k) * 2
        y = 40 - q * 30
        cv.rect(x, y, 3, 2, "N13" if k % 2 else "N9")
    return cv.outline()


KINDS = dict(fire=fire, electric=electric, gravity=gravity, acid=acid)


def build():
    for name, fn in KINDS.items():
        strip([fn(i) for i in range(N)]).save(f"assets/anomalies/{name}.png")


if __name__ == "__main__":
    build()
