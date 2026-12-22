"""Body, glass, lights and trim, traced from the 2018 G63 drawing (millimetres)."""
from lib import *
from shapely import affinity as af
from shapely.geometry import box
from shapely.ops import unary_union

BELT = [1158, 1161, 1164, 1167, 1170]
CREASE = [790, 794, 798, 802]


# ================================================================== reference surfaces
def W(y, z):
    """Half-width of the body side."""
    y, z = np.asarray(y, float), np.asarray(z, float)
    up = 884 - (z - 1164) * .143
    lo = np.where(z < 1000, 893 - 25 * ((1000 - z) / 473) ** 2, 893 - 4 * ((z - 1000) / 164) ** 2) - 4 * (1 - sstep(791, 801, z))
    s = sstep(1159, 1169, z)
    return (lo * (1 - s) + up * s - 100 * (np.clip(300 - y, 0, None) / 900) ** 2.3
            - 35 * (np.clip(y - 3000, 0, None) / 600) ** 2)


def side(y, z): return np.stack([W(y, z), np.asarray(y, float), np.asarray(z, float)], -1)


def Yr(z):
    """Rear wall."""
    z = np.asarray(z, float)
    return np.where(z > 1164, 3634 - (z - 1164) * .215, 3634 + 14 * sstep(1164, 1110, z))


RC, UC = 55., 3590.


def quarter(u, z):
    """Body side continuing round the rear corner."""
    u, z = np.asarray(u, float), np.asarray(z, float)
    yc = Yr(z) - RC
    y = np.where(u < 3300, u, 3300 + (u - 3300) * (yc - 3300) / (UC - 3300))
    xw = W(yc, z); a = np.clip((u - UC) / RC, 0, math.pi / 2); s = np.clip(u - UC - RC * math.pi / 2, 0, None)
    x = np.where(u <= UC, W(np.minimum(y, yc), z), xw - RC + RC * np.cos(a) - s)
    return np.stack([x, np.where(u <= UC, y, yc + RC * np.sin(a)), z], -1)


def u_of_y(y, z): return y if y < 3300 else 3300 + (y - 3300) * (UC - 3300) / (float(Yr(z)) - RC - 3300)
def u_of_x(x, z): return UC + RC * math.pi / 2 + float(W(Yr(z) - RC, z)) - RC - x


def rear(x, z): return np.stack([np.asarray(x, float), Yr(z), np.asarray(z, float)], -1)


zc = pch([(-520, 1055), (-300, 1085), (0, 1117), (300, 1140), (612, 1160)])        # fender crease
ze = pch([(-690, 1080), (-400, 1108), (0, 1135), (300, 1155), (600, 1174)])         # hood edge
def xc(y): return 500 + (np.asarray(y, float) + 600) / 1200 * 362


def Zt(x, y):
    """Fender top between the crease and the hood edge."""
    y = np.maximum(np.asarray(y, float), -640); xo, xi = W(y, 1000) - 14, xc(y)
    return zc(y) + (ze(y) - 3 - zc(y)) * np.clip((xo - x) / np.maximum(xo - xi, 20), 0, 1)


# ================================================================== lofted plan paths (mask, bumpers)
class Plan:
    """Vertical surface following a plan path; mirrored across x = 0."""
    def __init__(s, pts, prof, yfront=True, inset=lambda q: 1., bow=None):
        a = np.array(clean(densify(rnd(pts, False, 14), 6, False))); s.p = a
        s.u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]); s.L = s.u[-1]
        s.sg = 1 if yfront else -1
        b = np.array(rnd(prof, False, 8)); s.d, s.z = b[:, 0], b[:, 1]
        s.v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(b, axis=0), axis=1))]); s.inset = inset; s.bow = bow
        t = unit(np.gradient(a, axis=0)); ang = np.arctan2(t[:, 1] * s.sg, t[:, 0])
        k = max(3, int(60 / 6)); w = np.ones(2 * k + 1) / (2 * k + 1)
        s.a = np.convolve(np.pad(ang, k, 'edge'), w, 'valid') * sstep(0, 160, s.u)      # no fold on the centre line

    def __call__(s, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float); q = np.abs(u); m = np.where(u < 0, -1., 1.)
        x, y = np.interp(q, s.u, s.p[:, 0]), np.interp(q, s.u, s.p[:, 1])
        over = np.clip(q - s.L, 0, None); y = y + over * s.sg
        a = np.interp(q, s.u, s.a); d = np.interp(v, s.v, s.d) * s.inset(q / s.L); z = np.interp(v, s.v, s.z)
        if s.bow: y = y + s.bow(z)
        return np.stack([(x - d * np.sin(a)) * m, y + d * np.cos(a) * s.sg, z], -1)

    def U(s, x): return math.copysign(float(np.interp(abs(x), s.p[:, 0], s.u)), x)
    def V(s, z): return float(np.interp(z, s.z, s.v))
    def uv(s, pts): return [(s.U(p[0]), s.V(p[1])) for p in pts]
    def u_at_y(s, y, v):
        q = np.linspace(s.L * .5, s.L + 200, 1500); Y = s(q, np.full_like(q, v))[:, 1]
        return float(np.interp(y * s.sg, Y * s.sg, q))


# ================================================================== side view outlines (y, z)
FDOOR = rnd([(713, 527, 48), (1692, 527, 48), (1692, 1815, 55), (1012, 1815, 60), (713, 1258, 60)], n=8)
RDOOR = rnd([(1743, 527, 48), (2318, 527, 55), (2583, 962, 40), (2583, 1200, 300), (2538, 1815, 70), (1743, 1815, 55)], n=8)
FWIN = rnd([(790, 1262, 30), (1614, 1262, 45), (1630, 1767, 62), (1090, 1767, 70)], n=8)
RWIN = rnd([(1804, 1262, 50), (2490, 1262, 50), (2472, 1767, 65), (1800, 1767, 65)], n=8)
QWIN = rnd([(2676, 1262, 50), (3432, 1262, 50), (3352, 1767, 75), (2632, 1767, 65)], n=8)
ARCH_F = [(525, 485), (279, 885, 150), (-297, 885, 150), (-384, 702)]
ARCH_R = [(2388, 485), (2631, 885, 150), (3185, 885, 150), (3292, 682)]
ARCH_F2, ARCH_R2 = ARCH_F[:3] + [(-528, 398)], ARCH_R[:3] + [(3434, 398)]


FRAME = []


def arch_poly(a, off):
    p = rnd(a, False, 14); return Polygon(p + [(p[-1][0], 0), (p[0][0], 0)]).buffer(off)


def glazing(win, surf, mat, group, mirror=True, flip=False, band=20):
    """Rubber seal plus a slightly sunk pane."""
    w = Polygon(win); q = lambda g: list(g.exterior.coords)[:-1]
    panel(q(w.buffer(-.5)), surf, 'rubber', group, [q(w.buffer(-band))], prof=[(-7, -1), (-2, -3.2), (1, -1), (1, 8)], grid=80, mirror=mirror, flip=flip)
    sk = lambda u, v: surf(u, v) - nrm(surf, u, v, flip) * 7
    panel(q(w.buffer(-band + 8)), sk, mat, group, prof=[(0, 0)], grid=60, mirror=mirror, flip=flip)
    # printed border on the inside of the glass
    panel(q(w.buffer(-band + 8)), lambda u, v: sk(u, v) - nrm(surf, u, v, flip) * 3, 'black_satin', group, [q(w.buffer(-band - 14))], prof=[(0, 0), (0, 1)], grid=80, mirror=mirror, flip=flip)


def nrm(surf, u, v, flip=False):
    h = .4; u, v = np.asarray(u, float), np.asarray(v, float)
    return unit(np.cross(surf(u + h, v) - surf(u - h, v), surf(u, v + h) - surf(u, v - h))) * (-1 if flip else 1)


def off(surf, d, flip=False): return lambda u, v: surf(u, v) + nrm(surf, u, v, flip) * d


# ================================================================== body sides
def sides():
    hl = lambda zs, a=-700, b=4300: [[(a, z), (b, z)] for z in zs]
    # doors
    for out, win, g in ((FDOOR, FWIN, 'door_F{s}'), (RDOOR, RWIN, 'door_R{s}')):
        panel(out, side, 'paint', g, [win, circ(1525 if win is FWIN else 2416, 996, 47.5, 40)], lines=hl(BELT + CREASE), grid=70, t=72, mirror=True)
        glazing(win, side, 'glass' if win is FWIN else 'glass_tint', g)
    # frame: A-pillar, roof strip, B-pillar, quarter panel wrapped round the corner
    top = lambda u: 1840 + 47 * float(sstep(3270, 3560, u))
    zs = np.linspace(1886, 682, 14)
    edge = lambda z: 578 if z < 1164 else 578 - (z - 1164) * .038
    out = [(403, 805), (411, 811), (621, 1164), (642, 1262)] + [(657 + .607 * (z - 1288), z) for z in (1288, 1500, 1700, 1838)]
    out += [(u, top(u)) for u in np.linspace(1100, 3240, 6)] + [(u, top(u)) for u in np.linspace(3270, u_of_x(edge(1886), 1886) - 4, 14)]
    out += [(u_of_x(edge(z), z), z) for z in zs] + [(3292, 682), (3292, 500), (589, 500), (403, 700)]
    g = Polygon(out).buffer(0).difference(arch_poly(ARCH_R, 34)).difference(arch_poly(ARCH_F, 34))
    g = g.intersection(Polygon([(-300, 0), (0, 100), (411 - .595 * 400, 411), (411, 811), (5000, 811), (5000, 3000), (-300, 3000)]).union(box(300, 0, 6000, 3000)))
    for d in (FDOOR, RDOOR): g = g.difference(Polygon(d).buffer(4.2))
    g = max(polys(g), key=lambda p: p.area)
    wl = [[(UC + RC * k * math.pi / 12, 600), (UC + RC * k * math.pi / 12, 1900)] for k in range(7)] + [[(3300, 600), (3300, 1900)]]
    holes = [list(i.coords)[:-1] for i in g.interiors]; FRAME.append(g)
    # door apertures are interior rings only where the frame closes around them
    panel(list(g.exterior.coords)[:-1], quarter, 'paint', 'body', holes + [[(u_of_y(p[0], p[1]), p[1]) for p in QWIN]],
          lines=hl(BELT + CREASE) + wl, grid=70, step=60, t=62, mirror=True)
    glazing([(u_of_y(p[0], p[1]), p[1]) for p in QWIN], quarter, 'glass_tint', 'body')
    # aperture seals close the shut lines from inside
    for d in (FDOOR, RDOOR):
        a, b = Polygon(d).buffer(6), Polygon(d).buffer(-16)
        panel(list(a.exterior.coords)[:-1], off(side, -40), 'rubber', 'body', [list(b.exterior.coords)[:-1]], prof=[(-3, 0), (0, 3), (0, 24)], grid=90, mirror=True)
    # D-pillar vent
    c = [(3421, 1722), (3500, 1312)]
    for w, m, h in ((21, 'black_satin', 1.2), (9, 'under', 2.0)):
        s = LineString(c).buffer(w)
        panel([(u_of_y(x, z), z) for x, z in list(s.exterior.coords)[:-1]], quarter, m, prof=[(-1.5, -h), (0, -h + 1), (0, 2)], mirror=True, grid=60)
    for k in range(11):
        t = (k + .5) / 11; x, z = c[0][0] + (c[1][0] - c[0][0]) * t, c[0][1] + (c[1][1] - c[0][1]) * t
        rbox(tuple(quarter(u_of_y(x, z), z) + (2.2, 0, 0)), (3, 14, 9), 1.2, 'black_satin', mirror=True, seg=1)
    # protective side strips
    def strip(y0, y1, g, s0=0, s1=0):
        for ins, h, m in ((0, 9, 'black_gloss'), (8.5, 11.2, 'alu')):
            q = [(y0 + ins, 978 + ins), (y1 - s1 - ins * (1 if not s1 else 1.6), 978 + ins), (y1 - ins, 1010 - ins), (y0 + s0 + ins, 1010 - ins)]
            panel(rnd(q, r=3, n=2), side if y1 < 2600 or y1 > 3000 else side, m, g, prof=[(-3, -h), (-.8, -h + 1.2), (0, -h + 4), (0, 1)], grid=120, mirror=True)
    strip(-466, 474, 'body', s1=22); strip(552, 670, 'body', s0=20); strip(750, 1400, 'door_F{s}'); strip(1780, 2292, 'door_R{s}'); strip(2622, 3470, 'body')
    # handles, locks and hinges
    for yc, g in ((1545, 'door_F{s}'), (2436, 'door_R{s}')):
        P0 = side(yc - 20, 996.); M = frame(P0, (0, 1, 0), (0, 0, 1))
        revolve([(0, -13), (28, -11), (42, -3), (45, 1.2), (48, 1.4), (50, .4)], 'black_gloss', g, o=tuple(P0), axis='x', seg=40, mirror=True, angle=50)
        sec = rnd([(-15, -7, 5), (15, -7, 5), (13, 8, 7), (-13, 8, 7)], n=4)
        path = [M((a, 0, c)) for a, c in ((-104, 14), (-96, 25), (-80, 31), (-30, 34), (30, 34), (52, 32), (62, 30))]
        sweep(smooth3(path, 24), sec, 'black_gloss', g, up=(1, 0, 0), mirror=True)
        rbox(None, (60, 34, 34), 6, 'black_gloss', g, M=lambda p, M=M: M(np.asarray(p) + (92, 0, 16)), mirror=True)
        revolve([(0, 2), (9, 2), (11, 0)], 'chrome', g, o=tuple(M((92, 0, 33))), axis='x', seg=24, mirror=True)
        rbox(None, (24, 26, 30), 5, 'black_gloss', g, M=lambda p, M=M: M(np.asarray(p) + (-96, 0, 8)), mirror=True)
    for y in (713, 1743):
        for z in (1098, 730):
            x = float(W(y, z)); g = 'body'
            revolve([(0, -48), (6, -48), (9, -44), (9, -17), (10.5, -15), (10.5, 15), (9, 17), (9, 44), (6, 48), (0, 48)], 'paint', g, o=(x + 5, y - 1, z), axis='z', seg=20, mirror=True)
            rbox((x - 1, y - 14, z), (10, 26, 60), 3, 'paint', g, mirror=True)


# ================================================================== fender, hood, mask
hood_y = lambda x: -690 + 52 * (np.abs(x) / 488) ** 6
MASK = None


def hood_edge(n=40):
    """Hood outline in plan: front edge centre -> corner -> rear corner."""
    f = [(x, float(hood_y(x))) for x in np.linspace(0, 473, 26)]
    s = [(float(xc(yp)), float(yp + (hood_y(xc(yp)) + 690) * (1 - (yp + 690) / 1290))) for yp in np.linspace(-690, 600, n)]
    return f, s


def front_mask():
    """Grille surround and the two headlight panels."""
    global MASK
    path = [(0, -786), (455, -770, 160), (794, -592, 46), (float(W(-517, 950)), -517)]
    MASK = m = Plan(path, [(0, 690), (0, 1100)])
    X, Y = lambda u: np.interp(np.abs(u), m.u, m.p[:, 0]), lambda u: np.interp(np.abs(u), m.u, m.p[:, 1])
    R = lambda q: 38 - 24 * sstep(.55, 1, q)

    def surf(u, v):
        u, v = np.asarray(u, float), np.asarray(v, float); q = np.abs(u); sg = np.where(u < 0, -1., 1.)
        r = R(q / m.L); a = np.interp(q, m.u, m.a); x, y = X(u), Y(u)
        xi, yi = x - r * np.sin(a), y + r * np.cos(a)
        zt = np.where(xi < 470, ze(-690) - 3 - 4 * (1 - xi / 470), Zt(xi, yi)); z0 = zt - r
        z = np.where(v < 960, v, 960 + (np.minimum(v, 1038) - 960) / 78 * (z0 - 960))
        th = np.clip((v - 1038) / 40 * math.pi / 2, 0, math.pi / 2); s = np.clip(v - 1078, 0, None)
        d = r * (1 - np.cos(th)); y0 = y + 25 * (np.clip(800 - z, 0, None) / 100) ** 2
        return np.stack([(x - d * np.sin(a)) * sg, y0 + d * np.cos(a) + s, z + r * np.sin(th)], -1)
    m.surf = surf
    U = m.U; ln = [[(-900, v), (900, v)] for v in (960, 1000, 1038, 1046, 1054, 1062, 1070, 1078)]
    # grille surround
    top = [(U(x), 1078 + float(hood_y(x) - 4 - surf(U(x), 1078.)[1])) for x in np.linspace(462, -462, 25)]
    grille = rnd([(-414, 768, 48), (414, 768, 48), (438, 1014, 52), (-438, 1014, 52)], n=8)
    g_uv = [(U(x), z) for x, z in grille]
    panel([(U(-444), 722), (U(-420), 722), (U(-405), 703), (U(405), 703), (U(420), 722), (U(444), 722)] + top, surf, 'paint', holes=[g_uv], lines=ln, grid=55, t=26)
    # headlight panels
    pocket = rnd([(486, 794, 46), (738, 800, 46), (744, 1016, 42), (492, 1022, 46)], n=8)
    p_uv = [(U(x), z) for x, z in pocket]
    out = [(U(447.5), 706), (m.L, 706), (m.L, 1078), (U(600), 1078)] + [(U(465.5), 1078)]
    vl = [[(m.L - k, 700), (m.L - k, 1078)] for k in range(10, 170, 14)]
    panel(out, surf, 'paint', holes=[p_uv], lines=ln + vl, grid=45, step=22, t=20, mirror=True, prof=[(-7, 0), (-4.3, .5), (-2, 2), (-.5, 4.3), (0, 7), (0, 20)])
    headlight(surf, p_uv)
    grille_parts(surf, grille)
    # dark slot under the mask
    P = np.array([[surf(u, z) + (0, 14, 0) for z in (690, 730)] for u in np.linspace(-U(790), U(790), 40)]); gridmesh(P, 'under')
    return surf


def fenders():
    m, surf = MASK, MASK.surf; r = 14; q = r * math.pi / 2

    def fs(y, v):
        y, v = np.asarray(y, float), np.asarray(v, float); c = zc(np.maximum(y, -520)); z0 = c - r
        a = np.clip((v - z0) / r, 0, math.pi / 2); s = np.clip(v - z0 - q, 0, None)
        x0 = W(y, np.minimum(v, z0)); x = x0 - r * (1 - np.cos(a)) - s
        z = np.where(v < z0, v, np.where(s > 0, Zt(x, y), z0 + r * np.sin(a)))
        return np.stack([x, y, z], -1)
    vof = lambda x, y: float(zc(max(y, -520)) - r + q + W(y, zc(max(y, -520)) - r) - r - x)
    F, S = hood_edge()
    pts = [(-514, 706), (300, 706), (338, 690), (614, 1158)]
    pts += [(y, vof(x + 4.5, y)) for x, y in S[::-1] if y < 606]
    pts += [(y - 4.5, vof(x, y)) for x, y in F[::-1] if x > 468]
    us = np.linspace(m.U(468), m.L, 30); C = surf(us, np.full_like(us, 1078.))
    pts += [(c[1] + 3, vof(c[0] - 1, c[1] + 3)) for c in C if c[1] < -517]
    g = Polygon(pts).buffer(0).difference(arch_poly(ARCH_F, 34))
    g = max(polys(g), key=lambda p: p.area)
    ys = np.linspace(-514, 612, 40)
    ln = [[(y, float(zc(y)) - r + k * q / 4) for y in ys] for k in range(5)] + [[(-514, z), (640, z)] for z in CREASE]
    panel(list(g.exterior.coords)[:-1], fs, 'paint', lines=ln, grid=45, t=18, mirror=True)
    # repeater lamps on the fenders
    for k, (ins, h, mt) in enumerate(((0, 14, 'black_gloss'), (9, 62, 'lens'), (16, 48, 'lamp_silver'))):
        b = rnd([(642 + ins, -545 + ins, 14), (782 - ins, -545 + ins, 14), (782 - ins, -362 - ins * 1.6, 14), (642 + ins, -362 - ins * 1.6, 14)], n=4)
        t = rnd([(672, -496 + k * 4, 8), (752, -496 + k * 4, 8), (752, -424 - k * 4, 8), (672, -424 - k * 4, 8)], n=4)
        f = [0, .25, 1] if k == 0 else [0, 1]
        rings = []
        for w in f:
            rings.append([(bx + (tx - bx) * (w if k else w * .25), by + (ty - by) * (w if k else w * .25), float(Zt(bx, by)) - 6 + (h + 6) * w) for (bx, by), (tx, ty) in zip(b, t)])
        loft(rings, mt, mirror=True, cap=(False, True))
    for x in (690, 712, 734): rbox((x, -462, 1118), (12, 44, 26), 3, 'led_amber', mirror=True)
    # V8 BITURBO script
    s2 = off(side, 0)
    fr = lambda u, v: side(u, v)
    emboss(af.translate(text_polys('V8', 40, stretch=1.35), 640, 908), fr, 'chrome', h=2.2, r=.4)
    emboss(af.translate(text_polys('BITURBO', 17, stretch=1.3), 640, 876), fr, 'chrome', h=2.2, r=.4)
    fl = lambda u, v: np.stack([-W(1280 - np.asarray(u, float), v), 1280 - np.asarray(u, float), np.asarray(v, float)], -1)
    emboss(af.translate(text_polys('V8', 40, stretch=1.35), 640, 908), fl, 'chrome', h=2.2, r=.4)
    emboss(af.translate(text_polys('BITURBO', 17, stretch=1.3), 640, 876), fl, 'chrome', h=2.2, r=.4)


def hood():
    zt = pch([(-690, 1092), (-684, 1116), (-664, 1139), (-630, 1157), (-580, 1177), (-530, 1188), (-400, 1206), (0, 1240), (300, 1259), (600, 1276)])
    ys = np.concatenate([[-690, -688, -684, -678, -670, -660, -648, -632, -612, -590, -565, -535], np.linspace(-490, 600, 34)])
    rows = []
    for yp in ys:
        t = (yp + 600) / 1200; f = float(sstep(-690, -560, yp)); z = float(zt(yp))
        xa, xb, xe = 305 + 240 * t, 440 + 332 * t, float(xc(yp)); zb = z - 24 * f - 6; zed = float(ze(yp)) + 2
        zb = max(zb, zed + 3)
        half = rnd([(0, z), (xa, z - 5 * f, 90), (xa + 16, z - 15 * f, 26), (xb, zb, 34), (xe, zed)], False, n=7)
        a = np.array(half); a = np.concatenate([np.array([[x, z] for x in np.linspace(0, a[1, 0], 7)[:-1]]) * [1, 1] + [0, 0], a[1:]])
        a[:6, 1] = z + (half[1][1] - z) * (a[:6, 0] / half[1][0])
        x = np.concatenate([-a[::-1, 0], a[1:, 0]]); zz = np.concatenate([a[::-1, 1], a[1:, 1]])
        y = yp + (hood_y(x) + 690) * (1 - (yp + 690) / 1290)
        rows.append(np.stack([x, y, zz], -1))
    P = np.moveaxis(np.array(rows), 1, 0)
    gridmesh(P, 'paint', rim=(3, 16))
    H = lambda x, y: np.stack([np.asarray(x, float), np.asarray(y, float), zt(y) - 5 * np.abs(x) / 480], -1)
    # louvred air intake ahead of the windscreen
    o = rrect(0, 475, 610, 138, 22)
    panel(o, H, 'plastic', prof=[(-3, -2.5), (0, 0), (0, 2)], grid=60)
    for k in range(47):
        rbox(tuple(H(-276 + k * 12, 475) + (0, 0, 3.4)), (4, 112, 3.4), 1, 'plastic', seg=1)
    # laurel badge
    M = lambda p: np.asarray(p, float) @ np.array([[1, 0, 0], [0, .957, .29], [0, -.29, .957]]) + H(0, -610) + (0, 0, 3)
    th = lambda r, z: [(r * math.cos(t), r * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 41)[:-1]]
    loft([M(np.array(th(27, -4))), M(np.array(th(27, 1.5))), M(np.array(th(25, 3)))], 'chrome')
    loft([M(np.array(th(23, 2.9))), M(np.array(th(22, 3.4)))], 'black_gloss', cap=(False, True)); star(18, lambda p: M(np.asarray(p) + (0, 0, 3.2)), 'chrome')


def ygr(x, z):
    """Slightly bowed grille plane."""
    x = np.asarray(x, float); return np.interp(np.abs(x), MASK.p[:, 0], MASK.p[:, 1]) + 17 - 15 * np.clip(1 - ((np.asarray(z, float) - 890) / 128) ** 2, 0, None)


def grille_parts(surf, grille):
    g = Polygon(grille); q = lambda p: list(p.exterior.coords)[:-1]
    G = lambda d: (lambda x, z: np.stack([np.asarray(x, float), ygr(x, z) + d, np.asarray(z, float)], -1))
    panel(q(g.buffer(3)), G(6), 'black_gloss', holes=[q(g.buffer(-10))], prof=[(-2, 0), (0, 2), (0, 60)], grid=60)
    panel(q(g.buffer(2)), G(86), 'under', prof=[(0, 0)], grid=80)
    for z in np.linspace(792, 990, 8):                                               # horizontal lamellae
        s = LineString([(-460, z), (460, z)]).intersection(g.buffer(-6)); x0, _, x1, _ = s.bounds
        xs = np.linspace(x0, x1, 24)
        P = np.array([[(x, float(ygr(x, z)) + d, z + e) for d, e in ((24, 3), (26, 5), (66, 11), (66, 5), (26, 0), (24, 3))] for x in xs])
        gridmesh(P, 'black_satin', angle=30)
    for k in range(-7, 8):                                                            # 15 Panamericana bars
        x = k * 54.5
        s = LineString([(x * .975, 700), (x * 1.01, 1100)]).intersection(g.buffer(-4)); _, z0, _, z1 = s.bounds
        zs = np.linspace(z0, z1, 26); xs = np.interp(zs, [z0, z1], [s.coords[0][0], s.coords[-1][0]])
        path = np.stack([xs, ygr(xs, zs), zs], -1)
        sweep(path, rnd([(-5.2, 13, 1), (5.2, 13, 1), (4.6, -2, 3.5), (-4.6, -2, 3.5)], n=3), 'chrome', up=(0, 1, 0), angle=40)
        sweep(path + (0, 13, 0), rnd([(-4, 0, 1), (4, 0, 1), (2.6, 46, 1), (-2.6, 46, 1)], n=1), 'black_satin', up=(0, 1, 0), angle=40)
    # star carrier
    y0 = float(ygr(0, 890)); th = np.linspace(0, 2 * math.pi, 73)[:-1]
    revolve([(0, 4), (84, 4), (88, 0), (96, 0), (100, -4), (101, -10), (101, -60)][::-1], 'black_gloss', o=(0, y0 - 6, 890), axis='y', seg=72, angle=30) if False else None
    ring = lambda r, d: [(r * math.cos(t), y0 + d, 890 + r * math.sin(t)) for t in th]
    loft([ring(101, 50), ring(101, 0), ring(97, -5), ring(86, -5), ring(84, -1)], 'black_gloss', cap=(False, True), angle=30)
    star(97, frame((0, y0 - 3, 890), (1, 0, 0), (0, 0, 1)), 'chrome', depth=15, ring=.10, w=.13)
    # camera above the star, AMG script on the driver side
    rbox((0, y0 - 1, 1003), (34, 34, 22), 8, 'black_gloss'); revolve([(0, -19), (6, -18), (7, -14)], 'lens', o=(0, y0, 1003), axis='y', seg=20)
    b = af.translate(amg_polys(17), 322, 872); bx = b.bounds
    rbox(((bx[0] + bx[2]) / 2, float(ygr(322, 872)) + 1, 872), (bx[2] - bx[0] + 10, 10, 5), 2, 'black_gloss')
    emboss(b, G(-3), 'chrome', h=3)


def headlight(surf, pocket):
    yaw = math.radians(17); C = np.array((634., -657., 906.))
    M = frame(C, (math.cos(yaw), math.sin(yaw), 0), (0, 0, 1)); n = 96; th = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    ph = np.array(densify(pocket, 3)); P3 = surf(ph[:, 0], ph[:, 1]) - nrm(surf, ph[:, 0], ph[:, 1]) * 6
    a = np.unwrap(np.arctan2(P3[:, 2] - C[2], P3[:, 0] - C[0])); a = (a % (2 * math.pi)); o = np.argsort(a)
    A = np.concatenate([a[o] - 2 * math.pi, a[o], a[o] + 2 * math.pi]); B = np.concatenate([P3[o]] * 3)
    outer = np.stack([np.interp(th, A, B[:, k]) for k in range(3)], -1)
    inner = M(np.stack([112 * np.cos(th), 112 * np.sin(th), np.full(n, -4.)], -1))
    rings = []
    for t in np.linspace(0, 1, 11):
        w = 1 - math.cos(t * math.pi / 2); e = math.sin(t * math.pi / 2)
        c = outer + (inner - outer) * w; c[:, 1] = outer[:, 1] + (inner[:, 1] - outer[:, 1]) * e; rings.append(c)
    gridmesh(np.array(rings), 'paint', closed_v=True, mirror=True, flip=True)
    T = lambda pr: [[tuple(q) for q in M(np.stack([r * np.cos(th), r * np.sin(th), np.full(n, float(d))], -1))] for r, d in pr]
    L = lambda pr, mt, cap=(False, False), ang=30: loft(T(pr), mt, cap=cap, angle=ang, mirror=True)
    L([(113, -30), (113, 6), (110, 10), (105, 10), (103, 7), (102, -30)], 'black_gloss')            # bezel
    L([(102, 0), (101, 5), (98, 6), (97, 2)], 'chrome')
    # daytime ring: upper and lower arcs with a small break each side
    for a0, a1 in ((4, 176), (184, 356)):
        t = np.radians(np.linspace(a0, a1, 50))
        sec = [(97, -2), (97, 3), (94, 6.5), (87, 6.5), (84, 3), (84, -2)]
        R = [[tuple(M((r * math.cos(k), r * math.sin(k), d))) for r, d in sec] for k in t]
        loft(R, 'led_white', mirror=True, angle=50)
    L([(97, 1), (84, 1), (83, -3), (80, -34)], 'lamp_silver'); L([(82, -30), (60, -44), (0.1, -46)], 'black_gloss')
    pl = lambda d: (lambda u, v: M(np.stack([np.asarray(u, float), np.asarray(v, float), np.full_like(np.asarray(u, float), float(d))], -1)))
    circ82 = Point(0, 0).buffer(81, 48); q = lambda g: list(g.exterior.coords)[:-1]
    # multibeam module band with the nested rectangular projector
    band = circ82.intersection(box(-90, -33, 90, 33))
    panel(q(band), pl(-12), 'lamp_silver', holes=[rrect(8, 0, 96, 54, 15)], r=2, t=16, mirror=True)
    for k, (w, h, d, mt) in enumerate(((94, 52, -16, 'black_gloss'), (78, 42, -13, 'lamp_silver'), (64, 32, -11, 'black_gloss'))):
        panel(rrect(8, 0, w, h, 14 - k * 3), pl(d), mt, holes=[rrect(8, 0, w - 9, h - 8, 11 - k * 3)] if k < 2 else [], r=1.5, t=10, mirror=True)
    P = np.array([[M((8 + 28 * math.sin(i) * 1.02, 13 * math.sin(j), -10 + 9 * math.cos(i) * math.cos(j))) for j in np.linspace(-1.4, 1.4, 10)] for i in np.linspace(-1.4, 1.4, 16)])
    gridmesh(P, 'lens', mirror=True); panel(rrect(8, 0, 50, 22, 6), pl(-10.6), 'led_white', r=1, t=3, mirror=True)
    for x in (-52, 62): panel(rrect(x, 0, 16, 40, 5), pl(-10), 'black_gloss', r=1, t=4, mirror=True)
    # lower cells and the upper blade
    for x in (-34, 0, 34):
        cell = circ82.buffer(-4).intersection(box(x - 15.5, -74, x + 15.5, -39)); panel(q(cell), pl(-22), 'lamp_silver', r=1.5, t=8, mirror=True)
        panel(q(cell.buffer(-5)), pl(-20), 'led_white' if x == 0 else 'black_gloss', r=1, t=4, mirror=True)
    up = circ82.buffer(-5).intersection(box(-60, 40, 60, 62)); panel(q(up), pl(-24), 'lamp_silver', r=1.5, t=8, mirror=True)
    panel(q(up.buffer(-4)), pl(-22), 'black_gloss', r=1, t=3, mirror=True)
    # clear dome
    L([(103, 6), (100, 10), (90, 15), (70, 20), (40, 24), (.1, 25)], 'lens', ang=60)
    # washer / sensor buttons on the inner cheek
    s = surf(MASK.U(476), 905.); revolve([(0, -4), (6, -4), (8, -1), (8, 6)], 'black_satin', o=tuple(s), axis='y', seg=20, mirror=True, flip=True)


# ================================================================== bumpers
def mesh_poly(region, cx=26, cz=15, w=2.6):
    """Diamond wire mesh clipped to a region."""
    x0, z0, x1, z1 = region.bounds; H = z1 - z0; L = []
    k = cz / cx; n = int((x1 - x0 + H / k) / cx) + 2
    for i in range(-1, n):
        x = x0 - H / k + i * cx
        L += [LineString([(x, z0), (x + H / k, z1)]), LineString([(x + H / k, z0), (x, z1)])]
    return unary_union([l.buffer(w / 2, cap_style=2) for l in L]).union(region.exterior.buffer(4)).intersection(region)


def front_bumper():
    pr = [(225, 404), (118, 424, 70), (30, 476, 40), (3, 520, 40), (0, 660, 26), (22, 693, 16), (112, 705)]
    B = Plan([(0, -892), (474, -884, 135), (893, -618, 90), (952, -440, 60), (966, -370)], pr, inset=lambda q: 1 - .55 * sstep(.55, .95, q))
    uz = lambda z: B.u_at_y(-384 - (702 - z) * .478 - 3, B.V(z))
    q = lambda g: list(g.exterior.coords)[:-1]
    R = [(uz(z), B.V(z)) for z in np.linspace(406, 700, 12)]
    out = [(-u, v) for u, v in R[::-1]] + B.uv([(-560, 406), (-498, 452), (498, 452), (560, 406)]) + R + [(B.U(880), B.v[-1]), (-B.U(880), B.v[-1])]
    si = [(534, 634, 16), (826, 634, 22), (858, 596, 26), (850, 508, 26), (800, 446, 22), (534, 446, 16)]
    side_in = rnd(si, n=5); cen = rnd([(-352, 482, 16), (352, 482, 16), (368, 634, 16), (-368, 634, 16)], n=5)
    lz = [[(-B.L - 100, v), (B.L + 100, v)] for v in B.v[1:-1:2]]
    lu = [[(s * u, 0), (s * u, B.v[-1])] for s in (1, -1) for u in np.concatenate([np.linspace(B.U(440), B.U(520), 7), np.linspace(B.U(850), B.U(850) + 190, 12)])]
    panel(out, B, 'paint', holes=[B.uv(cen), B.uv(side_in), [(-u, v) for u, v in B.uv(side_in)]], lines=lz, grid=48, step=30, t=22)
    # intakes: mesh, fins and backing
    for reg, mir in ((Polygon(side_in), True), (Polygon(cen), False)):
        uv = Polygon(B.uv(q(reg.buffer(3))))                                       # depths are taken from B itself: an offset of an offset folds in the tight corner
        for p in polys(mesh_poly(uv)):
            panel(q(p), B, 'black_satin', holes=[list(i.coords)[:-1] for i in p.interiors], prof=[(-.6, 34), (0, 34.8), (0, 39)], grid=200, step=200, mirror=mir)
        panel(q(uv), B, 'under', prof=[(0, 70)], grid=60, mirror=mir)
        panel(q(uv), B, 'black_satin', holes=[q(uv.buffer(-5))], prof=[(0, 20), (0, 72)], grid=90, mirror=mir)
    def fin(z, x0, x1, tall, dep, mt, fwd=0):
        us = np.linspace(B.U(x0), B.U(x1), 26); P = off(B, fwd)(us, np.full_like(us, B.V(z))); nn = nrm(B, us, np.full_like(us, B.V(z)))
        R = [[tuple(p - n_ * d + (0, 0, e)) for d, e in rnd([(0, -tall / 2, 5), (0, tall / 2, 5), (dep, tall / 2 - 3, 2), (dep, -tall / 2 + 3, 2)], n=3)] for p, n_ in zip(P, nn)]
        loft(R, mt, mirror=True, angle=40, flip=True)
    fin(572, 545, 842, 17, 46, 'black_gloss', -4); fin(510, 545, 842, 17, 46, 'black_gloss', -4)
    us = B.U(552); P = B(us, B.V(541)); rbox(tuple(P + (6, 24, 0)), (20, 44, 62), 5, 'black_gloss', mirror=True)
    # aluminium straps over the top edge
    strap = B.uv([(398, 486), (486, 486)]) + [(B.U(486), B.v[-1] - 20), (B.U(398), B.v[-1] - 20)]
    panel(rnd(strap, r=3, n=3), B, 'alu', lines=[[(0, v), (B.L, v)] for v in B.v[1:-1]], prof=[(-3, -6), (-.9, -5.1), (0, -3), (0, 1)], grid=30, step=14, mirror=True)
    # number plate
    y = float(B(0., B.V(630))[1]); fp = plane((0, y - 11, 628), (1, 0, 0), (0, 0, 1))
    panel(rrect(0, 0, 532, 124, 10), fp, 'black_satin', r=3, t=16); panel(rrect(0, 0, 520, 112, 8), off(fp, 1.6), 'plate', r=1, t=2)
    emboss(text_polys('Mercedes-AMG G 63', 50, bold=False, font='DejaVu Serif', stretch=.92), off(fp, 1.6), 'white', h=1, r=.2)
    # lower lip and skid plate
    K = Plan([(0, -848), (500, -838, 60), (640, -758)], [(90, 396), (16, 404, 12), (0, 418, 10), (4, 455)])
    panel([(-K.U(566), 0), (K.U(566), 0), (K.U(500), K.v[-1]), (-K.U(500), K.v[-1])], K, 'alu', grid=50, lines=[[(-700, v), (700, v)] for v in K.v[1:-1]], t=14)
    C = Plan([(0, -716), (440, -706, 60), (520, -640)], [(60, 318), (0, 338, 14), (0, 420)])
    panel([(-C.L, 0), (C.L, 0), (C.L, C.v[-1]), (-C.L, C.v[-1])], C, 'black_satin', grid=60, t=14, holes=[rrect(k * 128, C.V(376), 66, 40, 10) for k in range(-3, 4)])
    for u, z in ((uz(560) - 70, 560),):
        P = B(u, B.V(z)); f = lambda a, b, u=u, z=z: off(B, 0)(np.asarray(a, float) + u, np.asarray(b, float) + B.V(z)); panel(circ(0, 0, 11, 24), f, 'black_gloss', prof=[(-2, -1.4), (0, 0), (0, 1)], mirror=True, grid=30)
    return B


def rear_bumper():
    pr = [(120, 402), (46, 440, 50), (3, 520, 50), (0, 646, 24), (16, 676, 12), (100, 684)]
    B = Plan([(0, 3727), (650, 3722, 260), (896, 3640, 78), (956, 3440, 120), (976, 3270)], pr, yfront=False, inset=lambda q: 1 - .5 * sstep(.6, .97, q))
    uz = lambda z: B.u_at_y(3292 + (682 - z) * .507 + 3, B.V(z)); q = lambda g: list(g.exterior.coords)[:-1]
    ls = [[(-B.L - 100, v), (B.L + 100, v)] for v in B.v[1:-1:2]]; zs = 505
    rec = rnd([(-296, 508), (296, 508), (296, 662, 12), (-296, 662, 12)], n=4)
    up = [(-uz(z), B.V(z)) for z in np.linspace(680, zs + 2, 8)] + [(uz(z), B.V(z)) for z in np.linspace(zs + 2, 680, 8)] + [(B.U(870), B.v[-1]), (-B.U(870), B.v[-1])]
    body = Polygon(up).difference(Polygon(B.uv([(-296, 480), (296, 480), (296, 662), (-296, 662)])))
    panel(q(max(polys(body), key=lambda p: p.area)), B, 'paint', lines=ls, grid=48, step=30, t=22, flip=True)
    lo = [(-uz(z), B.V(z)) for z in np.linspace(zs - 2, 404, 6)] + B.uv([(-640, 404), (-600, 440), (600, 440), (640, 404)]) + [(uz(z), B.V(z)) for z in np.linspace(404, zs - 2, 6)]
    panel(lo, B, 'steel', lines=ls, grid=48, step=30, t=16, flip=True)
    # plate recess with lamps
    R = off(B, -34, True); r_uv = B.uv([(-296, 503), (296, 503), (296, 664), (-296, 664)])
    panel(r_uv, R, 'black_satin', prof=[(0, 0)], grid=70, flip=True)
    P = [[tuple(B(u, B.V(z)) - (0, d, 0)) for d in (0, 38)] for u, z in zip([B.U(x) for x in (-296, -296, 296, 296)], (503, 662, 662, 503))]
    gridmesh(np.array(P), 'black_satin', angle=20, flip=True)
    fp = plane((0, 3714, 578), (-1, 0, 0), (0, 0, 1)); panel(rrect(0, 0, 532, 124, 10), fp, 'black_satin', r=3, t=12); panel(rrect(0, 0, 520, 112, 8), off(fp, 1.6), 'plate', r=1, t=2)
    emboss(text_polys('Mercedes-AMG G 63', 50, bold=False, font='DejaVu Serif', stretch=.92), off(fp, 1.6), 'white', h=1, r=.2)
    for x in (282, -282): rbox((x, 3708, 612), (16, 14, 44), 4, 'lens'); rbox((x, 3704, 612), (12, 8, 38), 3, 'lamp_silver')
    strap = B.uv([(400, 500), (476, 500)]) + [(B.U(476), B.v[-1] - 6), (B.U(400), B.v[-1] - 6)]
    panel(rnd(strap, r=3, n=3), B, 'alu', lines=[[(0, v), (B.L, v)] for v in B.v[1:-1]], prof=[(-3, -6), (-.9, -5.1), (0, -3), (0, 1)], grid=30, step=14, mirror=True, flip=True)
    a = B.uv(rrect(686, 622, 206, 27, 8)); panel(a, B, 'reflector', prof=[(-3, -3.4), (-.8, -2.2), (0, 0), (0, 1)], grid=30, mirror=True, flip=True)
    for x in (372, 762): panel([(p, w) for p, w in B.uv(circ(x, 556, 11, 24))], B, 'black_gloss', prof=[(-2, -1.4), (0, 0), (0, 1)], mirror=True, flip=True, grid=30)
    # tread pads on top of the step
    for k in range(5): rbox((610 - 0, 3640 + k * 13, 688), (300, 5, 4), 1.5, 'plastic', mirror=True, seg=1)
    return B


# ================================================================== flares, sills
def flares():
    for a, xm in ((ARCH_F, 976), (ARCH_R, 990)):
        p = np.array(clean(densify(rnd(a, False, 14), 40, False))); t = unit(np.gradient(p, axis=0)); s = 1 if a is ARCH_F else -1
        n = np.stack([t[:, 1], -t[:, 0]], 1) * (1 if a is ARCH_F else -1); 
        c = np.array((p[:, 0].mean(), 500)); n = np.where(np.sum(n * (p - c), 1)[:, None] < 0, -n, n)
        for e, i in ((np.array((np.sign(p[0, 0] - c[0]), 0)), 0), (np.array((np.sign(p[-1, 0] - c[0]), 0)), len(p) - 1)):
            k = 1 / max(.3, abs(n[i] @ e))
            for j in range(4):
                w = 1 - j / 4; jj = i + j if i == 0 else i - j; n[jj] = n[jj] * (1 - w) + e * k * w
        sec = rnd([(16, xm - 120), (0, xm - 70, 6), (0, xm - 2, 9), (34, xm - 5, 16), (48, xm - 22, 12), (68, 0)], False, n=5)
        rings = []
        for q, m in zip(p, n):
            r = []
            for o, x in sec:
                y, z = q + m * o
                bx = float(W(y, z)) - 5
                xx = bx if x == 0 else x
                r.append((xx, y, z))
            rings.append(r)
        P = np.array(rings); gridmesh(P, 'paint', mirror=True, flip=(a is ARCH_F))
        # wheel-house liner
        full = ARCH_F2 if a is ARCH_F else ARCH_R2; l = np.array(densify(rnd(full, False, 10), 60, False)); c = l.mean(0)
        cy = 0. if a is ARCH_F else 2890.; l2 = np.array([(cy + (y - cy) * 1.05, z + 22 if z > 500 else z) for y, z in l])
        P = np.array([[(x, y, z) for x in (520, 700, 880 if z > 560 else 800, 944 if z > 640 else 820)] for y, z in l2]); gridmesh(P, 'under', mirror=True, flip=(a is not ARCH_F))
        add([(520, y, z) for y, z in l2] + [(520, l2[:, 0].mean(), 398)], [((i, i + 1, len(l2)) if a is ARCH_F else (i + 1, i, len(l2))) for i in range(len(l2) - 1)], 'under', mirror=True)


def boards():
    # sill
    P = np.array([[(x, y, z) for x, z in ((876, 524), (884, 500), (884, 470), (850, 420))] for y in np.linspace(560, 2420, 12)]); gridmesh(P, 'plastic', mirror=True)
    # step: moulded base, brushed insert, rubber ribs, end caps
    s = lambda: rnd([(866, 486, 4), (952, 480, 12), (966, 462, 10), (958, 432, 10), (880, 424, 8)], n=4)
    ys = [566, 580, 2352, 2366]; R = [[(x, y, z) for x, z in s()] for y in ys]; loft(R, 'black_satin', mirror=True, angle=40)
    e = rnd([(940, 484, 2), (955, 482, 10), (970, 463, 10), (963, 440, 3)], False, n=5)
    gridmesh(np.array([[(x, y, z) for x, z in e] for y in (590, 2342)]), 'alu', mirror=True, angle=40)
    for x in (884, 897, 910, 923): rbox((x, 1466, 486.5 - (x - 884) * .06), (7, 1740, 5), 2, 'alu', mirror=True, seg=2)
    for y0, d in ((560, -1), (2372, 1)):
        R = []
        for t, k in ((0, 1.02), (8, 1.05), (34, 1.0), (52, .86), (58, .72)):
            R.append([(915 + (x - 915) * k, y0 + d * (t - 12) + d * (486 - z) * .35, 456 + (z - 456) * k) for x, z in s()])
        loft(R if d > 0 else R, 'black_satin', mirror=True, flip=d < 0, angle=50)
    # side pipes ahead of the rear wheels
    for y in (2218, 2322):
        o = np.array((800., y, 366.)); ax = unit((1, .28, -.12)); M = frame(o, (0, 1, 0), (0, 0, 1)); 
        th = np.linspace(0, 2 * math.pi, 41)[:-1]
        rg = lambda k, d, sl=0: [tuple(o + ax * (d + sl * math.cos(t)) + np.array((0, 50 * k * math.cos(t), 33 * k * math.sin(t)))) for t in th]
        loft([rg(1, 0), rg(1, 118, 12), rg(.985, 122, 12), rg(.93, 122, 12), rg(.90, 116, 12), rg(.88, 20)], 'chrome', cap=(True, False), mirror=True, angle=40)
        loft([rg(.88, 30), rg(.87, 31)], 'under', cap=(False, True), mirror=True)
    tube(smooth3([(700, 1700, 380), (740, 2000, 372), (790, 2210, 366)], 20), 34, 'steel', mirror=True); rbox((700, 2150, 372), (150, 330, 110), 40, 'steel', mirror=True)


# ================================================================== roof, glasshouse
HX, Y0, Y1 = 768., 985., 3486.


def roof_z(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); r = 120.
    qx, qy = np.abs(x) - (HX - r), np.abs(y - (Y0 + Y1) / 2) - ((Y1 - Y0) / 2 - r)
    d = r - np.where((qx > 0) & (qy > 0), np.hypot(np.clip(qx, 0, None), np.clip(qy, 0, None)), np.maximum(qx, qy))
    f = np.sqrt(np.clip(1 - (1 - np.clip(d / 118, 0, 1)) ** 2, 0, 1))
    g = np.where(y < 2230, 1 - .95 * ((2230 - y) / 1245) ** 2, 1 - .55 * ((y - 2230) / 1250) ** 2)
    zb = 1862 + 34 * sstep(3250, 3500, y)
    return zb + f * (52 + 46 * (1 - (x / HX) ** 2) * g - 34 * sstep(3250, 3500, y) * .6)


def roof():
    r = 120.; rings = []
    ins = [0, .7, 2, 4.5, 8, 13, 20, 29, 40, 54, 70, 88, 106, 118]
    for i in ins:
        c = np.array(rrect(0, (Y0 + Y1) / 2, 2 * (HX - i), Y1 - Y0 - 2 * i, max(r - i, 1.5), n=12))
        c = np.array(c) if i == 0 else c
        rings.append([(x, y, float(roof_z(x * (1 - 1e-9), y))) for x, y in c])
    n = len(rings[0])
    # keep straight sections dense enough for the crown
    def dens(rg):
        out = []
        for a, b in zip(rg, rg[1:] + rg[:1]):
            k = 1 if math.dist(a[:2], b[:2]) < 300 else 22
            out += [tuple(np.array(a) + (np.array(b) - a) * j / k) for j in range(k)]
        return out
    # equal counts: sample every ring by the same schedule
    base = rings[0]; ks = [1 if math.dist(a[:2], b[:2]) < 300 else 22 for a, b in zip(base, base[1:] + base[:1])]
    RR = []
    for rg in rings:
        out = []
        for a, b, k in zip(rg, rg[1:] + rg[:1], ks):
            for j in range(k):
                p = np.array(a) + (np.array(b) - a) * j / k; out.append((p[0], p[1], float(roof_z(p[0], p[1]))))
        RR.append(out)
    RR = [[(x, y, z - 14) for x, y, z in RR[0]]] + RR
    S = lambda x, y: np.stack([np.asarray(x, float), np.asarray(y, float), roof_z(x, y)], -1)
    P = np.array(RR); m = len(P)
    N = unit(np.cross(np.gradient(P, axis=0), np.roll(P, -1, 1) - np.roll(P, 1, 1)))
    N = np.where(N[..., 2:] < 0, -N, N)
    x, y = P[-1, :, 0], P[-1, :, 1]; e = 1.; N[-1] = unit(np.stack([-(roof_z(x + e, y) - roof_z(x - e, y)) / 2, -(roof_z(x, y + e) - roof_z(x, y - e)) / 2, np.ones_like(x)], -1))
    F = [(i * P.shape[1] + j, i * P.shape[1] + (j + 1) % P.shape[1], (i + 1) * P.shape[1] + (j + 1) % P.shape[1], (i + 1) * P.shape[1] + j) for i in range(m - 1) for j in range(P.shape[1])]
    add(P, F, 'paint', N=N.reshape(-1, 3))
    panel([(q[0], q[1]) for q in RR[-1]], S, 'paint', prof=[(0, 0)], grid=70, step=400)
    for x in (-530, -318, -106, 106, 318, 530):                                       # pressed ribs
        o = rrect(x, 2270, 40, 2140, 19, n=8)
        panel(o, S, 'paint', prof=[(-13, -9), (-9.5, -8.6), (-6, -7), (-3, -3.2), (0, -.4), (4, .4)], grid=60, step=120)
    # drip rail
    def rail(y): return 1850 + 38 * float(sstep(3270, 3500, y))
    L = [(778, y, rail(y)) for y in np.concatenate([np.linspace(1040, 3200, 10), np.linspace(3260, 3440, 8)])]
    c = [(778 - 60 + 60 * math.cos(a), 1040 - 60 + 0 - 0 + (-60 * math.sin(a)) + 60, 1850) for a in ()]
    fr = [(0, 958, 1850), (600, 962, 1850), (720, 968, 1850), (762, 985, 1850), (776, 1010, 1850)]
    rr = [(768, 3478, rail(3470)), (735, 3502, rail(3500)), (690, 3508, 1889), (0, 3510, 1893)]
    H = fr + L + rr; half = smooth3(H, 170); full = np.concatenate([half, half[::-1][1:-1] * (-1, 1, 1)])
    sweep(full, rnd([(-9, -8, 3), (8, -8, 4), (10, 4, 5), (0, 9, 5), (-9, 7, 3)], n=3), 'paint', closed=True, angle=60)
    base = full + (0, 0, -1); inn = np.array([(p[0] * .985, 2230 + (p[1] - 2230) * .985, p[2] - 3) for p in full])
    gridmesh(np.stack([base, inn], 0), 'under', closed_v=True, flip=False, angle=60); gridmesh(np.stack([base, inn], 0) + (0, 0, 2), 'under', closed_v=True, flip=True, angle=60)
    # shark fin
    F = [[(w * math.cos(t) * (1 - k) ** .6, 3210 + 74 * k * 1.0 + 80 * math.sin(t) * (1 - .62 * k), float(roof_z(0, 3210)) - 4 + 62 * k) for t in np.linspace(0, 2 * math.pi, 25)[:-1]] for k, w in ((0, 34), (.12, 31), (.35, 24), (.6, 18), (.82, 12), (.96, 7))]
    loft(F, 'paint', angle=60)


def ws(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    return np.stack([x, 617 + .607 * (z - 1288) + 26 * (x / 800) ** 2, z], -1)


def windscreen():
    hw = lambda z: float(W(700, max(z, 1172))) - 13
    zs = np.linspace(1268, 1838, 8); out = [(-hw(z), z) for z in zs[::-1]] + [(hw(z), z) for z in zs]
    win = rnd([(-778, 1318, 55), (778, 1318, 55), (726, 1806, 70), (-726, 1806, 70)], n=8)
    panel(out, ws, 'paint', holes=[win], grid=70, step=70, t=30); w = Polygon(win); q = lambda g: list(g.exterior.coords)[:-1]
    panel(q(w.buffer(-.5)), ws, 'rubber', holes=[q(w.buffer(-14))], prof=[(-5, -1), (-2, -2.6), (1, -1), (1, 8)], grid=80)
    sk = off(ws, -5); panel(q(w.buffer(-7)), sk, 'glass', prof=[(0, 0)], grid=60)
    inner = w.buffer(-34).difference(rrectp(0, 1775, 230, 130, 26)); panel(q(w.buffer(-7)), off(ws, -8), 'black_satin', holes=[q(max(polys(inner), key=lambda p: p.area))], prof=[(0, 0), (0, 1)], grid=70)
    # rounded A-pillar corner
    zz = np.linspace(1240, 1840, 16); P = np.array([(float(W(700, max(z, 1172))) - 14, ws(840., z)[1] + 13, z) for z in zz]); tube(P, 14.5, 'paint', mirror=True, up=(1, 0, 0), seg=20)
    # cowl
    P = np.array([[(x, y, z) for y, z in ((598, 1262), (610, 1272), (640 + 26 * (x / 800) ** 2, 1276), (650 + 26 * (x / 800) ** 2, 1300))] for x in np.linspace(-850, 850, 20)]); gridmesh(P, 'plastic', angle=50)
    # painted shoulders between the hood corners and the A-pillars
    for sg in (1, -1):
        P = np.array([[(sg * x, y, z) for y in (598, 668)] for x, z in ((600, 1266), (700, 1258), (768, 1248), (800, 1222), (840, 1186), (866, 1163), (882, 1140))]); gridmesh(P, 'paint', flip=sg < 0)
    # wipers
    for px, tipx in ((-120, -650), (555, 45)):
        a = ws(px, 1292.) + (0, -20, 4); b = ws((px + tipx) / 2 + 40, 1352.) + (0, -22, 6)
        revolve([(0, 24), (13, 22), (17, 12), (18, 0)], 'black_satin', o=tuple(a + (0, 0, -12)), axis='z', seg=20)
        path = smooth3([a, a + (math.copysign(60, tipx - px), 5, 16), b], 14); sweep(path, rnd([(-9, -4, 3), (9, -4, 3), (6, 5, 3), (-6, 5, 3)], n=2), 'black_satin', up=(0, -.85, .5), scale_fn=lambda t: 1.15 - .45 * t)
        bl = np.array([ws(x, 1338 + 6 * math.cos((x - tipx) / 200)) + (0, -9, 4) for x in np.linspace(px - (20 if tipx < px else -20), tipx, 24)])
        sweep(bl, rnd([(-9, -5, 2), (9, -5, 2), (5, 7, 2), (-5, 7, 2)], n=1), 'rubber', up=(0, -.85, .5))


def rrectp(*a): return Polygon(rrect(*a))


# ================================================================== tailgate and rear lamps
SP = np.array((155., 3796., 1172.))


def tailgate():
    g = 'tailgate'; q = lambda p: list(p.exterior.coords)[:-1]
    out = rnd([(-572, 692, 10), (572, 692, 10), (569, 1164), (543, 1878, 14), (-543, 1878, 14), (-569, 1164)], n=4)
    win = rnd([(-498, 1280, 46), (498, 1280, 46), (490, 1794, 50), (-490, 1794, 50)], n=8)
    panel(out, rear, 'paint', g, [win], lines=[[(-600, z), (600, z)] for z in (1110, 1125, 1140, 1152, 1164, 1172)], flip=True, t=40, grid=70)
    glazing(win, rear, 'glass_tint', g, mirror=False, flip=True, band=24)
    a, b = Polygon(out).buffer(5), Polygon(out).buffer(-20); panel(q(a), off(rear, -44, True), 'rubber', 'body', [q(b)], prof=[(-3, 0), (0, 3), (0, 20)], flip=True, grid=90)
    # high-mounted brake lamp
    c = rnd([(-250, 1799, 6), (250, 1799, 6), (214, 1834, 12), (-214, 1834, 12)], n=4); panel(c, rear, 'black_gloss', g, prof=[(-6, -20), (-1.8, -18.2), (0, -14), (0, 1)], flip=True, grid=60)
    panel(rrect(0, 1816, 400, 15, 6), off(rear, 20, True), 'led_red', g, prof=[(-1, -1.6), (0, 0), (0, 1)], flip=True, grid=60)
    # rear wiper parked below the glass
    P = np.array([rear(x, 1300.) + (0, 13, 0) for x in np.linspace(-430, -30, 12)]); sweep(P, rnd([(-6, -5, 2), (6, -5, 2), (4, 7, 2), (-4, 7, 2)], n=1), 'rubber', g, up=(0, 1, 0))
    revolve([(0, 26), (17, 24), (21, 16), (21, 0)], 'black_satin', g, o=(-440, float(Yr(1290)), 1290), axis='y', seg=24, flip=True)
    # handle plate
    panel(rrect(-425, 1008, 226, 134, 18), rear, 'paint', g, prof=[(-4, -5), (-1.2, -3.8), (0, -1), (0, 1)], flip=True)
    revolve([(0, -7), (30, -5), (44, 4), (48, 6)], 'black_gloss', g, o=(-412, 3650, 1010), axis='y', seg=40, flip=True, angle=50)
    P = [(-325 - k, 3649 + d, 1010) for k, d in ((0, 8), (8, 20), (26, 27), (80, 29), (130, 28), (146, 24))]; sweep(smooth3(P, 20), rnd([(-15, -7, 5), (15, -7, 5), (13, 8, 7), (-13, 8, 7)], n=4), 'black_gloss', g, up=(0, 1, 0))
    rbox((-497, 3664, 1010), (56, 30, 34), 6, 'black_gloss', g)
    # hinges on the car's left
    for z in (1222, 878):
        y = float(Yr(z)); rbox((588, y + 7, z), (56, 20, 72), 6, 'black_satin', g); revolve([(0, -44), (9, -44), (12, -40), (12, 40), (9, 44), (0, 44)], 'black_satin', g, o=(616, y + 10, z), axis='z', seg=20)
    # lettering
    R = lambda u, v: rear(-np.asarray(u, float), v)
    emboss(af.translate(text_polys('G 63', 46, stretch=1.25), 455, 905), R, 'chrome', g, h=3)
    emboss(af.translate(amg_polys(21), -735, 905), lambda u, v: quarter(np.asarray([u_of_x(-a, b) for a, b in np.broadcast(u, v)]).reshape(np.shape(u)), v), 'chrome', h=3)
    # spare wheel: carrier, tyre-width drum, polished ring, painted disc with the star
    x, y, z = SP; seg = 96
    ax = lambda pr, m, ang=30, **k: revolve([(r, d) for r, d in pr], m, g, o=(x, 0, z), axis='y', seg=seg, angle=ang, flip=True, **k)
    revolve([(110, 3630), (110, 3690)], 'black_satin', g, o=(x, 0, z), axis='y', seg=32, flip=True)
    ax([(.1, 3662), (330, 3662), (372, 3670), (386, 3692), (386, 3716)], 'tyre')
    ax([(386, 3708), (391, 3712), (391, 3896), (388, 3914), (378, 3930), (362, 3937), (334, 3939), (330, 3936), (329, 3926)], 'chrome', 40)
    for d in (3726, 3880): ax([(391, d - 5), (393.5, d - 2), (393.5, d + 2), (391, d + 5)], 'chrome', 60)
    F = lambda u, v: np.stack([x - np.asarray(u, float), np.full_like(np.asarray(u, float), 3931.), z + np.asarray(v, float)], -1)
    bar = Polygon(rnd([(0, -62), (400, -62), (400, 62), (0, 62)], n=1)).union(Point(0, 0).buffer(62, 32)).intersection(Point(0, 0).buffer(325, 64))
    disc = Point(0, 0).buffer(327.5, 48).difference(bar.buffer(2.2)); 
    panel(q(disc), F, 'paint', g, [list(i.coords)[:-1] for i in disc.interiors], r=2, t=14, grid=90, step=60)
    panel(q(bar), off(F, -1.5), 'paint', g, r=2, t=12, grid=90, step=60); star(47, frame((x, 3930, z), (-1, 0, 0), (0, 0, 1)), 'chrome', g, depth=9, ring=.11)
    revolve([(0, 3931), (300, 3920)], 'under', g, o=(x, 0, z), axis='y', seg=32, flip=True)
    rbox((x - 155, 3830, 806), (110, 90, 34), 10, 'black_satin', g)                    # reversing camera housing


def tail_lamps():
    zq = 763; q = lambda p: list(p.exterior.coords)[:-1]; U = lambda x: u_of_x(x, zq); c = lambda x0, x1, z0, z1, r: rrect((U(x0) + U(x1)) / 2, (z0 + z1) / 2, abs(U(x1) - U(x0)), z1 - z0, r, n=6)
    ln = [[(UC + RC * k * math.pi / 12, 650), (UC + RC * k * math.pi / 12, 850)] for k in range(7)]
    o = Polygon(c(588, 852, 704, 822, 24)); S = quarter
    panel(q(o), S, 'black_gloss', prof=[(-2, -5), (0, -3), (0, 1)], lines=ln, grid=26, step=20, mirror=True)
    shell = o.buffer(-4); lit = Polygon(c(612, 826, 742, 784, 13))
    panel(q(shell), S, 'lens_red', prof=[(-7, -19), (-3.5, -18), (-1, -14.5), (0, -8), (0, -4)], lines=ln, grid=26, step=14, mirror=True, holes=[q(lit.buffer(3))])
    # U-shaped light guide around the clear centre
    ring = lit.buffer(17).difference(lit.buffer(9)); p = polys(ring)[0]
    panel(q(p), S, 'led_red', holes=[list(i.coords)[:-1] for i in p.interiors], prof=[(-1.5, -21), (0, -19.5), (0, -8)], lines=ln, grid=26, step=12, mirror=True)
    panel(q(lit.buffer(3)), S, 'lamp_silver', prof=[(-2, -8), (0, -6), (0, 0)], lines=ln, grid=24, step=12, mirror=True)
    for k in range(9): xx = 628 + k * 22.5; panel(c(xx - 8, xx + 8, 750, 776, 3), S, 'led_amber' if k > 4 else 'white', prof=[(-1.5, -10.5), (0, -9), (0, -6)], grid=30, mirror=True)
    panel(q(lit), S, 'lens', prof=[(-3, -17), (-1, -16), (0, -13), (0, -6)], lines=ln, grid=24, step=12, mirror=True)
    for z in (716, 727, 799, 810): panel(c(600, 838, z - 1.2, z + 1.2, 1), S, 'reflector', prof=[(-.5, -20), (0, -19), (0, -15)], grid=30, step=20, mirror=True)


# ================================================================== mirrors, underbody
def mirrors():
    g = 'door_F{s}'
    o = np.array(clean(densify(rnd([(884, 1264, 34), (1062, 1258, 46), (1094, 1330, 60), (1052, 1408, 62), (930, 1424, 44), (884, 1404, 30)], n=8), 12))); c = np.array((975., 1338.))
    ex = lambda t: (1 - (1 - t) ** 2.6) ** (1 / 2.6); R, N = [], len(o)
    ts = [0, .0015, .008, .03, .08, .16, .27, .4, .55, .72, .88, 1]
    for t in ts: R.append([(c[0] + (x - c[0]) * ex(t) + 14 * (1 - t), 748 + 228 * t + (x - 975) * .16 * ex(t), c[1] + (z - c[1]) * ex(t)) for x, z in o])
    # lower third in gloss black, cap in paint
    P = np.array(R); gridmesh(P, 'paint', g, closed_v=True, mirror=True)
    R2 = [[(c[0] + (x - c[0]) * k, 976 + d + (x - 975) * .16, c[1] + (z - c[1]) * k) for x, z in o] for k, d in ((1, 0), (.985, 8), (.94, 9), (.93, 2))]
    loft(R2, 'black_gloss', g, cap=(False, False), mirror=True, flip=False); loft([[(c[0] + (x - c[0]) * .932, 979 + (x - 975) * .16, c[1] + (z - c[1]) * .932) for x, z in o]] * 2, 'mirror', g, cap=(False, True), mirror=True)
    # indicator blade and lower trim
    B = []
    for t in np.linspace(0, 1, 14):
        x = 925 + 160 * t; f = 1 - (1 - min(1, 1.0 - .55 * t)) ** 2; y = 748 + 26 + 130 * t ** 2.2; B.append((x + 4, y, 1336 + 10 * t))
    s = lambda x, z: None
    tube(smooth3([(1000, 789, 1329), (1050, 822, 1334), (1082, 868, 1340), (1094, 920, 1344)], 18), 7, 'lens_amber', g, mirror=True, up=(0, 0, 1))
    # foot
    a = rnd([(866, 786, 10), (912, 800, 12), (912, 886, 12), (866, 902, 10)], n=4); b = rnd([(872, 800, 8), (930, 812, 14), (930, 900, 14), (872, 916, 8)], n=4)
    loft([[(x, y, 1186) for x, y in a], [(x + 2, y, 1215) for x, y in a], [(x, y + 6, 1262) for x, y in b], [(x + 6, y + 8, 1290) for x, y in b]], 'black_satin', g, mirror=True, angle=50)
    panel(rnd([(764, 1268, 12), (884, 1268, 12), (884, 1420, 14)], n=4), off(side, 0), 'black_satin', g, prof=[(-2, -3), (0, -1), (0, 1)], mirror=True)


def underbody():
    for s in (1,):
        P = smooth3([(430, -560, 520), (430, -350, 500), (430, -120, 560), (430, 300, 540), (430, 520, 430), (430, 1400, 420), (430, 2300, 430), (430, 2560, 560), (430, 3200, 560), (430, 3560, 480)], 50)
        sweep(P, rnd([(-32, -52, 6), (32, -52, 6), (32, 52, 6), (-32, 52, 6)], n=2), 'under', mirror=True)
    for y in (-600, 620, 1500, 2300, 3520): rbox((0, y, 450), (860, 70, 80), 14, 'under')
    rbox((0, 1500, 500), (1620, 1960, 70), 20, 'under'); rbox((0, 3150, 610), (1040, 880, 60), 20, 'under'); rbox((0, -120, 640), (800, 900, 260), 40, 'under')
    rbox((0, 820, 400), (330, 620, 210), 60, 'steel'); rbox((210, 1420, 400), (260, 360, 170), 50, 'steel')
    for y, dx in ((0, 180), (2890, 0)):                                              # axles, diffs, dampers, springs
        tube([(-700, y, 392), (700, y, 392)], 46, 'under', up=(0, 0, 1), seg=20)
        F = [[(dx + r * math.cos(t), y + d, 392 + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 29)[:-1]] for r, d in ((60, -130), (112, -90), (138, -20), (138, 30), (100, 100), (44, 150))]; loft(F, 'steel', angle=60, flip=True)
        for sx in (1,):
            t = np.linspace(0, 6.5 * 2 * math.pi, 150); H = np.stack([520 + 62 * np.cos(t), y + 62 * np.sin(t), 440 + (320 if dx else 210) * t / t[-1]], -1); tube(H, 8, 'black_satin', mirror=True, seg=8, up=(1, 0, 0.01))
            tube([(600, y + 90, 380), (570, y + 90, 800 if dx else 690)], 30, 'steel', mirror=True, up=(0, 1, 0), seg=16)
    tube([(180, 100, 400), (120, 640, 430)], 32, 'steel'); tube([(210, 1600, 420), (0, 2740, 400)], 36, 'steel')
    rbox((0, 3560, 470), (1500, 60, 130), 20, 'under'); rbox((0, -600, 560), (1000, 100, 200), 20, 'under')
    # bulkhead and hidden shells
    rbox((0, 640, 850), (1640, 40, 720), 10, 'under')


def build():
    front_mask(); fenders(); hood(); sides(); front_bumper(); rear_bumper(); flares(); boards(); roof(); windscreen(); tailgate(); tail_lamps(); mirrors(); underbody()
