"""Painted panels, glass, seals, trims and cladding. Outlines are in factory millimetres."""
import numpy as np
from .surface import *
from .charts import *
from .meshkit import *

r_ = lambda *a: np.concatenate([np.asarray(i, float).reshape(-1, len(np.atleast_2d(i)[0])) for i in a])
rev = lambda a: np.asarray(a, float)[::-1]

# ---- shared cut lines, side view (x, z) unless noted -------------------------------------------
DF_FRONT = curve([(1503, 296), (1488, 350), (1471, 420), (1457, 500), (1451, 580), (1449, 660), (1451, 740), (1456, 800), (1463, 843), (1476, 873), (1495, 897)], 22)
FR_FRONT = curve([(1495, 897), (1600, 987), (1700, 1072), (1800, 1155), (1900, 1235), (1985, 1300), (2025, 1324), (2065, 1338), (2120, 1346), (2300, 1354), (2585, 1361)], 34)
B_SEAM = curve([(2585, 1361), (2570, 1275), (2551, 1140), (2536, 1010), (2526, 900), (2515, 800), (2507, 700), (2504, 600), (2506, 520), (2514, 440), (2525, 365), (2537, 296)], 26)
FR_REAR = curve([(2585, 1361), (2900, 1363), (3040, 1361), (3100, 1351), (3145, 1328), (3190, 1291), (3240, 1249), (3400, 1101), (3548, 957)], 30)
DR_REAR = curve([(3548, 957), (3544, 925), (3534, 870), (3519, 820), (3500, 786), (3478, 762), (3445, 742), (3400, 722), (3365, 701), (3335, 674), (3310, 640), (3285, 590), (3262, 540),
                 (3236, 480), (3211, 410), (3191, 350), (3174, 296)], 40)
HOLE_F = rounded([(1562, 911), (1727, 911), (2000, 917), (2250, 923), (2457, 929), (2538, 1327), (2300, 1321), (2110, 1313), (2050, 1300), (2005, 1273), (1900, 1190), (1800, 1110), (1700, 1026)],
                 [4, 0, 0, 0, 10, 12, 0, 30, 30, 40, 0, 0, 0], 5)
HOLE_R = rounded([(2613, 938), (2850, 943), (3150, 953), (3486, 964), (3310, 1143), (3200, 1250), (3143, 1294), (3096, 1317), (3035, 1328), (2618, 1327)],
                 [10, 0, 0, 12, 0, 30, 30, 30, 0, 12], 5)
# top view (x, y)
SHUT_HOOD = curve([(252, 685), (400, 690), (600, 697), (800, 704), (1000, 711), (1200, 717), (1420, 723)], 26)
SEAM_ROOF = curve([(1987, 565), (2050, 555), (2200, 536), (2400, 523), (2600, 511), (2800, 500), (3000, 488), (3200, 476), (3506, 457)], 30)
WS_SIDE = curve([(1470, 706), (1600, 676), (1700, 647), (1800, 617), (1900, 588), (1987, 565)], 14)
WS_TOP = curve([(1987, 565), (1953, 450), (1928, 300), (1912, 150), (1908, 0)], 18)
WS_BOT = curve([(1334, 0), (1341, 150), (1361, 300), (1396, 450), (1441, 600), (1470, 706)], 18)
HOOD_REAR = curve([(1254, 0), (1260, 100), (1272, 200), (1293, 300), (1322, 400), (1357, 500), (1398, 600), (1432, 680), (1450, 724)], 22)
BL_TOP = curve([(3543, 0), (3536, 200), (3524, 370), (3506, 457), (3486, 512), (3466, 548)], 18)
BL_SIDE = curve([(3466, 548), (3472, 566), (3560, 592), (3700, 629), (3850, 667), (3950, 689), (3968, 684)], 16)
BL_BOT = curve([(3968, 684), (4010, 644), (4058, 575), (4083, 480), (4096, 350), (4105, 180), (4108, 0)], 20)
LID_FRONT = curve([(4128, 0), (4125, 180), (4116, 350), (4103, 480), (4078, 582), (4030, 655), (3988, 688)], 18)
SHUT_LID = curve([(3988, 688), (4200, 664), (4400, 641), (4560, 622), (4640, 612)], 16)
# rear view (y, z)
LID_DIAG = np.array([(611, 966), (534, 838), (404, 645)], float)

CAP = Capsule(1400, 4330, 300, 700)            # sides
CAPF = Capsule(620, 3400, 330, 500)            # front wing
CAPH = Capsule(760, 3400, 200, 640)            # lamps, nose
CAPT = Capsule(300, 4330, 250, 740)            # tail lamps
CYH = CylY(900, 300, 600)
CYL = CylY(4250, 650, 420)
FRONTV, REARV = PlaneX(-1, 1000, 0, 1400), PlaneX(1, 4100, 0, 1400)
Fv = lambda F, p: onto(FRONTV, F, p)
Rv = lambda F, p: onto(REARV, F, p)
Fd = lambda F, p: Fv(F, dens(p, 22, False))      # straight lines stay straight in the drawing's view
Rd = lambda F, p: Rv(F, dens(p, 22, False))
f_glass = lambda x, y, z: (np.abs(y) - y_glass(x, z)) / 1.06


def mir(P):
    """Append the y-mirrored half to an open half contour (3-D points that start and end near y=0)."""
    P = np.asarray(P, float)
    M = P[::-1] * [1, -1, 1]
    a = P[:-1] if abs(P[-1, 1]) < 1 else P
    M = M[:-1] if abs(P[0, 1]) < 1 else M
    return np.r_[a, M] if abs(P[-1, 1]) >= 1 else np.r_[P, M[1:]]


def outlines():
    """3-D outlines of all big panels (also used by the overlay check)."""
    O = {}
    p = f_paint
    zc = lambda x: np.c_[x, z_clad(np.asarray(x, float)) - 14]
    af, ar = ARCH_FS, ARCH_RS
    dfu = DF_FRONT[DF_FRONT[:, 1] > 529]
    afu, aru = af[af[:, 1] > 529], ar[ar[:, 1] > 557]
    O['fender'] = np.r_[T(p, SHUT_HOOD), T(p, [(1448, 748)]), S(p, rev(dfu)), S(p, zc([1456., 1300, 1180])), S(p, rev(afu)), S(p, [(505, 527), (400, 526), (285, 526)]),
                        S(p, [(287, 577), (306, 598), (334, 685), (353, 733), (348, 745), (330, 752), (300, 758), (275, 763)])]
    zb = z_clad(2505.) - 14
    bl, dr = B_SEAM[B_SEAM[:, 1] > zb + 4], DR_REAR[DR_REAR[:, 1] > 557]
    O['door_f'] = np.r_[S(p, dfu), S(p, FR_FRONT[1:]), S(p, bl[1:]), S(p, zc([2505., 2200, 1900, 1650, 1455]))]
    O['door_r'] = np.r_[S(p, rev(bl)), S(p, FR_REAR[1:]), S(p, dr[1:]), S(p, zc([3268., 3000, 2750, 2505]))]
    # tail lamp: level edges round the corner of the wing, sampled by rays from inside it
    ring = lambda a, b, za, zb, n=26: solve(p, np.c_[np.tile([4480., 500.], (n, 1)), np.linspace(za, zb, n)],
                                            np.c_[np.cos(np.radians(np.linspace(a, b, n))), np.sin(np.radians(np.linspace(a, b, n))), np.zeros(n)], 20, 420)
    lamp_top = ring(10.5, 73, 838, 841)
    lamp_side = S(p, [(4545, 839.6), (4537, 836.4), (4531, 831), (4526.5, 822), (4505, 755), (4490.5, 690), (4488, 677), (4489.5, 667), (4495, 660), (4504, 656.4)])
    lamp_bot = ring(72, -13, 654.5, 646.5)
    O['side'] = np.r_[S(p, FR_FRONT), S(p, FR_REAR[1:]), S(p, dr[1:]), S(p, zc([3272., 3300, 3330])), S(p, aru[2:]), S(p, zc([3960., 4150, 4300, 4450, 4560, 4640])),
                      Rd(p, [(690, 556), (690, 640)]), rev(lamp_bot[lamp_bot[:, 1] > 678]), rev(lamp_side), rev(lamp_top), Rd(p, rev(LID_DIAG[:2])), T(p, rev(SHUT_LID)[1:]),
                      T(p, rev(BL_SIDE)[1:]), T(p, rev(BL_TOP[BL_TOP[:, 1] > 457.1])[1:]), T(p, rev(SEAM_ROOF)), T(p, rev(WS_SIDE)[1:]), T(p, [(1454, 728)])]
    ny = np.array([684, 600, 500, 420, 362.])
    O['hood'] = np.r_[T(p, [(205, 0), (205, 200), (206, 330), (207, 356)]), Fv(p, [(357, 772)]), Fv(p, np.c_[rev(ny), 0 * ny + 772]), T(p, SHUT_HOOD[1:]), T(p, rev(HOOD_REAR))]
    O['roof'] = np.r_[T(p, rev(WS_TOP)), T(p, SEAM_ROOF[1:]), T(p, rev(BL_TOP[BL_TOP[:, 1] < 456.9]))]
    O['windshield'] = np.r_[T(p, WS_BOT), T(p, WS_SIDE[1:]), T(p, WS_TOP[1:])]
    O['backlight'] = np.r_[T(p, BL_TOP), T(p, BL_SIDE[1:]), T(p, BL_BOT[1:])]
    O['lid'] = np.r_[T(p, LID_FRONT), T(p, SHUT_LID[1:]), Rd(p, LID_DIAG), Rd(p, [(400, 645), (0, 645)])]
    O['lamp_r'] = np.r_[Rd(p, [(411, 648), (538, 836)]), lamp_top, lamp_side, lamp_bot]
    O['head'] = Fd(p, [(361, 768), (420, 768), (500, 768), (600, 768), (683, 768), (683, 577), (600, 577), (500, 577), (420, 577), (350, 577), (360, 764)])
    O['ind'] = np.r_[Fd(p, [(683, 577), (683, 768)]), S(p, [(262, 764), (300, 758), (330, 752), (348, 745), (353, 733), (334, 685), (306, 598), (287, 577)]), ]
    O['strip'] = np.r_[Fd(p, [(338, 528), (350, 575.5), (690, 575.5)]), S(p, [(283, 575.5), (283, 527)]), Fd(p, [(690, 528), (360, 528)])]
    O['valance'] = Rd(p, [(0, 555), (687, 555), (687, 643.5), (0, 643.5)])
    c = f_clad
    zt = lambda x, d=0: np.c_[x, z_clad(np.asarray(x, float)) - d]
    dfl, bsl, drl = DF_FRONT[DF_FRONT[:, 1] < 538], B_SEAM[B_SEAM[:, 1] < 552], DR_REAR[DR_REAR[:, 1] < 563]
    afl = af[(af[:, 0] > 900) & (af[:, 1] < 534) & (af[:, 1] > 300)]
    arl = ar[(ar[:, 0] < 3500) & (ar[:, 1] < 563) & (ar[:, 1] > 300)]
    arr = ar[(ar[:, 0] > 3700) & (ar[:, 1] < 566)]
    O['clad_f'] = np.r_[S(c, zt([1102., 1200, 1300, 1455])), S(c, rev(dfl)), S(c, [(1191, 296)]), S(c, rev(afl))]
    O['clad_df'] = np.r_[S(c, zt([1455., 1700, 2000, 2300, 2504])), S(c, bsl), S(c, dfl)]
    O['clad_dr'] = np.r_[S(c, zt([2504., 2700, 2900, 3100, 3272])), S(c, drl), S(c, rev(bsl))]
    O['clad_q1'] = np.r_[S(c, zt([3273., 3345])), S(c, rev(arl)), S(c, [(3239, 296)]), S(c, rev(drl))]
    O['clad_q2'] = np.r_[S(c, zt([3896., 4050, 4250, 4452])), S(c, [(4448, 540), (4426, 400), (4418, 322), (4300, 303), (4150, 283), (4060, 269)]), S(c, rev(arr))]
    O['sill'] = S(c, [(1191, 294), (1503, 294), (2000, 294), (2537, 294), (3000, 294), (3239, 294), (3207, 206), (3180, 212), (3100, 231), (3000, 235), (2300, 236), (1560, 236), (1400, 224), (1219, 198)])
    return O


HALF = {'hood', 'roof', 'windshield', 'backlight', 'lid', 'valance'}      # outlines given for y >= 0 only


def build(part):
    from .trim import handle_holes
    O = outlines()
    p = f_paint
    PT, CL = 'paint', 'cladding'
    fl = lambda k: mir(O[k]) if k in HALF else O[k]
    h = Q['h']

    def P(k, name, mat, F, chart, holes=(), **kw):
        panel(name, mat, F, chart, [chart.inv(fl(k))] + [chart.inv(q) for q in holes], **{'mirror': k not in HALF, **kw})
    if part == 'fender':
        P('fender', 'Fender', PT, p, CAPF, h=h * .85)
        P('strip', 'NosePanel', PT, p, CAPH, gap=1.5)
    elif part == 'doors':
        P('door_f', 'DoorFront', PT, p, side, [S(p, HOLE_F), S(p, handle_holes(0))], group='door')
        P('door_r', 'DoorRear', PT, p, side, [S(p, HOLE_R), S(p, handle_holes(1))], group='door')
    elif part == 'side':
        P('side', 'SideFrame', PT, p, CAP, h=h * .6, ds=Q['ds'] * .8, fine=.5)
    elif part == 'hood_roof':
        P('hood', 'Hood', PT, p, CYH, group='hood', h=h * .62)
        P('roof', 'Roof', PT, p, top, h=h * 1.3, gap=1.2)
    elif part == 'lid':
        P('lid', 'BootLid', PT, p, CYL, group='boot')
        P('valance', 'RearPanel', PT, p, REARV, gap=1.5)
    elif part == 'clad':
        for k in ('clad_f', 'clad_df', 'clad_dr', 'clad_q1', 'clad_q2'):
            P(k, 'Cladding_' + k[5:], CL, f_clad, side if k != 'clad_q2' else Capsule(1000, 5000, 300, 480), gap=2, r=3.5, depth=16, group='door' if 'd' in k[5:] else 'body')
        P('sill', 'Sill', CL, f_clad, side, r=5, depth=20)
