"""Body surfaces of the W124 as implicit fields (F < 0 inside, mm).

Axes: x from the front bumper to the rear (0..4740), y to the car's left, z up.
Every number was traced from the factory three-view drawing; the final warp to
the dimensions printed on the customer's sheet happens in meshkit.warp().
"""
import numpy as np
from scipy.interpolate import UnivariateSpline, PchipInterpolator

TOTAL, FRONT, WB = 4740.0, 815.0, 2800.0
AXLE_F, AXLE_R = FRONT, FRONT + WB


def sm(pts, s=1.5):
    """C2 smoothing spline through traced points, linear outside the range."""
    a = np.array(pts, float)
    f = UnivariateSpline(a[:, 0], a[:, 1], k=3, s=len(a) * s * s)
    lo, hi = a[0, 0], a[-1, 0]
    d = f.derivative()
    dlo, dhi = float(d(lo)), float(d(hi))

    def g(x):
        x = np.asarray(x, float)
        c = np.clip(x, lo, hi)
        return f(c) + np.where(x < lo, (x - lo) * dlo, 0) + np.where(x > hi, (x - hi) * dhi, 0)
    return g


def smax(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * k * .25


def smin(a, b, k):
    return -smax(-a, -b, k)


def sstep(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0, 1)
    return t * t * t * (t * (t * 6 - 15) + 10)


# ---------------------------------------------------------------- wheel arches
ARCH_F = np.array([(428, 235), (455, 330), (482, 440), (520, 530), (555, 582), (600, 636), (650, 668), (715, 684),
                   (815, 690), (915, 684), (965, 672), (1005, 648), (1055, 592), (1100, 532), (1140, 440), (1180, 330), (1217, 200)], float)
ARCH_R = np.array([(3206, 205), (3245, 310), (3290, 430), (3335, 540), (3380, 612), (3425, 655), (3475, 677), (3530, 686),
                   (3615, 690), (3705, 688), (3760, 681), (3805, 662), (3850, 622), (3897, 565), (3940, 480), (3985, 380), (4035, 262)], float)


def smooth_poly(p, n=90):
    p = np.asarray(p, float)
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    fx, fy = PchipInterpolator(t, p[:, 0]), PchipInterpolator(t, p[:, 1])
    s = np.linspace(0, t[-1], n)
    q = np.c_[fx(s), fy(s)]
    for _ in range(6):
        q[1:-1] = .25 * q[:-2] + .5 * q[1:-1] + .25 * q[2:]
    return q


ARCH_FS, ARCH_RS = smooth_poly(ARCH_F), smooth_poly(ARCH_R)


def seg_dist(px, pz, line):
    a, b = line[:-1], line[1:]
    d = b - a
    L = (d ** 2).sum(1)
    sh = px.shape
    px, pz = px.ravel()[:, None], pz.ravel()[:, None]
    t = np.clip(((px - a[:, 0]) * d[:, 0] + (pz - a[:, 1]) * d[:, 1]) / L, 0, 1)
    r = np.hypot(px - a[:, 0] - t * d[:, 0], pz - a[:, 1] - t * d[:, 1]).min(1)
    return r.reshape(sh)


def flare(x, z):
    """1 on the arch lip, falling smoothly to 0 about 70 mm away from it."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    out = np.zeros(x.shape)
    for line, c in ((ARCH_FS, AXLE_F), (ARCH_RS, AXLE_R)):
        m = np.abs(x - c) < 560
        if m.any():
            d = seg_dist(x[m], z[m], line)
            out[m] = np.maximum(out[m], 1 - sstep(10, 84, d))
    return out


# ------------------------------------------------------------------ lower body
z_center = sm([(0, 786), (100, 812), (200, 836), (260, 849), (400, 874), (500, 889), (600, 902), (700, 914), (800, 925), (930, 939),
               (1050, 950), (1150, 959), (1250, 968), (1420, 972), (1700, 958), (2200, 950), (2800, 970), (3400, 1010), (3700, 1040), (3900, 1056), (4000, 1057),
               (4100, 1053), (4200, 1046), (4300, 1036), (4400, 1025), (4500, 1014), (4600, 1005), (4740, 994)], 1.6)
y_B = sm([(0, 660), (180, 680), (400, 690), (600, 697), (800, 705), (1000, 711), (1200, 717), (1420, 724), (1700, 735), (2000, 741), (2400, 744),
          (2800, 741), (3200, 733), (3500, 723), (3800, 706), (3960, 691), (4200, 664), (4400, 640), (4640, 611), (4740, 600)])
z_B = sm([(0, 715), (180, 757), (250, 777), (290, 791), (420, 822), (600, 850), (800, 869), (1000, 886), (1200, 902), (1420, 915), (1700, 916), (2000, 920),
          (2400, 931), (2800, 944), (3200, 957), (3500, 970), (3700, 985), (3850, 996), (4000, 1001), (4200, 994), (4400, 985), (4620, 973), (4740, 967)])
y_C = sm([(0, 700), (150, 732), (300, 757), (500, 778), (800, 800), (1100, 812), (1450, 824), (1700, 829), (2000, 833), (2600, 834), (3100, 830),
          (3600, 821), (3900, 806), (4200, 782), (4500, 746), (4640, 724), (4740, 706)])
z_C = sm([(0, 742), (200, 755), (430, 770), (700, 793), (950, 807), (1200, 820), (1450, 832), (1900, 847), (2400, 860), (2700, 868), (3100, 879),
          (3500, 887), (4000, 893), (4300, 891), (4550, 888), (4740, 885)])
y_W = sm([(0, 690), (150, 722), (250, 747), (360, 777), (450, 800), (530, 819), (600, 830), (700, 839), (815, 844), (1000, 847), (1200, 850), (1700, 854),
          (2400, 857), (3000, 855), (3400, 850), (3700, 842), (3900, 831), (4100, 815), (4300, 795), (4450, 776), (4550, 760), (4640, 742), (4740, 720)])
Z_BELLY = 600.0


def crown_pow(x):
    return 1.9 + 2.6 * sstep(3300, 3900, x)


C1_Y = lambda x: 385 + (x - 250) * .226          # hood character line, top view


def z_top(x, y):
    """Height of hood / shoulder / boot lid above the side crease."""
    y = np.abs(y)
    zc, zb, z0, yb, yc = z_C(x), z_B(x), z_center(x), y_B(x), y_C(x)
    p = crown_pow(x)
    D = z0 - zb
    t = np.maximum(y, 1e-6) / yb
    crown = z0 - D * (.2 * t ** 2 + .8 * t ** p)
    # raised centre section of the hood between the two character lines
    w = (1 - sstep(1230, 1420, x)) * sstep(150, 330, x)
    crown = crown + w * 7.0 * (1 - sstep(-32, 32, y - C1_Y(x))) - w * 3.5 * (1 - sstep(.84, 1, t))     # level with the wing at the shut line
    # hood trailing edge kicks up towards the wipers
    kick = 24 * sstep(1140, 1290, x - 1.15e-4 * y ** 2.1) * (1 - sstep(1500, 1650, x))
    crown = crown + kick * (1 - sstep(420, 700, y))
    sB = -D / yb * (.4 + .8 * p)
    L = yc - yb
    u = (y - yb) / L
    sC = -2.35
    uu = np.clip(u, 0, 1)
    h00, h10 = 2 * uu ** 3 - 3 * uu ** 2 + 1, uu ** 3 - 2 * uu ** 2 + uu
    h01, h11 = -2 * uu ** 3 + 3 * uu ** 2, uu ** 3 - uu ** 2
    sh = h00 * zb + h10 * L * sB + h01 * zc + h11 * L * sC + np.maximum(u - 1, 0) * L * sC
    return np.where(y < yb, crown, sh)


def y_side(x, z, fl=True):
    zc, yc, w = z_C(x), y_C(x), y_W(x)
    s = (z - Z_BELLY) / (zc - Z_BELLY)
    dy = w - yc
    up = w - dy * s ** 2
    ex = yc - 2 * dy * (s - 1)
    lo = w - 26 * (np.maximum(Z_BELLY - z, 0) / 300) ** 2
    y = np.where(z < Z_BELLY, lo, np.where(s <= 1, up, ex))
    if fl:
        y = y + 13 * flare(x, z)
    return y


_xfp = PchipInterpolator([0, 150, 300, 350, 500, 600, 690, 735, 770, 800, 840], [100, 103, 109, 113, 135, 153, 178, 206, 262, 350, 520])


def x_front(y, z):
    return _xfp(np.minimum(np.abs(y), 840)) + .405 * (z - 575)


_xrp = PchipInterpolator([0, 150, 300, 450, 560, 640, 700, 745, 780, 820], [4697, 4696, 4692, 4684, 4674, 4662, 4643, 4600, 4520, 4380])
_xrz = PchipInterpolator([500, 575, 660, 760, 860, 930, 1000, 1100], [-24, -23, -22, -15, -7, -3, -4, -10])


def x_rear(y, z):
    return _xrp(np.minimum(np.abs(y), 820)) + _xrz(np.clip(z, 500, 1100))


def _norm(f, a, h=1.0):
    return np.sqrt(1 + ((f(a + h) - f(a - h)) / (2 * h)) ** 2)


def f_body(x, y, z, fl=True):
    ay = np.abs(y)
    ft = (z - z_top(x, ay)) / _norm(lambda q: z_top(x, q), ay)
    fs = (ay - y_side(x, z, fl)) / _norm(lambda q: y_side(x, q, False), z)
    f = smax(ft, fs, 9)
    ff = (x_front(ay, z) - x) / np.minimum(_norm(lambda q: x_front(q, z), ay), 3)
    fr = (x - x_rear(ay, z)) / np.minimum(_norm(lambda q: x_rear(q, z), ay), 3)
    f = np.where(x < 900, smax(f, ff, 34), f)
    return np.where(x > 4100, smax(f, fr, 46), f)


# ----------------------------------------------------------------------- cabin
_dxg = sm([(1300, 4), (1500, 4), (1900, 4), (2400, 3), (3000, 0), (3400, -4), (3600, -8), (3800, -16), (3950, -25), (4150, -40)], .6)


def y_glass(x, z):
    t = (z - 905) / 440.0
    return 773 - 155 * t + 16 * t * (1 - t) + _dxg(x)


_wind = sm([(1180, 872), (1330, 978), (1400, 1029), (1500, 1101), (1600, 1171), (1700, 1238), (1800, 1301), (1900, 1361), (2000, 1417), (2100, 1469)], .8)
_back = sm([(3350, 1440), (3540, 1343), (3600, 1313), (3700, 1262), (3800, 1211), (3900, 1159), (4000, 1106), (4100, 1052), (4250, 968)], .8)
SAG_W, SAG_B = 4.35e-4, 4.6e-4


def z_wind(x, y):
    return _wind(x - SAG_W * y ** 2)


def z_back(x, y):
    return _back(x + SAG_B * y ** 2)


_roof = sm([(1800, 1366), (1905, 1381), (2000, 1394), (2100, 1404), (2300, 1416), (2500, 1424), (2700, 1428), (2900, 1428), (3100, 1423),
            (3200, 1417), (3300, 1407), (3400, 1392), (3500, 1371), (3600, 1346)], .8)


def z_roof(x, y):
    return _roof(x) - 17 * (np.abs(y) / 500) ** 2.2


def f_cabin(x, y, z):
    ay = np.abs(y)
    fs = (ay - y_glass(x, z)) / 1.06
    fr = z - z_roof(x, ay)
    f = smax(fs, fr, 62)
    fw = (z - z_wind(x, ay)) / np.sqrt(1 + .66 ** 2 * (1 + (2 * SAG_W * ay) ** 2))
    fb = (z - z_back(x, ay)) / np.sqrt(1 + .52 ** 2 * (1 + (2 * SAG_B * ay) ** 2))
    f = np.where(x < 2500, smax(f, fw, 26), f)
    return np.where(x > 2900, smax(f, fb, 26), f)


def f_paint(x, y, z):
    """Outer painted skin: lower body united with the cabin."""
    b = f_body(x, y, z)
    c = np.maximum(f_cabin(x, y, z), 800 - z)          # the cabin's side planes must not widen the doors below the belt
    k = 10 + 16 * sstep(3540, 3700, x)
    return np.where((x > 1250) & (x < 4200), smin(b, c, k), b)


# ------------------------------------------------------- lower cladding panels
z_clad = sm([(1080, 540), (1450, 542), (1800, 545), (2400, 553), (3000, 563), (3300, 569), (3900, 572), (4700, 572)], .8)
y_cladw = sm([(900, 850), (1130, 853), (1500, 859), (2000, 865), (2400, 869), (2700, 869), (3100, 866), (3400, 862), (3700, 855), (3930, 845), (4060, 834),
              (4200, 818), (4350, 802), (4450, 789), (4550, 772), (4650, 748), (4740, 720)])
_cp = PchipInterpolator([-30, 0, 14, 45, 100, 160, 220, 270, 310, 380], [-9, -5, -1, .5, -1, -7, -16, -27, -40, -70])


def y_clad(x, z):
    d = np.clip(z_clad(x) - z, -30, 380)
    return y_cladw(x) + _cp(d) + 4 * flare(x, z)


def f_clad(x, y, z):
    return (np.abs(y) - y_clad(x, z)) / 1.02
