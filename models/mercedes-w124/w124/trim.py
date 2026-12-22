"""Glass, rubber seals, window frames, bright mouldings, cowl, wiper, handles, mirrors, small exterior parts."""
import numpy as np
from shapely.geometry import Polygon, box as sbox, LineString
from .surface import *
from .charts import *
from .meshkit import *
from .body import *

xy = lambda g: np.array(g.exterior.coords)[:-1]
off = lambda L, d: xy(Polygon(L).buffer(d, join_style=2, mitre_limit=2.5))


def strip(name, mat, F, chart, uv, w, h, n0=0., closed=False, prof=None, **kw):
    """Moulding that lies on a surface: w wide, h proud."""
    P = onto(chart, F, uv)
    if prof is None:
        prof = np.array([(-w / 2, -2), (w / 2, -2), (w / 2, h * .55), (w * .3, h), (-w * .3, h), (-w / 2, h * .55)])
    sweep(name, mat, P, prof + [0, n0], normals=grad(F, P), closed=closed, **kw)


def side_glass():
    for nm, H in (('Front', HOLE_F), ('Rear', HOLE_R)):
        panel('Seal' + nm, 'seal', f_glass, side, [off(H, 1.5), off(H, -11)], gap=0, r=2.2, depth=10, offset=-4, h=0, ds=22, group='door', mirror=True)
        g = off(H, -5)
        if nm == 'Rear':                       # fixed quarter light behind the divider post
            poly = Polygon(g)
            a = max(poly.intersection(sbox(2500, 800, 3134, 1500)).geoms if hasattr(poly.intersection(sbox(2500, 800, 3134, 1500)), 'geoms') else [poly.intersection(sbox(2500, 800, 3134, 1500))], key=lambda q: q.area)
            b = poly.intersection(sbox(3156, 800, 3600, 1500))
            post = Polygon(off(H, -3)).intersection(sbox(3131, 800, 3159, 1500))
            panel('GlassRear', 'glass', f_glass, side, [xy(a)], gap=0, r=.6, depth=3, offset=-11, h=60, ds=40, group='glass', mirror=True)
            panel('GlassQuarter', 'glass', f_glass, side, [xy(b)], gap=0, r=.6, depth=3, offset=-9, h=60, ds=40, group='glass', mirror=True)
            panel('DividerPost', 'seal', f_glass, side, [xy(post)], gap=0, r=2.5, depth=12, offset=-3, h=0, ds=30, group='door', mirror=True)
            strip('DividerTrim', 'chrome', f_glass, side, dens([(3145, 957), (3145, 1286)], 40, False), 9, 2.5, -3, group='door', mirror=True)
        else:
            panel('GlassFront', 'glass', f_glass, side, [g], gap=0, r=.6, depth=3, offset=-11, h=60, ds=40, group='glass', mirror=True)
        # bright frame moulding around the opening, on the door frame itself
        L = xy(Polygon(H).buffer(4.5, join_style=1))
        L = dens(L, 16)
        L = L[L[:, 1] > np.interp(L[:, 0], [1560, 3486], [914, 966]) + 6]
        i = np.argmax(np.linalg.norm(np.diff(np.r_[L, L[:1]], axis=0), axis=1))
        L = np.roll(L, -i - 1, axis=0)
        strip('FrameTrim' + nm, 'chrome', f_paint, side, L, 6.5, 2.2, group='door', mirror=True)
    # belt line mouldings: rubber lip + bright strip, split at the door gap
    zb = lambda x: np.interp(x, [1520, 1727, 2000, 2250, 2457, 2613, 2850, 3150, 3484, 3540], [908, 909, 914.5, 920.5, 926.5, 934, 940.5, 950.5, 961.5, 963])
    for nm, a, b in (('Front', 1512, 2526), ('Rear', 2536, 3532)):
        x = np.linspace(a, b, 26)
        strip('BeltTrim' + nm, 'chrome', f_paint, side, np.c_[x, zb(x) - 7], 9, 4.5, group='door', mirror=True)
        x = np.linspace(a + 50 if nm == 'Front' else 2616, 2456 if nm == 'Front' else 3478, 26)
        strip('BeltSeal' + nm, 'seal', f_paint, side, np.c_[x, zb(x) + .5], 8, 6, group='door', mirror=True)
    # drip moulding over the doors, from the A-pillar foot to the C-pillar
    top_edge = np.r_[FR_FRONT[2:], FR_REAR[1:-3]]
    L = np.array(LineString(top_edge).parallel_offset(15, 'left', join_style=1).coords)
    L = L if L[0, 0] < L[-1, 0] else L[::-1]
    L = curve(L[::3], 70)
    strip('DripMoulding', 'chrome', f_paint, side, L, 8, 5, mirror=True)


def screens(O):
    for nm, k in (('Windscreen', 'windshield'), ('RearWindow', 'backlight')):
        L = top.inv(mir(O[k]))
        panel(nm + 'Seal', 'seal', f_cabin, top, [off(L, -1), off(L, -17)], gap=0, r=3, depth=12, offset=-1.5, h=0, ds=22)
        panel(nm, 'glass', f_cabin, top, [off(L, -10)], gap=0, r=.6, depth=4, offset=-5, h=45, ds=30, group='glass')
        M = dens(rounded(off(L, -7), 14, 5), 22)
        strip(nm + 'Trim', 'chrome', f_cabin, top, M, 6, 4.5, -1, closed=True)
    # heater wires of the rear window
    for i in range(9):
        t = .12 + .076 * i
        y = np.linspace(-1, 1, 22) * (470 + 130 * t)
        x = 3556 + (4080 - 3556) * t - SAG_B * y ** 2 * 1.0
        strip(f'HeaterWire{i}', 'steel', f_cabin, top, np.c_[x, y], 1.4, .5, -9.5, group='glass')


def cowl():
    a, b = HOOD_REAR + [-26, 0], WS_BOT + [16, 0]
    a, b = a[a[:, 1] < 718], b[b[:, 1] < 704]
    L = np.r_[a, rev(b)]
    M = np.r_[L, rev(L) * [1, -1]]
    zc = lambda x, y: np.minimum(z_top(1235 + .00021 * y * y, y) - 6, 990) + (x - 1255 - .00036 * y * y) * .12
    F = lambda x, y, z: z - np.minimum(zc(x, y), z_top(x, np.maximum(np.abs(y), 560)) - 5)
    panel('Cowl', 'plastic', F, top, [M], gap=0, r=1, depth=6, h=45, ds=24)
    for i in range(1, 7):                         # air intake louvres
        t = i / 7
        y = np.linspace(-520, 520, 26)
        x0, x1 = np.interp(np.abs(y), HOOD_REAR[:, 1], HOOD_REAR[:, 0]), np.interp(np.abs(y), WS_BOT[:, 1], WS_BOT[:, 0])
        strip(f'CowlLouvre{i}', 'seal', F, top, np.c_[x0 + (x1 - x0) * t, y], 4, 4)
    # the W124's single wiper, parked
    Fw = f_cabin
    y = np.linspace(-215, 505, 30)
    x = 1420 + SAG_W * y ** 2 - .035 * (y - 150)
    strip('WiperBlade', 'seal', Fw, top, np.c_[x, y], 9, 14, 2)
    strip('WiperRail', 'plastic', Fw, top, np.c_[x[5:-5] - 3, y[5:-5]], 6, 8, 15)
    P = onto(top, Fw, [(1405, 60), (1412, 140), (1420 + SAG_W * 150 ** 2 - 3, 150)])
    n = grad(Fw, P)
    piv = np.array([1320, -20, 990.])
    sweep('WiperArm', 'plastic', np.r_[[piv], P + n * [[24], [28], [27]]], rrect(17, 9, 3), up=(-.55, 0, .83))
    V, F = lathe([(0, 34), (17, 32), (21, 24), (22, 0), (22, -30)], 24, 'z')
    add('WiperPivot', 'plastic', V + piv - [0, 0, 18], F)


# ------------------------------------------------------------------------------------------------ handles
HANDLES = (('Front', 2371, 803, 2262, 2494), ('Rear', 3326, 826, 3216, 3450))


def handle_holes(i):
    nm, cx, cz, a, b = HANDLES[i]
    return rrect(140, 78, 34, 8, (cx, cz + 1))


def handles():
    for i, (nm, cx, cz, a, b) in enumerate(HANDLES):
        H = handle_holes(i)
        rows = []
        for ins, d in ((-3, 6), (4, 13), (14, 24), (26, 31), (36, 32.5)):
            L = dens(off(H, -ins) if ins > 0 else off(H, -ins), 12)
            L = dens(rrect(140 - 2 * ins, 78 - 2 * ins, max(34 - ins, 2.5), 8, (cx, cz + 1)), 400)
            P = S(f_paint, L)
            rows.append(P - grad(f_paint, P) * d)
        m = len(rows[0])
        R = np.array([np.r_[r, r[:1]] for r in rows])
        loft('HandleBowl' + nm, 'plastic', R, flip=True, group='door', mirror=True)
        c = R[-1][:-1]
        add('HandleBowlFloor' + nm, 'plastic', c, [tuple(range(m))], group='door', mirror=True, turn=True)
        x = np.linspace(a, b - 54, 16)
        P = S(f_paint, np.c_[x, 0 * x + cz]); n = grad(f_paint, P)
        lift = 5 + 8 * np.sin(np.clip((x - a) / 34, 0, 1) * np.pi / 2) * 1
        sweep('Handle' + nm, 'plastic', P + n * lift[:, None], rrect(25, 15, 6, 4), normals=n, group='door', mirror=True)
        sweep('HandleInlay' + nm, 'chrome', (P + n * lift[:, None] + n * 7.2)[1:-1], rrect(5, 2.4), normals=n[1:-1], group='door', mirror=True)
        # lock block
        q = rrect(52, 33, 6, 4, (b - 26, cz))
        panel('HandleLock' + nm, 'plastic', f_paint, side, [q], gap=0, r=4, depth=14, offset=11, h=0, group='door', mirror=True)
        if nm == 'Front':
            p = S(f_paint, [(b - 25, cz)])[0]; g = grad(f_paint, p[None])[0]
            V, F = lathe([(0, 2.6), (8.5, 2.6), (9.5, 1.5), (9.5, -4)], 24, 'y')
            add('LockCylinder', 'chrome', V + p + g * 11, F, group='door', mirror=True, turn=True)


# ------------------------------------------------------------------------------------------------ mirrors
def mirrors():
    tri = np.array([(1572, 914), (1722, 914), (1722, 1040)], float)
    panel('MirrorSail', 'plastic', f_glass, side, [rounded(tri, [3, 5, 8], 4)], gap=0, r=3, depth=12, offset=1.5, h=0, group='door', mirror=True)
    cy, cz, w, h = 872, 964, 156, 113
    sh = lambda V: V + np.c_[.30 * (V[:, 1] - 800), 0 * V[:, 0], -.03 * (V[:, 1] - 800)]
    secs = [(-72, .06, .05, 3), (-71, .26, .22, 12), (-68.5, .42, .37, 18), (-64, .56, .51, 24), (-57, .69, .65, 27), (-46, .81, .785, 28), (-31, .905, .895, 26), (-14, .97, .965, 22), (0, 1, 1, 18), (2.5, .985, .98, 17), (2.5, .93, .9, 13), (-6, .915, .88, 12)]
    rows = []
    for x, a, b, r in secs:
        q = rrect(w * a, h * b, r, 7)
        q = np.r_[q, q[:1]]
        inner = (1 - a) * w * .18                       # the shell leans towards its outer end
        rows.append(sh(np.c_[np.full(len(q), 1706. + x), cy + q[:, 0] - inner, cz + q[:, 1] - (1 - b) * 6]))
    loft('MirrorShell', 'paint', rows, group='door', mirror=True, smooth=55)
    add('MirrorShellFront', 'paint', rows[0][:-1], [tuple(range(len(rows[0]) - 1))], group='door', mirror=True, turn=True)
    g = rows[-1][:-1]
    add('MirrorGlass', 'mirror', g + [.5, 0, 0], [tuple(range(len(g)))], group='door', mirror=True)
    # foot between sail and shell
    q = rrect(1, 1, .3, 5); q = np.r_[q, q[:1]]
    F = []
    for y, x, z, sx, sz in ((742, 1672, 948, 76, 62), (766, 1672, 946, 70, 56), (790, 1674, 946, 56, 48), (806, 1677, 948, 48, 46), (822, 1682, 950, 44, 44)):
        F.append(np.c_[x + q[:, 0] * sx, np.full(len(q), y), z + q[:, 1] * sz])
    loft('MirrorFoot', 'plastic', F, flip=True, group='door', mirror=True)


def small():
    # bright strip that runs along the top of the cladding
    zc = lambda x: np.c_[x, z_clad(np.asarray(x, float)) - 5]
    for nm, a, b in (('Wing', 1104, 1450), ('FrontDoor', 1456, 2501), ('RearDoor', 2509, 3268), ('Arch', 3276, 3342), ('Quarter', 3902, 4448)):
        x = np.linspace(a, b, max(3, int((b - a) / 40)))
        strip('SideTrim' + nm, 'chrome', f_clad, side if nm != 'Quarter' else Capsule(1000, 5000, 300, 480), side.inv(S(f_clad, zc(x))) if nm != 'Quarter' else Capsule(1000, 5000, 300, 480).inv(S(f_clad, zc(x))), 8, 4, mirror=True)
    # jacking point covers
    for nm, a, b in (('F', 1536, 1596), ('R', 3026, 3092)):
        panel('JackCover' + nm, 'cladding', f_clad, side, [rounded([(a, 240), (b, 240), (b, 270), (a, 270)], 4, 3)], gap=0, r=1.5, depth=4, offset=1.8, h=0, mirror=True)
    # washer jets
    for s_ in (-1, 1):
        p = T(f_paint, [(1160, 185 * s_)])[0]
        softbox(f'WasherJet{"L" if s_ > 0 else "R"}', 'plastic', p + [0, 0, 3], (34, 15, 11), 5, 4, rot=rot('y', -5), group='hood')
    # power aerial on the left rear wing
    p = T(f_paint, [(4300, 722)])[0]; n = grad(f_paint, p[None])[0]
    V, F = lathe([(0, 16), (3.2, 15), (3.6, 9), (9, 7), (13, 3), (14, -4)], 24, 'z')
    R = np.c_[np.cross([0, 1, 0], n), np.cross(n, np.cross([0, 1, 0], n)), n]
    add('Aerial', 'chrome', V @ R.T + p, F)
    # fuel filler flap: right rear wing only
    u = rounded([(3648, 826), (3862, 826), (3862, 912), (3648, 912)], 18, 6)
    P = S(f_paint, dens(u, 14)); n = grad(f_paint, P)
    sweep('FuelFlapGap', 'black', P * [1, -1, 1], rrect(3, 1.6), normals=n * [1, -1, 1], closed=True)
