"""Bumpers, radiator grille with star, lamps, badges, number plate beds."""
import numpy as np, shapely
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
from .surface import *
from .charts import *
from .meshkit import *
from .body import *

# ------------------------------------------------------------------------------------------------ bumpers
FP = curve([(0, 0), (3, 100), (8, 200), (13, 290), (23, 400), (38, 500), (57, 600), (75, 680), (90, 718), (110, 747), (140, 769), (185, 788), (245, 805), (330, 823), (420, 838), (470, 846)], 56)
RP = curve([(0, 0), (.5, 100), (2, 200), (5, 300), (10, 400), (18, 500), (31, 600), (43, 660), (58, 700), (78, 730), (110, 753), (152, 770), (215, 783), (310, 797)], 52)
arch_x = lambda z, line: float(np.interp(z, *(line[np.argsort(line[:, 1])][:, ::-1].T)))
_af = ARCH_FS[ARCH_FS[:, 0] < 700]


def frow(dx, dy, z, xe=None):
    """One horizontal contour of the front bumper; dx = set-back at the nose, dy = side set-back."""
    xe = arch_x(z, _af) - 7 if xe is None else xe
    k = (xe - dx) / 470
    return np.c_[dx + FP[:, 0] * k, FP[:, 1] * (1 + dy / 846), np.full(len(FP), z)]


def rrow(dx, dy, z, xe):
    k = (4740 - xe - dx) / 310
    return np.c_[4740 - dx - RP[:, 0] * k, RP[:, 1] * (1 + dy / 797), np.full(len(RP), z)]


def full(R):
    return np.array([np.r_[r[::-1], r[1:] * [1, -1, 1]] for r in R])


def capends(name, mat, R):
    """Close the bumper ends towards the wheel arch."""
    for s, e in (('L', 0), ('R', -1)):
        E = np.array([r[e] for r in R])
        inn = E - np.c_[0 * E[:, 0], np.sign(E[:, 1]) * 70, 0 * E[:, 0]]
        loft(name + 'End' + s, mat, [E, inn], flip=(e == 0))


def bumpers():
    Z = lambda rows: full([frow(*r) for r in rows])
    top_ = Z([(75, -44, 534, 503), (40, -20, 534, 503), (20, -7, 531, 503), (9, -2, 524, 502), (6, -1, 514, 501), (7, -1, 505, 499), (14, -7, 502, 498)])
    loft('BumperFrontTop', 'cladding', top_, flip=True)
    band = Z([(12, -7, 503, 498), (3, 1, 501, 498), (1, 3, 494, 497), (0, 4, 480, 494), (0, 4, 452, 487), (1, 4, 437, 483), (4, 2, 434, 482), (4, 2, 431, 481), (1, 4, 428, 480), (2, 3, 412, 475), (4, 0, 400, 471), (11, -6, 393, 469), (24, -16, 391, 469)])
    loft('BumperFrontBand', 'rubber', band, flip=True)
    capends('BumperFrontBand', 'rubber', band[1:-1])
    capends('BumperFrontTop', 'cladding', top_[1:])
    # painted apron with the air intake
    rows = [(20, -12, 392), (23, -14, 376), (30, -20, 358), (52, -34, 335), (82, -46, 310), (106, -56, 291), (126, -64, 276), (138, -70, 262), (147, -75, 246), (158, -84, 236), (176, -98, 232)]
    zz = np.array([r[2] for r in rows][::-1], float)
    fdx, fdy = PchipInterpolator(zz, [r[0] for r in rows][::-1]), PchipInterpolator(zz, [r[1] for r in rows][::-1])
    gx = PchipInterpolator(FP[:, 1], FP[:, 0])
    ax = np.vectorize(lambda z: arch_x(z, _af) - 7)
    zt = np.linspace(225, 400, 60); at = ax(zt)

    def f_apron(x, y, z):
        zc = np.clip(z, 233, 391)
        dx = fdx(zc)
        ay = np.abs(y) / (1 + fdy(zc) / 846)
        g = gx(np.minimum(ay, 846)) + np.maximum(ay - 846, 0) * 9
        return dx + g * (np.interp(zc, zt, at) - dx) / 470 - x

    def line(z):
        dx, xe = float(fdx(z)), float(np.interp(z, zt, at)); k = (xe - dx) / 470
        Q_ = np.c_[dx + FP[:, 0] * k, FP[:, 1] * (1 + float(fdy(z)) / 846), np.full(len(FP), z)]
        return Q_
    a, b = line(390), line(238)
    ends = np.array([line(z)[-1] for z in np.linspace(388, 240, 9)])
    half = np.r_[a, ends, b[::-1]]
    m = lambda H: np.r_[H, (H * [1, -1, 1])[::-1]]
    outer = m(half)
    ops = [(0, 374), (300, 374), (596, 374), (560, 338), (532, 306), (300, 306), (0, 306)]
    fr = PlaneX(-1, 1000, 0, 1100)
    op = onto(fr, f_apron, rounded(dens(np.array(ops, float), 60, closed=False), 0))
    ch2 = _Front()
    panel('Apron', 'cladding', f_apron, ch2, [ch2.inv(outer), ch2.inv(m(op))], gap=0, r=5, depth=22, h=26, ds=20)
    for i, z in enumerate((361, 348, 335, 322)):              # intake slats
        w = np.interp(z, [306, 374], [532, 596]) - 4
        y = np.linspace(-w, w, 44)
        p = onto(fr, f_apron, np.c_[y, 0 * y + z])
        sweep(f'IntakeSlat{i}', 'plastic', p + [20, 0, 0], rrect(4, 22, 1.5, 2), up=(-1, 0, 0))
    y = np.linspace(-600, 600, 30)
    q = onto(fr, f_apron, np.c_[y, 0 * y + 340]) + [48, 0, 0]
    loft('IntakeBack', 'black', [q + [0, 0, 45], q - [0, 0, 45]])
    # bright strip on top of the rubber band, meets the strip on the body side
    t = full([frow(1, 2, 503.5, 498)])[0]
    n = np.gradient(t, axis=0); n = np.c_[n[:, 1], -n[:, 0], 0 * n[:, 0]]; n[:, 0] = -np.abs(n[:, 0]); n[:, 1] = np.abs(n[:, 1]) * np.sign(t[:, 1])
    sweep('BumperFrontTrim', 'chrome', t, [(-3.6, -4), (3.6, -4), (3.6, 1.6), (0, 3.4), (-3.6, 1.6)], normals=n)
    plate_bed('PlateFront', -1, 449, 0)

    # rear
    R = lambda rows: full([rrow(*r) for r in rows])
    top_ = R([(92, -60, 574, 4451), (44, -22, 573, 4451), (22, -7, 569, 4450), (12, -2, 562, 4450), (9, 0, 553, 4449), (16, -7, 547, 4448)])
    loft('BumperRearTop', 'cladding', top_)
    band = R([(14, -7, 548, 4448), (5, 0, 546, 4448), (1, 3, 538, 4447), (0, 5, 520, 4444), (0, 5, 466, 4434), (3, 2, 462, 4434), (3, 2, 459, 4433), (1, 4, 455, 4432), (4, 2, 432, 4428), (10, -3, 415, 4426), (20, -10, 406, 4425), (32, -18, 404, 4425)])
    loft('BumperRearBand', 'rubber', band)
    ap = R([(28, -14, 405, 4425), (32, -17, 396, 4424), (44, -24, 378, 4422), (62, -34, 356, 4420), (84, -46, 336, 4419), (100, -55, 325, 4419), (116, -64, 319, 4419), (170, -90, 319, 4419)])
    dz = -26 * sstep(520, 780, np.abs(ap[..., 1])) * np.linspace(0, 1, len(ap))[:, None]
    ap[..., 2] += dz
    loft('RearApron', 'cladding', ap)
    for nm, mt, B in (('BumperRearTop', 'cladding', top_[1:]), ('BumperRearBand', 'rubber', band[1:-1]), ('RearApron', 'cladding', ap)):
        for s, e in (('L', 0), ('R', -1)):
            E = B[:, e]; loft(nm + 'End' + s, mt, [E, E - np.c_[0 * E[:, 0], np.sign(E[:, 1]) * 60, 0 * E[:, 0]]], flip=(e == -1))
    t = full([rrow(3, 2, 548.5, 4448)])[0]
    n = np.gradient(t, axis=0); n = np.c_[np.abs(n[:, 1]), np.abs(n[:, 0]) * np.sign(t[:, 1]), 0 * n[:, 0]]
    sweep('BumperRearTrim', 'chrome', t, [(-3.6, -4), (3.6, -4), (3.6, 1.6), (0, 3.4), (-3.6, 1.6)], normals=n)


class _Front:
    """Front apron: angle around a vertical axis against height."""
    lo, hi = 20, 1500

    def rays(s, uv):
        a = uv[:, 0] / 700.
        return np.c_[0 * a + 760, 0 * a, uv[:, 1]], np.c_[-np.cos(a), np.sin(a), 0 * a]

    def inv(s, P): return np.c_[np.arctan2(P[:, 1], 760 - P[:, 0]) * 700., P[:, 2]]


def plate_bed(name, sgn, z, x0):
    """Euro plate carrier 520 x 112 in front, on the bumper band."""
    x = 4740 if sgn > 0 else 0
    poly = Polygon(rrect(536, 104, 8, 4))
    solid(name, 'plate', poly, 9, (x - sgn * 9, 0, z), (0, 1, 0), (0, 0, 1), (sgn, 0, 0), bevel=2.5)
    ring = Polygon(rrect(522, 92, 5, 4)).difference(Polygon(rrect(514, 84, 4, 4)))
    solid(name + 'Frame', 'alloy', ring, 1.6, (x - sgn * .1, 0, z), (0, 1, 0), (0, 0, 1), (sgn, 0, 0))


# ------------------------------------------------------------------------------------------------- grille
_gx = PchipInterpolator([480, 535, 560, 600, 650, 700, 750, 800, 850, 900], [42, 45, 47.5, 54, 66.5, 81, 98, 118, 140, 163])
_gp = lambda y: 38 * (np.abs(y) / 340) ** 2


def f_grille(x, y, z):
    fr = (_gx(np.clip(z, 480, 900)) + _gp(y) - x) / 1.09
    tp = z - (839 + .045 * (x - 170) - 29 * (np.abs(y) / 325) ** 2.2)
    return smax(fr, tp, 44)


GR_OUT = np.array([(334, 536), (339, 552), (346, 610), (351, 700), (352, 772)], float)
GR_IN = [(0, 776), (150, 774.5), (290, 769), (311, 764), (318, 748), (317, 690), (312, 612), (306, 570), (296, 557), (150, 556), (0, 556)]


def grille():
    ch = CylY(420, 400, 420)
    fv = lambda p: onto(FRONTV, f_grille, p)
    half = np.r_[fv([(0, 536), (170, 536)]), fv(GR_OUT), T(f_grille, [(196, 351), (207, 340), (207, 200), (207, 0)])]
    M = np.r_[half, (half[1:-1] * [1, -1, 1])[::-1]]
    inn = rounded(np.array(GR_IN, float), [0, 0, 0, 14, 10, 0, 0, 8, 8, 0, 0], 5)
    inn = fv(dens(inn, 18, closed=False))
    I = np.r_[inn, (inn[1:-1] * [1, -1, 1])[::-1]]
    panel('GrilleShell', 'chrome', f_grille, ch, [ch.inv(M), ch.inv(I)], gap=0, r=5, depth=34, h=16, ds=12)
    e = fv(dens(GR_OUT, 16, closed=False))
    e = np.r_[e, T(f_grille, [(172, 352.5), (196, 352)])]
    loft('GrilleShellSide', 'chrome', [e + [3.5, -1.2, 0], e * [0, 1, 1] + [212, -1.2, 0]], mirror=True)
    hw = lambda z: np.interp(z, [556, 570, 612, 690, 748, 776], [296, 306, 312, 317, 318, 311]) - 1

    def bar(name, mat, z, back, prof, y1=None):
        w = y1 or hw(z)
        y = np.linspace(-w, w, 27)
        P = np.c_[_gx(z) + _gp(y) + back, y, 0 * y + z]
        sweep(name, mat, P, prof, up=(-1, 0, .42))
    main = [(-5.5, -14), (5.5, -14), (5.5, -1), (3.2, 2.5), (-3.2, 2.5), (-5.5, -1)]
    for i, z in enumerate((612, 666, 719)):
        bar(f'GrilleBar{i + 1}', 'chrome', z, 7, main)
    n = 0
    for a, b in ((556, 612), (612, 666), (666, 719), (719, 773)):        # black slats between the bright bars
        for k in (1, 2, 3):
            z = a + (b - a) * k / 4
            bar(f'GrilleSlat{n}', 'plastic', z, 19, [(-2, -16), (2, -16), (2, 0), (0, 2), (-2, 0)]); n += 1
    z = np.linspace(556.5, 775, 14)
    P = np.c_[_gx(z) + 1, 0 * z, z]
    sweep('GrilleCentreBar', 'chrome', P, [(-7, -22), (7, -22), (7, -2), (4.5, 1.6), (-4.5, 1.6), (-7, -2)], up=(-1, 0, .4))
    V, F, k = [], [], 0                                                    # fine vertical fins behind
    for y in np.arange(-308, 309, 11):
        if abs(y) < 9: continue
        zz = np.linspace(558, 768 if abs(y) < 296 else 757, 9)
        zz = zz[np.abs(y) <= np.interp(zz, [556, 570, 612, 690, 748, 776], [296, 306, 312, 317, 318, 311])]
        x = _gx(zz) + _gp(y) + 28
        for s in (-.9, .9):
            V += [np.c_[x, 0 * x + y + s, zz], np.c_[x + 20, 0 * x + y + s, zz]]
        m = len(zz)
        a, b, c, d = k, k + m, k + 2 * m, k + 3 * m
        for i in range(m - 1):
            F += [(a + i, a + i + 1, b + i + 1, b + i), (c + i, d + i, d + i + 1, c + i + 1), (a + i, c + i, c + i + 1, a + i + 1)]
        k += 4 * m
    add('GrilleFins', 'plastic', np.concatenate(V), F, smooth=10., turn=True)
    y = np.linspace(-330, 330, 13)
    rows = [np.c_[_gx(zv) + _gp(y) + 62, y, 0 * y + zv] for zv in (540, 600, 660, 720, 790)]
    loft('GrilleBack', 'black', rows, flip=True)
    # round badge on the shell
    p = onto(ch, f_grille, ch.inv(np.array([[140., 0, 812]])))[0]; g = grad(f_grille, p[None])[0]
    ey = np.cross(np.cross(g, [0, 0, 1.]), g); ex = np.array([0, 1., 0])
    V, F = extrude(shapely.Point(0, 0).buffer(19, 20), 3.4, 1.2, 2)
    add('GrilleBadge', 'chrome', frame(V, p - g, ex, ey, g), F if np.dot(np.cross(ex, ey), g) > 0 else [f[::-1] for f in F])
    solid('GrilleBadgeField', 'plastic', shapely.Point(0, 0).buffer(15.5, 20), .5, p + g * 2.35, ex, ey, g)
    star('GrilleBadgeStar', 'chrome', 14.5, 1.6, p + g * 2.8, ex, ey, g)
    # standing star
    c = np.array([181, 0, 889.]); up = np.array([.22, 0, 1.]); up /= np.linalg.norm(up); nf = np.array([-up[2], 0, up[0]])
    torus('HoodStarRing', 'chrome', 34, 2.7, c, ex, up, n=72, m=12, group='hood')
    star('HoodStar', 'chrome', 34, 4.2, c, ex, up, nf, k=.15, two=True, group='hood')
    b = np.array([168.5, 0, 836.])
    R = np.c_[np.cross(up, ex), ex, up]
    V, F = lathe([(0, 24), (3.2, 23), (3.4, 14), (6, 11), (11, 8.5), (14.5, 5), (15.5, 0), (15.5, -8)], 28, 'z')
    add('HoodStarBase', 'chrome', V @ R.T + b, F, group='hood', turn=True)


# ------------------------------------------------------------------------------------------------- lamps
def lamps(O):
    p = f_paint
    fs = Q['seg']
    # --- headlamps: two reflector chambers behind ribbed glass
    main = np.array([(484, 581), (680, 581), (680, 765), (484, 765)], float)
    inner = np.array([(354, 581), (477, 581), (477, 765), (361, 765)], float)
    for nm, L in (('Main', main), ('Inner', inner)):
        L = rounded(L, 7, 4)
        panel('HeadlampGlass' + nm, 'lens', p, FRONTV, [L], gap=.5, r=2.5, depth=6, offset=-2, h=22, ds=14, mirror=True, group='lamps')
        y0, y1 = L[:, 0].min(), L[:, 0].max()
        n = int((y1 - y0 - 10) / 12.5)
        for i, y in enumerate(np.linspace(y0 + 12, y1 - 9, n)):            # moulded flutes on the glass
            zl = 588 if y > 372 else 640
            P = Fv(p, dens([(y, zl), (y, 759)], 45, False)); g = grad(p, P)
            sweep(f'Flute{nm}{i}', 'lens', P - g * 2, [(-4.2, -.3), (4.2, -.3), (2.6, .9), (0, 1.35), (-2.6, .9)], normals=g, mirror=True, group='lamps')
    ring = [off_(O['head'], 1.0), rounded(inner, 7, 4), rounded(main, 7, 4)]
    panel('HeadlampBezel', 'seal', p, FRONTV, ring, gap=0, r=1.6, depth=12, offset=-2.5, h=0, ds=24, mirror=True, group='lamps')
    fx = lambda y, z: onto(FRONTV, p, [(y, z)])[0, 0]
    for nm, cy, cz, r, y0, y1 in (('Main', 583, 673, 84, 482, 682), ('Inner', 418, 673, 56, 352, 479)):
        # flat bright surround with a parabolic bowl
        poly = Polygon(rrect(y1 - y0, 188, 5, 3, ((y0 + y1) / 2, 673))).difference(shapely.Point(cy, cz).buffer(r, 24))
        V, F = extrude(poly, 1, 0, 0, 24)
        x = np.interp(V[:, 1], [577, 768], [0, 77]) + np.interp(V[:, 0], FP_y := np.linspace(350, 683, 8), [fx(q, 577) for q in FP_y]) + 30
        add('HeadlampSurround' + nm, 'reflector', np.c_[x, V[:, 0], V[:, 1]], F, group='lamps', mirror=True, smooth=40, turn=True)
        c = np.array([fx(cy, 577) + .405 * (cz - 577) + 30, cy, cz])
        t = np.linspace(1, 0, 14)
        V, F = lathe(np.c_[r * t, 62 * (1 - t ** 2)], int(48 * fs), 'x')
        # tilt the rim into the surround plane
        V[:, 0] += .405 * V[:, 2] * np.repeat([t], int(48 * fs), 0).ravel()
        add('HeadlampBowl' + nm, 'lamp_main_bowl' if nm == 'Main' else 'lamp_fog_bowl', V + c, F, group='lamps', mirror=True, smooth=60)
        V, F = lathe([(0, 4), (7, 6), (10.5, 12), (11, 40), (8, 60)], 20, 'x')
        add('HeadlampBulb' + nm, 'lamp_main_bulb' if nm == 'Main' else 'lamp_fog_bulb', V + c, F, group='lamps', mirror=True, turn=True)
        if nm == 'Main': add('SideLampBulb', 'lamp_side_bulb', V * [.62, .5, .5] + c + [14, 0, -42], F, group='lamps', mirror=True, turn=True)
        V, F = lathe([(0, 0), (10, 1.5), (14, 6), (14.5, 14)], 24, 'x')
        add('HeadlampCap' + nm, 'chrome', V + c - [4, 0, 0], F, group='lamps', mirror=True, turn=True)
    # housing walls
    H = O['head']; H = dens(H, 40)
    loft('HeadlampBox', 'black', [np.r_[H, H[:1]] + [d, 0, 0] for d in (4, 110)], flip=True, mirror=True, group='lamps')
    # --- indicators wrap round the corner, horizontal ribs
    ch = Capsule(620, 3400, 330, 640)
    I = ch.inv(O['ind'])
    ind = Polygon(I).buffer(0)
    panel('IndicatorBase', 'lamp_turn_@_front', p, ch, [off_uv(I, -3)], gap=1, r=3, depth=12, offset=-5.5, h=24, ds=16, mirror=True, group='lamps')
    hz = lambda z: ch.inv(np.r_[Fv(p, np.c_[np.linspace(600, 720, 9), np.full(9, z)]), S(p, np.c_[np.linspace(262, 420, 9), np.full(9, z)])])
    for i in range(6):                                                    # six lens ribs
        z0 = 577 + 191 / 6 * i
        lo, hi = hz(z0), hz(z0 + 191 / 6)
        g = ind.buffer(-4).intersection(Polygon(np.r_[lo, hi[::-1]]).buffer(0)).buffer(-1.2)
        g = max(g.geoms, key=lambda q: q.area) if hasattr(g, 'geoms') else g
        if g.area < 200: continue
        panel(f'IndicatorRib{i}', 'lamp_turn_@_front', p, ch, [np.array(g.simplify(.3).exterior.coords)[:-1]], gap=0, r=7, depth=3, offset=1.2, h=16, ds=11, mirror=True, group='lamps')
    panel('IndicatorBezel', 'seal', p, ch, [off_uv(I, 1.5), off_uv(I, -3.5)], gap=0, r=1.5, depth=14, offset=-4, h=0, ds=20, mirror=True, group='lamps')

    tail_lamps(O)


# Tail lamp of the cars built before the 1993 facelift. Heights of the seven lens bands, from the drawing (bottom to top);
# bands 1, 3 and 5 are recessed so that the raised ones between them keep the lens clean on the road.
TAIL_Z = (666.5, 688, 710.5, 733, 755, 776.5, 799, 819)
TAIL_HI, TAIL_LO = 4.2, -7.2
TAIL_SPLIT = 618.                                                         # joint between reversing lamp and indicator
TAIL_BLOCK = (-68., 27.)                                                  # bright brake lamp block, measured from that joint


def grid(name, mat, P, **kw):
    """Quads through a grid of points; quads that have collapsed are left out."""
    k, m = P.shape[:2]
    i = np.arange(k * m).reshape(k, m)
    q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    V = P.reshape(-1, 3)
    A = np.linalg.norm(np.cross(V[q[:, 2]] - V[q[:, 0]], V[q[:, 3]] - V[q[:, 1]]), axis=1) / 2
    F = []
    for f in q[A > .02]:
        f = [a for a, b in zip(f, np.roll(f, -1)) if np.linalg.norm(V[a] - V[b]) > 1e-3]
        if len(f) > 2: F.append(tuple(int(a) for a in f))
    V, _, F = compact(V, None, F)
    add(name, mat, V, F, **kw)


def tail_lamps(O):
    p, light = f_paint, bool(Q.get('light'))
    kw = dict(mirror=True, group='lamps')
    L = CAPT.inv(O['lamp_r'])
    inner = Polygon(off_uv(L, -5))
    # horizontal sections: rays from a point inside the wing, sorted by the arc length from the joint
    phi = np.radians(np.linspace(-27, 97, 125))

    def ray(z, a, d):
        z, a, d = (q.ravel() for q in np.broadcast_arrays(np.asarray(z, float), a, d))
        D = np.c_[np.cos(a), np.sin(a), 0 * a]
        return solve(lambda *q: p(*q) - d, np.c_[0 * a + 4480., 0 * a + 500., z], D, 20, 420)

    zt = np.linspace(TAIL_Z[0] - 1, TAIL_Z[-1] + 1, 32)
    table = []
    for P in ray(zt[:, None], phi[None], 0.).reshape(len(zt), len(phi), 3):
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        j = np.argmax(P[:, 1])
        s -= np.interp(TAIL_SPLIT, P[:j, 1], s[:j])
        uv = CAPT.inv(P); line = LineString(uv)
        cut = line.intersection(inner)
        cut = max(cut.geoms, key=lambda g: g.length) if hasattr(cut, 'geoms') else cut
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(uv, axis=0), axis=1))]
        table.append(np.r_[s, np.sort([np.interp(line.project(shapely.Point(cut.coords[i])), t, s) for i in (0, -1)])])
    table = np.array(table)

    def section(z):
        """Arc lengths of the rays at height z and the two ends of the lens."""
        i = np.clip(np.searchsorted(zt, z) - 1, 0, len(zt) - 2)
        w = (z - zt[i]) / (zt[i + 1] - zt[i])
        r = table[i] * (1 - w) + table[i + 1] * w
        return r[:-2], r[-2], r[-1]

    def points(z, s, d):
        """Grid of points: rows at heights z, arc lengths s, depths d."""
        a = np.array([np.interp(q, section(h)[0], phi) for h, q in zip(z, s)])
        return ray(np.asarray(z)[:, None], a, d).reshape(*a.shape, 3)

    hi, lo, deep = TAIL_HI, TAIL_LO, TAIL_LO - 7
    edge = [(0, deep), (.05, hi - 2.4), (.7, hi - .8), (2.2, hi)] if not light else [(0, deep), (.05, hi)]
    step = [(3, 0), (1.3, .5), (.35, 1.5), (0, 3.2)] if not light else [(0, 0)]     # rounding of the raised bands: inset, drop

    def lens(name, mat, k0, k1, s0=None, s1=None):
        """One moulding from band k0 to k1; s0/s1 = straight joint in place of the end of the lamp."""
        rows = []                                                         # height, depth from the bands, cap from the outer edge
        for k in range(k0, k1 + 1):
            z0, z1 = TAIL_Z[k], TAIL_Z[k + 1]
            if k % 2:
                rows += [(z0 + .8, lo, 99), (z1 - .8, lo, 99)]
                if k == k0: rows.insert(0, (z0, hi - 3.2, 99))
                if k == k1: rows.append((z1 - .05, lo, 99))
            else:
                up = [(z0 + i, hi - d, 99) for i, d in step[::-1]] if k else [(z0 + i, 99, d) for i, d in edge]
                dn = [(z1 - i, hi - d, 99) for i, d in step] if k < 6 else [(z1 - i, 99, d) for i, d in edge[::-1]]
                rows += up + dn
        flange = [(5.6, hi), (6.6, hi - .6), (7.4, hi - 3), (7.9, lo)] if not light else [(6, hi), (7, lo)]
        S_, D_ = [], []
        for z, dz, cap in rows:
            s, a, b = section(z)
            a, b = a if s0 is None else s0, b if s1 is None else s1
            ea = [(a + i, 99, d) for i, d in edge] + [(a + i, d, 99) for i, d in flange] if s0 is None else [(a, -99, 99)]
            eb = [(b - i, 99, d) for i, d in edge] + [(b - i, d, 99) for i, d in flange] if s1 is None else [(b, -99, 99)]
            n = max(2, int(np.ceil((section(TAIL_Z[k0])[2] - section(TAIL_Z[k0])[1]) * (1 if s0 is None and s1 is None else .5) / (60 if light else 14))))
            m = np.linspace(ea[-1][0], eb[-1][0], n + 1)[1:-1]
            c = np.array(ea + [(q, -99, 99) for q in m] + eb[::-1])
            dz = hi if dz == 99 else dz
            S_.append(c[:, 0]); D_.append(np.minimum(np.minimum(np.maximum(dz, np.where(c[:, 1] > 90, hi, c[:, 1])), c[:, 2]), cap))
        grid(name, mat, points([r[0] for r in rows], S_, np.array(D_)), smooth=40, **kw)

    lens('TailLensRed', 'lens_red', 0, 3)
    lens('TailLensAmber', 'lens_amber', 4, 6, s0=.5)
    lens('TailLensWhite', 'lens', 4, 6, s1=-.5)

    # fluted optics behind the smooth lens
    def optics(name, mat, k, s0, s1, pitch=5., depth=1.1, diamond=False):
        up = k % 2 == 0
        z = np.linspace(TAIL_Z[k] + 1, TAIL_Z[k + 1] - 1, 9 if diamond else 3)
        d = (hi if up else lo) - 3.4
        ins = 2.5 if up else 8.5
        a = min(section(q)[1] for q in z) if s0 is None else s0
        b = max(section(q)[2] for q in z) if s1 is None else s1
        n = max(1, int(round((b - a) / pitch)))
        if light: u = np.linspace(a, b, max(2, n // 9 + 1))
        else: u = np.linspace(a, b, 2 * n + 1)
        z = z[[0, -1]] if light else z
        S_, D_ = [], []
        for i, q in enumerate(z):
            _, l, r = section(q)
            S_.append(np.clip(u, l + ins if s0 is None else -999, r - ins if s1 is None else 999))
            D_.append(d - (0 * u if light else depth * ((np.arange(len(u)) + (i if diamond else 0)) % 2)))
        grid(name, mat, points(z, S_, np.array(D_)), smooth=25, **kw)

    for k in range(7):
        if k < 4:
            optics(f'TailOptic{k}Inner', 'lamp_tail_in_@', k, None, TAIL_BLOCK[0] - .6)
            optics(f'TailOptic{k}Brake', 'lamp_brake', k, *TAIL_BLOCK, pitch=5.2, depth=1.4, diamond=not light)
            optics(f'TailOptic{k}Outer', 'lamp_tail_out', k, TAIL_BLOCK[1] + .6, None)
        else:
            optics(f'TailOptic{k}White', 'lamp_reverse', k, None, -.8)
            optics(f'TailOptic{k}Amber', 'lamp_turn_@_rear', k, .8, None)

    # black frame round the lens and the back of the housing
    zz = np.linspace(TAIL_Z[0] - .4, TAIL_Z[-1] + .4, 16)
    ends = points(zz, [np.array(section(z)[1:]) + [-.4, .4] for z in zz], 0.)
    rim = [points([z], [np.linspace(*section(z)[1:], 40)[1:-1]], 0.)[0] for z in zz[[0, -1]]]
    hole = CAPT.inv(np.r_[ends[:, 0], rim[1], ends[::-1, 1], rim[0][::-1]])
    panel('TailLampFrame', 'trim_black', p, CAPT, [off_uv(L, -1), hole], gap=0, r=2.6, depth=14, offset=.8, h=0, ds=16, **kw)
    panel('TailLampBack', 'black', p, CAPT, [off_uv(L, -3)], gap=0, r=1, depth=4, offset=deep - 1, h=40, ds=30, **kw)


def off_(P, d):
    return np.array(Polygon(FRONTV.inv(P)).buffer(d, join_style=2).exterior.coords)[:-1]


def off_uv(L, d):
    g = Polygon(L).buffer(0).buffer(d, join_style=2, mitre_limit=2)
    g = max(g.geoms, key=lambda q: q.area) if hasattr(g, 'geoms') else g
    return np.array(g.exterior.coords)[:-1]


# ------------------------------------------------------------------------------------------------- badges
def glyphs(txt, h, w, s, gap):
    """Badge lettering built from strokes: h height, w width, s stroke."""
    a, b = s / 2, h - s / 2
    l, r = s / 2, w - s / 2
    c = min(w, h) * .30
    arc = lambda cx, cy, rx, ry, t0, t1, n=9: [(cx + rx * np.cos(np.radians(t)), cy + ry * np.sin(np.radians(t))) for t in np.linspace(t0, t1, n)]
    m = h / 2
    G = {
        'E': [[(r, b), (l, b), (l, a), (r, a)], [(l, m), (r - w * .1, m)]],
        '3': [arc(r - c, b - c, c, c, 90, -90)[:0] + [(l, b)] + arc(r - c, (b + m) / 2, c, (b - m) / 2, 90, -90) + [(l + w * .24, m)], [(r - c, m)] + arc(r - c, (a + m) / 2, c, (m - a) / 2, 90, -90) + [(l, a)]],
        '2': [[(l, b)] + arc(r - c, (b + m) / 2 + h * .02, c, (b - m) / 2 - h * .02, 90, -35) + [(l, a), (r, a)]],
        '0': [arc(r - c, b - c, c, c, 0, 90) + arc(l + c, b - c, c, c, 90, 180) + arc(l + c, a + c, c, c, 180, 270) + arc(r - c, a + c, c, c, 270, 360) + [(r, b - c)]],
        ' ': []}
    out, x = [], 0
    for ch in txt:
        if ch == ' ': x += w * .62; continue
        g = unary_union([LineString(q).buffer(s / 2, cap_style=2, join_style=1 if ch != 'E' else 2) for q in G[ch]])
        out.append(shapely.affinity.translate(g, x, 0)); x += w + gap
    return unary_union(out), x - gap


def badges():
    p = f_paint
    flat = lambda u0, z0: (lambda u, v: (u0 - u, z0 + v))                   # text runs to the right seen from behind
    g, w = glyphs('E 320', 34, 27, 6.6, 8)
    decal('BadgeE320', 'badge', g, 3.6, p, REARV, flat(516, 868), bevel=1.0, nb=2, grid=None, base=-.4, group='boot')
    c = Rv(p, [(0, 903)])[0]; n = grad(p, c[None])[0]
    ex, ey = np.array([0, 1., 0]), np.cross([0, 1., 0], n); ey = ey * np.sign(ey[2])
    torus('BootStarRing', 'badge', 45.5, 3.4, c + n * 3, ex, ey, n=80, m=12, squash=.8, group='boot')
    star('BootStar', 'badge', 45, 5.5, c + n * .3, ex, ey, n, k=.15, base=.6, group='boot')


def boot_details():
    p = f_paint
    y = np.linspace(-478, 478, 40)
    P = Rv(p, np.c_[y, 0 * y + 819]); n = grad(p, P)                          # grip strip above the plate
    sweep('BootGrip', 'plastic', P, [(-13, -3), (13, -3), (13, 8), (8, 13), (-9, 13), (-13, 9)], normals=n, group='boot')
    sweep('BootGripTrim', 'chrome', P + n * 13, [(-4, -2), (4, -2), (4, 1), (0, 2.2), (-4, 1)], normals=n, group='boot')
    # darker plate field between the lamps and plate frame, as drawn
    fld = rounded(np.array([(-396, 657), (396, 657), (468, 798), (-468, 798)], float), 6, 4)
    panel('PlateField', 'cladding', p, REARV, [fld], gap=0, r=1.5, depth=5, offset=1.6, h=40, ds=30, group='boot')
    ring = Polygon(rrect(536, 118, 7, 4)).difference(Polygon(rrect(522, 104, 5, 4)))
    mp = lambda u, v: (u, 728 + v)
    decal('PlateRear', 'plate', Polygon(rrect(530, 112, 6, 4)), 5, p, REARV, mp, bevel=1, base=1, grid=40, group='boot')
    decal('PlateRearFrame', 'chrome', ring, 8, p, REARV, mp, bevel=1.5, base=1, group='boot')
    # boot lock in the rear panel
    c = Rv(p, [(0, 612)])[0]
    V, F = lathe([(0, 3), (7, 3), (8, 1), (13, 1.5), (15.5, .5), (16, -4)], 32, 'x')
    add('BootLock', 'chrome', V + c, F)
