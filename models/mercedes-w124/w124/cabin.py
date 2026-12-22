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
    patch('Headlining', 'dial', c, top, Polygon(np.r_[rev(WS_TOP), SEAM_ROOF, rev(BL_TOP[:14])][:, :2].tolist() + (np.r_[rev(WS_TOP), SEAM_ROOF, rev(BL_TOP[:14])][::-1] * [1, -1]).tolist()).buffer(0).buffer(-6), -24, 70, turn=True)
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


def seat(nm, x, y, w=500):
    softbox(nm + 'Cushion', 'leather', (x + 250, y, 455), (540, w, 170), 62, 7, rot=rot('y', -6), **IN)
    for s in (-1, 1):
        softbox(nm + f'CushionBolster{s}', 'leather', (x + 240, y + s * (w / 2 - 38), 482), (520, 86, 170), 42, 6, rot=rot('y', -6), **IN)
        softbox(nm + f'BackBolster{s}', 'leather', (x + 560, y + s * (w / 2 - 44), 725), (150, 84, 520), 42, 6, rot=rot('y', 17), **IN)
    softbox(nm + 'Back', 'leather', (x + 582, y, 740), (130, w - 20, 600), 60, 7, rot=rot('y', 17), **IN)
    softbox(nm + 'Headrest', 'leather', (x + 695, y, 1088), (92, 252, 182), 44, 7, rot=rot('y', 12), **IN)
    for s in (-1, 1):
        tube(nm + f'HeadrestPost{s}', 'chrome', [(x + 668, y + s * 60, 960), (x + 690, y + s * 60, 1070)], 6, 10, **IN)
    softbox(nm + 'Base', 'interior', (x + 270, y, 330), (470, w - 60, 130), 20, 4, **IN)


def interior():
    box('CarpetFloor', 'interior', (2450, 0, 257), (1940, 1520, 10), **IN)
    door = sbox(1500, 270, 3420, 905)
    patch('DoorCard', 'interior', lambda x, y, z: np.abs(y) - y_side(x, z, False), side, door, -58, 70, 'interior', True, turn=True)
    for nm, a, b in (('F', 1700, 2420), ('R', 2640, 3180)):
        softbox('Armrest' + nm, 'leather', ((a + b) / 2, 762, 690), (b - a, 74, 62), 28, 5, mirror=True, **IN)
        softbox('WoodTrim' + nm, 'wood', ((a + b) / 2, 776, 858), (b - a + 60, 22, 34), 8, 4, mirror=True, **IN)
    # dashboard: swept profile with instrument hood
    y = np.linspace(-745, 745, 61)
    hood = 34 * np.exp(-((y - 360) / 175) ** 6)
    pr = [(1440, 925, 0), (1500, 948, .3), (1590, 962, 1), (1668, 962, 1), (1692, 948, 1), (1690, 930, .9), (1672, 900, .1), (1688, 842, 0), (1692, 780, 0), (1672, 700, 0), (1610, 610, 0), (1540, 560, 0)]
    def yw(px, pz):                                      # stay inside the raked screen and the doors
        lim = np.sqrt(max(px - 1330 - (pz - 978) / .68, 1) / SAG_W) - 62
        return y * min(1, lim / 745)
    loft('Dashboard', 'interior', [np.c_[0 * y + px, yw(px, pz), pz + hood * k] for px, pz, k in pr], flip=True, smooth=50, **IN)
    loft('DashWood', 'wood', [np.c_[0 * y + px, y * .97, 0 * y + pz] for px, pz in ((1686, 868), (1693, 866), (1695, 846), (1688, 842))], flip=True, **IN)
    for i, (dy, r) in enumerate(((0, 56), (-122, 44), (122, 44))):
        c = np.array([1684 - abs(dy) * .02, 360 + dy, 925])
        V, F = lathe([(0, 0), (r, 0), (r + 3, 3), (r + 4, -4)], 40, 'x')
        add(f'Gauge{i}', 'plastic', V + c, F, **IN)
        torus(f'GaugeRing{i}', 'dial', r - 8, 1.6, c + [2, 0, 0], (0, 1, 0), (0, 0, 1), n=40, m=6, **IN)
        tube(f'GaugeNeedle{i}', 'amber', [c + [3, 0, 0], c + [3, -r * .55, r * .35]], 1.4, 6, **IN)
    softbox('Console', 'interior', (2110, 0, 395), (880, 165, 270), 30, 5, **IN)
    softbox('ConsoleWood', 'wood', (1880, 0, 531), (300, 120, 14), 6, 4, **IN)
    softbox('CentreStack', 'plastic', (1690, 0, 760), (40, 210, 260), 14, 4, **IN)
    for i in range(3):
        softbox(f'Vent{i}', 'black', (1711, (-1 + i) * 0 + (i - 1) * 62, 850), (6, 54, 40), 3, 3, **IN)
    softbox('Radio', 'black', (1711, 0, 740), (8, 180, 52), 3, 3, **IN)
    tube('GearLever', 'chrome', [(1900, 0, 535), (1885, 0, 610)], 7, 10, **IN)
    softbox('GearKnob', 'leather', (1882, 0, 630), (46, 46, 60), 21, 6, **IN)
    softbox('CentreArmrest', 'leather', (2390, 0, 560), (330, 150, 80), 34, 5, **IN)
    # steering wheel, axis tilted as in the factory side view
    c = np.array([1915., 360, 912]); ax = np.array([.905, 0, .425]); ax /= np.linalg.norm(ax); ev = np.array([-ax[2], 0, ax[0]]); eh = np.array([0, 1., 0])
    torus('SteeringRim', 'leather', 192, 14.5, c, eh, ev, n=72, m=14, **IN)
    R = np.c_[ax, eh, ev]
    softbox('SteeringPad', 'leather', c - ax * 18, (62, 200, 150), 28, 6, rot=R, **IN)
    for a, b in ((1, .25), (-1, .25), (.82, -.62), (-.82, -.62)):
        q = c + eh * a * 182 + ev * b * 182
        softbox('SteeringSpoke' + str(a) + str(b), 'leather', c + (q - c) * .72 - ax * 9, (16, abs(182 * .52), 34), 7, 4,
                rot=R @ rot('x', np.degrees(np.arctan2(b, a))), **IN)
    star('SteeringStar', 'chrome', 24, 2, c + ax * 13.5, eh, ev, ax, **IN)
    torus('SteeringStarRing', 'chrome', 25, 1.8, c + ax * 14, eh, ev, n=40, m=8, **IN)
    tube('SteeringColumn', 'plastic', [c - ax * 230, c - ax * 30], 42, 18, **IN)
    for s in (1, -1):
        tube(f'Stalk{s}', 'plastic', [c - ax * 62 + eh * s * 30, c - ax * 55 + eh * s * 165 + ev * 12], 6, 8, **IN)
    seat('SeatDriver', 1985, 372); seat('SeatPassenger', 1985, -372)
    softbox('BenchCushion', 'leather', (3020, 0, 480), (520, 1330, 170), 66, 7, rot=rot('y', -7), **IN)
    softbox('BenchBack', 'leather', (3345, 0, 740), (150, 1310, 580), 64, 7, rot=rot('y', 22), **IN)
    softbox('BenchArmrest', 'leather', (3275, 0, 735), (110, 210, 420), 40, 6, rot=rot('y', 22), **IN)
    for s in (1, -1):
        softbox(f'BenchHeadrest{s}', 'leather', (3520, s * 380, 1030), (80, 250, 120), 36, 6, rot=rot('y', 16), **IN)
    F = lambda x, y, z: z - (985 + (x - 3500) * .05)
    y = lambda x: np.interp(x, [3420, 3700, 3960, 4085], [700, 690, 640, 480])
    xs = np.linspace(3420, 4085, 12)
    loft('ParcelShelf', 'interior', [np.c_[xs, y(xs) * s, 985 + (xs - 3500) * .05] for s in (-1, 1)], **IN)
    # rear-view mirror on the screen
    softbox('RearViewMirror', 'plastic', (1968, 0, 1268), (34, 288, 62), 15, 6, rot=rot('y', -10), **IN)
    solid('RearViewGlass', 'mirror', Polygon(rrect(274, 48, 12, 6)), .6, (1985.4, 0, 1265), (0, 1, 0), (.17, 0, .98), (.98, 0, -.17), **IN)
    tube('RearViewStem', 'plastic', [(1962, 0, 1292), (1950, 0, 1352)], 9, 10, **IN)
