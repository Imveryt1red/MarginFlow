"""Seats, door trims and everything overhead."""
import numpy as np
from .surface import *
from .meshkit import *
from .facework import *

bell = lambda d, w: np.exp(-(d / w) ** 2)
INNER = 58                                                    # door card, measured inwards from the body side


# ------------------------------------------------------------------------------------------------------- seats
def cushion(name, f, outline, h, field, bevel=34, grid=13, back=0.):
    """Upholstered pad: outline in the plane of f, top shaped by field(u, v), piping round the edge, flat back if wanted."""
    P = dens(outline, 24); g = Polygon(P)
    f.solid(name, 'leather', g, h, 0, bevel, 5, None if Q.get('light') else grid, None if Q.get('light') else field, smooth=60)
    if back:
        r = Face(f.o, f.ey, -f.ex); r.solid(name + 'Shell', 'leather', Polygon(P * [-1, 1]), back, 0, min(30, back * .7), 4, 60, smooth=60)
    if not Q.get('light'):
        c = np.array(g.buffer(-bevel * .30).exterior.coords)[:-1]; n = h - bevel * .29 + field(c[:, 0], c[:, 1])
        sweep(name + 'Piping', 'piping', f.place(np.c_[c, n]), circ(2.6, 7), normals=np.tile(f.en, (len(c), 1)), closed=True, **IN)


def shape(half, n=60):
    """Smooth symmetric outline from the points of its right half, listed from the bottom to the top."""
    h = curve(half, n); return np.r_[h, (h * [-1, 1])[-2:0:-1]]


def pleats(u, v, hw, v0, v1, step, deep=6.):
    """Transverse seams of the centre panel plus the two seams that divide it from the side bolsters."""
    m = sstep(v0 - 5, v0 + 5, v) * (1 - sstep(v1 - 5, v1 + 5, v)); c = (1 - sstep(hw - 6, hw, np.abs(u)))
    s = (v - v0) / step; d = (s - np.round(s)) * step
    return -deep * m * c * bell(d, 6.5) + 2.5 * m * c * np.cos(2 * np.pi * (s - .5)) - deep * bell(np.abs(u) - hw, 7) * m


def front_seat(nm, y, side):
    x = 1985.
    f = Face((x + 10, y, 452), (1, 0, -.13), (0, 1, 0))                       # cushion: v runs to the rear
    out = rounded([(-245, 0), (245, 0), (252, 300), (232, 520), (-232, 520), (-252, 300)], [70, 70, 0, 60, 60, 0], 9)
    side_b = lambda u, a, b: sstep(a, b, np.abs(u))
    cushion(nm + 'Cushion', f, out, 92, lambda u, v: 24 * side_b(u, 140, 205) * sstep(-20, 160, v) - 14 * bell(v - 380, 150) * (1 - side_b(u, 120, 170)) + pleats(u, v, 145, 60, 470, 82))
    f.solid(nm + 'Skirt', 'leather', Polygon(dens(out * [.985, .985] + [0, 4], 40)), 60, -58, 0)
    f.solid(nm + 'Base', 'plastic', rr(400, 420, 30, 0, 270), 95, -150, 8)
    a = np.radians(17); b = Face((x + 498, y, 508), (np.sin(a), 0, np.cos(a)), (0, 1, 0))    # backrest, looking forward
    out = shape([(0, -40), (165, -40), (208, -22), (232, 60), (250, 200), (247, 380), (226, 485), (182, 556), (110, 587), (0, 593)])
    fb = lambda u, v: (34 * side_b(u, 140, 210) * sstep(-10, 120, v) * (1 - sstep(330, 560, v)) + 14 * bell(v - 130, 130) * (1 - side_b(u, 110, 170))
                       + pleats(u, v, 142, 20, 440, 84) - 5 * bell(v - 440, 7) * (1 - side_b(u, 138, 145)))
    cushion(nm + 'Back', b, out, 66, fb, back=62)
    r = Face(b.p(0, 0, -62), b.ey, (0, -1, 0)); r.solid(nm + 'MapPocket', 'leather', rr(330, 250, 30, 0, 170), 9, -2, 5, 3, 60)
    r.mark(nm + 'PocketGap', 'black', rr(300, 3, 1, 0, 291), 7.3)
    R = np.c_[b.en, b.ex, b.ey]
    ellipsoid(nm + 'Headrest', 'leather', b.p(0, 690, 4), (50, 128, 92), R, 36, 22, .58)
    if not Q.get('light'):
        t = np.linspace(0, 2 * np.pi, 48, endpoint=False); sg = lambda q: np.sign(q) * np.abs(q) ** .58
        for s in (-1, 1):
            ring = np.array([b.p(sg(np.cos(k)) * 121, 690 + sg(np.sin(k)) * 87, 4 + s * 30) for k in t]); sweep(nm + f'HeadrestPiping{s}', 'piping', ring, circ(2.4, 6), normals=np.tile(b.en, (48, 1)), closed=True, **IN)
    for s in (-1, 1): tube(nm + f'HeadrestPost{s}', 'chrome', [b.p(s * 62, 575, 0), b.p(s * 62, 640, 0)], 6, 10, **IN)
    q = Face((x + 430, y - side * 270, 470), (-.2, 0, 1), (0, -1, 0))          # belt buckle on the tunnel side
    q.slab(nm + 'BuckleStalk', 'plastic', 0, -45, 24, 130, 12, -12, 4, 3)
    q.slab(nm + 'Buckle', 'plastic', 0, 45, 32, 62, 24, -18, 5, 4); q.slab(nm + 'BuckleButton', 'hazard', 0, 58, 25, 30, 5, 5, 2, 1.2)
    q.print('BuckleText', 'PRESS', 4.6, 0, 58, n=10.4, stroke=.18)
    h = Face((x + 300, y + side * 262, 400), (0, 0, 1), (-side, 0, 0)); h.slab(nm + 'RecliningCover', 'plastic', 0, 0, 330, 66, 14, 0, 18, 5)


def armrest():
    f = Face((2300, 0, 548), (1, 0, -.02), (0, 1, 0))
    out = rounded([(-74, 0), (74, 0), (70, 330), (-70, 330)], [34, 34, 10, 10], 8)
    cushion('CentreArmrest', f, out, 74, lambda u, v: 3 * bell(u, 60), 26, 18, back=44)


def bench():
    w = 655.
    f = Face((2760, 0, 440), (1, 0, -.12), (0, 1, 0))
    out = rounded([(-w, 0), (w, 0), (w + 6, 260), (w - 30, 520), (-w + 30, 520), (-w - 6, 260)], [70, 70, 0, 40, 40, 0], 9)
    seatc = lambda u: np.abs(np.abs(u) - 352)                                 # distance from the middle of either place
    fc = lambda u, v: 16 * sstep(150, 250, seatc(u)) - 12 * bell(v - 330, 160) * (1 - sstep(120, 220, seatc(u))) + pleats(seatc(u), v, 165, 60, 470, 82)
    cushion('BenchCushion', f, out, 100, fc, grid=16)
    f.solid('BenchBase', 'carpet', rr(1290, 470, 20, 0, 260), 175, -178, 6)
    a = np.radians(23); b = Face((3262, 0, 480), (np.sin(a), 0, np.cos(a)), (0, 1, 0))
    out = shape([(0, -30), (w - 90, -30), (w - 45, -12), (w - 14, 80), (w + 3, 220), (w - 6, 380), (w - 34, 472), (w - 88, 532), (w - 170, 558), (0, 562)], 90)
    fb = lambda u, v: (18 * sstep(150, 250, seatc(u)) * (1 - sstep(380, 540, v)) + 10 * bell(v - 130, 130) * (1 - sstep(110, 180, seatc(u))) + pleats(seatc(u), v, 160, 20, 430, 82)
                       - 9 * bell(np.abs(u) - 104, 7) * (1 - sstep(440, 450, v)) - 7 * bell(v - 445, 7) * (np.abs(u) < 104))
    cushion('BenchBack', b, out, 70, fb, grid=16, back=30)
    b.slab('BenchArmrestStrap', 'piping', 0, 428, 46, 26, 6, 82, 4, 2)
    for s in (1, -1):
        ellipsoid(f'BenchHeadrest{s}', 'leather', b.p(s * 370, 612, 8), (40, 130, 62), np.c_[b.en, b.ex, b.ey], 30, 18, .6)
        for k in (-1, 1): tube(f'BenchHeadrestPost{s}{k}', 'chrome', [b.p(s * 370 + k * 50, 530, 6), b.p(s * 370 + k * 50, 580, 6)], 5, 8, **IN)
        for k, d in ((0, 190), (1, 130)):
            q = Face((3212, s * d, 560), (.3, 0, 1), (0, 1, 0)); q.slab(f'RearBuckle{s}{k}', 'plastic', 0, 0, 30, 56, 20, 0, 5, 4); q.slab(f'RearBuckleButton{s}{k}', 'hazard', 0, 12, 23, 26, 4, 19.5, 2, 1.2)


# ------------------------------------------------------------------------------------------------------- doors
class Door(Face):
    """Plane of a door seen from inside; it follows the curve of the door card."""
    def __init__(s, side, xc, zc): super().__init__((xc, 0, zc), (0, 0, 1), (-side, 0, 0)); s.side = side
    def place(s, V):
        P = s.o + V[:, :1] * s.ex + V[:, 1:2] * s.ey
        return np.c_[P[:, 0], s.side * (y_side(P[:, 0], P[:, 2], False) - INNER - V[:, 2]), P[:, 2]]
    def p(s, u, v, n=0.): return s.place(np.array([[u, v, n]], float))[0]


def folds(u, v): return 2.6 * np.sin(u / 5.2 + 1.3 * np.sin(u / 31) + .5 * np.sin(v / 37 + u / 50))


def door(side, rear):
    """All positions are (x, z) of the car; the plane's u runs forward on the left door and rearward on the right one."""
    T = 'Rear' if rear else 'Front'; T += 'L' if side > 0 else 'R'
    d = Door(side, 0, 0); X = lambda pts: Polygon([(-side * x, z) for x, z in pts])
    a, b, ax = (2545, 3215, 2640) if rear else (1560, 2435, 2010)
    G = None if Q.get('light') else 45
    sill = rounded([(a, 868), (b + (90 if rear else 0), 868), (b + (90 if rear else 0), 900), (a, 900)], 7); d.solid('DoorSill' + T, 'interior', X(dens(sill, 50)), 15, 0, 6, 3)
    d.solid('DoorWood' + T, 'wood', X(dens([(ax + 12, 832), (b, 832), (b, 862), (ax + 30, 862)], 60)), 10, 0, 3, 3)
    ins = rounded([(ax - (0 if rear else 62), 690), (b - 10, 690), (b - 10, 822), (ax + 18, 822)] if not rear else [(ax + 30, 690), (b - 10, 690), (b - 10, 822), (ax + 4, 822)], 12)
    d.solid('DoorInsert' + T, 'leather', X(dens(ins, 40)), 6, 0, 3, 2, None if Q.get('light') else 9, None if Q.get('light') else (lambda u, v: folds(u, v) * sstep(690, 712, v) * (1 - sstep(800, 822, v))), smooth=60)
    low = rounded([(a, 300), (b, 300), (b, 655), (ax - 40 if not rear else ax, 655), (a, 610)], [30, 30, 14, 60, 20]); d.solid('DoorLower' + T, 'interior', X(dens(low, 45)), 9, 0, 4, 3, G)
    # armrest with the pull that sweeps up into the handle module
    m0, m1 = (2552, 2652) if rear else (1688, 2022)
    pts = [(m0 + 72, 806), (m0 + 90, 762), (m0 + 140, 706), (m0 + 240, 682), (b - 130, 680), (b - 24, 680)] if rear else [(1846, 806), (1872, 762), (1930, 706), (2040, 682), (2240, 680), (b - 24, 680)]
    limb('Armrest' + T, 'interior', [d.p(-side * x, z, n) for (x, z), n in zip(pts, (14, 24, 32, 36, 36, 30))], [13, 17, 28, 40, 40, 34], [13, 14, 17, 21, 21, 18], up=(.35, 0, 1), n=30, m=18, power=.75)
    # handle module: well, chrome lever, seat controls
    mod = rounded([(m0 + 26, 798), (m1 - 6, 798), (m1 + 14, 866), (m0, 866)], [10, 6, 6, 14]); d.solid('DoorHandleModule' + T, 'plastic', X(dens(mod, 40)), 13, 0, 3, 3)
    hx = m0 + 62
    well = rounded([(hx - 40, 808), (hx + 36, 808), (hx + 44, 857), (hx - 46, 857)], 9); d.mark('DoorHandleWell' + T, 'black', X(well), 13.3)
    d.solid('DoorHandleRim' + T, 'switch', X(well).buffer(2.5).difference(X(well)), 3, 12.5, .8)
    d.solid('DoorHandleLever' + T, 'chrome', X(rounded([(hx - 34, 814), (hx - 20, 814), (hx + 26, 838), (hx + 28, 850), (hx - 30, 850)], 5)), 7, 14, 2.5, 3)
    if not rear: seat_switches(T, side)
    else:
        u = -side * (m1 - 14 + 40)
        d.slab('RearWindowPlate' + T, 'plastic', u, 846, 60, 24, 12, 0, 4, 2)
        d.slab('RearWindowSwitch' + T, 'switch', u, 846, 42, 17, 5, 12, 3, 1.4); d.sign('DoorSigns', 'window', 14, u, 846, n=17.3)
        d.slab('RearAshtray' + T, 'plastic', -side * 2740, 630, 92, 26, 22, 8, 5, 3); d.slab('RearAshtrayLid' + T, 'chrome', -side * 2740, 640, 84, 5, 2, 30, 1, .6)
    # map pocket, courtesy reflector, lock pin
    c = (a + b) / 2 + (0 if rear else 60); w = 400 if rear else 620
    d.solid('DoorPocket' + T, 'interior', X(dens(rounded([(c - w / 2, 330), (c + w / 2, 330), (c + w / 2, 505), (c - w / 2, 505)], [30, 30, 12, 12]), 45)), 34, 6, 11, 4, G)
    d.mark('DoorPocketGap' + T, 'black', X(dens(rounded([(c - w / 2 + 14, 508), (c + w / 2 - 14, 508), (c + w / 2 - 14, 530), (c - w / 2 + 14, 530)], 8), 45)), 9.4)
    d.slab('DoorReflector' + T, 'optic_red', -side * (b - 60), 575, 62, 20, 3, 8, 3, 1.2)
    o = d.p(-side * (b - 40 if not rear else b - 60), 899, 12); tube('LockPin' + T, 'switch', [o, o + [0, 0, 26]], 4.5, 10, **IN)


def seat_switches(T, side):
    """Power seat controls drawn as a little seat, with the memory keys."""
    S = lambda u: -side * 1950 + u
    d = Door(side, 0, 0); c = 832
    d.solid('SeatPanel' + T, 'switch', rr(112, 50, 6, S(0), c), 2, 12.5, .8)
    fl = -1 if side > 0 else 1                                                # the little seat faces forward: right on the left door
    F = lambda pts: Polygon([(S(-fl * u), c + v) for u, v in pts])
    d.solid('SeatKeyCushion' + T, 'key', F(rounded([(-24, -16), (18, -16), (22, -6), (-22, -3)], 2.5)), 6, 14, 1.4)
    d.solid('SeatKeyBack' + T, 'key', F(rounded([(-36, -4), (-25, -1), (-30, 17), (-40, 15)], 2.5)), 6, 14, 1.4)
    d.solid('SeatKeyHead' + T, 'key', F(rounded([(-46, 4), (-43, 16), (-49, 18), (-52, 6)], 1.6)), 5, 14, 1)
    for i, t in enumerate('M12'):
        u = S(-4 + 17 * i); d.slab(f'SeatMemoryKey{t}' + T, 'key', u, c + 12, 14, 13, 4, 14, 2, 1); d.print('DoorSigns', t, 6.5, u, c + 12, n=18.3, stroke=.18)
    d.mark('DoorSigns', 'lamp_green', Polygon(circ(1.8, 10, (S(44), c + 12))), 14.8)


# ---------------------------------------------------------------------------------------------------- overhead
def overhead():
    zin = lambda x, y=0.: float(z_roof(np.array([x]), np.array([abs(y)]))[0]) - 25
    def plane(x, y): return Face((x, y, zin(x, y)), (1, 0, (zin(x + 40, y) - zin(x - 40, y)) / 80))
    f = plane(2070, 0)
    f.solid('OverheadConsole', 'interior', rr(178, 128, 18), 20, -2, 7, 4)
    for s in (-1, 1): f.at(s * 58, 14, 17).turned(f'ReadingLamp{s}', 'plastic', [(18, 0), (18, 2.5), (16.5, 3.4), (14.5, 2), (0, 2)], seg=32); f.at(s * 58, 14, 17).turned(f'ReadingLens{s}', 'optic_white', [(14.4, 1.6), (12, 3.8), (6, 5), (0, 5.4)], seg=28)
    f.slab('DomeLamp', 'optic_white', 0, 26, 68, 34, 5, 17, 6, 2.5); f.solid('DomeLampRim', 'plastic', rr(75, 41, 8, 0, 26).difference(rr(68, 34, 6, 0, 26)), 4, 17, 1)
    for u, nm, what in ((-26, 'Dome', 'cabin_light'), (26, 'Sunroof', 'level')):
        f.slab('SwitchWell', 'black', u, -28, 34, 26, .4, 18, 3)
        if nm == 'Dome': f.rocker('SwitchDome', u, -28, 30, 22, 4, 1.2, 'switch', what, 8.5, marks='OverheadSigns', n=18)
        else:
            f.slab('SwitchSunroof', 'switch', u, -28, 30, 22, 5.5, 18, 2, 1.2); f.solid('SwitchSunroofGrip', 'key', rr(8, 20, 2, u, -28), 4, 23, 1.2)
            for s in (-1, 1): f.mark('OverheadSigns', 'print', Polygon([(u + s * 13, -28), (u + s * 7.5, -24.4), (u + s * 7.5, -31.6)]), 23.8)
    for s in (-1, 1):
        g = plane(2052, s * 330).at(0, 0, 6)
        k = rounded([(-185, -62), (185, -62), (185, 62), (-185, 62)], [22, 22, 14, 14], 6); g.solid(f'SunVisor{s}', 'dial', Polygon(dens(k, 40)), 15, 0, 6, 4)
        tube(f'SunVisorRod{s}', 'plastic', [g.p(-180 * 1, -56, 7), g.p(180, -56, 7)], 5.5, 10, **IN)
        g.slab(f'SunVisorClip{s}', 'plastic', s * 196, -56, 26, 18, 14, 0, 4, 3)
    # inside mirror with the dipping lever
    softbox('RearViewMirror', 'plastic', (1968, 0, 1268), (34, 288, 62), 15, 6, rot=rot('y', -10), **IN)
    solid('RearViewGlass', 'mirror', rr(274, 48, 12, n=6), .6, (1985.4, 0, 1265), (0, 1, 0), (.17, 0, .98), (.98, 0, -.17), **IN)
    tube('RearViewStem', 'plastic', [(1962, 0, 1292), (1950, 0, 1352)], 9, 10, **IN)
    m = Face((1978, 0, 1230), (.17, 0, .98)); m.slab('RearViewLever', 'switch', 0, 0, 26, 18, 9, -6, 4, 3)
    # grab handles with coat hooks above the doors
    for nm, s, x in (('FrontR', -1, 2150), ('RearL', 1, 2930), ('RearR', -1, 2930)):
        z = 1312.; y = lambda xx, zz: s * (float(y_glass(np.array([xx]), np.array([zz]))[0]) - 34)
        P = [(x - 105, z - 2), (x - 92, z - 14), (x, z - 20), (x + 92, z - 14), (x + 105, z - 2)]
        limb('GrabHandle' + nm, 'interior', [np.array([a, y(a, b) - s * k, b]) for (a, b), k in zip(P, (-6, 16, 22, 16, -6))], [11, 10, 10, 10, 11], [6, 6, 7, 6, 6], n=22, m=12)


def belts():
    for s in (-1, 1):
        for nm, x, top, bot in (('Front', 2478, 1165, 330), ('Rear', 3440, 1090, 640)):
            yi = lambda z: float(y_glass(np.array([x]), np.array([z]))[0]) - 38 if z > 905 else float(y_side(np.array([x]), np.array([z]), False)[0]) - 78
            zs = np.array([top, 1000, 880, 700, bot]) if nm == 'Front' else np.array([top, 1040, 995])
            P = np.array([(x + (top - z) * (-.02 if nm == 'Front' else -.5), s * min(yi(z), yi(880) if z < 905 else 9999), z) for z in zs])
            sweep(f'Belt{nm}{s}', 'belt', curve(P, 16), rrect(46, 1.8), up=(0, 1, 0), **IN)
            softbox(f'BeltAnchor{nm}{s}', 'plastic', P[0], (54, 18, 40), 7, 4, **IN)


def shelf():
    xs = np.linspace(3420, 4085, 12); y = np.interp(xs, [3420, 3700, 3960, 4085], [700, 690, 640, 480])
    z = lambda x: 985 + (x - 3500) * .05
    loft('ParcelShelf', 'carpet', [np.c_[xs, y * s, z(xs)] for s in (-1, 1)], **IN)
    f = Face((3800, 0, z(3800)), (1, 0, .05), (0, 1, 0))
    for s in (-1, 1):
        f.slab(f'ShelfSpeaker{s}', 'plastic', s * 430, 0, 170, 170, 14, -2, 26, 6)
        for i in range(9): f.mark('ShelfSpeakerSlots', 'black', rr(130 - 8 * abs(i - 4), 4, 2, s * 430, (i - 4) * 15), 12.4)
    f.slab('FirstAidLid', 'carpet', 0, 10, 330, 190, 5, -1, 12, 3)


def seats():
    front_seat('SeatDriver', 372, 1); front_seat('SeatPassenger', -372, -1); armrest(); flush()


def rear(): bench(); shelf(); belts(); flush()


def doors():
    for s in (1, -1):
        for r in (False, True): door(s, r)
    flush()


def roof(): overhead(); flush()
