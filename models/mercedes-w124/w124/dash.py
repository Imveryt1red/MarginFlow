"""Cockpit: dashboard, instruments, vents, centre stack, radio, selector, switches and steering wheel.

Laid out after the press photos of the 124 series: automatic, burr walnut, push-button climate control, power windows."""
import numpy as np
from shapely.affinity import rotate, scale, translate
from .surface import *
from .meshkit import *
from .facework import *
from .meshkit import _hand

WHEEL_C = np.array([1915., 360, 912]); WHEEL_AX = unit((.905, 0, .425))
CY = 360.                                                     # centre line of the instruments and the steering wheel
A, B = np.array([1697., 924]), np.array([1716., 872])         # upper and lower edge of the vent band (x, z)
BAND = lambda y: Face((*[(A + B)[0] / 2], y, (A + B)[1] / 2), (A[0] - B[0], 0, A[1] - B[1]))
STACK = Face.tilted((1716, 0, 806), 22)                       # plane of the centre stack, v runs down from 0 to -296
TUNNEL = Face((2070, 0, 516), (-1, 0, .05))                   # top of the console, v runs forward
CLUSTER = Face.tilted((1651, CY, 955), 17)                    # origin = hub of the speedometer
KPX = .2334                                                   # mm per pixel of the cluster photo
cu = lambda x: (x - 825) * KPX
cv = lambda y: (525 - y) * KPX
VENTS = ((-690, -582), (-122, -8), (20, 134), (582, 690))
PULL = (-214, -158)


def body():
    front = lambda y: 1345 + SAG_W * y * y                   # the pad follows the curved foot of the windscreen
    def top(y):
        a = front(y); b = a + 62
        return [(a, 890, 0, 0), (a, 951, 0, 0), (a + 8, 957, 0, 0), (b, 958, 0, 0), ((b + 1650) / 2, 957.5, .66, .3), (1650, 953, .95, .8), (1681, 944, 1, 1), (1692, 935, .97, 1)]
    en = unit((52, 19)); inn = lambda p, d: p - d * en
    low = [(1722, 862), (1724, 848), (1721, 834), (1713, 826), (1700, 822), (1660, 822)]
    ramp = lambda y: 92 * np.clip((205 - abs(y - CY)) / 95, 0, 1)

    def column(y, deep=0.):
        h = ramp(y); row = []
        for x, z, k, m in top(y): row.append((x - .27 * h * m, y, z + h * k))
        a = A + np.array([-.27 * h, h])
        R0, R3 = a + (B - a) * .05, a + (B - a) * .95
        if deep == 'hood':
            R3 = np.array([1713., 876]); R2 = np.array([1655., 884]); z = R0[1] + 2; R1 = np.array([1650 - (z - 886) * .306, z])
        elif deep: R1, R2 = inn(R0, deep), inn(R3, deep)
        else: R1, R2 = R0 + (R3 - R0) / 3, R0 + (R3 - R0) * 2 / 3
        return row + [(q[0], y, q[1]) for q in (a, R0, R1, R2, R3, B)] + [(x, y, z) for x, z in low]
    holes = sorted([(a, b, 44.) for a, b in VENTS] + [(PULL[0], PULL[1], 24.), (CY - 187, CY + 187, 'hood')])
    ys, cols = -745., []
    for a, b, d in holes + [(745., None, None)]:
        n = max(1, int(np.ceil((a - ys) / 45)))
        cols += [column(y) for y in np.linspace(ys, a, n + 1)]
        if b is None: break
        k = [CY - 110, CY, CY + 110] if d == 'hood' else []
        cols += [column(y, d) for y in sorted(list(np.linspace(a, b, 2 if d != 'hood' else 9)) + k[::2])]; ys = b
    k, m = len(cols), len(cols[0]); V = np.array(cols).reshape(-1, 3)
    F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(k - 1) for j in range(m - 1)]
    add('Dashboard', 'dash', V, F, smooth=40, **IN)
    y = np.linspace(-690, 690, 25); loft('Bulkhead', 'black', [np.c_[1334 - t + SAG_W * y * y, y, 0 * y + z] for t, z in ((0, 974), (0, 640), (8, 640), (8, 974))], flip=True, close_v=True, **IN)
    y = np.linspace(-742, 742, 31)
    loft('DashWoodStrip', 'wood', [np.c_[0 * y + px, y, 0 * y + pz] for px, pz in ((1700, 823), (1716, 822), (1720, 817), (1721, 810), (1717, 804), (1700, 802))], flip=True, smooth=45, **IN)
    pr = [(1700, 806), (1712, 802), (1722, 792), (1729, 765), (1729, 730), (1723, 700), (1708, 674), (1680, 656), (1620, 646), (1540, 642)]
    for nm, a, b in (('Passenger', -745, -118), ('Driver', 118, 745)):
        y = np.linspace(a, b, 15)
        loft('DashLower' + nm, 'interior', [np.c_[0 * y + px, y, 0 * y + pz] for px, pz in pr], flip=True, smooth=50, **IN)
    # shut lines of the glove box and of the padded strip above it
    f = Face((1729, -362, 0), (0, 0, 1)); low = lambda u, v: np.interp(v, [674, 700, 730, 765, 792, 802], [-21, -6, 0, 0, -7, -17])
    ring = Polygon(dens(rrect(414, 84, 7, 4, (0, 756)), 9)); f.mark('GloveBoxGap', 'black', ring.difference(Polygon(dens(rrect(411, 81, 6, 4, (0, 756)), 9))), .5, low)
    for y in (-147.5, -250, -566): BAND(y).mark('GloveBoxGap', 'black', sbox(-.6, -26, .6, 26), .3)
    # speaker covers at the ends and demister slots along the screen
    g = Face((1590, 0, 957.5), (-1, 0, -.02))
    for s in (-1, 1):
        g.mark('PadLines', 'black', Polygon([(s * 540, -72), (s * 541.5, -72), (s * 556, 60), (s * 554.5, 60)]), 1.2, lambda u, v: np.interp(v, [-72, -60, 0, 90], [-10, -4.6, 0, 0]))
        for i in range(8):
            y = s * (42 + 82 * i); Face((front(y) + 34, y, 957.8), (-1, 2 * SAG_W * y, 0), (0, -1, 0)).mark('DemisterSlots', 'black', rr(70, 6, 2.8), .8)
    latch(); vents()


def latch():
    f = BAND(-186)
    plate = rr(72, 47, 3).difference(rr(52, 27, 3))
    f.solid('GloveBoxLatchFrame', 'plastic', plate, 1.8, 0, .7)
    f.prism('GloveBoxPull', 'dash', [(12, -20), (12, -3), (9, -1), (-4, -6), (-5, -8), (8, -5), (9, -20)], -25, 25, 1.)
    g = f.at(48, 0)                                            # the lock sits to the right of the pull
    g.solid('GloveBoxLockPlate', 'plastic', rr(24, 47, 3), 1.8, 0, .7)
    g.turned('GloveBoxLock', 'chrome', [(9.5, 1), (9.5, 3.4), (8.6, 4.2), (7.4, 4.2), (7, 3.2), (0, 3.2)])
    g.mark('GloveBoxGap', 'black', rr(1.6, 8), 3.5)


def vents():
    for i, (a, b) in enumerate(VENTS):
        f, w = BAND((a + b) / 2), b - a
        f.solid(f'VentFrame{i}', 'plastic', rr(w + 4, 50, 3).difference(rr(w - 3, 43.5, 2)), 2.2, -.6, .8)
        f.solid(f'VentBack{i}', 'black', rr(w, 47), 1, -40)
        for k in range(9):                                     # upright vanes behind the slats
            f.at((k - 4) * w / 9.4, 0).solid(f'VentVane{i}{k}', 'plastic', sbox(-.6, -22, .6, 22), 13, -30)
        for k in range(5):
            v = (k - 2) * 8.7
            f.prism(f'VentSlat{i}{k}', 'plastic', [(v - 1.6, -14), (v + 1.0, 0), (v + 1.9, .6), (v + 2.4, -.4), (v - .4, -14)], -w / 2 + 1, w / 2 - 1)
        f.slab(f'VentTab{i}', 'switch', 0, .8, 15, 5.2, 4.5, -1, 1, .8)
        for k in (-4, -2, 0, 2, 4): f.mark('VentTabGrip', 'hub', rr(.7, 3.6, 0, k, .8), 3.75)
    for i, y in enumerate((6, 574, -574)):                     # one wheel for the centre pair, one for each outer vent
        f = BAND(y); w = 21 if i == 0 else 13
        f.solid(f'VentWheelPlate{i}', 'plastic', rr(w, 50, 2).difference(rr(7.5, 27)), 2.4, -.6, .6)
        f.solid(f'VentWheelSlot{i}', 'black', rr(9, 29), .5, -.2)
        f.wheel(f'VentWheel{i}', 'switch', 0, 0, 16, 6.4, 5.5, 1)
        f.print('VentSigns', '0', 4.2, 0, -19.5, n=2.1)
        for k in range(3): f.mark('VentSigns', 'print', rr(1.6 + 2.2 * k, .9, 0, 0, 16.6 + 1.9 * k), 2.1)


# ------------------------------------------------------------------------------------------------ instruments
def dial(name, x, y, r, flat=None):
    f = CLUSTER.at(cu(x), cv(y)); r *= KPX
    g = Polygon(circ(r + .2, 64))
    if flat: g = g.intersection(sbox(-99, flat, 99, 99))
    f.solid(name, 'dial_face', g, .4, 0)
    return g, cu(x), cv(y)


def tick(name, x, y, a, r0, r1, w, mat='figures'):
    """Radial line on the dial around photo point (x, y): angle in degrees, radii in photo pixels."""
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
    CLUSTER.mark(name, mat, LineString([(cu(x) + r * KPX * c, cv(y) + r * KPX * s) for r in (r0, r1)]).buffer(w / 2, cap_style=2), .7)


speed = lambda v: 219.6 - (v - 20) * 257.6 / 220                      # angle of a speed on the dial, km/h
rev = lambda v: float(np.interp(v, [0, 5, 10, 20, 30, 40, 50, 60, 70], [208, 194, 177, 144, 112, 80, 48, 12, -18]))     # hundreds of rpm


def _aim(hub, x, y): return float((np.degrees(np.arctan2(hub[1] - y, x - hub[0])) + 90) % 360 - 90)          # -90 to 270, no jump along the scale
def _rev(v): a = np.radians(rev(v)); return _aim((1303, 492), 1307 + 146 * np.cos(a), 533 - 146 * np.sin(a))


# pointer: hub on the photo, length, radius of the hub, height, width, position in the finished file, scale as (value, angle)
GAUGES = {
    'Speed': ((825, 525), 240, 28, 2.6, 9, 0, [(0, speed(20)), (20, speed(20)), (240, speed(240))]),
    'Rev': ((1303, 492), 136, 27, 2.6, 9, 0, [(100 * v, _rev(v)) for v in (0, 5, 10, 20, 30, 40, 50, 60, 70)]),
    'Fuel': ((335, 440), 90, 20, 2.6, 11, 0, [(0, 142), (.02, 135), (.17, 118), (.5, 87), (.75, 57), (1, 42)]),
    'Coolant': ((241, 532), 101, 20, 2.6, 11, 40, [(40, 227), (80, 199), (100, 174), (120, 140)]),
    'Oil': ((425, 532), 97, 20, 2.6, 11, 0, [(0, -41), (1, -18), (2, 17), (3, 40)]),
    'Economy': ((334, 626), 104, 20, 2.6, 11, 1, [(0, 228), (1, 317)]),              # 0 = strong vacuum in the inlet, 1 = none
    'Hour': ((1303, 631), 58, 15, 2.2, 8, 10.15, [(0, 90), (12, -270)]),
    'Minute': ((1303, 631), 79, 15, 3.2, 7, 9, [(0, 90), (60, -270)]),
}


def needle(name):
    """Pointer in the place of the switched-off car."""
    (x, y), r, hub, n, w, at, scale_ = GAUGES[name]
    t = np.radians(np.interp(at, *zip(*scale_))); a = np.array([cu(x), cv(y)]); d = np.array([np.cos(t), np.sin(t)]); b = a + d * r * KPX; q = np.array([-d[1], d[0]]) * KPX * w / 2
    CLUSTER.solid('Needle' + name, 'needle', Polygon([a - q, b - q * .45, b + q * .45, a + q]), .7, n, .25, 1)
    CLUSTER.at(*a).turned('NeedleHub' + name, 'hub', [(hub * KPX, .6), (hub * KPX, n + 1.2), (hub * KPX - .7, n + 1.9), (0, n + 1.9)], seg=24)


def cluster():
    c = CLUSTER
    P = [(12, 812), (12, 700), (18, 560), (45, 480), (165, 372), (300, 292), (430, 272), (825, 260), (1200, 272), (1330, 292), (1470, 372), (1588, 480), (1612, 560), (1618, 700), (1618, 812)]
    panel = Polygon([(cu(x), cv(y)) for x, y in P])
    dials = [dial('DialLeft', 330, 528, 201), dial('DialSpeed', 825, 525, 253, cv(730)), dial('DialRev', 1307, 533, 190)]
    for g, u, v in dials: panel = panel.difference(translate(g, u, v))
    strip = sbox(cu(48), cv(806), cu(1566), cv(748))
    c.solid('ClusterPanel', 'cluster', panel.difference(strip), 3.2, 0, .5)
    c.solid('ClusterBack', 'black', Polygon([(cu(x), cv(y)) for x, y in P]).buffer(1), .2, -.4)
    c.mark('ClusterLines', 'black', sbox(cu(30), cv(741), cu(1600), cv(738)), 3.4)
    T, L = 'ClusterScale', 'ClusterFigures'
    say = lambda t, x, y, h, **k: c.print(L, t, h * KPX, cu(x), cv(y), n=.7, **{**dict(stroke=.17, mat='figures'), **k})
    # speedometer 20 to 240 km/h
    ang = speed
    for v in range(20, 241, 10):
        big = v % 20 == 0
        tick(T, 825, 525, ang(v), 202 if big else 210, 244, 9 * KPX if big else 6 * KPX)
        if big:
            a = np.radians(ang(v)); R = 181 - (v > 90) * 3 * abs(np.cos(a))
            say(str(v), 825 + R * np.cos(a), 525 - R * np.sin(a), 27, wide=.92)
    a0, a1 = np.radians(ang(50)), np.radians(ang(59.4))          # red hatching for town traffic
    seg = Polygon([(cu(825) + r * KPX * np.cos(a), cv(525) + r * KPX * np.sin(a)) for r, q in ((208, 1), (244, -1)) for a in np.linspace(a0, a1, 5)[::q]])
    c.mark(T, 'figures_red', seg, .65)
    say('km', 823, 437, 15); say('km/h', 825, 647, 23); say('VDO', 825, 680, 9, wide=1.5, stroke=.24)
    for x0, y, s, w in ((735, 470, '000712', 30), (776, 582, '161', 34)):
        c.mark('ClusterCounters', 'black', sbox(cu(x0), cv(y + 16), cu(x0 + w * len(s)), cv(y - 16)), .6)
        for i, ch in enumerate(s):
            c.mark('ClusterCounters', 'switch', rr((w - 3) * KPX, 30 * KPX, .4, cu(x0 + w * (i + .5)), cv(y)), .7); c.print(L, ch, 23 * KPX, cu(x0 + w * (i + .5)), cv(y), 'figures', .85, .17)
    c.mark('ClusterCounters', 'figures', rr(20 * KPX, 32 * KPX, .3, cu(906), cv(582)), .7); c.print('ClusterCounters', '4', 24 * KPX, cu(906), cv(582), 'black', .85, .2)
    # fuel, coolant, oil pressure, economy
    for x, y in ((263, 368), (292, 359), (339, 353), (387, 360), (417, 366)):
        d = unit((x - 335, 440 - y)); tick(T, 335, 440, np.degrees(np.arctan2(d[1], d[0])), 78, 98, (5 if x in (292, 387) else 8) * KPX)
    say('R', 283, 393, 25); say('1/2', 337, 381, 20, gap=.12); say('1/1', 396, 391, 24, gap=.12)
    c.mark(T, 'needle', Polygon([(cu(a), cv(b)) for a, b in ((234, 382), (234, 409), (257, 396))]), .7)
    c.sign('ClusterSigns', 'fuel', 36 * KPX, cu(339), cv(487), 'figures', .7)
    for x, y, b in ((168, 607, 1), (156, 562, 0), (155, 523, 0)): tick(T, 330, 528, np.degrees(np.arctan2(528 - y, x - 330)), 171 if b else 175, 193, (8 if b else 5) * KPX)
    tick(T, 330, 528, 160, 160, 191, 14 * KPX, 'figures_red'); tick(T, 330, 528, 157, 160, 191, 5 * KPX)
    say('40', 203, 594, 25); say('80', 187, 548, 25); say('120', 201, 485, 25); say('C', 249, 487, 16)
    c.sign('ClusterSigns', 'thermometer', 42 * KPX, cu(264), cv(586), 'figures', .7)
    for x, y, b in ((508, 604, 1), (520, 563, 1), (519, 503, 1), (508, 463, 1)): tick(T, 330, 528, np.degrees(np.arctan2(528 - y, x - 330)), 168, 193, 7 * KPX)
    say('0', 486, 592, 24); say('1', 501, 553, 24); say('2', 496, 515, 24); say('3', 487, 478, 24)
    c.sign('ClusterSigns', 'oil', 50 * KPX, cu(409), cv(586), 'figures', .7)
    say('ECONOMY', 336, 673, 16, wide=.8)
    arc = lambda r, a, b, n=12: [(cu(335) + r * KPX * np.cos(q), cv(620) + r * KPX * np.sin(q)) for q in np.radians(np.linspace(a, b, n))]
    out = Polygon(arc(74, 226, 316) + arc(98, 320, 222)); c.mark(T, 'figures', out.difference(out.buffer(-.9)), .7)
    c.mark(T, 'figures_red', Polygon(arc(78, 291, 314) + arc(94, 317, 290)), .65)
    # rev counter with the clock in its lower half
    f = rev
    for v in [0, 5, 10] + list(range(15, 71, 5)):
        if v in (60, 65, 70): continue
        big = v % 10 == 0; tick(T, 1307, 533, f(v), 146 if big else 152, 178, (9 if big else 6) * KPX)
    q = np.radians(np.linspace(f(60), f(70), 7)); rim = lambda r, s=1: [(cu(1307) + r * KPX * np.cos(a), cv(533) + r * KPX * np.sin(a)) for a in q[::s]]
    c.mark(T, 'figures_red', Polygon(rim(124) + rim(156, -1)), .65)
    for v in (60, 65, 70): tick(T, 1307, 533, f(v), 122, 158, 6 * KPX)
    for t, x, y in (('5', 1177, 540), ('10', 1179, 496), ('20', 1206, 441), ('30', 1250, 403), ('40', 1314, 397), ('50', 1370, 430), ('60', 1404, 486), ('70', 1401, 556)): say(t, x, y, 27)
    say('x100', 1294, 434, 16); say('1/min', 1294, 454, 16)
    for h in range(12):
        big = h % 3 == 0; tick(T, 1300, 631, 90 - 30 * h, 70 if big else 72, 90 if big else 84, (6 if big else 3.5) * KPX)
    for t, x, y in (('12', 1297, 576), ('3', 1352, 631), ('6', 1296, 686), ('9', 1240, 631)): say(t, x, y, 20)
    for nm in GAUGES: needle(nm)
    # indicator arrows, reset knobs, row of warning lamps
    for x, s, nm in ((556, -1, 'l'), (1092, 1, 'r')): c.mark('ClusterArrow', 'lamp_tell_turn_' + nm, translate(scale(icon('arrow', 60 * KPX), s, 1, origin=(0, 0)), cu(x), cv(361)), 3.45)
    for i, x in enumerate((567, 1087)): c.at(cu(x), cv(690)).turned(f'ClusterKnob{i}', 'switch', [(3.2, 3), (3.2, 12), (4.4, 12.6), (4.4, 17), (3.8, 17.8), (0, 17.8)], seg=20)
    lamps = [(55, 'high_beam', 0), (150, 'battery', 0), (246, 'brake_pad', 0), (340, 'brake', 0), (434, 'coolant', 0), (527, 'oil', 0), (1037, 'bulb', 0), (1127, 'washer', 0), (1216, 'abs', 1), (1305, 'srs', 1)]
    for x, nm, txt in lamps:                                      # each lamp has a material of its own, dark until a game lights it
        u, v = cu(x + 42), cv(777); c.slab('WarningLamp_' + nm, 'lamp_tell_' + nm, u, v, 82 * KPX, 46 * KPX, 1.6, 0, .6, .3)
        if txt: c.print('WarningSigns', nm.upper(), 4.2, u, v, 'dial_face', 1.8, .17)
        else: c.sign('WarningSigns', nm, 9., u, v, 'dial_face', 1.8)
    for a, b in ((640, 1008), (1396, 1562)): c.slab('WarningBlank', 'cluster', cu((a + b) / 2), cv(777), (b - a) * KPX, 46 * KPX, 1.6, 0, .6, .3)


# ----------------------------------------------------------------------------------------------- centre console
def cheeks():
    """Side walls of the stack; they sweep into the low walls along the tunnel."""
    p = rounded([(1650, 806), (1725, 806), (1836, 531), (2322, 506), (2336, 264), (1650, 264)], [0, 12, 120, 22, 8, 0], 9)
    p = dens(p, 45)
    taper = lambda x: np.interp(x, [1790, 1960, 2330], [1, .86, .76])
    for s, nm in ((1, 'L'), (-1, 'R')):
        V, F = extrude(Polygon(p), 28, 9, 4, None if Q.get('light') else 60)
        inner = V[:, 2]
        W = np.c_[V[:, 0], s * (108 + inner) * taper(V[:, 0]), V[:, 1]]
        add('ConsoleCheek' + nm, 'interior', W, _hand(F, (1, 0, 0), (0, 0, 1), (0, s, 0)), **IN)
        q = p[(p[:, 0] > 1712) & (p[:, 1] > 300)] ; q = q[np.argsort(-q[:, 1] + q[:, 0])]
        W = np.r_[np.c_[q[:, 0], s * 108.2 * taper(q[:, 0]), q[:, 1]], np.c_[q[:, 0] - 40, s * 108.2 * taper(q[:, 0]), q[:, 1] - 40]]
        k = len(q); add('ConsoleCheekInner' + nm, 'interior', W, [(i, i + 1, i + 1 + k, i + k)[::-s] for i in range(k - 1)], **IN)
    box('ConsoleEnd', 'interior', (2318, 0, 380), (24, 172, 236), 4, **IN)


def stack():
    f = STACK
    f.solid('StackBack', 'dash', sbox(-109, -296, 109, 2), 2, -6)
    f.prism('StackCap', 'wood', [(0, -4), (1, 3), (-3, 8), (-15, 8.5), (-17.5, 7), (-17.5, -4)], -107, 107, .5)
    f.prism('StackTrim0', 'chrome', [(-19.2, -4), (-19.2, 7.6), (-17.8, 7.6), (-17.8, -4)], -107, 107)
    f.solid('SwitchPanel', 'wood', sbox(-107, -61, 107, -19.4), 6.5, -4, .3)
    f.prism('StackTrim1', 'chrome', [(-62.6, -4), (-62.6, 7.6), (-61.2, 7.6), (-61.2, -4)], -107, 107)
    g = f.at(0, -40.3, 2.5)
    for nm, u, what, led in (('RearHeater', -90.8, 'rear_heat', 'tint_amber'), ('Headrests', -70.5, 'headrest', None), ('Recirculation', -25.8, 'recirc', 'tint_red'), ('Hazard', -4, 'hazard', None), ('CabinLight', 88, 'cabin_light', None)):
        g.slab('SwitchWell', 'black', u, 0, 19, 39.5, .4, 0, 2)
        g.rocker('Switch' + nm, u, 0, 16.6, 37, 5.2, 1.8, 'lamp_hazard' if nm == 'Hazard' else 'switch', what, 9.6 if nm != 'Hazard' else 11, led=led, marks='SwitchSigns' if nm != 'Hazard' else 'HazardSign')
    climate(f)
    radio(f.at(0, -189.5, 0))
    f.solid('AshtrayFrame', 'wood', rr(210, 74, 5, 0, -259), 7, -4, 1.2)
    f.solid('AshtrayDoor', 'wood', rr(172, 54, 5, 0, -257), 2.6, 3, 1.2)
    f.mark('AshtrayGap', 'black', rr(175, 57, 6, 0, -257), 3.15)


def climate(f):
    slots = unary_union([rr(20, 56, 3, -79, -105), rr(101, 32, 3, -10, -121), rr(24, 61, 3, 66, -109)])
    f.solid('ClimatePanel', 'wood', rr(212, 93, 11, 0, -110).difference(slots), 11, -4, 1.4)
    f.solid('ClimateWell', 'black', rr(200, 80, 2, 0, -110), .5, -3)
    f.wheel('TemperatureWheel', 'switch', -76.5, -105, 32, 11, 13, 1)
    for m, a, b in (('tint_red', -34, -14), ('print', -14, 14), ('tint_blue', 14, 34)): f.band('TemperatureScale_' + m, m, -82, -78.2, -105, 32, 13, 90 - b, 90 - a)
    f.solid('TemperatureTrim', 'chrome', sbox(-88.6, -132, -87.4, -78), 8, 0)
    for nm, what, i in (('Defrost', 'demist', 0), ('FaceVents', 'blow1', 1), ('Bilevel', 'blow2', 2), ('FootVents', 'blow3', 3), ('Off', '0', 4)):
        u = -46.7 + 18.35 * i; f.slab('ClimateKey' + nm, 'switch', u, -121, 17.3, 27, 13.5, -3, 1.4, 1.1); f.mark('ClimateKeyEdges', 'hub', rr(.7, 23, 0, u + 7.6, -121), 10.65)
        (f.print('ClimateSigns', '0', 9.5, u - .6, -121, n=10.75, stroke=.2) if what == '0' else f.sign('ClimateSigns', what, 12.2, u - .6, -121, n=10.75))
    f.solid('ClimateTrim', 'chrome', unary_union([sbox(-60.6, -137, -59.4, -106), sbox(-60.6, -137.8, 40.6, -136.6), sbox(54, -139.6, 55.2, -79), sbox(54, -140, 78, -138.8)]), 8, 0)
    for i, (nm, v) in enumerate((('FanHigh', -89.5), ('FanAuto', -109), ('FanLow', -128.5))):
        f.slab('ClimateKey' + nm, 'switch', 66, v, 20, 18.4, 13.5, -3, 1.4, 1.1); f.mark('ClimateKeyEdges', 'hub', rr(.7, 14.5, 0, 74.8, v), 10.65)
        if i == 1: f.print('ClimateSigns', 'AUTO', 4.4, 65.4, v, n=10.75, stroke=.2, wide=.8)
        else: f.sign('ClimateSigns', 'fan', 13 if i == 0 else 9.5, 65.4, v, n=10.75)


def radio(f):
    U, W = (lambda x: (x - 700) / 6.9), (lambda y: (210 - y) / 6.9)
    f.solid('RadioSurround', 'dash', rr(212, 59, 3), 4, -4, 1); f.solid('Radio', 'switch', rr(184, 55, 2), 6, -1, 1)
    b = lambda nm, x0, y0, x1, y1, h=2.4, mat='key': f.slab('RadioKey' + nm, mat, U((x0 + x1) / 2), W((y0 + y1) / 2), (x1 - x0) / 6.9, (y1 - y0) / 6.9, h, 5, .8, .5)
    say = lambda t, x, y, h, n=7.6, **k: f.print('RadioText', t, h, U(x), W(y), n=n, **{**dict(stroke=.17), **k})
    for i, t in enumerate('12345MS'): b(t, 225 + 118 * i, 45, 331 + 118 * i, 98); say(t, 278 + 118 * i, 71, 4.4)
    for i, t in enumerate(('T', 'TP')): b(t, 1060 + 112 * i, 45, 1160 + 112 * i, 98); say(t, 1110 + 112 * i, 71, 4., mat='tint_red')
    b('Balance', 110, 125, 325, 205); b('Search', 1060, 150, 1255, 215)
    say('L', 150, 165, 3.6); say('R', 288, 165, 3.6); f.mark('RadioText', 'print', rr(1.2, 7, 0, U(220), W(165)), 7.6)
    f.mark('RadioText', 'print', unary_union([rr(17, .7, 0, U(1157), W(135))] + [Polygon([(U(1157) + s * 11, W(135)), (U(1157) + s * 7.4, W(135) + 1.8), (U(1157) + s * 7.4, W(135) - 1.8)]) for s in (-1, 1)]), 5.3)
    f.mark('RadioLed', 'lamp_radio_led', rr(13.5, 4.8, .5, U(412), W(163)), 5.4); f.print('RadioLed', 'STEREO', 2.4, U(412), W(163), 'dial_face', 5.6, .16, wide=.8)
    f.solid('RadioDisplayFrame', 'plastic', rr(53, 16.5, 1, U(692), W(167)).difference(rr(47.4, 12, .6, U(692), W(167))), 1.4, 5, .4)
    f.mark('RadioDisplay', 'lamp_radio_lcd', rr(48, 12.6, 0, U(692), W(167)), 5.3); f.print('RadioDigits', 'FM 98.4', 6.6, U(692), W(167), 'dial_face', 5.5, .15)
    for i in range(9): f.slab('RadioGrille', 'plastic', U(962), W(125 + 11 * i), 21, .8, .9, 5, 0, .2)
    b('VolumeLever', 90, 238, 312, 284, 7.5); b('ToneLever', 1055, 262, 1268, 302, 7.5)
    for nm, x0, x1 in (('Eject', 330, 505), ('Back', 512, 672), ('Forward', 680, 860), ('Bar', 870, 1035)): b(nm, x0, 232, x1, 272)
    f.sign('RadioText', 'tape', 6.4, U(400), W(252), n=7.6)
    for x, s in ((570, 180), (800, 0)):
        for d in (-1.9, 1.9): f.mark('RadioText', 'print', Polygon([(U(x) + d + np.cos(np.radians(s + a)) * 2, W(252) + np.sin(np.radians(s + a)) * 2) for a in (0, 120, 240)]), 7.6)
    b('In', 205, 318, 316, 358); say('EIN', 260, 338, 3.); b('Tape', 1058, 318, 1168, 358); say('TAPE', 1113, 338, 3.)
    b('CassetteFlap', 330, 302, 1035, 388, 1.8)
    f.print('RadioText', 'BECKER', 3.1, U(690), W(327), n=7, wide=1.25, stroke=.2); f.print('RadioText', 'GRAND PRIX ELECTRONIC', 3.1, U(690), W(358), n=7, wide=1.25, stroke=.2)


def tunnel():
    """Wooden top of the console: selector gate, window switches, mirror joystick, seat heating."""
    f = TUNNEL; x2v = lambda x: 2070 - x
    w = lambda x: 107 * np.interp(x, [1790, 1960, 2330], [1, .86, .76])
    xs = np.linspace(1822, 2308, 12)
    f.solid('ConsoleWood', 'wood', Polygon([(-w(x), x2v(x)) for x in xs] + [(w(x), x2v(x)) for x in xs[::-1]]), 8, -8, 0)
    f.mark('ConsoleGaps', 'black', unary_union([sbox(-w(x) + 1, x2v(x) - .4, w(x) - 1, x2v(x) + .4) for x in (1872, 2112)]), .3)
    g = f.at(0, x2v(1992))                                        # selector gate
    g.solid('SelectorFrame', 'plastic', rr(112, 196, 14, 0, 0, 6).difference(rr(94, 178, 9, 0, 0, 5)), 7, -1, 3, 3)
    slot = Polygon([(31, 58), (21, 58), (21, 36), (16, 36), (16, 8), (21, 8), (21, -22), (27, -22), (27, -58), (36, -58), (36, -16), (31, -16), (31, 14), (26, 14), (26, 30), (31, 30)]).buffer(1.2, 3)
    g.solid('SelectorPlate', 'switch', rr(98, 182, 9).difference(slot), 1.2, .2, 0); g.mark('SelectorSlot', 'black', rr(80, 150), .35)
    for t, v in (('P', 58), ('R', 33), ('N', 17), ('D', 0), ('3', -20), ('2', -50)): g.print('SelectorSigns', t, 9.5, 2, v, n=1.6, stroke=.19)
    g.solid('SelectorModeTrack', 'black', rr(9, 54, 4, -27, -34), .5, 1.2); g.slab('SelectorModeKnob', 'switch', -27, -48, 13, 16, 8, 1.4, 3, 2)
    g.print('SelectorSigns', 'S', 5.4, -27, 4, n=1.6, stroke=.19); g.print('SelectorSigns', 'E', 5.4, -27, -69, n=1.6, stroke=.19)
    a = g.p(26, 58, 0)                                            # lever in P
    limb('SelectorLever', 'switch', [a, a + [-3, 0, 45], a + [0, 1, 88], a + [6, 2, 112]], [5, 6, 10, 17], [5, 7, 11, 15], up=(1, 0, 0), m=14, n=12)
    ellipsoid('SelectorKnob', 'dash', a + [10, 3, 124], (44, 23, 17), rot('y', 12), 24, 14, .8)
    g.at(26, 58, 112).turned('SelectorBoot', 'chrome', [(5.4, -109), (5.4, -92), (0, -92)])
    for s, side in ((1, 'R'), (-1, 'L')):                          # u > 0 is the passenger side
        for nm, x in (('Front', 2158), ('Rear', 2238)):
            q = f.at(s * 50, x2v(x), 0); q.slab('SwitchWell', 'black', 0, 0, 23, 45, .4, 0, 3)
            q.prism('WindowSwitch' + nm + side, 'switch', [(-21, 0), (-20, 7.4), (-18, 7.8), (0, 5.2), (18, 7.8), (20, 7.4), (21, 0)], -10.5, 10.5, .9)
            q.at(0, 0, 0).mark('WindowSigns', 'print', rotate(icon('window', 17), 90, origin=(0, 0)), .3, lambda u, v: 5.2 + 2.6 * np.abs(v) / 18)
        q = f.at(s * 58, x2v(1852), 0, 0); q.slab('SwitchWell', 'black', 0, 0, 40, 19, .4, 0, 3)
        for k, d in enumerate((-9.4, 9.4)):
            q.slab(f'SeatHeatingKey{side}{k}', 'switch', d, 0, 17.8, 16.5, 6, 0, 1.5, 1); q.sign('WindowSigns', 'seat', 9, d, 1, n=6.3); q.mark('WindowSigns', 'tint_amber', Polygon(circ(.9, 8, (d + 6, -5.6))), 6.3)
    q = f.at(0, x2v(2198)); q.slab('SwitchWell', 'black', 0, 32, 14, 19, .4, 0, 3); q.slab('WindowLockout', 'switch', 0, 32, 11.5, 16.5, 6.5, 0, 2, 1.2); q.mark('WindowSigns', 'tint_red', Polygon(circ(1.5, 10, (0, 35))), 6.8)
    q.solid('MirrorSwitchFrame', 'chrome', rr(37, 37, 4).difference(rr(33.4, 33.4, 3)), 2.2, 0, .5); q.slab('MirrorSwitchWell', 'switch', 0, 0, 34, 34, .8, 0, 3)
    q.turned('MirrorJoystick', 'switch', [(11, .6), (6.5, 3), (6, 10), (8.5, 13), (8, 15), (0, 16)], seg=24)
    for a in range(4): q.at(0, 0, 0, 90 * a).mark('WindowSigns', 'print', Polygon([(-2, 12.6), (2, 12.6), (0, 15.4)]), 1.)


# -------------------------------------------------------------------------------------- left and right of the column
def lights():
    f = Face((1732, 600, 750), (0, 0, 1))
    f.solid('LightPanel', 'plastic', rr(124, 96, 5, -3), 14, -8, 1.5)
    f.mark('LightPanelLines', 'black', rr(120, 1.2, 0, -3, -22), 6.3)
    k = f.at(-18, 11, 6)
    k.turned('LightKnobRing', 'plastic', [(25, 0), (25, 1.4), (23.5, 2), (21, 1), (0, 1)], seg=40)
    k.turned('LightKnob', 'switch', [(20, .5), (19.4, 6), (18.4, 7), (0, 7)], seg=36); k.slab('LightKnobGrip', 'switch', 0, 0, 11, 38, 17, 1, 5, 3)
    k.mark('LightKnobPointer', 'print', Polygon([(-2.3, 5), (2.3, 5), (.7, 15.5), (-.7, 15.5)]), 18.3); k.mark('LightKnobPointer', 'tint_amber', Polygon(circ(2.4, 14, (0, 0))), 18.3)
    for a, t in ((158, 'P-'), (124, '-P'), (90, '0'), (58, 'side_lamps'), (24, 'low_beam')):
        u, v = 32 * np.cos(np.radians(a)), 30.5 * np.sin(np.radians(a))
        k.print('LightSigns', t.replace('-', ''), 6, u, v, stroke=.19) if len(t) < 3 else k.sign('LightSigns', t, 9.5, u, v)
        if '-' in t: s = -1 if t[0] == 'P' else 1; k.mark('LightSigns', 'print', Polygon([(u + s * 6.4, v), (u + s * 3.4, v + 1.9), (u + s * 3.4, v - 1.9)]), .3)
    f.sign('LightSigns', 'fog_front', 9.5, 15, -10, n=6.3); f.sign('LightSigns', 'fog_rear', 9.5, 15, 1.5, n=6.3)
    w = f.at(38, 13, 6)                                            # headlamp range
    w.solid('RangeFrame', 'switch', rr(26, 58, 3).difference(rr(9, 32, 2, -4, 0)), 1.6, 0, .6); w.mark('SwitchHole', 'black', rr(9, 32, 0, -4, 0), .2); w.wheel('RangeWheel', 'switch', -4, 0, 21, 7.4, 6, 1)
    for i in range(4): w.print('LightSigns', str(i), 4.4, 6.6, 12 - 8 * i, n=1.9, stroke=.18)
    w.sign('LightSigns', 'level', 9, 0, 22.5, n=1.9)
    f.slab('ParkBrakeRelease', 'switch', 0, -35, 100, 21, 9, 4, 3, 2.5); f.sign('LightSigns', 'park_brake', 13, -26, -35, n=13.3)
    # ignition lock
    g = Face((1730, 196, 765), (0, 0, 1))
    g.solid('IgnitionPlate', 'plastic', rr(84, 66, 6), 12, -7, 1.6)
    g.turned('IgnitionRing', 'switch', [(21, 4), (21, 7), (19.5, 8), (14, 6.5), (0, 6.5)], u=-6, seg=36)
    g.turned('IgnitionLock', 'chrome', [(12, 6), (12, 9), (11, 10), (9, 10), (8.4, 9), (0, 9)], u=-6, seg=32)
    k = g.at(-6, 0, 0, 35)                                         # lock and key stand at 0
    k.mark('IgnitionSlot', 'black', rr(2.4, 10), 9.3); k.slab('IgnitionKeyBlade', 'chrome', 0, 0, 1.8, 8.4, 9, 8, .4, .3)
    k.prism('IgnitionKeyHead', 'plastic', rounded([(-5.5, 13), (5.5, 13), (12, 21), (13, 40), (7, 46), (-7, 46), (-13, 40), (-12, 21)], [1, 1, 5, 6, 6, 6, 6, 5], 4), -3.1, 3.1, 1.3, 2)
    for t, a in (('0', 125), ('1', 90), ('2', 55), ('3', 20)): g.print('LightSigns', t, 5, -6 + 26 * np.cos(np.radians(a)), 26 * np.sin(np.radians(a)), n=5.3, stroke=.18)


# ----------------------------------------------------------------------------------------------- steering wheel
def steering():
    ex, ax = np.array([0, -1., 0]), WHEEL_AX
    f = Face(WHEEL_C, (0, 0, 1) - ax[2] * ax, ex)
    torus('SteeringRim', 'wheel', 192, 14.5, WHEEL_C, (0, 1, 0), f.ey, n=84, m=14, **IN)
    k = .94
    pad = Polygon(rounded(np.array([(-134, 40), (-126, 56), (0, 62), (126, 56), (134, 40), (122, -62), (102, -84), (0, -90), (-102, -84), (-122, -62)]) * k, [14, 26, 0, 26, 14, 14, 24, 0, 24, 14], 6))
    dome = lambda u, v: 7 * (1 - (u / 130) ** 2) * (1 - ((v + 14) / 80) ** 2)
    f.solid('AirbagPad', 'dash', pad, 44, -62, 13, 5, 13, dome); top = lambda u, v: -18 + dome(u, v)
    f.solid('AirbagPadBack', 'plastic', pad.buffer(-3), 14, -74, 0)
    c = f.at(0, -8); R = 33
    f.turned('StarRecess', 'plastic', [(R + 1.6, 6.4), (R + 1.2, 8.2), (R - 1.2, 8.2), (R - 2.4, 6.6), (0, 6.6)], v=-8, n=-18, seg=56)
    star('SteeringStar', 'chrome', 27, 2.6, c.p(0, 0, -11.2), c.ex, c.ey, c.en, **IN); torus('SteeringStarRing', 'chrome', 27.5, 1.9, c.p(0, 0, -10), c.ex, c.ey, n=48, m=8, **IN)
    for s in (-1, 1):                                             # split lines of the airbag cover
        f.mark('AirbagSplit', 'black', Polygon(dens([(s * (R + 2), -9), (s * 119, -9), (s * 119, -10.6), (s * (R + 2), -10.6)], 8)), .4, top)
    f.mark('AirbagSplit', 'black', Polygon(dens([(-.8, -8 - R - 2), (.8, -8 - R - 2), (.8, -80), (-.8, -80)], 6)), .4, top)
    f.print('AirbagText', 'AIRBAG', 8.5, 0, -60, 'hub', .4, .16, f=top, wide=1.35)
    for s in (-1, 1):
        limb(f'SteeringSpokeU{s}', 'dash', [f.p(s * 100, 18, -38), f.p(s * 140, 22, -30), f.p(s * 186, 30, -2)], [21, 18, 15], [9, 8, 7], up=ax, n=9, m=16, power=.7)
        limb(f'SteeringSpokeL{s}', 'dash', [f.p(s * 92, -62, -40), f.p(s * 122, -88, -30), f.p(s * 153, -112, -2)], [19, 17, 14], [9, 8, 7], up=ax, n=9, m=16, power=.7)
    limb('ColumnShroud', 'plastic', [f.p(0, -14, -70), f.p(0, -14, -100), f.p(0, -14, -190), f.p(0, -6, -262)], [58, 66, 72, 74], [50, 58, 62, 60], up=f.ey, n=10, m=28, power=.55)
    # combination lever and cruise control, both on the left of the column
    limb('ComboLever', 'switch', [f.p(-50, -30, -92), f.p(-112, -36, -84), f.p(-162, -40, -72), f.p(-190, -42, -66)], [6, 7, 9, 9.5], [5, 5.5, 6.5, 6.5], up=ax, n=12, m=14)
    limb('ComboLeverTip', 'plastic', [f.p(-190, -42, -66), f.p(-203, -43, -63), f.p(-207, -43.3, -62.4)], [9.8, 9.8, 7], [6.8, 6.8, 5], up=ax, n=6, m=14)
    q = Face(f.p(-170, -40.6, -61.6), f.ey, unit(f.p(-112, -36, -84) - f.p(-190, -42, -66)))
    for t, u in (('0', 14), ('I', 7), ('II', -1)): q.print('LeverSigns', t, 6, u, 0, n=.5, stroke=.19)
    q.sign('LeverSigns', 'wiper', 7.5, -11, 0, n=.5)
    limb('CruiseLever', 'switch', [f.p(-52, 18, -94), f.p(-110, 26, -88), f.p(-150, 31, -80)], [4.5, 5.5, 7], [4, 4.5, 5.5], up=ax, n=8, m=12)
    limb('CruiseLeverTip', 'plastic', [f.p(-150, 31, -80), f.p(-160, 32.3, -78), f.p(-163, 32.7, -77.6)], [7.2, 7.2, 5], [5.7, 5.7, 4], up=ax, n=5, m=12)


def footwell():
    pr = [(1600, 648), (1500, 640), (1452, 590), (1440, 470), (1462, 360), (1530, 285), (1640, 262), (1700, 261)]
    y = np.linspace(-742, 742, 9)
    loft('Footwell', 'carpet', [np.c_[0 * y + px, y, 0 * y + pz] for px, pz in pr], flip=True, smooth=60, **IN)


def pedals():
    for nm, y, z, w, h, a in (('Brake', 335, 415, 74, 50, 35), ('Accelerator', 225, 385, 46, 118, 35), ('ParkBrake', 640, 470, 58, 46, 30)):
        f = Face.tilted((1560, y, z), a); f.slab('Pedal' + nm, 'rubber', 0, 0, w, h, 9, 0, 6, 2)
        for i in range(int(h // 9)): f.slab('PedalRibs' + nm, 'rubber', 0, -h / 2 + 7 + 9 * i, w - 14, 3, 1.6, 9, 1, .6)
        tube('PedalArm' + nm, 'plastic', [f.p(0, 0, -1), f.p(0, 30, -40), (1480, y, z + 190)], 7, 8, **IN)


def dashboard(): body(); flush()
def instruments(): cluster(); lights(); flush()
def console(): cheeks(); stack(); tunnel(); flush()
def controls(): steering(); pedals(); footwell(); flush()
