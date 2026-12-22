"""195/65 R15 tyres with the 13-slot covers of the drawing. Built in final (already warped) millimetres."""
import numpy as np
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from .meshkit import *
from . import meshkit as mk

RT, WT, RC = 312., 195., 197.
TRACK_F, TRACK_R = 1501 * KY, 1491 * KY


def tyre():
    n = max(32, int(168 * Q['seg']) // 4 * 4)
    prof = [(192, -78), (199, -86), (212, -92), (232, -96.5), (252, -97.5), (270, -95.5), (286, -90.5), (298, -84), (304.5, -78), (308, -70)]
    def groove(c, w=4.5, d=7): return [(None, c - w), (-d, c - w * .7), (-d, c + w * .7), (None, c + w)]
    crown = lambda y: RT - 4.2 * (abs(y) / 78) ** 2.6
    for c in (-46, -16, 16, 46):
        for a, y in groove(c) if not Q.get('light') else ((0, c),): prof.append((crown(y) + (a or 0), y))
    prof += [(r, -y) for r, y in prof[:10][::-1]]
    prof = np.array(prof, float)
    if Q.get('light'): prof = prof[[0, 2, 4, 7, 9, 10, 11, 12, 13, 14, 16, 19, 21, 23]]
    # raised rings on the sidewall
    V, F = lathe(prof[::-1], n, 'y')
    m = len(prof)
    r = np.hypot(V[:, 0], V[:, 2]); a = np.arange(len(V)) // m
    sh = (np.abs(V[:, 1]) > 50) & (r > 290) & (a % 4 == 0) & (not Q.get('light'))       # shoulder block notches
    k = np.where(sh, (r - 5.5) / r, 1)
    V[:, 0] *= k; V[:, 2] *= k
    return V, [f[::-1] for f in F]


def cover(ny):
    """Wheel cover; +y is outboard. ny: list collecting (name, mat, V, F, smooth)."""
    fs = Q['seg']; na = int(32 * fs)
    dome = lambda r: 13 * (1 - (np.minimum(r, 190) / 190) ** 2)
    def put(name, mat, poly, h, base, bevel, grid=None, smooth=32.):
        V, F = extrude(poly, h, bevel, 2, grid)
        r = np.hypot(V[:, 0], V[:, 1])
        ny.append((name, mat, np.c_[V[:, 0], base + dome(r) + V[:, 2], V[:, 1]], [f[::-1] for f in F], smooth))
    disc = Point(0, 0).buffer(181, na)
    slots = []
    for i in range(13):
        a = np.radians(90 + 360 / 13 * i)
        w0, w1 = 15.5, 18.5
        q = rounded(np.array([(148, -w0), (173, -w1), (173, w1), (148, w0)]), 3, 4)
        c, s = np.cos(a), np.sin(a)
        slots.append(Polygon(np.c_[q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c]))
    face = disc.difference(unary_union(slots)).difference(Point(0, 0).buffer(76, na))
    put('Cover', 'hubcap', face, 5, 0, 1.8, 15 if not Q.get('light') else None)
    put('CoverMedal', 'cladding', Point(0, 0).buffer(76, na), 2.6, 0, 1, 16 if not Q.get('light') else None)
    V, F = lathe([(181, 3), (182.5, 9), (187, 12.5), (192, 11.5), (196, 6), (197, -2), (196, -10)][::-1], int(120 * fs), 'y')
    ny.append(('CoverRim', 'chrome', V, F, 50.))
    a = np.linspace(0, 2 * np.pi, int(96 * fs), endpoint=False)
    for nm, R, t in (('CoverMedalRing', 72.5, 4.2),):
        V, F = lathe([(R + t, dome(R) + 1), (R + t * .8, dome(R) + 4.8), (R, dome(R) + 6.6), (R - t * .8, dome(R) + 4.8), (R - t, dome(R) + 1)], int(96 * fs), 'y')
        ny.append((nm, 'chrome', V, F, 50.))
    p = star_polygon(70, .15)
    V = np.r_[np.c_[p[:, 0], dome(np.hypot(*p.T)) + 2.4, p[:, 1]], [[0, dome(0) + 9.5, 0]]]
    ny.append(('CoverStar', 'chrome', V, [((i + 1) % 6, i, 6) for i in range(6)], 1.))


def rim():
    prof = [(181, -4), (183, -8), (194, -10), (199, -4), (200.5, -9), (196, -14), (190, -22), (184, -40), (176, -80), (176, -150), (190, -165), (198, -172)]
    return lathe(np.array(prof), int(96 * Q['seg']), 'y')


def build():
    cov = []; cover(cov)
    tv, tf = tyre()
    rv, rf = rim()
    face = WT / 2 - 13                                    # cover sits slightly inside the tyre bulge
    dv, df = lathe([(0, -26), (176, -26), (178, -30)][::-1], 48, 'y')
    bv, bf = lathe([(60, -52), (142, -52), (142, -74), (60, -74)][::-1], 48, 'y')
    for nm, xa, tr in (('F', mk.XV[1], TRACK_F), ('R', mk.XV[2], TRACK_R)):
        for sd, s in (('L', 1), ('R', -1)):
            c = np.array([xa, s * tr / 2, RT])
            g = f'wheel_{nm}{sd}'
            def put(name, mat, V, F, sm):
                W = V * [1, s, 1] + c
                add(f'{name}_{nm}{sd}', mat, W, F if s > 0 else [f[::-1] for f in F], group=g, raw=True, smooth=sm)
                mk.PARTS[-1]['origin'] = tuple(c)
            put('Tyre', 'tyre', tv, tf, 30.)
            put('Rim', 'steel', rv + [0, face, 0], rf, 40.)
            put('RimDisc', 'black', dv + [0, face, 0], df, 40.)
            put('BrakeDisc', 'steel', bv + [0, face, 0], bf, 40.)
            for name, mat, V, F, sm in cov:
                put(name, mat, V + [0, face, 0], F, sm)
