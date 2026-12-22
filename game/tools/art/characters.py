"""Люди 32x32: герой, двое враждебных, трое жителей базы.

Все собраны на одном скелете: поза описывает ступни, руки, наклон и оружие,
а внешность задаёт spec. Поэтому анимации одинаково плавные у всех.
"""
import math

import numpy as np

from px import Cv, Figure, m_ellipse, m_line, m_path, m_poly, ramp, strip

S = 32
GROUND = 30  # нижняя строка ступней, строка 31 остаётся под контур

SKIN = ramp("E", 2, 15, 4)
WOOD = ramp("E", 12, 25, 3)
STEEL = ramp("M", 5, 20, 3)
GUN = ramp("M", 13, 26, 3)

# Лица без глаз: под капюшоном, козырьком или полями лежит тень.
# d — самая глубокая тень, k — её край, D — затенённое лицо под ней.
DARK, EDGE = "U32", "U28"
CANVAS = ["I3", "I7", "I11", "B27"]  # выгоревший брезент
OLIVE = ["I10", "I14", "I18", "I23"]
DENIM = ["L25", "L27", "L29", "L31"]
WHITE = ["U1", "U3", "U6", "U11"]
FACE_DIM = ["E17", "E20", "E24"]

SPEC = {
    # Герой: брезентовый плащ, глубокий острый капюшон, рыжий шарф. Лица не видно совсем.
    "hero": dict(
        torso=["..sssssssss..", ".csssssssscc.", "cccccccsscccc", "ccccccwsscccc", "ccccccwcccccc", ".cppppwppppc.",
               ".bbbbbybbbbb.", ".cccccwccccc.", "ccccccwcccccc", "cccccc.cccccc"],
        head=["....hhhh.....", "..hhhhhhhh...", ".hhhhhhhhhhh.", ".hhhhhhhhhhhh", "hhhhhhHHHHHHh", "hhhhhHddddddH",
              "hhhhhHddddddH", "hhhhhHdddddkH", ".hhhhHkdddkk.", ".hhhhHHkkkk..", "..hhhssssssss", "..sssssssss.."],
        coat=CANVAS, hood=CANVAS, pants=ramp("M", 17, 28, 3),
        boots=ramp("E", 18, 29, 3), glove=ramp("E", 14, 26, 3),
        back="pack", weapon="rifle",
        key={"s": (ramp("K", 6, 13, 3),), "H": (["I9", "I11", "B27"],), "w": "B27", "p": (["I6", "I10", "B25"],),
             "b": (ramp("E", 20, 28, 3),), "y": "X12", "k": EDGE, "d": DARK},
    ),
    # Мародёр: драный бурый плащ с меховым воротом, шапка и красная повязка, лом.
    "marauder": dict(
        torso=["..tttttttt...", ".tttttttttt..", "ctttttttttcc.", "ccccccccccccc", "cccccwccccccc", ".ccccwcccccc.",
               ".bbbbybbbbbb.", ".ccccwcccccc.", "cccccwccccccc", "cc.ccc.cc.ccc"],
        head=[".....qqqq....", "...qqqqqqqq..", "..qqqqqqqqqq.", ".qqqqqqqqqqq.", ".QQQQQQQQQQQ.", ".QQQQQQQQQQQQ",
              ".kddddddddd..", ".kddddddddd..", ".rrrrrrrrrrr.", "rrrrrrrrrrrr.", "r.rrrrrrrrr..", "...rrrrrr...."],
        coat=ramp("B", 19, 38, 4), hood=ramp("B", 24, 40, 4), pants=ramp("E", 22, 30, 3),
        boots=ramp("U", 21, 30, 3), glove=ramp("U", 18, 28, 3),
        back="cape", weapon="crowbar",
        key={"q": (ramp("M", 14, 26, 4),), "Q": (ramp("M", 20, 28, 3),), "r": (ramp("K", 9, 17, 3),),
             "b": (ramp("E", 22, 30, 3),), "w": "B42", "y": "M8", "t": (["E5", "E9", "E15", "E21"],),
             "k": EDGE, "d": DARK},
    ),
    # Дезертир: каска с широким краем, бронежилет с подсумками, рация за спиной.
    "deserter": dict(
        torso=["...nnnnnnn...", ".ccvvvvvvvcc.", "ccvvvvvvvvvcc", "ccvvvvvvvvvcc", "ccvvvvvvvvvcc", ".cvpppvpppvc.",
               ".cvpppvpppvc.", ".bbbbbybbbbb.", ".ccccccccccc.", ".ccccc.ccccc."],
        head=["....ggggg....", "..ggggggggg..", ".ggggggggggg.", ".ggggggggggg.", ".GGGGGGGGGGGG", "ggggggggggggg",
              "..kdddddddd..", "..kdddddddd..", "..nnnnnnnnn..", "..nnnnnnnnn..", "..nnnnnnnn...", "...nnnnnn...."],
        coat=OLIVE, hood=OLIVE, pants=["I17", "I21", "I25"],
        boots=ramp("U", 22, 30, 3), glove=ramp("U", 20, 28, 3),
        back="radio", weapon="carbine",
        key={"g": (["N25", "N29", "N34", "N40"],), "G": (["N36", "N39", "N43"],), "n": (ramp("U", 15, 23, 3),),
             "v": (["M10", "M14", "M18", "M23"],), "p": (["N27", "N32", "N37"],), "b": (ramp("U", 24, 30, 3),),
             "y": "M6", "k": EDGE, "d": DARK},
    ),
    # Торговец Фрол: широкий тулуп с овчиной, фартук, кепка, густая рыжая борода.
    "trader": dict(
        torso=["..wwwwwwwww..", ".wwwwwwwwwww.", "ccwwaaaaawwcc", "ccaaaaaaaaacc", "ccaaaaaaaaacc", "ccaaPPPPPaacc",
               "ccaapppppaacc", ".caapppppaac.", ".caaaaaaaaac.", ".ccaaaaaaacc."],
        head=["....qqqqqq...", "..qqqqqqqqqq.", ".qqqqqqqqqqq.", ".qqqqqqqqqqqq", ".hQQQQQQQQQQQ", ".hkdddddddd..",
              ".hkdddddddd..", ".hrDDDDDDDff.", ".rrrrfffffrr.", ".rrrrrrrrrrr.", ".rrrrrrrrrrr.", "..rrrrrrrrr.."],
        coat=["E14", "E18", "E22", "E27"], hood=ramp("E", 10, 24, 4), pants=ramp("B", 32, 42, 3),
        boots=ramp("E", 23, 31, 3), glove=SKIN, beard=["rrrrrrr", ".rrrrr.", "..rrr.."],
        back=None, weapon="shotgun",
        key={"q": (["A20", "A21", "A22", "A23"],), "Q": "A24", "f": (["E4", "E8", "E13"],), "D": (FACE_DIM,),
             "r": (["L15", "L17", "L18", "E19"],), "h": (["E17", "E20", "E23"],),
             "a": (["B5", "B9", "B14", "B20"],), "p": (["B11", "B14", "B19"],), "P": "B25",
             "w": (["E1", "E3", "E7"],), "k": "E31", "d": DARK},
    ),
    # Медик Вера: белый халат и шапочка с крестом, каштановое каре, бирюзовая маска, сумка.
    "medic": dict(
        torso=["..cccwwwcc...", ".ccccctcccc..", "cccccctcccccc", "ccccccxcccccc", "ccccccxccaccc", ".cccccxcaaac.",
               ".ttttttttttt.", ".cccccxccccc.", ".cccccxccccc.", "ccccccxcccccc", "ccccccxcccccc", "cccccc.cccccc"],
        head=["....cccccc...", "..cccccaccc..", ".cccccaaaccc.", ".ccccccacccc.", ".hhhhhhhhhhh.", "hhhhhhhhhhhh.",
              "hhhhkddddddh.", "hhhhkddddddh.", "hhhhwwwwwwww.", "hhhhwwwwwwww.", ".hhhwwwwwww..", ".hhh.wwwww..."],
        coat=WHITE, hood=WHITE, pants=ramp("A", 21, 24, 3),
        boots=ramp("E", 21, 29, 3), glove=ramp("A", 19, 22, 3),
        back="bag", weapon="syringe",
        key={"h": (["E18", "E21", "E24", "E28"],), "w": (["A19", "A20", "A21"],), "t": (ramp("A", 20, 22, 3),),
             "x": "U11", "a": "N23", "k": "E31", "d": DARK},
    ),
    # Проводник Осип: широкополая шляпа, долгополый плащ, седая борода, посох с фонарём.
    "guide": dict(
        torso=["...cccccc....", ".cccccccccc..", "cccccccccccc.", "ccccccncccccc", "ccccccncccccc", "ccccccncccccc",
               ".bbbbbbbbbbb.", ".cccccnccccc.", "ccccccncccccc", "ccccccncccccc", "ccccccncccccc", "ccccccncccccc"],
        head=["....qqqqq.....", "...qqqqqqqq...", "...qqqqqqqq...", "...tttttttt...", ".qqqqqqqqqqqq.", "qqqqqqqqqqqqqq",
              "...kdddddddd..", "...kdddddddd..", "...rDDDDDDDf..", "...rrrrrrrrr..", "...rrrrrrrrr..", "....rrrrrrr..."],
        coat=DENIM, hood=DENIM, pants=["M25", "M28", "M30"],
        boots=ramp("E", 22, 31, 3), glove=SKIN, headx=-1, beard=["rrrrrr", ".rrrrr", "..rrr.", "...r.."],
        back=None, weapon="staff",
        key={"q": (["E15", "E18", "E22", "E27"],), "t": (ramp("K", 10, 15, 3),), "r": (["M1", "M3", "M6", "M9"],),
             "f": (["E8", "E12", "E16"],), "D": (FACE_DIM,), "n": "L31", "b": (ramp("E", 19, 27, 3),),
             "k": "E31", "d": DARK},
    ),
}

# Поза: b — смещение тела, lean — наклон, n/f — ступни (ближняя, дальняя),
# hn/hf — кисти рук, w — оружие (x, y, угол в градусах, вниз положительный).
STAND = dict(b=(0, 0), lean=0, n=(12, 30), f=(17, 30), hn=(15, 19), hf=(20, 20), w=(17, 19, 27))


def pose(**kw):
    p = dict(STAND)
    p.update(kw)
    return p


def rot(x, y, ang, u, v):
    a = math.radians(ang)
    return x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)


def draw_weapon(f, kind, x, y, ang):
    def seg(u0, v0, u1, v1, t, colors):
        f.add(m_line(S, S, *rot(x, y, ang, u0, v0), *rot(x, y, ang, u1, v1), t), colors)

    if kind == "rifle":
        seg(-6, 1, -2, 0, 2.6, WOOD)
        seg(-2, 0, 4, 0, 2.2, GUN)
        seg(4, 0, 11, 0, 1, STEEL)
        seg(3, 1, 7, 1, 1, WOOD)
    elif kind == "carbine":
        seg(-6, 1, -2, 0, 2.2, GUN)
        seg(-2, 0, 5, 0, 2.6, GUN)
        seg(5, 0, 11, 0, 1, STEEL)
        seg(1, 1, 2, 4, 1.8, STEEL)
    elif kind == "shotgun":
        seg(-5, 1, -1, 0, 2.6, WOOD)
        seg(-1, 0, 9, 0, 2.0, STEEL)
    elif kind == "crowbar":
        seg(-3, 0, 10, 0, 1.6, ramp("K", 10, 17, 3))
        seg(10, 0, 11, 2, 1.6, STEEL)
    elif kind == "syringe":
        seg(0, 0, 4, 0, 2.2, ramp("A", 17, 20, 3))
        seg(4, 0, 7, 0, 1, STEEL)
    elif kind == "staff":
        seg(-11, 0, 13, 0, 1.4, WOOD)
        lx, ly = rot(x, y, ang, 13, 0)
        lx, ly = int(round(lx)), int(round(ly))
        f.dots([(lx + 1, ly), (lx + 2, ly)], "E22")
        f.stamp([".m.", "LLL", "LlL", ".m."], lx + 1, ly + 1, {"m": "M18", "L": "L4", "l": "L9"})


def draw_leg(f, hip, foot, lift_knee, pants, boots, dark):
    ax, ay = foot[0], foot[1] - 2
    kx = (hip[0] + ax) / 2 + 1 + lift_knee
    ky = (hip[1] + ay) / 2
    f.add(m_path(S, S, [hip, (kx, ky), (ax, ay)], 4.0, 3.0), pants, bias=dark)
    x, y = int(round(ax)) - 2, foot[1]
    f.stamp(["ooo..", "oooo.", "ooooo"], x, y - 2, {"o": (boots, dark)})


def draw_back(f, kind, x, y, lean):
    x += int(round(lean * 0.6))
    if kind == "pack":
        f.stamp([".ppppp", "pppppp", "pppppp", "pppppp", "pppppp", "pppppp", "pppppp", ".ppppp"], x - 5, y,
                {"p": (ramp("N", 23, 41, 5),)})
        f.stamp(["rrrrrr", "rrrrrr", "rrrrrr"], x - 5, y - 3, {"r": (ramp("E", 6, 20, 4),)})
        f.stamp(["qqq", "qqq"], x - 5, y + 4, {"q": (ramp("N", 19, 34, 3),)})
    elif kind == "cape":
        f.stamp(["..ppp", ".pppp", ".pppp", "ppppp", "ppppp", "ppppp", "pp.pp", "p..p."], x - 2, y + 1,
                {"p": (ramp("B", 22, 42, 4),)})
    elif kind == "radio":
        f.stamp(["a....", "a....", "a....", "a....", ".pppp", "ppppp", "ppppp", "ppppp", ".pppp"], x - 3, y - 4,
                {"a": "M10", "p": (ramp("N", 28, 43, 4),)})


def draw_human(spec, p):
    f = Figure(S, S)
    bx, by = p["b"]
    lean = p["lean"]
    hip_y = 21 + by
    draw_leg(f, (17 + bx, hip_y), p["f"], p.get("kf", 0), spec["pants"], spec["boots"], 1.2)
    # дальняя рука
    shoulder = (19 + bx + lean, 14 + by)
    if p.get("hf"):
        hx, hy = p["hf"][0] + bx, p["hf"][1] + by
        ex, ey = (shoulder[0] + hx) / 2 + 0.5, (shoulder[1] + hy) / 2 + 1
        f.add(m_path(S, S, [shoulder, (ex, ey), (hx, hy)], 3.0, 2.4), spec["coat"], bias=1.2)
    draw_leg(f, (13 + bx, hip_y), p["n"], p.get("kn", 0), spec["pants"], spec["boots"], 0)
    draw_back(f, spec["back"], 9 + bx, 13 + by, lean)
    if spec["back"] == "bag":
        f.stamp(["..g...", "ggggggg", "gggxggg", "ggxxxgg", "gggxggg", "ggggggg"], 3 + bx, 18 + by,
                {"g": (ramp("U", 2, 13, 4),), "x": "N21"})
    key = dict(spec["key"])
    key["c"] = (spec["coat"],)
    key.setdefault("h", (spec["hood"],))
    f.stamp(spec["torso"], 9 + bx, 12 + by, key, lean, whole=True)
    hx, hy = p.get("head", (0, 0))
    headx = 10 + bx + lean + hx + spec.get("headx", 0)
    if spec.get("beard"):
        f.stamp(spec["beard"], headx + 3, 13 + by + hy, key, whole=True)
    f.stamp(spec["head"], headx, 1 + by + hy, key, whole=True)
    if p.get("w"):
        wx, wy, ang = p["w"]
        draw_weapon(f, spec["weapon"], wx + bx, wy + by, ang)
    if p.get("hn"):
        shoulder = (12 + bx + lean, 14 + by)
        hx, hy = p["hn"][0] + bx, p["hn"][1] + by
        ex, ey = (shoulder[0] + hx) / 2 - 1, (shoulder[1] + hy) / 2 + 1
        f.add(m_path(S, S, [shoulder, (ex, ey), (hx, hy)], 3.6, 2.6), spec["coat"], bias=-0.4)
        f.add(m_ellipse(S, S, hx, hy, 1.2, 1.2), spec["glove"])
    if p.get("flash"):
        fx, fy = p["flash"]
        f.dots([(fx, fy), (fx + 1, fy), (fx + 1, fy - 1), (fx + 1, fy + 1), (fx + 2, fy)], "L2")
        f.dots([(fx + 3, fy), (fx + 2, fy - 1), (fx + 2, fy + 1), (fx + 1, fy - 2), (fx + 1, fy + 2)], "L10")
    if p.get("arc"):
        # след от удара: серп перед персонажем
        outer = m_ellipse(S, S, 17, 14, 13, 12) & ~m_ellipse(S, S, 15, 15, 12.5, 11.5)
        front = m_poly(S, S, [(17, 14), (22, 0), (32, 0), (32, 20)])
        f.fixed_mask(outer & front, "U3")
    return f


# --- анимации -----------------------------------------------------------

def rest(weapon):
    """Стойка покоя зависит от того, что в руках."""
    if weapon == "crowbar":
        return dict(hn=(12, 21), hf=(22, 20), w=(22, 20, -72))
    if weapon == "syringe":
        return dict(hn=(13, 21), hf=(20, 21), w=None)
    if weapon == "staff":
        return dict(hn=(12, 21), hf=(22, 18), w=(22, 18, -90))
    if weapon == "shotgun":
        return dict(hn=(15, 20), hf=(20, 20), w=None)
    return {}


def anim_idle(weapon):
    r = rest(weapon)
    out = []
    for dy in (0, 0, 1, 1):
        q = dict(r)
        out.append(pose(b=(0, dy), **q))
    out[1]["head"] = (0, 0)
    out[2]["head"] = (0, 0)
    out[3]["head"] = (0, -1)
    return out


def anim_walk(weapon):
    dxs, lifts = [4, 2, -1, -4, -2, 2], [0, 0, 0, 0, 2, 3]
    out = []
    for i in range(6):
        j = (i + 3) % 6
        r = rest(weapon)
        sway = [-1, 0, 1, 1, 0, -1][i]
        base = pose(**r)
        hn, hf, w = base["hn"], base["hf"], base["w"]
        if weapon in ("syringe", "shotgun"):
            hn, hf = (hn[0] + sway * 2, hn[1]), (hf[0] - sway * 2, hf[1])
        out.append(pose(b=(0, [1, 0, 0, 1, 0, 0][i]), lean=1,
                        n=(14 + dxs[i], 30 - lifts[i]), f=(15 + dxs[j], 30 - lifts[j]),
                        kn=1 if lifts[i] else 0, kf=1 if lifts[j] else 0,
                        hn=hn, hf=hf, w=w))
    return out


def anim_attack(weapon):
    if weapon in ("rifle", "carbine", "shotgun"):
        wide = dict(n=(10, 30), f=(18, 30))
        return [
            pose(hn=(15, 16), hf=(20, 16), w=(17, 15, 0), lean=1, **wide),
            pose(hn=(14, 16), hf=(19, 16), w=(16, 15, 0), flash=(28, 15), b=(-1, 0), lean=0, **wide),
            pose(hn=(13, 15), hf=(18, 14), w=(15, 14, -27), b=(-1, 0), lean=-1, head=(0, 0), **wide),
            pose(hn=(15, 17), hf=(20, 17), w=(17, 16, 0), lean=0, **wide),
        ]
    if weapon in ("crowbar", "staff"):
        return [
            pose(hn=(8, 11), hf=(12, 9), w=(9, 9, -117) if weapon == "crowbar" else (14, 14, -117), lean=-2,
                 n=(10, 30), f=(17, 30)),
            pose(hn=(17, 12), hf=(20, 13), w=(18, 12, -30), lean=1, n=(10, 30), f=(20, 30), arc=True),
            pose(hn=(18, 18), hf=(21, 18), w=(18, 18, 27), lean=2, b=(1, 1), n=(10, 30), f=(21, 30)),
            pose(hn=(15, 20), hf=(20, 20), w=(15, 20, -27), lean=1, n=(11, 30), f=(19, 30)),
        ]
    return [
        pose(hn=(9, 18), hf=(20, 19), w=(9, 17, 0), lean=-1, n=(11, 30), f=(17, 30)),
        pose(hn=(20, 16), hf=(18, 20), w=(21, 16, 0), lean=2, n=(9, 30), f=(19, 30)),
        pose(hn=(18, 17), hf=(18, 20), w=(19, 17, 0), lean=1, n=(10, 30), f=(18, 30)),
    ]


def anim_hurt(weapon):
    r = rest(weapon)
    w = r.get("w", STAND["w"])
    back = dict(hn=(17, 15), hf=(22, 16), lean=-2, b=(-1, 0), n=(12, 30), f=(18, 30), head=(-1, 1))
    if w:
        back["w"] = (18, 16, -27) if weapon != "staff" else (22, 18, -90)
    else:
        back["w"] = None
    return [pose(tint="L1", **back), pose(**back), pose(**{**r, "lean": -1})]


def anim_death(weapon):
    r = rest(weapon)
    return [
        pose(hn=(17, 15), hf=(22, 15), w=None, lean=-2, b=(-1, 0), n=(12, 30), f=(18, 30), head=(-1, 0)),
        pose(hn=(16, 22), hf=(21, 22), w=None, lean=0, b=(0, 4), n=(9, 30), f=(17, 30), kn=4, kf=4, head=(1, 1)),
        pose(hn=(18, 24), hf=(23, 23), w=None, lean=3, b=(0, 6), n=(8, 30), f=(14, 30), kn=5, kf=5, head=(1, 2)),
        pose(hn=(20, 19), hf=(22, 17), w=None, lie=True, drop=9, n=(12, 30), f=(17, 30)),
        pose(hn=(18, 20), hf=(21, 18), w=None, lie=True, drop=11, n=(12, 30), f=(16, 30)),
    ]


ANIMS = dict(idle=anim_idle, walk=anim_walk, attack=anim_attack, hurt=anim_hurt, death=anim_death)
FACING_LEFT = {"marauder", "deserter"}


def frames(name, anim):
    spec = SPEC[name]
    flip = name in FACING_LEFT
    out = []
    for p in ANIMS[anim](spec["weapon"]):
        fig = draw_human(spec, p)
        lie = p.get("lie", False)
        cv = fig.render(flip=flip, lie=lie, tint=p.get("tint"))
        if lie:
            solid = np.argwhere(cv.a >= 0)
            low = solid[:, 0].max()
            from px import NONE, shift
            cv.a = shift(cv.a, 0, S - 1 - low, NONE)
        out.append(cv)
    return out


def build():
    for name in SPEC:
        for anim in ANIMS:
            fr = frames(name, anim)
            strip(fr).save(f"assets/characters/{name}_{anim}.png")


if __name__ == "__main__":
    build()
