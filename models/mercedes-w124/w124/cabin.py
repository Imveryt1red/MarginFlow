"""Interior, underbody, wheel wells and the dark liners behind the shut lines."""
import numpy as np
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union
from .surface import *
from .charts import *
from .meshkit import *
from .body import *

IN = dict(group='interior')


def patch(name, mat, F, chart, poly, offset, h=60, group='interior', mirror=False, turn=False):
    if Q.get('light'):                                   # coarse skins need a deeper backing
        h *= 3; offset = offset * 2.4 if mat == 'black' else offset
    for i, g in enumerate(getattr(poly, 'geoms', [poly])):
        loops = [dens(np.array(g.exterior.coords)[:-1], h)] + [dens(np.array(q.coords)[:-1], h) for q in g.interiors]
        F1 = lambda x, y, z: F(x, y, z) - offset
        vo, T_, _ = fill([l if (area2(l) > 0) == (k == 0) else l[::-1] for k, l in enumerate(loops)], h)
        P = onto(chart, F1, vo); n = grad(F1, P); T_ = drop_slivers(P, n, T_)
        a = P[T_]; fn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
        if (fn * n[T_[:, 0]]).sum() < 0: T_ = T_[:, ::-1]
        add(name + (str(i) if i else ''), mat, P, [tuple(t) for t in T_], n, group=group, mirror=mirror, turn=turn)


def liners():
    """Black skin 18 mm under the panels, so gaps read as dark lines, plus the headlining."""
    b = lambda x, y, z: f_body(x, y, z, False)
    arches = [Polygon(np.r_[l, [[l[-1, 0], 0], [l[0, 0], 0]]]).buffer(12) for l in (ARCH_FS, ARCH_RS)]
    low = Polygon([(330, 400), (560, 300), (1190, 240), (3230, 240), (3990, 330), (4300, 400), (4600, 420), (4600, 800), (330, 800)]).difference(unary_union(arches))
    patch('LinerSide', 'black', b, side, low, -19, 55, 'under', True)
    belt = Polygon([(330, 780), (4600, 780), (4600, 860), (3560, 868), (1480, 822), (900, 790), (330, 760)]).buffer(0)
    patch('LinerBelt', 'black', b, side, belt, -19, 50, 'under', True)
    patch('LinerHood', 'black', b, top, sbox(250, -735, 1470, 735), -19, 70, 'under')
    patch('LinerBoot', 'black', b, top, sbox(3990, -690, 4620, 690), -19, 70, 'under')
    patch('LinerQuarter', 'black', b, top, sbox(3550, 640, 4060, 770), -19, 50, 'under', True)
    patch('LinerTail', 'black', b, PlaneX(1, 4100, 0, 1400), sbox(-640, 560, 640, 940), -19, 70, 'under')
    c = f_cabin
    patch('Headlining', 'headliner', c, top, Polygon(np.r_[rev(WS_TOP), SEAM_ROOF, rev(BL_TOP[:14])][:, :2].tolist() + (np.r_[rev(WS_TOP), SEAM_ROOF, rev(BL_TOP[:14])][::-1] * [1, -1]).tolist()).buffer(0).buffer(-6), -24, 70, turn=True)
    rail = np.r_[FR_FRONT, FR_REAR[1:]]
    win = Polygon(np.r_[rail, [[3548, 905], [1495, 895]]]).buffer(0)
    fr = win.difference(Polygon(HOLE_F).buffer(-8)).difference(Polygon(HOLE_R).buffer(-8))
    patch('PillarTrim', 'interior', f_glass, side, fr, -26, 45, 'interior', True, turn=True)
    cp = Polygon([(3240, 1249), (3400, 1101), (3548, 957), (3880, 985), (3480, 1300)])
    patch('CPillarTrim', 'interior', c, side, cp, -24, 50, 'interior', True, turn=True)


def wells():
    for nm, line in (('F', ARCH_FS), ('R', ARCH_RS)):
        L = np.array(Polygon(np.r_[line, [[line[-1, 0], 150], [line[0, 0], 150]]]).buffer(16, join_style=1).exterior.coords)
        L = L[L[:, 1] > 190]
        c = L.mean(0); a = np.arctan2(L[:, 1] - 200, L[:, 0] - c[0]); L = L[np.argsort(-a)]
        yo = S(lambda x, y, z: f_body(x, y, z) + 9, L)[:, 1]
        rows = [np.c_[L[:, 0], y, L[:, 1]] for y in (yo, 0 * yo + 700, 0 * yo + 560)]
        loft('WheelWell' + nm, 'under', rows, group='under', mirror=True, smooth=50)
        r = rows[-1]
        add('WheelWellInner' + nm, 'under', np.r_[r, [[c[0], 560, 200]]], [(i, i + 1, len(r)) for i in range(len(r) - 1)], group='under', mirror=True, smooth=1)


def underbody():
    U = dict(group='under')
    box('FloorPan', 'under', (2350, 0, 222), (2260, 1500, 34), 20, **U)
    box('EngineTray', 'under', (800, 0, 228), (1080, 1090, 40), 20, **U)
    box('RearFloor', 'under', (3900, 0, 330), (1300, 1090, 60), 20, **U)
    box('TransTunnel', 'under', (1900, 0, 205), (1100, 190, 40), 18, **U)
    for s in (-1, 1):
        tube(f'FrontArm{s}', 'under', [(815, s * 330, 235), (815, s * 690, 262)], 22, **U)
        tube(f'RearArm{s}', 'under', [(3615, s * 200, 285), (3615, s * 690, 300)], 30, **U)
    tube('PropShaft', 'steel', [(1700, 0, 190), (3420, 0, 262)], 28, 14, **U)
    softbox('Differential', 'under', (3560, 0, 285), (320, 260, 210), 70, **U)
    # exhaust: two pipes into the silencer, oval tail pipe on the left as drawn
    tube('ExhaustPipe', 'steel', curve([(1500, 110, 200), (2600, 120, 190), (3300, 230, 190), (3700, 430, 215), (4090, 470, 262), (4200, 470, 270)], 40), 27, 14, **U)
    softbox('Silencer', 'steel', (4380, 430, 280), (400, 330, 132), 62, 7, **U)
    p = curve([(4540, 505, 282), (4600, 508, 284), (4640, 510, 280), (4682, 511, 271)], 16)
    for nm, a, b, mat in (('TailPipe', 34, 24, 'chrome'), ('TailPipeInner', 30, 20, 'black')):
        t = np.linspace(0, 2 * np.pi, 28, endpoint=False)
        sweep(nm, mat, p if mat == 'chrome' else p + [.8, 0, 0], np.c_[a * np.cos(t), b * np.sin(t)], caps=mat == 'black', **U)


def floor():
    """Carpet and door cards; the cockpit, the seats and the trim have their own modules."""
    box('CarpetFloor', 'carpet', (2450, 0, 257), (1940, 1520, 10), **IN)
    patch('DoorCard', 'interior', lambda x, y, z: np.abs(y) - y_side(x, z, False), side, sbox(1500, 270, 3420, 905), -58, 70, 'interior', True, turn=True)
    x = np.linspace(1470, 3280, 13); yd = y_side(x, 0 * x + 300, False) - 55         # sill, closes the slot between floor and doors
    up = [np.c_[x, 0 * x + 742, 0 * x + 263], np.c_[x, yd - 14, 0 * x + 270], np.c_[x, yd, 0 * x + 300]]
    loft('SillTrim', 'carpet', up + [r - [0, 0, 5] for r in up[::-1]], mirror=True, close_v=True, **IN)
    f = lambda nm, x, y, w, l: softbox('FloorMat' + nm, 'mat', (x, y, 264), (l, w, 6), 2.9, 3, **IN)
    for s in (-1, 1):
        f(f'F{s}', 1800, s * 395, 430, 420); f(f'R{s}', 2650, s * 380, 440, 260)
        for k in range(9): softbox('FloorMatRib', 'mat', (1660 + 35 * k, s * 395, 267.5), (12, 360, 4), 1.9, 3, **IN)
