"""Мутанты: колючник 48x48, топяник 64x64, молчун 64x64. Смотрят влево, на героя."""
import math

import numpy as np

from px import (NONE, Figure, m_ellipse, m_line, m_path, m_poly, make_noise, ramp, shift, strip)


def legs4(f, s, hips, feet, colors, hoof, bias, t=(6, 4)):
    for (hx, hy), (fx, fy) in zip(hips, feet):
        kx, ky = (hx + fx) / 2 - 1.5, (hy + fy) / 2
        f.add(m_path(s, s, [(hx, hy), (kx, ky), (fx, fy - 2)], *t), colors, bias=bias)
        f.stamp([".ooo.", "ooooo"], int(round(fx)) - 2, int(fy) - 1, {"o": (hoof, bias * 0.5)})


# --- Колючник: приземистый зверь, из спины растут кристаллы --------------

def kolyuchnik(p):
    s = 48
    f = Figure(s, s)
    dx, dy = p.get("b", (0, 0))
    hide = ramp("B", 17, 42, 6)
    dark = ramp("B", 26, 44, 5)
    hoof = ramp("U", 20, 30, 3)
    crystal = ramp("A", 17, 24, 5)
    hot = p.get("hot", 0)
    if hot:
        crystal = ["U1", "X1", "A18", "A20", "A22"]
    noise = make_noise(s, s, 4, 0.16)
    crouch = p.get("crouch", 0)
    top = 45
    gait = p.get("gait", (0, 0, 0, 0))
    lift = p.get("lift", (0, 0, 0, 0))
    hy = 31 + dy + crouch
    legs4(f, s, [(33 + dx, hy), (16 + dx, hy)], [(35 + dx + gait[1], top - lift[1]), (17 + dx + gait[3], top - lift[3])],
          dark, hoof, 1.3)
    # кристаллы за хребтом
    spikes = [(9, 24, -7, 9), (14, 21, -6, 13), (20, 19, -5, 16), (26, 17, -3, 15), (31, 17, -1, 11)]
    broken = p.get("broken", 0)
    for i, (x, y, lx, ln) in enumerate(spikes):
        if broken and i % 2:
            ln = 4
        x, y = x + dx, y + dy + crouch
        f.add(m_poly(s, s, [(x - 3, y + 5), (x + lx * 0.9 - 1, y - ln + 3), (x + lx, y - ln), (x + 4, y + 5)]),
              crystal, depth=1.6)
    # хвост
    f.add(m_path(s, s, [(9 + dx, 27 + dy + crouch), (5 + dx, 29 + dy + crouch), (4 + dx, 34 + dy + crouch)], 2.4, 1.4), dark)
    body = (m_ellipse(s, s, 20 + dx, 28 + dy + crouch, 13, 8.5) | m_ellipse(s, s, 29 + dx, 26 + dy + crouch, 9.5, 9.5))
    f.add(body, hide, noise=noise)
    # мелкие кристаллы на боку
    for x, y in ((17, 26), (23, 30), (28, 23)):
        f.stamp([".a", "ab", "bc"], x + dx, y + dy + crouch, {"a": "A18", "b": "A20", "c": "A22"})
    legs4(f, s, [(30 + dx, hy), (13 + dx, hy)], [(31 + dx + gait[0], top - lift[0]), (12 + dx + gait[2], top - lift[2])],
          hide, hoof, 0.6, (7, 4.5))
    # голова
    hx, hyy = p.get("head", (0, 0))
    hx, hyy = 37 + dx + hx, 30 + dy + crouch + hyy
    jaw = p.get("jaw", 0)
    if jaw:
        f.add(m_ellipse(s, s, hx + 3, hyy + 5 + jaw, 4.5, 2), dark)
        f.fixed_mask(m_ellipse(s, s, hx + 4, hyy + 4, 3.5, 1 + jaw / 2), "K19")
    f.add(m_ellipse(s, s, hx, hyy, 6, 6) | m_ellipse(s, s, hx + 4, hyy + 2, 4.6, 3.4), hide, bias=-0.3, noise=noise)
    f.add(m_poly(s, s, [(hx - 5, hyy - 3), (hx - 6, hyy - 10), (hx, hyy - 4)]), dark)
    f.stamp(["Ll", "lk"], hx + 1, hyy - 2, {"L": "L4", "l": "L11", "k": "K14"} if not p.get("dead") else
            {"L": "B40", "l": "B44", "k": "B44"})
    f.dots([(hx + 8, hyy + 1), (hx + 8, hyy + 2)], "B46")
    f.stamp(["..a", ".ab", "ab."], hx + 4, hyy + 3 + (0 if not jaw else 0), {"a": "U2", "b": "U8"})
    f.stamp(["a", "b"], hx + 2, hyy + 5, {"a": "U3", "b": "U9"})
    return f


KOL = dict(
    idle=[dict(), dict(crouch=0, head=(0, 0)), dict(crouch=1, head=(0, 0)), dict(crouch=1, head=(0, -1))],
    walk=[dict(gait=g, lift=l, b=(0, b), head=(0, b)) for g, l, b in [
        ((4, -4, -4, 4), (0, 0, 0, 0), 0), ((1, -1, -1, 1), (0, 3, 3, 0), -1), ((-2, 2, 2, -2), (0, 2, 2, 0), -1),
        ((-4, 4, 4, -4), (0, 0, 0, 0), 0), ((-1, 1, 1, -1), (3, 0, 0, 3), -1), ((2, -2, -2, 2), (2, 0, 0, 2), -1)]],
    attack=[dict(b=(-3, 0), crouch=2, head=(-2, 3), hot=1, gait=(2, 2, -1, -1)),
            dict(b=(-1, -1), crouch=0, head=(1, 1), hot=1, jaw=2, gait=(5, 6, -3, -2), lift=(3, 4, 0, 0)),
            dict(b=(-1, 0), crouch=1, head=(1, -3), jaw=3, gait=(4, 5, -3, -2)),
            dict(b=(0, 0), crouch=1, head=(0, 0))],
    hurt=[dict(b=(-2, 0), head=(-2, -2), tint="L1"), dict(b=(-3, 0), head=(-2, -3), jaw=2, crouch=1),
          dict(b=(-1, 0), crouch=1)],
    death=[dict(b=(-2, 0), head=(-1, -3), jaw=3, crouch=1), dict(b=(-1, 0), crouch=5, head=(0, 2), gait=(5, 6, -2, -1), jaw=1),
           dict(b=(-1, 0), crouch=7, head=(0, 1), gait=(6, 7, -4, -3), broken=1, dead=1),
           dict(b=(-1, 0), crouch=8, head=(0, 1), gait=(7, 8, -5, -4), broken=1, dead=1)],
)


# --- Топяник: высокий, сутулый, весь в тине, в брюхе светится кислота -----

def topyanik(p):
    s = 64
    f = Figure(s, s)
    dx, dy = p.get("b", (0, 0))
    lean = p.get("lean", 0)
    skin = ramp("N", 18, 40, 5)
    dark = ramp("N", 27, 45, 4)
    moss = ramp("N", 7, 30, 5)
    reed = ramp("E", 6, 22, 4)
    glow = p.get("glow", 0)
    n, fr = p.get("n", (24, 60)), p.get("f", (36, 60))
    hip = (28 + dx, 40 + dy)
    noise = make_noise(s, s, 9, 0.14)

    def leg(hipx, foot, col, bias, k):
        fx, fy = foot
        f.add(m_path(s, s, [(hipx, hip[1]), ((hipx + fx) / 2 + 3 + k, (hip[1] + fy) / 2 - 1), (fx, fy - 2)], 5.5, 3), col, bias)
        f.stamp(["..oooo.", ".oooooo", "oo.oo.o"], int(fx) - 3, int(fy) - 2, {"o": (col, bias)})

    def arm(shoulder, hand, col, bias, claw):
        ex, ey = (shoulder[0] + hand[0]) / 2 - 2, (shoulder[1] + hand[1]) / 2 + 2
        f.add(m_path(s, s, [shoulder, (ex, ey), hand], 5, 3.4), col, bias)
        hx, hy = int(round(hand[0])), int(round(hand[1]))
        rows = [".o.o.", "oooo.", "ooooo", "o.o.o", "a.a.a"] if claw == "down" else \
               ["oo...", "oooaa", "ooo..", "oooaa", ".oo..", "..oaa"]
        f.stamp(rows, hx - 2, hy - 1, {"o": (col, bias), "a": "E4"})

    sh = (31 + dx + lean, 21 + dy)
    hn = p.get("hn", (28, 46))
    hf = p.get("hf", (42, 44))
    leg(hip[0] + 4, fr, dark, 0.6, p.get("kf", 0))
    arm((sh[0] + 5, sh[1] + 2), (hf[0] + dx, hf[1] + dy), dark, 0.6, p.get("claw", "down"))
    # камыш на спине
    for i, (rx, ry) in enumerate(((-13, -12), (-9, -17), (-16, -5))):
        tipx, tipy = sh[0] + rx + p.get("sway", 0), sh[1] + ry
        f.add(m_line(s, s, sh[0] - 6, sh[1] + 4, tipx, tipy, 1), ramp("N", 18, 30, 3))
        f.add(m_line(s, s, tipx, tipy, tipx - 1, tipy + 4, 2.2), reed)
    leg(hip[0] - 2, n, skin, 0, p.get("kn", 0))
    # туловище: горб, грудь, брюхо
    trunk = (m_ellipse(s, s, sh[0] - 3, sh[1] + 2, 9.5, 8) | m_ellipse(s, s, 27 + dx + lean * 0.4, 32 + dy, 7.5, 9)
             | m_ellipse(s, s, 27 + dx, 39 + dy, 7, 5))
    f.add(trunk, skin, noise=noise)
    bx, by = 31 + dx + lean * 0.4, 34 + dy
    r = 4.6 + glow * 0.9
    f.add(m_ellipse(s, s, bx, by, r, r + 0.6), [["R9", "R11", "R13", "R16"], ["R4", "R7", "R9", "R12"], ["R1", "R1", "R4", "R8"]][glow], depth=1.4)
    f.dots([(bx - 2, by - 2), (bx + 1, by + 2)], "R1")
    # тина свисает прядями
    strands = ["mmmmmmmmmmmmmm", "mmmmmmmmmmmmmm", "mmm.mmmm.mmmmm", "mm..mmm...mmmm", "mm..mm.....mm.", ".m..mm.....m..", ".m...m.....m..", ".....m........"]
    f.stamp(strands, int(sh[0]) - 13, int(sh[1]) - 5, {"m": (moss,)})
    # голова-коряга
    hx, hy = p.get("head", (0, 0))
    hx, hy = sh[0] + 7 + hx, sh[1] - 4 + hy
    jaw = p.get("jaw", 0)
    f.add(m_ellipse(s, s, hx, hy, 6, 5) | m_ellipse(s, s, hx + 4, hy + 2, 5, 3), skin, bias=-0.3, noise=noise)
    f.add(m_path(s, s, [(hx - 3, hy - 4), (hx - 6, hy - 9), (hx - 9, hy - 10)], 2.4, 1), dark)
    f.add(m_path(s, s, [(hx + 1, hy - 4), (hx + 1, hy - 9)], 2.2, 1), dark)
    f.add(m_path(s, s, [(hx - 7, hy - 9), (hx - 8, hy - 13)], 1), dark)
    if jaw:
        f.fixed_mask(m_ellipse(s, s, hx + 5, hy + 4, 3.5, 1 + jaw * 0.7), "R3" if glow else "N46")
        f.add(m_ellipse(s, s, hx + 3, hy + 6 + jaw, 4.5, 1.6), skin)
    else:
        f.dots([(hx + i, hy + 4) for i in range(2, 9)], "N47")
    eye = "N44" if p.get("dead") else "L3"
    f.dots([(hx + 2, hy - 1), (hx + 6, hy), (hx + 4, hy - 3)], eye)
    if not p.get("dead"):
        f.dots([(hx + 3, hy - 1)], "L10")
    for x, y, r in p.get("spit", ()):
        f.add(m_ellipse(s, s, x, y, r, r), ["R1", "R4", "R8", "R12"], depth=1.5)
    return f


TOP = dict(
    idle=[dict(), dict(glow=1), dict(b=(0, 1), glow=1, sway=-1), dict(b=(0, 1), sway=-1)],
    walk=[dict(n=n, f=q, b=(0, b), hn=hn, hf=hf, kn=kn, kf=kf) for n, q, b, hn, hf, kn, kf in [
        ((34, 60), (24, 60), 1, (22, 45), (45, 43), 0, 0), ((30, 60), (26, 57), 0, (25, 46), (43, 44), 0, 2),
        ((26, 60), (34, 56), 0, (28, 46), (41, 45), 0, 2), ((22, 60), (38, 60), 1, (33, 44), (37, 46), 0, 0),
        ((25, 57), (34, 60), 0, (31, 45), (39, 45), 2, 0), ((31, 56), (29, 60), 0, (26, 46), (42, 44), 2, 0)]],
    attack=[dict(b=(-2, 1), lean=-3, glow=1, head=(-1, -2), hn=(22, 42), hf=(38, 42)),
            dict(b=(-3, 0), lean=-4, glow=2, head=(-2, -3), hn=(20, 38), hf=(38, 38), jaw=1),
            dict(b=(2, 1), lean=3, glow=2, head=(2, 1), hn=(20, 44), hf=(44, 34), claw="fwd", jaw=3,
                 spit=((54, 24, 2.6), (59, 26, 1.8))),
            dict(b=(1, 1), lean=2, glow=0, head=(1, 1), jaw=1, hn=(26, 46), hf=(42, 42))],
    hurt=[dict(b=(-3, 0), lean=-4, head=(-2, -1), hn=(34, 34), hf=(44, 32), tint="L1"),
          dict(b=(-3, 0), lean=-4, head=(-2, -1), hn=(34, 34), hf=(44, 32), jaw=2),
          dict(b=(-1, 1), lean=-1, hn=(30, 44))],
    death=[dict(b=(-3, 1), lean=-4, head=(-2, -2), hn=(32, 32), hf=(43, 30), jaw=3),
           dict(b=(0, 7), lean=3, n=(20, 60), f=(32, 60), kn=5, kf=5, head=(1, 3), hn=(38, 44), hf=(46, 42)),
           dict(b=(1, 13), lean=8, n=(14, 60), f=(20, 60), kn=6, kf=6, head=(2, 5), hn=(44, 43), hf=(50, 44), dead=1),
           dict(lie=True, dead=1, hn=(38, 34), hf=(44, 34), head=(0, 2)),
           dict(lie=True, dead=1, hn=(36, 38), hf=(43, 38), head=(0, 3))],
)


# --- Молчун: гриб-великан без лица ---------------------------------------

def molchun(p):
    s = 64
    f = Figure(s, s)
    dx, dy = p.get("b", (0, 0))
    lean = p.get("lean", 0)
    flesh = ramp("B", 3, 34, 6)
    dark = ramp("B", 18, 40, 5)
    cap = ramp("A", 4, 13, 5)
    cap_d = ["A7", "A9", "A11", "A12", "A12"]
    open_ = p.get("open", 0)
    noise = make_noise(s, s, 12, 0.12)
    n, fr = p.get("n", (22, 60)), p.get("f", (38, 60))

    def leg(hx, foot, col, bias):
        fx, fy = foot
        f.add(m_path(s, s, [(hx, 44 + dy), ((hx + fx) / 2 + 1, (44 + dy + fy) / 2), (fx, fy - 3)], 10, 8), col, bias, noise=noise)
        f.stamp(["..ooooooo..", ".ooooooooo.", "ooooooooooo", "oo.ooo.oo.o"], int(fx) - 5, int(fy) - 3, {"o": (col, bias)})

    def arm(sh, hand, col, bias):
        ex, ey = (sh[0] + hand[0]) / 2 - 3, (sh[1] + hand[1]) / 2 + 1
        f.add(m_path(s, s, [sh, (ex, ey), hand], 8, 6), col, bias, noise=noise)
        f.add(m_ellipse(s, s, hand[0], hand[1] + 1, 5.5, 5), col, bias - 0.3)
        hx, hy = int(round(hand[0])), int(round(hand[1]))
        f.dots([(hx - 2, hy + 4), (hx + 1, hy + 4), (hx + 3, hy + 3)], "B40")

    sx, sy = 30 + dx + lean, 28 + dy
    hn, hf = p.get("hn", (17, 46)), p.get("hf", (49, 45))
    leg(35 + dx, fr, dark, 0.4)
    arm((sx + 10, sy + 2), (hf[0] + dx, hf[1] + dy), dark, 0.4)
    leg(24 + dx, n, flesh, 0.3)
    body = m_ellipse(s, s, 30 + dx, 39 + dy, 13, 11) | m_ellipse(s, s, sx, sy + 2, 14, 9)
    f.add(body, flesh, noise=noise)
    # складки и споровые пятна
    for x, y, w in ((24, 41, 9), (28, 45, 8), (33, 38, 6)):
        f.dots([(x + i + dx, y + dy + (1 if i in (0, w - 1) else 0) * -1) for i in range(w)], "B26")
    for x, y in ((20, 37), (37, 42), (29, 34)):
        f.stamp([".a.", "aba", ".a."], x + dx, y + dy, {"a": "A8", "b": "A2" if open_ else "A5"})
    # шея со светящимися пластинами
    hx, hy = p.get("head", (0, 0))
    hx, hy = sx + 3 + hx, sy - 7 + hy
    f.add(m_ellipse(s, s, hx, hy + 3, 8, 6 + open_), ramp("B", 6, 30, 4))
    gill = ["A11", "A6", "A1"][min(open_, 2)]
    for i in range(-6, 8, 2):
        f.dots([(hx + i, hy + j) for j in range(1, 6 + open_ * 2)], gill)
        if open_ == 2:
            f.dots([(hx + i + 1, hy + j) for j in range(2, 7)], "A4")
    # шляпка
    lift = open_ * 2
    dome = m_ellipse(s, s, hx, hy - lift, 17, 13) & ~m_poly(s, s, [(-1, hy - lift + 1), (65, hy - lift + 1), (65, 70), (-1, 70)])
    rim = m_ellipse(s, s, hx, hy - lift, 17.4, 3)
    f.add(rim, cap_d, bias=0.5)
    f.add(dome, cap if not p.get("dead") else ramp("B", 26, 44, 5), noise=make_noise(s, s, 3, 0.08))
    for x, y, r in ((-8, -5, 2.4), (0, -9, 2.8), (8, -6, 2.0), (-2, -3, 1.2), (12, -2, 1.3), (-13, -1, 1.2)):
        f.add(m_ellipse(s, s, hx + x, hy - lift + y, r, r * 0.8), ["A1", "A2", "A4"] if not p.get("dead") else ["B10", "B16", "B22"])
    arm((sx - 10, sy + 3), (hn[0] + dx, hn[1] + dy), flesh, -0.2)
    if p.get("wave"):
        w = p["wave"]
        ring = m_ellipse(s, s, 40, 32, 10 + w * 7, 14 + w * 8) & ~m_ellipse(s, s, 39, 32, 9 + w * 7, 14 + w * 8)
        ring &= m_poly(s, s, [(36, 32), (70, 4), (70, 60)])
        f.fixed_mask(ring, "A2")
    return f


MOL = dict(
    idle=[dict(), dict(head=(0, 0), open=0), dict(b=(0, 1), head=(0, 0)), dict(b=(0, 1), head=(0, -1))],
    walk=[dict(n=n, f=q, b=(0, b), hn=hn, hf=hf) for n, q, b, hn, hf in [
        ((32, 60), (28, 60), 1, (14, 44), (52, 43)), ((27, 60), (31, 57), 0, (16, 46), (50, 45)),
        ((23, 60), (38, 57), 0, (18, 47), (48, 46)), ((18, 60), (42, 60), 1, (22, 46), (46, 46)),
        ((22, 57), (38, 60), 0, (19, 47), (48, 46)), ((29, 57), (33, 60), 0, (16, 46), (50, 45))]],
    attack=[dict(b=(-2, 1), lean=-2, open=1, hn=(14, 40), hf=(44, 40)),
            dict(b=(-3, 1), lean=-3, open=2, hn=(12, 34), hf=(46, 34), head=(-1, 0)),
            dict(b=(1, 1), lean=2, open=2, hn=(18, 44), hf=(50, 38), wave=1),
            dict(b=(1, 1), lean=1, open=1, hn=(18, 46), hf=(48, 43), wave=2),
            dict(b=(0, 1))],
    hurt=[dict(b=(-3, 0), lean=-3, head=(-2, 1), hn=(20, 38), hf=(46, 36), tint="L1"),
          dict(b=(-3, 0), lean=-3, head=(-2, 1), hn=(20, 38), hf=(46, 36)), dict(b=(-1, 1), lean=-1)],
    death=[dict(b=(-3, 1), lean=-4, open=1, hn=(16, 36), hf=(44, 34)),
           dict(b=(0, 6), lean=2, open=1, head=(1, 2), n=(16, 60), f=(42, 60), hn=(20, 46), hf=(48, 46)),
           dict(b=(-1, 11), lean=5, head=(3, 6), n=(12, 60), f=(44, 60), hn=(22, 45), hf=(52, 43), dead=1),
           dict(b=(-3, 15), lean=8, head=(4, 11), n=(12, 60), f=(42, 60), hn=(24, 42), hf=(52, 40), dead=1)],
)

MUTANTS = dict(kolyuchnik=(48, kolyuchnik, KOL), topyanik=(64, topyanik, TOP), molchun=(64, molchun, MOL))


def build():
    for name, (size, draw, anims) in MUTANTS.items():
        for anim, poses in anims.items():
            out = []
            for p in poses:
                cv = draw(p).render(flip=True, lie=p.get("lie", False), tint=p.get("tint"))
                rows = np.argwhere(cv.a >= 0)[:, 0]
                if p.get("lie") or rows.max() != size - 1:
                    cv.a = shift(cv.a, 0, size - 1 - rows.max(), NONE)
                out.append(cv)
            strip(out).save(f"assets/mutants/{name}_{anim}.png")


if __name__ == "__main__":
    build()
