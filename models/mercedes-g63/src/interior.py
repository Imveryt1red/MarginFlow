"""Cabin: shell, dashboard, console, steering wheel, seats, door cards."""
from lib import *
import exterior as X
from shapely import affinity as af
from shapely.geometry import box
from shapely.ops import unary_union

q = lambda p: list(p.exterior.coords)[:-1]
PIVOT = {'steering': (.39, 1.128, 1.300)}


def face(x, y, z, tilt=0., yaw=0.):
    """Local frame looking at the occupants: a = their right, b = up, c = out."""
    t, w = math.radians(tilt), math.radians(yaw)
    r = np.array((-math.cos(w), math.sin(w), 0)); n = np.array((math.sin(w), math.cos(w), 0))
    return frame((x, y, z), r, np.array((0, 0, 1)) * math.cos(t) - n * math.sin(t))


def pl(M, d=0.): return lambda u, v: M(np.stack([np.asarray(u, float), np.asarray(v, float), np.full_like(np.asarray(u, float), float(d))], -1))
def at(M, a, b, c=0.): return lambda p: M(np.asarray(p, float) + (a, b, c))


def boxuv(k): return lambda uv: uv / k


# ================================================================== shell
def shell():
    g = X.FRAME[0]; S = X.off(X.quarter, -64); qw = Polygon([(X.u_of_y(a, b), b) for a, b in X.QWIN])
    wl = [[(X.UC + X.RC * k * math.pi / 8, 500), (X.UC + X.RC * k * math.pi / 8, 1900)] for k in range(5)]
    g2 = g.difference(qw.buffer(-3)).intersection(box(640, 520, 3700, 1835)).buffer(-1)
    for part, mt in ((g2.intersection(box(0, 1240, 9e3, 3e3)), 'headliner'), (g2.intersection(box(0, 0, 9e3, 1238)), 'plastic')):
        for p in polys(part): panel(q(p), S, mt, holes=[list(i.coords)[:-1] for i in p.interiors], prof=[(-2, 0), (0, 2), (0, 8)], grid=90, lines=wl, flip=True, mirror=True)
    # D-pillar trim: closes the corner between the side lining and the tailgate frame
    for z0, z1, mt in ((1239, 1838, 'headliner'), (690, 1239, 'plastic')):
        P = []
        for z in np.linspace(z0, z1, 9):
            yr = float(X.Yr(z)); xw = float(X.W(yr - X.RC, z)); P.append([(xw - i, yr - j, z) for i, j in ((64, 230), (68, 150), (76, 116), (92, 94), (116, 82), (150, 76), (xw - 556, 75))])
        gridmesh(np.array(P), mt, angle=50, mirror=True, flip=True)
    # window reveals
    def reveal(w, surf, group='body', mirror=True, d1=66, flip=False):
        w = Polygon(w); panel(q(w.buffer(1)), X.off(surf, -9, flip), 'black_satin', group, [q(w.buffer(-4))], prof=[(0, 0), (0, d1 - 9)], grid=120, mirror=mirror, flip=flip)
    reveal(q(qw), X.quarter)
    for d in (X.FDOOR, X.RDOOR):                                                        # weatherstrip covering the shut line from inside
        D = Polygon(d); panel(q(D.buffer(16)), X.off(X.side, -77), 'rubber', holes=[q(D.buffer(-15))], prof=[(-5, 0), (-1.5, 1.5), (0, 5), (0, 15)], grid=120, flip=True, mirror=True)
    # headliner and roof frame
    H = lambda x, y: np.stack([np.asarray(x, float), np.asarray(y, float), 1812 + 22 * (1 - (np.asarray(x, float) / 700) ** 2) + 0 * np.asarray(y, float)], -1)
    panel(rrect(0, 2215, 1480, 2500, 70), H, 'headliner', prof=[(-20, 0), (-6, 6), (0, 20), (0, 40)], grid=120, flip=True)
    # floor, tunnel, toe board, rear bulkhead, boot
    fl = [(-760, 566), (-300, 566), (-190, 590), (-150, 700), (150, 700), (190, 590), (300, 566), (760, 566)]
    pf = rnd([(a, b, 40) for a, b in fl], False, n=4)
    P = np.array([[(x, y, z + max(0, 940 - y) * .55 * (abs(x) > 150)) for x, z in pf] for y in (690, 800, 940, 1500, 1960, 2000)]); gridmesh(P, 'carpet', angle=40, flip=True)
    rbox((0, 2060, 640), (1500, 180, 150), 30, 'carpet'); rbox((0, 2560, 640), (1500, 900, 150), 30, 'carpet'); rbox((0, 3240, 700), (1060, 760, 60), 14, 'carpet')
    for sx in (1,): rbox((660, 3010, 840), (300, 760, 340), 60, 'plastic', mirror=True); rbox((700, 3420, 760), (240, 330, 180), 20, 'plastic', mirror=True)
    rbox((0, 3590, 696), (1100, 50, 30), 8, 'alu')
    for x in (-360, -120, 120, 360): rbox((x, 3240, 732), (18, 660, 6), 2, 'alu', seg=1)
    # sill plates
    for y0, y1 in ((790, 1640), (1790, 2260)): rbox((846, (y0 + y1) / 2, 530), (70, y1 - y0, 8), 3, 'alu', mirror=True)
    # sills under the doors, inside
    P = np.array([[(x, y, z) for x, z in ((880, 526), (806, 528), (770, 560))] for y in (690, 2560)]); gridmesh(P, 'plastic', mirror=True, angle=40)
    # visors, mirror, overhead console, grab handles, lamps
    for sx in (1,): rbox((380, 1075, 1800), (420, 150, 18), 8, 'headliner', mirror=True, M=frame((380, 1068, 1794), (1, 0, 0), (0, 1, .16)))
    rbox(None, (200, 26, 70), 12, 'black_satin', M=frame((0, 1010, 1705), (1, 0, .0), (0, 1, .12))); panel(rrect(0, 0, 184, 58, 12), pl(face(0, 1024, 1706, -7), 0), 'mirror', r=1.5, t=3); tube([(0, 1000, 1720), (0, 962, 1770)], 9, 'black_satin', up=(1, 0, 0))
    rbox((0, 960, 1765), (150, 60, 70), 16, 'black_satin')
    rbox((0, 1180, 1822), (230, 190, 22), 9, 'headliner')
    for x in (-62, 62): panel(rrect(x, 1200, 70, 60, 16), lambda u, v: np.stack([u, v, np.full_like(u, 1809.)], -1), 'white', r=2, t=6, flip=True)
    for k in range(4): rbox((-48 + k * 32, 1140, 1809), (24, 20, 6), 2, 'piano', seg=1)
    for y in (1330, 2130, 3000):
        p = smooth3([(716, y - 120, 1800), (700, y - 104, 1776), (690, y, 1768), (700, y + 104, 1776), (716, y + 120, 1800)], 24); sweep(p, rnd([(-9, -5, 4), (9, -5, 4), (9, 5, 4), (-9, 5, 4)], n=3), 'headliner', up=(1, 0, 0), mirror=True)
    # belts on the B- and C-pillars
    for y, z0 in ((1706, 1600), (2620, 1560)):
        x = float(X.W(y, z0)) - 82; rbox((x, y, z0), (18, 46, 66), 8, 'plastic', mirror=True)
        P = np.array([[(float(X.W(y, z)) - 84 - k, y + d, z) for d in (-23, 23)] for z, k in zip(np.linspace(z0, 640, 9), (8, 9, 9, 8, 7, 6, 5, 4, 3))]); gridmesh(P, 'black_satin', mirror=True); gridmesh(P, 'black_satin', mirror=True, flip=True)
        rbox((x - 9, y, z0 - 210), (10, 56, 34), 5, 'plastic', mirror=True)


# ================================================================== dashboard
yf = pch([(880, 850), (940, 900), (1050, 955), (1150, 985), (1235, 1000), (1255, 1000), (1330, 985), (1372, 945)])


def vent(M, r, g='body'):
    th = np.linspace(0, 2 * math.pi, 57)[:-1]; ring = lambda rr, d: [tuple(p) for p in M(np.stack([rr * np.cos(th), rr * np.sin(th), np.full(56, float(d))], -1))]
    loft([ring(r + 4, -4), ring(r + 4, 3), ring(r + 1, 6), ring(r - 2, 4), ring(r - 3, -22)], 'chrome', g, cap=(False, False), angle=40)
    loft([ring(r - 3, -18), ring(1, -20)], 'under', g, cap=(False, True))
    for k in range(12):
        t = 2 * math.pi * k / 12; c, s = math.cos(t), math.sin(t); L = lambda a, b, d: (a * c - b * s, a * s + b * c, d)
        B = [L(9, -1.1, -16), L(r - 3, -2.6, -16), L(r - 3, 2.6, -16), L(9, 1.1, -16)]; T = [L(9, -.8, 0), L(r - 3, -1.6, 2), L(r - 3, 1.6, 2), L(9, .8, 0)]
        add(M(B + T), [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], 'trim', g, angle=20)
    panel(rrect(0, 0, r * .62, r * .34, r * .165), pl(M, 5), 'chrome', g, r=r * .025, t=20, holes=[rrect(0, 0, r * .44, r * .18, r * .085)]); panel(rrect(0, 0, r * .42, r * .18, r * .085), pl(M, 3), 'black_satin', g, r=.6, t=4)


def dash():
    # main moulding: padded top, face, knee area
    prof = rnd([(640, 1296), (760, 1352, 90), (944, 1374, 26), (986, 1330, 60), (1001, 1246, 40), (984, 1150, 60), (900, 940, 40), (760, 930)], False, n=8); xs = np.linspace(-772, 772, 60)
    P = np.array([[(x, y - 26 * (abs(x) / 772) ** 3 * (z > 940), z - 14 * (abs(x) / 772) ** 4) for y, z in prof] for x in xs]); gridmesh(P, 'leather', flip=True)
    P2 = np.array([[(x, y, z) for y, z in ((960, 1090), (900, 938), (740, 915), (690, 900))] for x in xs]); gridmesh(P2, 'plastic', flip=True, angle=40)
    Y = lambda x, z: float(yf(z)) - 26 * (abs(x) / 772) ** 3
    st = lambda x, z, d=0.: (x, Y(x, z) + d, z)
    # stitched seams across the pad
    for z0, y0 in ((1376.2, 930),):
        for a, b in ((-740, -170), (610, 740)):
            for x in np.arange(a, b, 11): rbox((x, y0, 1376.4 - 14 * (abs(x) / 772) ** 4), (6.5, 1.6, 1.8), .7, 'stitch', seg=1)
    # aluminium strip that runs from the outer vent to the centre stack, both sides
    def strip(xa, xb, z0, z1):
        xx = np.linspace(xa, xb, 40); sec = rnd([(z0, 0), (z0, 7, 3), (z1, 7, 3), (z1, 0)], False, n=3); gridmesh(np.array([[(x, Y(x, z) + d, z) for z, d in sec] for x in xx]), 'trim', flip=xa < xb, angle=50)
    strip(-752, -128, 1226, 1247); strip(128, 752, 1226, 1247)
    amb = np.array([[(x, Y(x, z) + 4, z) for z in (1220, 1224)] for x in np.linspace(-752, 752, 60)]); gridmesh(amb, 'ambient', flip=True)
    # outer vents in rounded-square bezels
    for sx in (1, -1):
        M = face(sx * 676, Y(676, 1292) + 4, 1292, 8, sx * -9); panel(rrect(0, 0, 128, 118, 34), pl(M, 8), 'trim', holes=[circ(0, 2, 45, 48)], r=5, t=22, prof=[(-9, 0), (-3.5, 1.6), (-1, 4.5), (0, 9), (0, 26)]); vent(at(M, 0, 2, 5), 42)
    # passenger grab handle in carbon
    p = smooth3([st(-500, 1300, -10), st(-490, 1303, 34), st(-440, 1305, 56), st(-340, 1305, 60), st(-240, 1305, 56), st(-190, 1303, 34), st(-180, 1300, -10)], 40); sweep(p, rnd([(-11, -15, 7), (11, -15, 7), (11, 15, 7), (-11, 15, 7)], n=4), 'leather', up=(0, 0, 1))
    M = face(-340, Y(340, 1305) + 71.5, 1305, 0); panel(rrect(0, 0, 214, 20, 6), pl(M, .5), 'carbon', r=1, t=3, uvs=boxuv(22)); panel(rrect(88, 0, 30, 9, 3), pl(M, 1.4), 'chrome', r=.6, t=2)
    # widescreen cockpit: hood, frame and two displays
    M = face(210, 1012, 1336, 9)
    out = rnd([(-392, -84, 34), (366, -84, 34), (366, 76, 30), (-392, 76, 30)], n=6); panel(out, pl(M, 2), 'leather', holes=[rrect(-13, -4, 706, 142, 20)], prof=[(-9, 0), (-4, 1.6), (-1, 5), (0, 10), (0, 76)], grid=80)
    hs = rnd([(0, 74, 4), (26, 76, 8), (28, 88, 8), (-70, 97, 30), (-150, 86)], False, n=4); xx = np.linspace(-398, 372, 30)
    R = [[tuple(M((x, b - 16 * abs((x + 13) / 385) ** 10, c))) for c, b in hs] for x in xx]
    gridmesh(np.array(R), 'leather', rim=(3, 10), flip=False); gridmesh(np.array(R) - (0, 0, 6), 'leather', flip=True)
    panel(rrect(-13, -4, 706, 142, 20), pl(M, -8), 'piano', r=2, t=8)
    uv = lambda x0, x1, z0, z1: (lambda p: np.stack([(p[:, 0] - x0) / (x1 - x0), (p[:, 1] - z0) / (z1 - z0)], 1))
    panel(rrect(-182, -4, 330, 124, 8), pl(M, -7), 'dials', prof=[(0, 0)], uvs=uv(-347, -17, -66, 58), grid=100); panel(rrect(163, -4, 330, 124, 8), pl(M, -7), 'screen', prof=[(0, 0)], uvs=uv(-2, 328, -66, 58), grid=100)
    for k in range(68): rbox(tuple(M((-380 + k * 11, -78, 6.5))), (6.5, 1.6, 1.8), .7, 'stitch', seg=1)
    # centre vents with the three differential locks
    M = face(0, 1006, 1178, -10); panel(rrect(0, 0, 316, 104, 34), pl(M, 14), 'trim', holes=[circ(-104, 0, 42, 44), circ(104, 0, 42, 44), rrect(0, 0, 92, 78, 8)], prof=[(-8, 0), (-3, 1.5), (-1, 4), (0, 8), (0, 50)], grid=60)
    for a in (-104, 104): vent(at(M, a, 0, 11), 40)
    panel(rrect(0, 0, 96, 82, 8), pl(M, 4), 'piano', r=1, t=4)
    for k in (-1, 0, 1):
        rbox(None, (26, 44, 12), 3, 'black_satin', M=at(M, k * 29, 2, 9)); rbox(None, (24, 9, 5), 1.6, 'chrome', M=at(M, k * 29, -15, 15)); rbox(None, (12, 1.6, 2), .6, 'white', M=at(M, k * 29, 12, 15), seg=1); rbox(None, (1.6, 14, 2), .6, 'white', M=at(M, k * 29, 8, 15), seg=1)
        rbox(None, (5, 2.4, 2), .6, 'reflector', M=at(M, k * 29, 19, 15), seg=1)
    # climate bar and the analogue clock
    M = face(0, 984, 1100, -14); panel(rrect(0, 0, 268, 40, 10), pl(M, 18), 'piano', r=2, t=46, grid=60); panel(rrect(0, 0, 272, 44, 12), pl(M, 17), 'chrome', holes=[rrect(0, 0, 265, 37, 9)], r=1, t=6, grid=80)
    for a, b in ((-128, -44), (-38, 38), (44, 128)):
        n = 2 if b - a < 80 else 4; w = (b - a) / n
        for k in range(n): rbox(None, (w - 2.4, 12, 9), 2, 'chrome', M=at(M, a + w * (k + .5), -7, 20)); rbox(None, (9, 1.6, 1), .4, 'white', M=at(M, a + w * (k + .5), 9, 18.4), seg=1)
    M = face(0, 966, 1050, -16); panel(rnd([(-118, -20, 9), (118, -20, 9), (128, 20, 9), (-128, 20, 9)], n=4), pl(M, 20), 'piano', r=2, t=46, grid=60); panel(rnd([(-120, -22, 10), (120, -22, 10), (131, 22, 10), (-131, 22, 10)], n=4), pl(M, 19), 'chrome', holes=[rnd([(-116, -18, 8), (116, -18, 8), (126, 18, 8), (-126, 18, 8)], n=4)], r=1, t=6, grid=80)
    panel(circ(0, 0, 21, 48), pl(M, 25), 'chrome', holes=[circ(0, 0, 18.6, 48)], r=1, t=8); panel(circ(0, 0, 19, 40), pl(M, 24), 'clock', prof=[(0, 0)], uvs=uv(-19, 19, -19, 19))
    for a in (-92, -66, -40, 40, 66, 92): rbox(None, (15, 1.8, 1), .5, 'white', M=at(M, a, 0, 20.3), seg=1)
    # start button and light switch
    M = face(176, Y(176, 1200) + 2, 1196, -6); panel(rrect(0, 0, 84, 50, 14), pl(M, 9), 'trim', holes=[circ(0, 0, 18.5, 36)], prof=[(-5, 0), (-2, 1), (0, 5), (0, 22)]); panel(circ(0, 0, 17.6, 36), pl(M, 11), 'black_satin', r=1.5, t=10); emboss(text_polys('START', 6.4), pl(M, 11), 'white', h=.4, r=.1)
    M = face(676, Y(676, 1180) + 4, 1186, -8, -9); panel(circ(0, 0, 27, 40), pl(M, 8), 'chrome', holes=[circ(0, 0, 23, 40)], r=1.5, t=12); panel(circ(0, 0, 22, 40), pl(M, 12), 'black_satin', r=2, t=14)
    # glovebox shut line and lower pads
    M = face(-430, Y(430, 1090) + 1, 1088, -17); panel(rrect(0, 0, 500, 176, 22), pl(M, 8), 'leather', r=6, t=20, grid=80); rbox(None, (84, 12, 8), 3, 'chrome', M=at(M, 0, 58, 10))
    M = face(470, Y(470, 1080) + 1, 1066, -18); panel(rrect(0, 0, 420, 150, 22), pl(M, 6), 'leather', r=6, t=20, grid=80)
    # defroster grille, speaker dots
    for k in range(36): rbox((-525 + k * 30, 724, 1338), (22, 40, 5), 2, 'black_satin', seg=1)
    # pedals and dead pedal
    for x, w, h, z in ((300, 62, 150, 690), (440, 96, 64, 740)):
        M = frame((x, 838, z), (1, 0, 0), (0, -.55, .83)); rbox(None, (w, h, 14), 5, 'alu', M=lambda p, M=M: M(np.asarray(p, float) * (1, 1, 1)))
        for a in range(3):
            for b in range(5 if h > 100 else 2): rbox(None, (w / 3 - 8, 9, 5), 2, 'rubber', M=lambda p, M=M, a=a, b=b, h=h, w=w: M(np.asarray(p, float) + ((a - 1) * w / 3, (b - (2 if h > 100 else .5)) * 26, -8)), seg=1)
        tube([(x, 830, z + 40), (x, 760, z + 220)], 9, 'under', up=(1, 0, 0))


# ================================================================== centre console
def console():
    zt = pch([(930, 985), (1000, 962), (1090, 916), (1180, 900), (1430, 896), (1440, 896)]); wd = lambda y: 122 - 6 * sstep(960, 1400, y) - 0
    ys = np.linspace(935, 1436, 26); sec = lambda y: [(-wd(y) - 26, 600), (-wd(y) - 20, float(zt(y)) - 40), (-wd(y) - 12, float(zt(y)) - 6), (-wd(y), float(zt(y)) + 2)]
    for sg in (1, -1): gridmesh(np.array([[(sg * x, y, z) for x, z in sec(y)] for y in ys]), 'leather', flip=sg < 0, angle=50)
    S = lambda x, y: np.stack([np.asarray(x, float), np.asarray(y, float), zt(y)], -1); u = lambda uv: uv / 24.
    panel([(-118, 942), (118, 942), (112, 1428), (-112, 1428)], S, 'carbon', prof=[(0, 0)], grid=24, uvs=u)
    for sg in (1, -1):                                                                  # silver rails
        P = np.array([[(sg * (wd(y) + a), y, float(zt(y)) + b) for a, b in rnd([(9, -6), (8, 7, 4), (-6, 7, 4), (-8, 0)], False, n=3)] for y in ys]); gridmesh(P, 'trim', flip=sg < 0, angle=50)
    rbox((0, 1434, 899), (244, 14, 12), 4, 'trim')
    # touch controller with its palm rest and button wings
    c = rnd([(-52, 1215, 22), (52, 1215, 22), (60, 1370, 30), (-60, 1370, 30)], n=6); R = []
    for k, h in ((1.0, 0), (1.0, 12), (.97, 22), (.9, 29), (.78, 33), (.4, 36), (.02, 37)): R.append([(x * k, 1296 + (y - 1296) * k, float(zt(y)) + h + (1370 - y) * .02) for x, y in c])
    loft(R, 'piano', cap=(False, True), angle=60); rbox((0, 1290, 934.5), (96, 9, 3), 1.4, 'chrome'); rbox((0, 1338, 931.5), (104, 5, 3), 1.4, 'chrome')
    loft([[(x * 1.06, 1296 + (y - 1296) * 1.04, float(zt(y)) + h) for x, y in c] for h in (0, 5, 7)], 'chrome', cap=(False, False)); P = smooth3([(-46, 1216, 918), (-30, 1204, 934), (0, 1200, 938), (30, 1204, 934), (46, 1216, 918)], 20); tube(P, 5, 'chrome', up=(0, 1, 0))
    for sg in (1, -1):
        w = [(sg * a, b) for a, b in ((66, 1206), (100, 1206), (100, 1300), (76, 1356), (66, 1366))]; w = [(p[0], p[1], 7) for p in w]; o = Polygon(rnd(w, n=4)); panel(q(o), X.off(S, 3), 'chrome', r=1, t=4, holes=[q(o.buffer(-2.6))]); panel(q(o.buffer(-2)), X.off(S, 2.2), 'piano', r=.6, t=3)
        rbox((sg * 83, 1226, 905), (26, 12, 7), 3, 'chrome')
        for k in range(3): rbox((sg * 82, 1256 + k * 27, 903.4), (22 - k * 3, 1.6, .8), .3, 'white', seg=1)
    # lid of the front stowage bin
    lid = Polygon(rrect(0, 1078, 208, 176, 12)); panel(q(lid), X.off(S, .4), 'under', holes=[q(lid.buffer(-1.6))], prof=[(0, 0)], grid=30, step=20)
    rbox(tuple(S(0., 1156.) + (0, 0, 3)), (64, 9, 6), 2.5, 'chrome')
    # split armrest, rear vents
    for sg in (1, -1): rbox((sg * 61, 1622, 932), (118, 352, 56), 20, 'leather', seg=5)
    for x in (-117, 117):
        for y in np.arange(1462, 1786, 11): rbox((x, y, 947), (1.6, 6.5, 1.6), .6, 'stitch', seg=1)
    rbox((0, 1622, 770), (240, 366, 300), 26, 'leather'); M = face(0, 1806, 830, 0); panel(rrect(0, 0, 200, 110, 20), pl(M, 2), 'trim', r=3, t=10, holes=[circ(-48, 18, 31, 40), circ(48, 18, 31, 40)]); [vent(at(M, a, 18, 1), 28) for a in (-48, 48)]; panel(rrect(0, -36, 150, 22, 6), pl(M, 4), 'piano', r=1, t=4)


# ================================================================== steering wheel
def steering():
    g = 'steering'; M = frame((390, 1128, 1300), (-1, 0, 0), (0, -.42, .907)); r = 183.; pts = []
    for t in np.linspace(0, 2 * math.pi, 121)[:-1]:
        x, y = r * math.sin(t), r * math.cos(t); y = -153 - (y + 153) * .06 if y < -153 else y; pts.append((x, y, 0))
    pts = np.array(pts); k = 5; w = np.ones(2 * k + 1) / (2 * k + 1); sm = np.stack([np.convolve(np.concatenate([pts[-k:, i], pts[:, i], pts[:k, i]]), w, 'valid') for i in range(3)], 1)
    up = unit(M(np.array([[0, 0, 1.]])) - M(np.zeros((1, 3))))[0]
    sweep(M(sm), [(17.5 * math.cos(a), 15.5 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 21)[:-1]], 'leather', g, up=up, closed=True, angle=70)
    for a in (0,): sweep(M(np.array([(r * math.sin(t), r * math.cos(t), 0) for t in np.linspace(-.035, .035, 6)])), [(18.2 * math.cos(a), 16.2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 21)[:-1]], 'leather2', g, up=up, angle=70)
    th = np.linspace(0, 2 * math.pi, 49)[:-1]; ring = lambda rr, d, sy=1.: [tuple(p) for p in M(np.stack([rr * np.cos(th), rr * sy * np.sin(th) - 4, np.full(48, float(d))], -1))]
    loft([ring(66, -34), ring(70, -12), ring(69, 4), ring(62, 15), ring(48, 22), ring(28, 26), ring(.5, 27)], 'leather', g, cap=(True, True), angle=60); M2 = at(M, 0, -4, 25.5); loft([[tuple(p) for p in M2(np.stack([26 * k_ * np.cos(th), 26 * k_ * np.sin(th), np.full(48, d)], -1))] for k_, d in ((1, -4), (1, 1.2), (.94, 2))], 'black_gloss', g, cap=(False, True)); star(23, at(M2, 0, 0, 1.6), 'chrome', g, depth=5, ring=.12)
    # side spokes with switch pads
    for sg in (1, -1):
        s = Polygon(rnd([(sg * 58, 26, 6), (sg * 128, 34, 16), (sg * 172, 22, 10), (sg * 172, -14, 10), (sg * 126, -34, 16), (sg * 58, -30, 6)], n=5)); panel(q(s), pl(M, 2), 'black_satin', g, r=5, t=22, back='black_satin'); p = Polygon(rnd([(sg * 72, 17, 9), (sg * 126, 25, 12), (sg * 146, 6, 10), (sg * 122, -22, 12), (sg * 72, -20, 9)], n=5)); panel(q(p), pl(M, 5), 'trim', g, r=2, t=5)
        rbox(None, (34, 12, 7), 3, 'chrome', g, M=at(M, sg * 100, -4, 6)); panel(rrect(sg * 100, 13, 40, 9, 3), pl(M, 6.4), 'piano', g, r=.8, t=2); panel(rrect(sg * 100, -17, 34, 6, 2), pl(M, 6.2), 'piano', g, r=.6, t=2)
        # paired lower spokes
        a = [M((sg * 30, -56, -2)), M((sg * 36, -96, 4)), M((sg * 44, -132, 4)), M((sg * 48, -162, 0))]; sweep(smooth3(a, 16), rnd([(-13, -7, 4), (13, -7, 4), (10, 7, 5), (-10, 7, 5)], n=3), 'trim', g, up=up)
        # shift paddles
        pd = Polygon(rnd([(sg * 78, 50, 8), (sg * 128, 66, 14), (sg * 146, 20, 12), (sg * 134, -26, 12), (sg * 92, -20, 8)], n=5)); panel(q(pd), pl(M, -24), 'alu', g, r=2, t=7, back='alu')
    panel(rrect(0, -150, 84, 30, 6), pl(M, 17.5), 'trim', g, r=2, t=34, back='trim'); emboss(af.translate(amg_polys(9), 0, -150), pl(M, 17.5), 'black_gloss', g, h=.7, r=.15)
    # column and stalks belong to the body
    c0, c1 = M((0, -4, -34)), M((0, -10, -150)); tube([c0, c1], 44, 'black_satin', seg=24, up=(1, 0, 0))
    for sg, b in ((-1, 6), (1, 10), (-1, -34)):
        tube([M((sg * 40, b, -58)), M((sg * 150, b + 8, -50))], 6.5, 'black_satin', up=(0, 1, 0)); rbox(None, (30, 16, 14), 5, 'black_satin', M=at(M, sg * 156, b + 8, -50)); rbox(None, (5, 17, 15), 2, 'chrome', M=at(M, sg * 141, b + 7.4, -50))


# ================================================================== seats
def pad(M, w, L, th, bol=34, ins=.60, quilt=True, crown=8, ends=.16, taper=None, nx=None, ny=None, mats=('leather2', 'leather'), px=74., py=128., mirror=False, back=.45):
    """Upholstered cushion: local x across, y along, z out of the seat face."""
    nx = nx or 74; ny = ny or 72; hw = w / 2
    s = np.linspace(-1, 1, nx); s = np.sign(s) * np.abs(s) ** .92; t = .5 - .5 * np.cos(np.linspace(0, math.pi, ny)); t = .55 * np.linspace(0, 1, ny) + .45 * t
    Sx, Tt = np.meshgrid(s, t); wd = np.ones_like(Tt) if taper is None else np.interp(Tt, *zip(*taper)); x = Sx * hw * wd; y = Tt * L
    a = np.abs(Sx); e = lambda q_, p=2.6: np.clip(1 - np.clip(q_, 0, 1) ** p, 0, 1) ** (1 / p)
    edge = e(np.clip((a - .80) / .20, 0, 1)) * e(np.clip((ends - np.minimum(Tt, 1 - Tt)) / ends, 0, 1))
    z = th * edge + bol * sstep(ins - .02, ins + .20, a) * edge * sstep(1.0, .86, a) + crown * (1 - (a / ins).clip(0, 1) ** 2) * edge
    d = np.abs(a - ins) * hw * wd; z -= 5.5 * np.exp(-(d / 5) ** 2) * edge                                  # welt seam
    inside = (a < ins - .015) & (Tt > ends * .55) & (Tt < 1 - ends * .55)
    if quilt:
        X_, Y_ = x / px, (y - L / 2) / py
        for q_ in (X_ + Y_, X_ - Y_):
            f = np.abs(q_ - np.round(q_)) * px / math.sqrt(1 + (px / py) ** 2); z += np.where(inside, 3.4 * (1 - np.exp(-(f / 11) ** 2)) - 3.4, 0) * 1.0
    P = np.stack([x, y, z], -1)
    # closed back shell
    B = np.stack([x * .97, y * .985 + L * .0075, -th * back * edge], -1)
    N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))); NB = -unit(np.cross(np.gradient(B, axis=1), np.gradient(B, axis=0)))
    V = np.concatenate([P.reshape(-1, 3), B.reshape(-1, 3)]); NN = np.concatenate([N.reshape(-1, 3), NB.reshape(-1, 3)]); k = nx * ny; F = [[], []]
    for i in range(ny - 1):
        for j in range(nx - 1):
            f = (i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1, (i + 1) * nx + j); mid = .5 * (s[j] + s[j + 1]); F[0 if abs(mid) < ins else 1].append(f)
            if i % 2 == 0 and j % 2 == 0 and i + 2 < ny + 1 and j + 2 < nx + 1:
                i2, j2 = min(i + 2, ny - 1), min(j + 2, nx - 1); F[1].append((k + i * nx + j, k + i2 * nx + j, k + i2 * nx + j2, k + i * nx + j2))
    rim = [j for j in range(nx)] + [(i + 1) * nx - 1 for i in range(1, ny)] + [(ny - 1) * nx + j for j in range(nx - 2, -1, -1)] + [i * nx for i in range(ny - 2, 0, -1)]
    for a_, b_ in zip(rim, rim[1:] + rim[:1]): F[1].append((a_, k + a_, k + b_, b_))
    W3 = M(V); N3 = M(NN) - M(np.zeros(3))
    for f, mt in zip(F, mats):
        if not f: continue
        u = np.unique(np.concatenate([np.array(q_) for q_ in f])); re = np.zeros(len(V), int); re[u] = np.arange(len(u)); add(W3[u], [tuple(int(re[i]) for i in q_) for q_ in f], mt, 'body', N3[u], mirror=mirror)


def front_seat():
    x0 = 390.; tilt = math.radians(21)
    cu = frame((x0, 1600, 852), (-1, 0, 0), (0, -1, .10)); pad(cu, 520, 520, 62, bol=36, taper=[(0, .90), (.3, 1), (.8, .99), (1, .93)], mirror=True)
    up = (0, math.sin(tilt), math.cos(tilt)); bk = frame((x0, 1588, 872), (1, 0, 0), up)          # z = x cross y points forward
    pad(bk, 520, 650, 66, bol=44, taper=[(0, .90), (.25, .98), (.62, 1.0), (.86, .84), (1, .62)], ends=.12, mirror=True, back=.75, ny=84)
    hd = frame(tuple(bk((0, 668, 4))), (1, 0, 0), (0, math.sin(tilt * .55), math.cos(tilt * .55))); pad(hd, 226, 196, 44, bol=10, quilt=False, ins=.62, crown=6, ends=.3, nx=34, ny=30, taper=[(0, .92), (.4, 1), (1, .88)], mirror=True, back=1.05)
    for a in (-46, 46): tube([bk((a, 610, 0)), hd((a, 30, 0))], 6.5, 'chrome', up=(1, 0, 0), mirror=True)
    # hard shell, base, rails, side controls, embossed crest
    rbox(None, (430, 520, 26), 13, 'plastic', M=lambda p: bk(np.asarray(p, float) + (0, 300, -58)), mirror=True, seg=4); rbox((x0, 1340, 806), (440, 440, 90), 24, 'plastic', mirror=True)
    for x in (x0 - 190, x0 + 190): rbox((x, 1360, 640), (46, 620, 40), 8, 'under', mirror=True); rbox((x, 1360, 710), (30, 420, 130), 8, 'under', mirror=True)
    rbox((x0 + 246, 1420, 832), (22, 260, 60), 10, 'plastic', mirror=True); rbox((x0 + 259, 1380, 842), (8, 74, 14), 3, 'chrome', mirror=True); rbox((x0 + 259, 1466, 850), (8, 14, 44), 3, 'chrome', mirror=True)
    emboss(amg_polys(14), lambda u, v: bk(np.stack([-np.asarray(u, float) * -1, np.asarray(v, float) + 592, np.full_like(np.asarray(u, float), 76.)], -1)), 'chrome', h=1.4, r=.3); emboss(amg_polys(14), lambda u, v: bk(np.stack([np.asarray(u, float), np.asarray(v, float) + 592, np.full_like(np.asarray(u, float), 76.)], -1)) - (780, 0, 0), 'chrome', h=1.4, r=.3)
    rbox((x0 - 262, 1560, 880), (30, 26, 90), 9, 'plastic', mirror=True); rbox((x0 - 262, 1560, 926), (24, 20, 8), 3, 'reflector', mirror=True)


def rear_seat():
    tilt = math.radians(23); up = (0, math.sin(tilt), math.cos(tilt))
    for x, w, m in ((432, 500, True), (0, 340, False)):
        cu = frame((x, 2500, 846 if m else 852), (-1, 0, 0), (0, -1, .09)); pad(cu, w, 500, 62, bol=26 if m else 6, ins=.62 if m else .74, taper=[(0, .97), (.5, 1), (1, .97)], mirror=m, nx=70 if m else 50, ny=66)
        bk = frame((x, 2490, 872), (1, 0, 0), up); pad(bk, w, 600, 58, bol=30 if m else 5, ins=.62 if m else .74, taper=[(0, .97), (.7, 1), (1, .90)], mirror=m, ends=.11, back=.8, nx=70 if m else 50, ny=78)
        hd = frame(tuple(bk((0, 606, 2))), (1, 0, 0), (0, math.sin(.2), math.cos(.2))); pad(hd, 220 if m else 190, 150 if m else 110, 40, bol=8, quilt=False, ins=.62, ends=.3, nx=30, ny=24, mirror=m, back=1.0)
        for a in (-44, 44): tube([bk((a, 560, 0)), hd((a, 24, 0))], 6, 'chrome', up=(1, 0, 0), mirror=m)
    rbox((0, 2280, 790), (1340, 420, 80), 20, 'plastic')
    for x in (150, 210): rbox((x, 2478, 922), (28, 40, 26), 6, 'plastic', mirror=True); rbox((x, 2462, 926), (20, 10, 14), 3, 'reflector', mirror=True)


# ================================================================== door cards
def door_card(out, win, g, front):
    S = lambda d: X.off(X.side, -d); D = Polygon(out); w = Polygon(win); hl = [[(600, z), (2700, z)] for z in (1150, 1164, 1180)]
    panel(q(D.buffer(-3)), S(70), 'leather', g, holes=[q(w.buffer(-3))], prof=[(-8, -4), (-3, -2.5), (0, 0), (0, 4)], grid=80, lines=hl, flip=True, mirror=True)
    panel(q(w.buffer(1)), X.off(X.side, -9), 'black_satin', g, [q(w.buffer(-4))], prof=[(0, 0), (0, 66)], grid=120, mirror=True)
    y0, y1 = (800, 1650) if front else (1790, 2510); hw = 884
    xi = lambda y, z, d: float(X.W(y, z)) - 70 - d
    def bar(pts, sec, mt, n=40): sweep(smooth3([(xi(y, z, d), y, z) for y, z, d in pts], n), sec, mt, g, up=(0, 0, 1), mirror=True, angle=50)
    # padded shoulder roll and its seam
    bar([(y0 - 30, 1222, 2), (y0 + 40, 1224, 12), ((y0 + y1) / 2, 1226, 14), (y1 - 30, 1224, 12), (y1 + 10, 1222, 2)], rnd([(-20, -20, 14), (16, -20, 14), (16, 22, 14), (-20, 22, 14)], n=4), 'leather')
    for y in np.arange(y0 + 40, y1 - 30, 11): rbox((xi(y, 1200, 16), y, 1200), (1.6, 6.5, 1.6), .6, 'stitch', g, mirror=True, seg=1)
    # carbon inlay, metal edge and ambient line
    c = rnd([(y0 + 6, 1112, 14), (y1 - 20, 1112, 14), (y1 - 8, 1172, 14), (y0 - 12, 1172, 14)], n=4); I = Polygon(c)
    panel(q(I.buffer(5)), S(80), 'trim', g, holes=[q(I.buffer(-1))], prof=[(-2, 0), (0, 2), (0, 12)], grid=80, flip=True, mirror=True); panel(c, S(79), 'carbon', g, prof=[(0, 0)], grid=50, flip=True, mirror=True, uvs=lambda uv: uv / 24., lines=hl); panel([(y0 + 10, 1098), (y1 - 24, 1098), (y1 - 24, 1103), (y0 + 10, 1103)], S(76), 'ambient', g, prof=[(0, 0)], flip=True, mirror=True)
    # armrest with contrast top, pull cup, switches
    ya, yb = (1010, 1610) if front else (1960, 2450); yy = np.concatenate([[ya - 40, ya - 32, ya - 14], np.linspace(ya + 12, yb - 20, 8), [yb + 6, yb + 18]]); R = []
    for y in yy:
        k = min(1, (y - ya + 52) / 80, (yb + 30 - y) / 50); d = 78 * max(.12, k) ** .6; xb = xi(y, 1010, -2); R.append([(xb - a * d, y, z) for a, z in rnd([(0, 968), (.72, 972, .2), (1.0, 1000, .2), (.98, 1034, .2), (.8, 1046, .1), (0, 1046)], False, n=1)])
    gridmesh(np.array(R), 'leather2', g, mirror=True, angle=60)
    ys = ya + 60
    rbox((xi(ys, 1046, 38), ys, 1048), (52, 150, 8), 3, 'piano', g, mirror=True)
    for k in range(4 if front else 1):
        rbox((xi(ys, 1046, 28 + 24 * (k % 2)), ys + (k // 2 - .5) * 48, 1054), (18, 32, 9), 3, 'chrome', g, mirror=True)
    # release lever on a dished plate, seat-shaped switches
    yl = ya - 96; M = frame((xi(yl, 1040, 6), yl, 1040), (0, 1, 0), (0, 0, 1)); panel(rrect(0, 0, 128, 62, 26), pl(lambda p, M=M: M(np.asarray(p, float) * (1, 1, -1))), 'trim', g, r=4, t=14, flip=True, mirror=True)
    tube(smooth3([(xi(yl - 44, 1042, 8), yl - 44, 1042), (xi(yl, 1044, 34), yl - 6, 1044), (xi(yl + 40, 1044, 38), yl + 44, 1044)], 14), 8, 'chrome', g, mirror=True, up=(0, 0, 1))
    if front:
        for k in range(3): rbox((xi(yl, 1140, 16), yl - 40 + k * 34, 1142), (10, 28 - 6 * k, 12 + 6 * k), 3, 'chrome', g, mirror=True)
    # lower pocket, speaker with a metal grille, courtesy lamp
    yp0, yp1 = (1000, 1600) if front else (1880, 2300); yy = np.linspace(yp0, yp1, 14); R = []
    for y in yy:
        k = max(.05, 1 - abs((y - (yp0 + yp1) / 2) / ((yp1 - yp0) / 2)) ** 8); xb = xi(y, 700, -3); R.append([(xb - a * 74 * k, y, z) for a, z in rnd([(0, 590), (.8, 596, .1), (1, 640, .1), (.92, 756, .1), (.8, 762), (.62, 756), (.55, 660)], False, n=1)])
    gridmesh(np.array(R), 'leather', g, mirror=True, angle=50)
    ysp, zsp, rs = (876, 700, 96) if front else (1862, 860, 62); Sx = S(84); panel(circ(ysp, zsp, rs, 60), Sx, 'alu', g, holes=[circ(ysp + a, zsp + b, 3.1, 6) for a in np.arange(-rs, rs, 11.5) for b in np.arange(-rs, rs, 11.5) if math.hypot(a, b) < rs - 14], r=4, t=14, flip=True, mirror=True, grid=60, step=9); panel(circ(ysp, zsp, rs - 5, 40), S(76), 'under', g, prof=[(0, 0)], flip=True, mirror=True)
    if front: panel(circ(800, 1300, 24, 36), S(80), 'alu', g, r=2, t=10, flip=True, mirror=True)
    yb = 1590 if front else 2190; rbox((xi(yb, 580, 2), yb, 580), (8, 70, 22), 3, 'reflector', g, mirror=True)


def rear_trim():
    # tailgate lining and windscreen/tailgate reveals
    out = Polygon(rnd([(-548, 712, 30), (548, 712, 30), (546, 1164), (520, 1850, 30), (-520, 1850, 30), (-546, 1164)], n=5)); win = Polygon(rnd([(-498, 1280, 46), (498, 1280, 46), (490, 1794, 50), (-490, 1794, 50)], n=8))
    ln = [[(-600, z), (600, z)] for z in (1110, 1140, 1164)]
    panel(q(out.buffer(14)), X.off(X.rear, -42, True), 'plastic', 'tailgate', [q(win.buffer(-3))], prof=[(-6, -3), (0, 0), (0, 6)], lines=ln, grid=90, flip=False); panel(q(win.buffer(1)), X.off(X.rear, -9, True), 'black_satin', 'tailgate', [q(win.buffer(-4))], prof=[(0, 0), (0, 40)], grid=120, flip=True)
    ap = Polygon(rnd([(-572, 692, 10), (572, 692, 10), (569, 1164), (543, 1878, 14), (-543, 1878, 14), (-569, 1164)], n=4)); panel(q(ap.buffer(26)), X.off(X.rear, -72, True), 'rubber', holes=[q(ap.buffer(-24))], prof=[(-4, 0), (0, 4), (0, 12)], lines=ln, grid=90, flip=False)
    panel(rrect(0, 950, 820, 330, 40), X.off(X.rear, -52, True), 'leather', 'tailgate', prof=[(-6, -4), (0, 0), (0, 8)], lines=ln, grid=90, flip=False)
    w = Polygon(rnd([(-778, 1318, 55), (778, 1318, 55), (726, 1806, 70), (-726, 1806, 70)], n=8)); fr = Polygon([(-838, 1290), (838, 1290), (768, 1832), (-768, 1832)])
    panel(q(fr), X.off(X.ws, -34), 'headliner', holes=[q(w.buffer(-4))], prof=[(0, 0)], grid=90, flip=True); panel(q(w.buffer(1)), X.off(X.ws, -9), 'black_satin', holes=[q(w.buffer(-5))], prof=[(0, 0), (0, 28)], grid=120)


def build():
    shell(); dash(); console(); steering(); front_seat(); rear_seat(); rear_trim()
    door_card(X.FDOOR, X.FWIN, 'door_F{s}', True); door_card(X.RDOOR, X.RWIN, 'door_R{s}', False)
