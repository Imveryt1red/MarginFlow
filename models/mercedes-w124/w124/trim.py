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
        if nm == 'Windscreen':                    # plain rubber along the bottom, bright strip on the other three sides
            low = M[:, 0] < np.interp(np.abs(M[:, 1]), WS_BOT[:, 1], WS_BOT[:, 0]) + 13
            i = np.flatnonzero(~low & np.roll(low, 1))[0]
            M, low = np.roll(M, -i, axis=0), np.roll(low, -i)
            k = np.count_nonzero(~low)
            strip('WindscreenRubber', 'seal', f_cabin, top, np.r_[M[k - 1:], M[:1]], 7, 3.5, -1)
            strip(nm + 'Trim', 'chrome', f_cabin, top, M[:k], 6, 4.5, -1)
        else: strip(nm + 'Trim', 'chrome', f_cabin, top, M, 6, 4.5, -1, closed=True)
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


def wiper():
    """The W124's single wiper, parked on the driver's side: hub cover, hinged arm, 600 mm blade with its yokes."""
    F, length = f_cabin, 600.
    a, b = T(F, [(np.interp(35, WS_BOT[:, 1], WS_BOT[:, 0]) + 26, 35), (np.interp(612, WS_BOT[:, 1], WS_BOT[:, 0]) + 9, 612)])
    n0 = grad(F, (a + b)[None] / 2)[0]

    down = np.cross(n0, (b - a) / np.linalg.norm(b - a)); down *= -np.sign(down[0])

    def glass(s):                                 # the blade follows the glass and gives a little towards its lower edge
        s = np.atleast_1d(np.asarray(s, float))
        o = a + (b - a) * (s / length)[:, None] + np.outer(9 * (1 - (2 * s / length - 1) ** 2), down)
        return solve(F, o - 60 * n0, np.tile(n0, (len(s), 1)), 0, 160)

    def at(s, w, h):
        """Point at length s, w across the blade (towards the roof) and h above the glass."""
        P = glass(s); n = grad(F, P); d = glass(np.asarray(s) + 1.) - glass(np.asarray(s) - 1.); d /= np.linalg.norm(d, axis=1, keepdims=True)
        return P + np.cross(n, d) * np.reshape(w, (-1, 1)) + n * np.reshape(h, (-1, 1))

    def rod(name, mat, s, h, prof):
        s = np.asarray(s, float)
        sweep(name, mat, at(s, 0 * s, h), prof, normals=grad(F, glass(s)))
    s = np.linspace(0, length, 25)
    rod('WiperRubber', 'seal', s, 0 * s, [(-.8, .4), (.8, .4), (1.4, 6), (4, 7), (4, 10), (-4, 10), (-4, 7), (-1.4, 6)])
    rod('WiperSpine', 'plastic', s[1:-1], 0 * s[1:-1] + 11, rrect(7, 2))
    bow = lambda c, r, n: (lambda t: (c + r * t, 1 - t ** 2))(np.linspace(-1, 1, n))
    for i, c in enumerate((75, 225, 375, 525)):
        q, k = bow(c, 48, 7); rod(f'WiperClawYoke{i}', 'plastic', q, 11.8 + 3.4 * k, rrect(8, 3, .8, 2))
        for j, e in enumerate((-45, 45)): rod(f'WiperClaw{i}{j}', 'plastic', [c + e - 4, c + e + 4], [9.6, 9.6], rrect(11.5, 8, 1.5, 2))
    for i, c in enumerate((150, 450)):
        q, k = bow(c, 80, 9); rod(f'WiperYoke{i}', 'plastic', q, 16 + 3.6 * k, rrect(9.5, 3.6, 1, 2))
    # main bridge with its row of slots
    plate = Polygon(dens(rrect(316, 13, 5, 4, (300, 0)), 40 if Q.get('light') else 18))
    for c in () if Q.get('light') else np.r_[np.arange(158, 270, 20), np.arange(346, 450, 20)]:
        plate = plate.difference(Polygon(rrect(13, 6, 2, 2, (c, 0))))
    V, faces = extrude(plate, 4.5, .8, 1, 24)
    add('WiperBridge', 'plastic', at(V[:, 0], V[:, 1], V[:, 2] + 18.5 + 6 * (1 - ((V[:, 0] - 300) / 158) ** 2)), faces)
    rod('WiperClip', 'plastic', [278, 322], [27, 27], rrect(17, 11, 3, 3))

    # hub cover: a chamfered block on the eccentric gear, half hidden by the bonnet
    hub, hinge = np.array([1300., -6, 981]), np.array([1341., 140, 1011])          # tops of the cover and of the hinge
    e1 = (hinge - hub) / np.linalg.norm(hinge - hub)
    n = np.array([-.42, 0, 1]); n -= (n @ e1) * e1; n /= np.linalg.norm(n)
    e2 = np.cross(n, e1) * -1
    e2 *= np.sign(e2[0])
    loc = lambda u, v, h: hub + np.outer(u, e1) + np.outer(v, e2) + np.outer(h, n)
    L = np.array([(-64, -34), (-46, -56), (38, -58), (62, -38), (66, 22), (44, 37), (-48, 36), (-64, 20)], float)
    L = dens(rounded(L, 20, 6), 400); mid = np.array([1., -10])
    rows = [loc(*(mid + (L - mid) * (1 - ins / np.array([65., 47]))).T, 0 * L[:, 0] + h)
            for ins, h in ((6, -17), (0, -15), (0, -8), (1.5, -5), (9, -1.2), (13, 0), (28, 1.4))]
    R = np.array([np.r_[r, r[:1]] for r in rows])
    loft('WiperCover', 'plastic', R, flip=True, smooth=40)
    add('WiperCoverTop', 'plastic', rows[-1], [tuple(range(len(L)))], turn=True)
    V, faces = lathe([(0, 0), (40, 0), (40, -60)], 28, 'z')
    add('WiperHub', 'plastic', V + loc([0.], [0.], [-14.]), faces)

    def bar(name, P, N, w, t, r=3.):
        """Flat bar through the points P (middle of its top), w wide and t thick."""
        P, N = np.asarray(P, float), np.asarray(N, float)
        d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True)
        N = N - (N * d).sum(1, keepdims=True) * d; N /= np.linalg.norm(N, axis=1, keepdims=True)
        S_ = np.cross(N, d)
        R = []
        for q, g, l, wi, ti in zip(P, N, S_, w, t):
            c = rrect(wi, ti, min(r, ti * .4), 3, (0, -ti / 2)); c = np.r_[c, c[:1]]
            R.append(q + np.outer(c[:, 0], l) + np.outer(c[:, 1], g))
        loft(name, 'plastic', R)
        add(name + 'End0', 'plastic', R[0][:-1], [tuple(range(len(R[0]) - 1))], turn=True)
        add(name + 'End1', 'plastic', R[-1][:-1], [tuple(range(len(R[0]) - 1))])
    u = np.array([46., 80, 110, 134]); D = np.linalg.norm(hinge - hub)
    bar('WiperStub', loc(u * D / 146, 0 * u - 4, [-3, -1.5, -.6, 0]), np.tile(n, (4, 1)), [52, 50, 48, 46], [13, 14, 15, 15])
    end = at([318.], [0.], [34.5])[0]; ne = grad(F, end[None])[0]
    ctl = np.array([hinge - e2 * 4 + e1 * 3, hinge - e2 * 3 + e1 * 40 + n * 2, hinge * .45 + end * .55 + n * 5, end])
    P = curve(ctl, 18)
    k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; k /= k[-1]
    bar('WiperArm', P, n * (1 - k[:, None]) + ne * k[:, None], np.interp(k, [0, .22, .5, .72, 1], [46, 43, 31, 17, 14]), np.interp(k, [0, .3, .7, 1], [15, 14, 8, 6]))
    V, faces = lathe([(0, -26), (5, -26), (5, 26), (0, 26)], 14, 'y')
    pin = hinge - e2 * 4 - n * 7
    add('WiperPin', 'steel', pin + V[:, :1] * e1 + V[:, 1:2] * e2 + V[:, 2:] * n, faces, turn=True)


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
