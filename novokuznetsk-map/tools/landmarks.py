"""Hand-made models of the best known buildings: the cathedral, the palaces of culture, churches, the mosque, chimneys, a mine headframe.

Proportions were taken from photographs and vertical imagery; every model stands on its real footprint.
"""
from houses import *
import footprints, houses

GOLD, BLUE, WINE, WHITE, DARKDOME = (236, 176, 72), (44, 74, 148), (112, 26, 34), (238, 236, 232), (74, 80, 86)
SHINE = 16                                                                 # flag of the city shader: polished metal
ONION = np.array([(0, .89), (.10, .95), (.19, .985), (.28, 1.), (.41, .99), (.53, .94), (.66, .86), (.78, .75), (.91, .63), (1.03, .50), (1.16, .39), (1.28, .30), (1.41, .22), (1.53, .13), (1.72, .07), (1.91, .035)])
HELM = np.array([(0, 1.), (.18, 1.), (.40, .94), (.62, .82), (.82, .64), (.98, .44), (1.12, .26), (1.26, .12), (1.45, .05), (1.6, .03)])


class Ax:
    """local axes of a building: a along the long side, b to its left"""
    def __init__(s, m, a): s.m = np.asarray(m, float); s.u = np.array([np.cos(a), np.sin(a)]); s.v = np.array([-s.u[1], s.u[0]])
    def __call__(s, a, b): return s.m + s.u * a + s.v * b
    def rect(s, a0, a1, b0, b1): return Polygon([s(a0, b0), s(a1, b0), s(a1, b1), s(a0, b1)])


def lathe(M, c, prof, col, mat='plainpaint', n=20, fl=0, a0=0., a1=2 * np.pi, flat=False):
    """surface of revolution; prof = [(z, r)] from the bottom up"""
    P = np.asarray(prof, float); a = np.linspace(a0, a1, n + 1); ca, sa = np.cos(a), np.sin(a); d = np.diff(P, axis=0)
    if flat:                                                               # hard edges between the rings
        for (z0, r0), (z1, r1) in zip(P[:-1], P[1:]): lathe(M, c, [(z0, r0), (z1, r1)], col, mat, n, fl, a0, a1)
        return
    t = np.vstack([d[:1], d[:-1] + d[1:], d[-1:]]); nr, nz = t[:, 0], -t[:, 1]; l = np.hypot(nr, nz) + 1e-12; nr, nz = nr / l, nz / l; k = len(P); w = n + 1; s = np.r_[0, np.cumsum(np.hypot(*d.T))]; rm = P[:, 1].max()
    V = np.stack([c[0] + P[:, 1:2] * ca, c[1] + P[:, 1:2] * sa, np.repeat(P[:, :1], w, 1)], -1).reshape(-1, 3); N = np.stack([nr[:, None] * ca, nr[:, None] * sa, np.repeat(nz[:, None], w, 1)], -1).reshape(-1, 3); uv = np.stack([np.broadcast_to(a * rm, (k, w)), np.repeat(s[:, None], w, 1)], -1).reshape(-1, 2)
    i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing='ij'); q = (i * w + j).ravel(); T = np.concatenate([np.c_[q, q + 1, q + w + 1], np.c_[q, q + w + 1, q + w]]); M.add(V, N, col, None, uv, (MAT[mat], 0, 0, fl), T)


def ring(M, c, r, z, col, h=.3, out=.18, n=20): lathe(M, c, [(z, r), (z, r + out), (z + h, r + out), (z + h, r)], col, 'plainpaint', n, flat=True)


def cross(M, c, z, h, d, col=GOLD):
    """eight-pointed cross; d = direction of its arms"""
    d = np.asarray(d, float); t = h * .035; k = dict(mat=MAT['plainpaint'], fl=SHINE); M.box(c, d, t * 2, t, z, z + h, col, **k)
    for y, w in ((.86, .20), (.70, .42)): M.box(c, d, h * w, t, z + h * y - t, z + h * y + t, col, **k)
    a, b = np.asarray(c) - d * h * .15, np.asarray(c) + d * h * .15; n = np.array([d[1], -d[0]]) * t / 2
    for s in (1, -1): p, q = (a, b) if s > 0 else (b, a); zp, zq = (z + h * .40, z + h * .30) if s > 0 else (z + h * .30, z + h * .40); M.quad((*(p + n * s), zp - t), (*(q + n * s), zq - t), (*(q + n * s), zq + t), (*(p + n * s), zp + t), col, **k)


def onion(M, c, z, R, d, prof=ONION, col=GOLD, n=20, ribs=0, crossh=None, mat='plainpaint'):
    P = np.c_[z + prof[:, 0] * R, prof[:, 1] * R]; lathe(M, c, P, col, mat, n, SHINE)
    for i in range(ribs): a = (i + .5) / ribs * 2 * np.pi; Q = P[P[:, 1] > R * .1]; M.tube([(c[0] + (r + .02) * np.cos(a), c[1] + (r + .02) * np.sin(a), y) for y, r in Q], [max(R * .026 * min(1, r / R * 1.6), .05) for y, r in Q], col, 5, MAT['plainpaint'], fl=SHINE)
    zt = P[-1, 0]; b = R * .055 if R > 3 else R * .09; lathe(M, c, [(zt - b, .02), (zt - b * .6, b * .8), (zt, b), (zt + b * .6, b * .8), (zt + b, .02)], GOLD, 'plainpaint', 8, SHINE); cross(M, c, zt + b * .8, crossh or R * 1.5, d); return zt


def kokoshniks(M, c, r, z, n, col=BLUE, inner=WHITE, k=.94):
    """ring of small round gables under a dome"""
    for i in range(n):
        a = (i + .5) / n * 2 * np.pi; o = np.array([np.cos(a), np.sin(a), 0]); t = np.array([-o[1], o[0], 0]); w = r * np.pi / n * k; m = np.array([c[0], c[1], z]) + o * r; t8 = np.linspace(0, np.pi, 9)
        for q, dd, cc in ((1., .0, col), (.66, .03, inner)): P = [m + o * dd + t * w * q * np.cos(x) + np.array([0, 0, w * q * np.sin(x)]) for x in t8]; M.add(P, o, cc, None, None, (MAT['plainpaint'], 0, 0, 0), [[0, j, j + 1] for j in range(1, 8)])


def arch(M, p, d, n, z, w, h, col, r=.10):
    """round-headed frame round a window: foot points p +- d w/2 at height z"""
    t = np.linspace(0, np.pi, 9); q = np.asarray(p, float) + np.asarray(n) * .06; pts = [(*(q + d * w / 2), z)] + [(*(q + d * w / 2 * np.cos(x)), z + h - w / 2 + w / 2 * np.sin(x)) for x in t] + [(*(q - d * w / 2), z)]; M.tube(pts, r, col, 5, MAT['plainpaint'])


def drum(M, c, r, z0, z1, n, win=(.12, .88), trim=WINE, col=(*WHITE, 20), op='arch', frames=True, seed=3):
    """round tower stage with an arched window in every bay"""
    a = np.arange(n + 1) / n * 2 * np.pi; P = np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]; h = z1 - z0; za, zb = z0 + h * win[0], z0 + h * win[1]; bw = 2 * r * np.sin(np.pi / n)
    for i in range(n):
        p, q = P[i], P[i + 1]; M.wall(p, q, z0, za, col, mat=MAT['plaster']); M.wall(p, q, zb, z1, col, mat=MAT['plaster']); M.wall(p, q, za, zb, col, i, i + 1, 0, 1, mat=MAT['plaster'], op=OPEN[op][0], seed=seed, fl=2)
        if frames: d = (q - p) / bw; o = np.array([d[1], -d[0]]); M.tube([(*(p + (p - c) / r * .10), za), (*(p + (p - c) / r * .10), zb - bw * .32)], bw * .075, trim, 6, MAT['plainpaint']); arch(M, (p + q) / 2, d, o, za + (zb - za) * .55, bw * .86, (zb - za) * .50, trim, bw * .05)


def vault(M, g, z, h, col, mat, trim=WINE, out=.45, steps=6):
    """curved roof rising from the eaves of a rectangle, like an upturned boat"""
    b = g.buffer(out, join_style='mitre'); eaves(M, b, z + .3, trim, .6, g); r = b.minimum_rotated_rectangle; c = np.array(shapely.geometry.polygon.orient(r, 1.).exterior.coords)[:4]; e = [np.hypot(*(c[(i + 1) % 4] - c[i])) for i in range(4)]; D = min(e) / 2 - .02; T = np.linspace(0, np.pi / 2, steps + 1); prev = None
    for t in T:
        d = D * (1 - np.cos(t)); q = np.array(b.buffer(-d, join_style='mitre', mitre_limit=8).exterior.coords)[:4] if d > 0 else c
        if d > 0: k = [int(np.argmin(np.hypot(*(q - (c[i] + ((c[(i + 1) % 4] - c[i]) / e[i] + (c[i - 1] - c[i]) / e[i - 1]) * d)).T))) for i in range(4)]; q = q[k]
        zz = z + .3 + h * np.sin(t)
        if prev is not None:
            p, zp, tp = prev
            for i in range(4):
                j = (i + 1) % 4; dr = (c[j] - c[i]) / e[i]; o = np.array([dr[1], -dr[0]]); V = [(*p[i], zp), (*p[j], zp), (*q[j], zz), (*q[i], zz)]; N = [np.r_[o * np.cos(x) / D * h if False else o * np.cos(x), np.sin(x) * D / h] for x in (tp, tp, t, t)]; N = [v / np.linalg.norm(v) for v in N]; s = lambda w: (w - c[i]) @ dr
                M.add(V, np.array(N), col, None, [[s(p[i]), tp * D], [s(p[j]), tp * D], [s(q[j]), t * D], [s(q[i]), t * D]], (MAT[mat], 0, 0, 0), [[0, 1, 2], [0, 2, 3]])
        prev = (q, zz, t)


def arcade(M, a, b, z0, z1, col, trim, lo, bay=3.3, rows=((.10, .52, 'arch'), (.60, .90, 'arch')), plinth=(150, 146, 142), piers=True):
    """plastered wall with rows of arched windows, piers and string courses; a -> b, outside on the right"""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.hypot(*(b - a))
    if L < .3: return
    d = (b - a) / L; n = np.array([d[1], -d[0]]); N = max(1, int(round(L / bay))); w = L / N; h = z1 - z0; mt = MAT['plaster']; M.wall(a, b, lo, z0, plinth, mat=MAT['stone']); y = z0
    for r0, r1, op in rows if L > 1.8 else ():
        M.wall(a, b, y, z0 + h * r0, col, mat=mt); M.wall(a, b, z0 + h * r0, z0 + h * r1, col, 0, N, 0, 1, mat=mt, op=OPEN[op][0], seed=1, fl=2); y = z0 + h * r1
        for i in range(N): arch(M, a + d * (i + .5) * w, d, n, z0 + h * (r0 + .12), min(w * .56, 1.9), h * (r1 - r0) * .80, trim, .09)
        p, q = a + n * .08, b + n * .08; zb = y + h * .025; M.wall(p, q, zb, zb + .28, trim, mat=MAT['plainpaint']); M.quad((*p, zb + .28), (*q, zb + .28), (*b, zb + .28), (*a, zb + .28), trim, mat=MAT['plainpaint'])
    M.wall(a, b, y, z1, col, mat=mt)
    if piers:
        for i in range(N + 1): p = a + d * min(max(i * w, .3), L - .3) + n * .08; M.box(p, d, .5, .24, lo, z1, col if 0 < i < N else trim, mt if 0 < i < N else MAT['plainpaint'], faces='flr')


def block_walls(M, G, k, z0, z1, col, trim, lo, **kw):
    """walls of one rectangle of a compound plan, only where they stay outside of the higher neighbours"""
    g, rest = G[k], unary_union([q for i, q in enumerate(G) if i != k]); c = np.array(shapely.geometry.polygon.orient(g, 1.).exterior.coords)
    for a, b in zip(c[:-1], c[1:]):
        l = LineString([a, b]).difference(rest.buffer(-.05, join_style='mitre'))
        for q in getattr(l, 'geoms', [l]):
            if q.length > .4: arcade(M, q.coords[0], q.coords[-1], z0, z1, col, trim, lo, **kw)


def cathedral(s):
    """cathedral of the Nativity of Christ: cruciform, seven small domes, a ribbed main dome, a bell tower in the west"""
    M, P = s.M, s.poly; A = Ax(P.minimum_rotated_rectangle.centroid.coords[0], np.radians(212.045)); zf = s.mid + 1.2; lo = s.lo - .6; col = (*WHITE, 24); EW = A.u; rc = (*BLUE, 10); NS = A.v
    G = [A.rect(-12.6, 4.1, -16.8, 16.8), A.rect(-19.6, 4.1, -7.6, 7.8), A.rect(4.0, 16.8, -7.1, 5.6), A.rect(-23.5, -19.5, -4.4, 2.8), A.rect(16.7, 23.5, -9.5, 8.0)]; H = [13.0, 13.0, 9.6, 8.2, 9.0]; V = [5.2, 5.0, 3.6, 2.0, 2.2]
    for k in range(5): block_walls(M, G, k, zf, zf + H[k], col, WINE, lo, rows=((.08, .50, 'arch'), (.60, .90, 'arch')) if k < 2 else ((.14, .72, 'arch'),)); vault(M, G[k], zf + H[k], V[k], rc, 'seam')
    s.parts = [(g, zf + h) for g, h in zip(G, H)]
    for a0, a1, b, sg in ((-12.6, 4.1, 16.8, 1), (-12.6, 4.1, -16.8, -1)):    # curved gables of the long arms
        m = A((a0 + a1) / 2, b + sg * .12); d = A.u * -sg; n = A.v * sg; z = zf + H[0] - .3; t = np.linspace(0, np.pi, 13); R = 4.2; Q = [(*(m + d * R * np.cos(x)), z + 2.5 * np.sin(x)) for x in t]; M.add(Q, (*n, 0), col, None, np.array([[R * np.cos(x), 2.5 * np.sin(x)] for x in t]), (MAT['plaster'], 0, 0, 0), [[0, i, i + 1] for i in range(1, 12)]); M.tube([(q[0] + n[0] * .1, q[1] + n[1] * .1, q[2]) for q in Q], .24, WINE, 6, MAT['plainpaint'])
        for x in (a0 + 1.1, a1 - 1.1): kok = A(x, b + sg * .15); k2 = [(*(kok + d * .95 * np.cos(y)), z + .5 + .95 * np.sin(y)) for y in t]; M.add(k2, (*n, 0), WHITE, None, None, (MAT['plainpaint'], 0, 0, 0), [[0, i, i + 1] for i in range(1, 12)]); M.tube([(q[0], q[1], q[2]) for q in k2], .14, BLUE, 5, MAT['plainpaint'])
    c = A(-4.2, 0); z = zf + 16.2; M.poly(A.rect(-11.2, 2.8, -7.0, 7.0), z + .4, rc, mat=MAT['seam']); [M.wall(a, b, zf + 12.5, z + .4, col, mat=MAT['plaster']) for a, b in ((A(-11.2, -7), A(2.8, -7)), (A(2.8, -7), A(2.8, 7)), (A(2.8, 7), A(-11.2, 7)), (A(-11.2, 7), A(-11.2, -7)))]
    lathe(M, c, [(z + .3, 6.9), (z + .8, 6.7), (z + 1.4, 6.3)], rc, 'seam', 32); drum(M, c, 6.25, z + .9, z + 6.6, 16, (.22, .82)); ring(M, c, 6.25, z + 1.2, WINE, .35, .22, 32); ring(M, c, 6.25, z + 5.75, WINE, .22, .16, 32); ring(M, c, 6.25, z + 6.6, WINE, .4, .30, 32); lathe(M, c, [(z + 6.9, 6.3), (z + 7.5, 6.35)], col, 'plaster', 32); kokoshniks(M, c, 6.42, z + 7.0, 30)
    onion(M, c, z + 7.6, 7.15, NS, n=48, ribs=16, crossh=5.6)
    for a in (-13.8, 5.4):                                                 # four corner turrets
        for b in (-9.2, 9.3):
            p = A(a, b); q = A.rect(a - 2.1, a + 2.1, b - 2.1, b + 2.1); cc = np.array(shapely.geometry.polygon.orient(q, 1.).exterior.coords); zt = zf + 17.0
            for e, f in zip(cc[:-1], cc[1:]): arcade(M, e, f, zf, zt, col, WINE, lo, bay=4.2, rows=((.10, .40, 'arch'), (.70, .90, 'arch')))
            s.parts.append((q, zt)); ring_sq(M, q, zt, WINE); M.poly(q.buffer(.3, join_style='mitre'), zt + .5, rc, mat=MAT['seam']); turret(M, p, zt + .5, 1.95, NS)
    for a, b in ((-4.2, 13.0), (-4.2, -13.0), (-17.4, 0)): turret(M, A(a, b), zf + 17.4, 1.7, NS, base=False)
    t = A(20.1, -.7); q = A.rect(16.6, 23.6, -4.2, 2.8); z1 = zf + 14.0; cc = np.array(shapely.geometry.polygon.orient(q, 1.).exterior.coords); s.parts.append((q, z1))
    for e, f in zip(cc[:-1], cc[1:]): arcade(M, e, f, zf, z1, col, WINE, lo, bay=3.5, rows=((.66, .92, 'arch'),))
    ring_sq(M, q, z1, WINE); o = [t + 3.35 / np.cos(np.pi / 8) * np.array([np.cos(x), np.sin(x)]) for x in np.arctan2(A.u[1], A.u[0]) + np.pi / 8 + np.arange(9) * np.pi / 4]; z2 = z1 + 8.2; M.poly(q.buffer(.3, join_style='mitre'), z1 + .5, rc, mat=MAT['seam'])
    for e, f in zip(o[:-1], o[1:]): arcade(M, e, f, z1 + .5, z2, col, WINE, z1 + .4, bay=2.8, rows=((.22, .74, 'arch'),))
    ring(M, t, 3.4, z2, WINE, .45, .30, 24); drum(M, t, 3.25, z2 + .4, z2 + 1.7, 8, (.98, .99), frames=False, op='none'); z3 = z2 + 1.7
    for i in range(8):                                                     # open belfry with bells
        x = (i + .5) * np.pi / 4; p = t + 3.0 * np.array([np.cos(x), np.sin(x)]); M.tube([(*p, z3), (*p, z3 + 3.4)], .42, WHITE, 8, MAT['plaster']); M.tube([(*p, z3 + 2.3), (*p, z3 + 2.6)], .52, WINE, 8, MAT['plainpaint']); y = i * np.pi / 4; e = np.array([np.cos(y), np.sin(y)]); arch(M, t + e * 3.1, np.array([-e[1], e[0]]), e, z3 + 2.0, 1.95, 1.9, WINE, .13)
        if i % 2 == 0: g = t + e * 1.7; lathe(M, g, [(z3 + 1.5, .55), (z3 + 1.65, .46), (z3 + 2.1, .34), (z3 + 2.4, .22), (z3 + 2.45, .02)], (120, 96, 58), 'plainpaint', 10, SHINE)
    M.poly(Point(t).buffer(3.2, quad_segs=4), z3 + .02, (190, 186, 180), mat=MAT['concrete']); lathe(M, t, [(z3 + 3.2, 2.3), (z3 + 3.2, 3.35), (z3 + 5.0, 3.35)], col, 'plaster', 24, flat=True); M.poly(Point(t).buffer(3.3, quad_segs=6), z3 + 3.25, WHITE, up=False, mat=MAT['plaster']); ring(M, t, 3.35, z3 + 4.0, WINE, .28, .2, 24); ring(M, t, 3.35, z3 + 5.0, WINE, .3, .25, 24); kokoshniks(M, t, 3.42, z3 + 5.3, 18); onion(M, t, z3 + 5.8, 3.65, NS, n=28, crossh=4.2)
    d = A.u; p = A(23.6, -.7); M.wall(p - A.v * 1.6 * -1 * -1 + d * .05, p + A.v * 1.6 + d * .05, zf, zf + 3.6, (92, 58, 40), 0, 1, 0, 1, mat=MAT['wood'], op=OPEN['door'][0], fl=4); arch(M, p, A.v, d, zf, 3.9, 5.0, WINE, .2); porch(M, s, p, d, float(s.c.z(*(p + d * 4))), zf, 6.0, 2.6, None)
    s.top = zf + 13


def ring_sq(M, q, z, col):
    b = q.buffer(.3, join_style='mitre'); eaves(M, b, z + .5, col, .5, q)


def turret(M, p, z, R, d, base=True):
    """small gilded dome on a thin drum"""
    if base: lathe(M, p, [(z, R * .98), (z + .9, R * .98)], WHITE, 'plaster', 8, flat=True); kokoshniks(M, p, R * .99, z + .1, 8, k=.98); z += .8
    lathe(M, p, [(z, R * .92), (z + .35, R * .84), (z + .7, R * .55), (z + .85, R * .52)], GOLD, 'plainpaint', 14, SHINE); r = R * .47; z += .8; drum(M, p, r, z, z + 2.9, 8, (.2, .78), frames=False, op='stair'); ring(M, p, r, z + .25, WINE, .18, .08, 12); ring(M, p, r, z + 2.35, WINE, .22, .1, 12)
    lathe(M, p, [(z + 2.8, r), (z + 2.95, r + .28), (z + 3.15, r * .9)], GOLD, 'plainpaint', 14, SHINE); onion(M, p, z + 3.1, R * .72, d, n=16, crossh=2.3)


def palace(s, street=(-1., .15), tone=(208, 189, 152), bays=(3, 6), rnd=False, rc=(118, 128, 136, 60), rise=5.6, stage=(-.74, -.42, .62), body=None, name=True):
    """palace of culture: gable front with a portico of pillars and a half-round window, cross gables, a stage house at the back"""
    o, M, P = s.o, s.M, s.poly; c, u, L, W = frame(P); u = u if u @ np.asarray(street) > 0 else -u; v = np.array([-u[1], u[0]]); s.col = tone; col = (*tone, 26); trim = (236, 228, 208); mt = MAT['plaster']; zf = s.mid + .7; H1, H2 = 4.4, 4.6; top = zf + H1 + H2; lo = s.lo - .6
    if body: a0, a1, b0, b1 = body; c = c + u * (a0 + a1) / 2 + v * (b0 + b1) / 2; L, W = a1 - a0, b1 - b0
    l, w = L / 2, W / 2; q = lambda x, y: c + u * x + v * y; pl = (150, 136, 112, 90); side = [(q(l, -w), q(l, w), 'front'), (q(l, w), q(-l, w), 'long'), (q(-l, w), q(-l, -w), 'back'), (q(-l, -w), q(l, -w), 'long')]; B = Polygon([q(l, -w), q(l, w), q(-l, w), q(-l, -w)]); i0, i1 = bays; pw = W * (i1 - i0) / 18
    for a, b, kind in side:
        D = np.hypot(*(b - a)); d = (b - a) / D; n = np.array([d[1], -d[0]]); N = 9 if kind == 'front' else int(round(D / 3.5)); bw = D / N; M.wall(a, b, lo, zf, pl, mat=MAT['concrete'])
        for i in range(N):
            e, f = a + d * i * bw, a + d * (i + 1) * bw; por = kind == 'front' and i0 <= i < i1; dp = n * (-2.6 if por else 0); wc = tuple(int(k * .93) for k in tone) + (26,) if por else col
            M.wall(e + dp, f + dp, zf, zf + H1, wc, i, i + 1, 0, 1, mat=mt, op=OPEN['door' if por and (i1 - i0 < 4 or i % 2 == 0) else 'arch'][0], seed=1, fl=2); M.wall(e + dp, f + dp, zf + H1, top, wc, i, i + 1, 0, 1, mat=mt, op=OPEN['warm'][0], seed=0, fl=2)
            if kind == 'front' and i in (i0, i1): r = a + d * i * bw; x, y = (r, r - n * 2.6) if i == i0 else (r - n * 2.6, r); M.wall(x, y, zf, top, col, mat=mt)
            if not por: M.wall(e + n * .06, f + n * .06, zf + H1 - .15, zf + H1 + .12, trim, mat=MAT['plainpaint'])
        for i in range(N + 1):                                             # pilasters with carved heads
            p = a + d * min(max(i * bw, .45), D - .45)
            if kind == 'front' and i0 <= i <= i1:
                m = p - n * .35
                if rnd: lathe(M, m, [(zf - .02, .66), (zf + .25, .66), (zf + .30, .52), (zf + 4., .50), (top - 1.1, .43), (top - .95, .60), (top - .75, .62)], (240, 236, 224, 20), 'plaster', 14); M.box(m, d, 1.3, 1.3, top - .75, top - .5, trim, MAT['plaster'], faces='fblrtu')
                else: M.box(m, d, 1.0, 1.0, lo, top - .5, tuple(min(int(k * 1.07), 255) for k in tone) + (26,), mt, faces='fblr'); M.box(m, d, 1.25, 1.25, top - 1.1, top - .5, trim, MAT['plaster'], faces='fblrtu')
                s.steps.append((m, d, 1., 1., lo, top)); continue
            M.box(p + n * .07, d, .62, .16, zf + (H1 + .1 if kind != 'front' else 0), top - .5, col, mt, faces='flr'); M.box(p + n * .16, d, .95, .32, top - 1.25, top - .5, trim, MAT['plaster'], faces='flrtu')
        k = int(D / .62)
        for i in range(k): p = a + d * (i + .5) * D / k + n * .22; M.box(p, d, .26, .44, top - .42, top - .12, trim, MAT['plaster'], faces='flru')      # dentils
    fl = Polygon([q(l, -pw), q(l, pw), q(l - 2.6, pw), q(l - 2.6, -pw)]); M.poly(fl, zf, (176, 172, 164, 60), mat=MAT['tile']); M.poly(fl, top - .5, trim, up=False, mat=MAT['plaster']); fr = q(l - .35, 0); M.box(fr, v, pw * 2 + 1., 1.0, top - .5, top, trim, MAT['plaster'], faces='fbu')
    rim = B.buffer(.55, join_style='mitre').difference(B.buffer(-.1)); M.poly(rim, top, trim, mat=MAT['plaster']); M.poly(rim, top - .12, trim, up=False, mat=MAT['plaster']); h = rise
    gable(M, s, c, u, L, W, top, h, 'gable', mt, col, rc, MAT['seam'], .7, trim, attic=False); half_round(M, q(l + .05, 0), v, u, top + .55, 3.3, trim)
    xs = -L * .08; ww = 17.; hs = h * .82                                  # cross gables of the long sides
    for sg in (1, -1):
        f = q(xs, sg * (w + .06)); d = -u * sg; n = v * sg; A, E, T = f - d * ww / 2, f + d * ww / 2, f; M.add([(*A, top), (*E, top), (*T, top + hs)], (*n, 0), col, None, [[-ww / 2, 0], [ww / 2, 0], [0, hs]], (mt, 0, 0, 0), [[0, 1, 2]]); half_round(M, f + n * .05, d, n, top + .5, 2.2, trim); back = q(xs, sg * (w - W / 2 * hs / h)); e = .7; A2, B2, T2 = A - d * e + n * e, E + d * e + n * e, T + n * e; dz = e * hs / (ww / 2)
        sloped(M, [[(*A2, top - dz), (*T2, top + hs + .08), (*back, top + hs + .08)], [(*B2, top - dz), (*T2, top + hs + .08), (*back, top + hs + .08)]], rc, MAT['seam']); M.tube([(*A2, top - dz), (*T2, top + hs), (*B2, top - dz)], .16, trim, 4, MAT['plaster'])
    s0, s1, sw = stage; b = Polygon([q(l * s1, -w * sw), q(l * s1, w * sw), q(l * s0, w * sw), q(l * s0, -w * sw)]); zz = top + rise + 1.8; cc = np.array(shapely.geometry.polygon.orient(b, 1.).exterior.coords); [M.wall(a, e, lo if s0 < -1 else top - .1, zz, col, mat=mt) for a, e in zip(cc[:-1], cc[1:])]; hip(M, b, zz, .16, .5, (150, 118, 96, 120) if s0 > -1 else (128, 126, 122, 90), MAT['seam'])
    if s0 < -1: s.parts = [(B, top), (b, zz)]
    for i in (0, 1, 2): f = q(l, 0); M.box(f + u * (.4 + .35 * i), v, pw * 2 + 2., .36, lo, zf - .02 - .17 * i, (190, 186, 178), MAT['concrete'], faces='fblrt')
    s.top = top; poi = (o.get('pois') or [None])[0]; poi and name and sign(poi, q(l + .75, 0), v, top - .2, 11, .62)


def palace2(s):
    """house of culture in Pushkin street: white columns to the north, rusty red roofs, a grey stage house behind"""
    palace(s, (.177, .984), (214, 184, 128), (2, 7), True, (132, 62, 48, 110), 6.3, (-1.24, -.54, .53), (-26.7, 36.4, -17., 17.))


def seminary(s):
    """seminary next to the cathedral: a horseshoe of white and wine red walls, blue roofs, round bays at both ends"""
    M, P = s.M, s.poly; zf, lo = s.mid + .9, s.lo - .6; col = (*WHITE, 24); top = zf + 10.8; c = np.array(shapely.geometry.polygon.orient(P, 1.).exterior.coords); rows = ((.03, .29, 'arch'), (.36, .62, 'arch'), (.69, .95, 'arch'))
    for a, b in zip(c[:-1], c[1:]): arcade(M, a, b, zf, top, col, WINE, lo, bay=3.3, rows=rows)
    hip(M, P, top, .52, .6, (*BLUE, 14), MAT['seam'])
    for x, y in ((145.7, -1081.5), (214.2, -1097.1)):                      # round bays with half domes
        i = int(np.argmin([LineString([a, b]).distance(Point(x, y)) for a, b in zip(c[:-1], c[1:])])); a, b = c[i], c[i + 1]; m = (a + b) / 2
        for k in range(3): drum(M, m, 4.1, zf + k * 3.4, zf + (k + 1) * 3.4, 12, (.18, .86), WINE); ring(M, m, 4.1, zf + (k + 1) * 3.4 - .12, WINE, .25, .16, 24)
        lathe(M, m, [(lo, 4.2), (zf + .02, 4.2)], (150, 146, 142), 'stone', 24); z = zf + 10.3; lathe(M, m, [(z, 4.5), (z + .5, 4.4), (z + 1.4, 3.9), (z + 2.4, 2.9), (z + 3.1, 1.6), (z + 3.4, .05)], (*BLUE, 10), 'seam', 24); s.steps.append((m, (b - a) / np.hypot(*(b - a)), 6.4, 6.4, lo, zf + 10))
    for x, y, r in ((154.3, -1110.3, 1.5), (194., -1119.7, 1.5), (178.4, -1105., 1.9)): z = top + 1.2; drum(M, (x, y), r * .8, z - 1.2, z + 2.0, 8, (.45, .9), WINE, frames=False, op='stair'); ring(M, (x, y), r * .8, z + 1.9, WINE, .2, .15, 14); onion(M, (x, y), z + 2.1, r, np.array([0., 1.]), ONION, BLUE, 18, crossh=1.9)
    for d in s.o.get('doors', []): p = np.array(d[:2]); n = np.array(d[2:4]); t = np.array([-n[1], n[0]]); M.wall(p - t * 1.1 + n * .1, p + t * 1.1 + n * .1, zf, zf + 2.9, (92, 58, 40), mat=MAT['wood'], op=OPEN['door'][0], fl=4); porch(M, s, p, n, float(s.c.z(*(p + n * 3))), zf, 4., 2.2, 'roof')
    s.top = top


def half_round(M, m, d, n, z, R, trim):
    """half-round window with two mullions"""
    t = np.linspace(0, np.pi, 15); d, n = np.asarray(d, float), np.asarray(n, float); k = 1. if np.cross([*d, 0], [0, 0, 1.])[:2] @ n > 0 else -1.; Q = [(*(m + n * .04 + d * k * R * np.cos(x)), z + R * .86 * np.sin(x)) for x in t]; M.add(Q, (*n, 0), (70, 84, 98), None, [[R * np.cos(x), R * np.sin(x)] for x in t], (MAT['glassy'], 0, 0, 0), [[0, i, i + 1] for i in range(1, 14)])
    M.tube([(q[0] + n[0] * .08, q[1] + n[1] * .08, q[2]) for q in Q], .22, trim, 6, MAT['plaster']); M.box(m + n * .1, d, R * 2.2, .3, z - .18, z + .04, trim, MAT['plaster'], faces='flrtu')
    for x in (-.36, .36): M.box(m + n * .08 + d * x * R, d, .32, .16, z, z + R * .78, trim, MAT['plaster'], faces='flr')


def nave(s, g, zf, H, col, roof, mat, trim, lo, bay=3.2, slope=.62):
    c = np.array(shapely.geometry.polygon.orient(g, 1.).exterior.coords)
    for a, b in zip(c[:-1], c[1:]): arcade(s.M, a, b, zf, zf + H, col, trim, lo, bay=bay, rows=((.16, .80, 'arch'),), piers=False)
    s.parts.append((g, zf + H))


def lantern(M, p, z, r, h, R, d, dome, trim, n=8, prof=ONION, crossh=None):
    drum(M, p, r, z, z + h, n, (.2, .84), trim, frames=r > 1.5, op='arch' if r > 1.2 else 'stair'); ring(M, p, r, z + h - .1, trim, .25, .22, 20); onion(M, p, z + h + .15, R, d, prof, dome, 24, crossh=crossh or max(R, 1.1) * 1.3)


def warrior(s):
    """church of John the Warrior: a cross of grey metal roofs with a dark central dome; the mapped outline is its paved yard"""
    A = Ax(s.poly.minimum_rotated_rectangle.centroid.coords[0], np.radians(154.)); M = s.M; zf, lo = s.mid + .9, s.lo - .5; col = (*WHITE, 30); s.parts = []; G = [A.rect(-17, 18, -5.6, 5.6), A.rect(-4.5, 8.5, -12.0, 12.0)]; roof = (176, 182, 188, 30)
    for k, g in enumerate(G): block_walls(M, G, k, zf, zf + 6.8, col, (206, 200, 188), lo, rows=((.16, .80, 'arch'),)); hip(M, g, zf + 6.8, .55, .6, roof, MAT['seam']); s.parts.append((g, zf + 6.8))
    d = A.v; lantern(M, A(2, 0), zf + 9.0, 4.0, 4.6, 4.6, d, DARKDOME, (206, 200, 188), 12, crossh=3.2); [lantern(M, A(a, 0), zf + 9.2, 1.1, 2.6, 1.35, d, DARKDOME, (206, 200, 188), 8, crossh=1.9) for a in (-12.5, 13.5)]
    p = A(18.0, 0); M.wall(p + A.v * 1.2 * -1 + A.u * .05, p + A.v * 1.2 + A.u * .05, zf, zf + 3.0, (92, 58, 40), mat=MAT['wood'], op=OPEN['door'][0], fl=4); porch(M, s, p, A.u, float(s.c.z(*(p + A.u * 3))), zf, 4., 2.4, 'roof'); s.top = zf + 6.8


def stone_church(s):
    """church on the Stone: low yard buildings and a nave with a blue roof"""
    A = Ax(s.poly.minimum_rotated_rectangle.centroid.coords[0], np.radians(25.)); M = s.M; zf, lo = s.mid + .4, s.lo - .5; col = (*WHITE, 60); s.parts = []; g = A.rect(-3.5, 14, -4.2, 5.0).intersection(s.poly.buffer(1)); g = g.minimum_rotated_rectangle; low = [q for q in getattr(s.poly.buffer(-3.0).difference(g.buffer(-.1)), 'geoms', [s.poly.buffer(-3.0).difference(g.buffer(-.1))]) if q.area > 30]
    for q in low:
        q = q.simplify(.4); c = np.array(shapely.geometry.polygon.orient(q, 1.).exterior.coords); [arcade(M, a, b, zf, zf + 3.4, col, (206, 200, 188), lo, rows=((.22, .82, 'house'),), piers=False) for a, b in zip(c[:-1], c[1:])]; M.poly(q.buffer(.25, join_style='mitre'), zf + 3.6, (190, 188, 184, 110), mat=MAT['bitumen']); eaves(M, q.buffer(.25, join_style='mitre'), zf + 3.6, TIN, .2, q); s.parts.append((q, zf + 3.6))
    c = np.array(shapely.geometry.polygon.orient(g, 1.).exterior.coords); [arcade(M, a, b, zf, zf + 5.4, col, (206, 200, 188), lo, rows=((.16, .82, 'arch'),), piers=False) for a, b in zip(c[:-1], c[1:])]; m, u, L, W = frame(g); gable(M, s, m, u, L, W, zf + 5.4, W * .42, 'gable', MAT['plaster'], col, (*BLUE, 20), MAT['seam'], .45, WHITE, attic=False); s.parts.append((g, zf + 5.4)); lantern(M, m + u * L * .22, zf + 5.4 + W * .36, 1.0, 2.6, 1.3, np.array([-u[1], u[0]]), GOLD, (206, 200, 188), 8, crossh=1.9); s.top = zf + 5.4


def sofrony(s):
    """church of Sophronius of Irkutsk: one long hall under a grey metal roof with a small dome on the ridge"""
    M = s.M; c, u, L, W = frame(s.poly); L, W = L - 4, W - 4; v = np.array([-u[1], u[0]]); zf, lo = s.mid + .6, s.lo - .5; col = (*WHITE, 50); s.parts = []; g = Polygon([c - u * L / 2 - v * W / 2, c + u * L / 2 - v * W / 2, c + u * L / 2 + v * W / 2, c - u * L / 2 + v * W / 2]); nave(s, g, zf, 5.6, col, None, None, (206, 200, 188), lo); gable(M, s, c, u, L, W, zf + 5.6, W * .26, 'gable', MAT['plaster'], col, (168, 176, 178, 40), MAT['seam'], .5, WHITE, attic=False)
    lantern(M, c + u * L * .12, zf + 5.6 + W * .22, .95, 2.8, 1.3, v, GOLD, (206, 200, 188), 8, crossh=1.9); p = c + u * L / 2; M.wall(p - v * 1.1 + u * .05, p + v * 1.1 + u * .05, zf, zf + 2.8, (92, 58, 40), mat=MAT['wood'], op=OPEN['door'][0], fl=4); porch(M, s, p, u, float(s.c.z(*(p + u * 3))), zf, 3.4, 2., 'roof'); s.top = zf + 5.6


def cube_church(s):
    """white cube with a dark dome on a wide drum and an apse to the east"""
    M = s.M; A = Ax(s.poly.minimum_rotated_rectangle.centroid.coords[0], 0.); zf, lo = s.mid + .8, s.lo - .5; col = (*WHITE, 24); s.parts = []; tr = (214, 210, 202); g = A.rect(-7.6, 7.4, -7.4, 7.4); c = np.array(shapely.geometry.polygon.orient(g, 1.).exterior.coords); [arcade(M, a, b, zf, zf + 8.6, col, tr, lo, bay=4.9, rows=((.10, .44, 'arch'), (.54, .88, 'arch'))) for a, b in zip(c[:-1], c[1:])]; hip(M, g, zf + 8.6, .34, .5, (84, 88, 94, 20), MAT['seam']); s.parts.append((g, zf + 8.6))
    lantern(M, A(0, 0), zf + 9.6, 3.5, 4.4, 3.9, A.v, DARKDOME, tr, 12, HELM, 3.0); p = A(7.4, 0); lathe(M, p, [(lo, 3.4), (zf + 6.4, 3.4)], col, 'plaster', 14, a0=-np.pi / 2, a1=np.pi / 2); lathe(M, p, [(zf + 6.4, 3.7), (zf + 7.6, 3.2), (zf + 8.6, 2.0), (zf + 9.0, .05)], (84, 88, 94, 20), 'seam', 14, a0=-np.pi / 2, a1=np.pi / 2); s.parts.append((Point(p).buffer(3.4, quad_segs=3), zf + 6.4)); q = A(-7.6, 0); M.wall(q + A.v * 1.3 - A.u * .05, q - A.v * 1.3 - A.u * .05, zf, zf + 3.2, (92, 58, 40), mat=MAT['wood'], op=OPEN['door'][0], fl=4); porch(M, s, q, -A.u, float(s.c.z(*(q - A.u * 3))), zf, 4., 2.4, 'roof'); s.top = zf + 8.6


def crescent(M, c, z, R, d):
    """gilded crescent on a short rod, standing in the plane of d"""
    d = np.asarray(d, float); t = np.radians(np.linspace(-50, 230, 15)); M.tube([(*c, z - .1), (*c, z + R * .5)], .05, GOLD, 5, MAT['plainpaint'], fl=SHINE); M.tube([(*(np.asarray(c) + d * R * np.cos(x + .5)), z + R * 1.4 - R * np.sin(x + .5)) for x in t], np.maximum(R * .24 * np.sin(np.linspace(0, np.pi, 15)), .02), GOLD, 6, MAT['plainpaint'], fl=SHINE)


def mosque(s):
    """mosque "Chulpan", once a cinema: a long hall under a silver barrel roof, low wings, a foyer and two minarets with blue caps"""
    M = s.M; A = Ax(s.poly.centroid.coords[0], np.radians(-58.8)); zf, lo = s.mid + .6, s.lo - .6; mint, tr, silver, blue = (190, 220, 210, 30), (240, 240, 236), (206, 212, 216, 20), (52, 104, 182, 10); s.parts = []
    for g, H, bay, rows in ((A.rect(-9.6, 3., 5.3, 14.4), 4.8, 3.1, ((.16, .80, 'arch'),)), (A.rect(-9.6, 3., -14.4, -5.3), 4.8, 3.1, ((.16, .80, 'arch'),)), (A.rect(5.7, 14.9, -8.6, 8.7), 4.2, 2.9, ((.14, .82, 'arch'),)), (A.rect(-14.2, 5.8, -5.4, 5.4), 8.6, 3.4, ((.68, .92, 'arch'),))):
        c = np.array(shapely.geometry.polygon.orient(g, 1.).exterior.coords); [arcade(M, a, b, zf, zf + H, mint, tr, lo, bay=bay, rows=rows, piers=False) for a, b in zip(c[:-1], c[1:])]; s.parts.append((g, zf + H))
        if H < 8: M.poly(g.buffer(-.25, join_style='mitre'), zf + H - .3, (150, 150, 148, 90) if H < 4.5 else (206, 208, 206, 60), mat=MAT['bitumen']); eaves(M, g.buffer(.12, join_style='mitre'), zf + H + .1, tr, .4, g)
    t = np.linspace(0, np.pi, 13); b, h, z = 5.85, 2.9, zf + 8.5; Q = lambda a, x: (*A(a, b * np.cos(x)), z + h * np.sin(x)); N = lambda x: np.array([*(A.v * np.cos(x) * h), b * np.sin(x)]) / np.hypot(np.cos(x) * h, b * np.sin(x))
    for x0, x1 in zip(t[:-1], t[1:]): M.add([Q(-14.6, x0), Q(6.2, x0), Q(6.2, x1), Q(-14.6, x1)][::-1], np.array([N(x0), N(x0), N(x1), N(x1)])[::-1], silver, None, [[-14.6, x1 * 4.4], [6.2, x1 * 4.4], [6.2, x0 * 4.4], [-14.6, x0 * 4.4]], (MAT['seam'], 0, 0, 0))
    for a, sg in ((6.0, 1), (-14.4, -1)):                                  # half-round gables with a window
        P = np.array([Q(a, x) for x in t]); n = np.array([*(A.u * sg), 0]); M.add(P, n, mint, None, np.c_[b * np.cos(t), h * np.sin(t)], (MAT['plaster'], 0, 0, 0), [[0, i, i + 1] if sg > 0 else [0, i + 1, i] for i in range(1, 12)]); M.tube([q + n * .1 for q in P], .16, tr, 5, MAT['plainpaint']); half_round(M, A(a + sg * .05, 0), A.v * sg, A.u * sg, z + .35, 1.7, tr)
    for sg in (1, -1):                                                     # minarets
        c = A(4.4, 7. * sg); lathe(M, c, [(lo, 1.5), (zf + 4.6, 1.42), (zf + 11.6, 1.2), (zf + 12.1, 1.75), (zf + 12.3, 1.75)], mint, 'plaster', 20); lathe(M, c, [(zf + 12.3, 1.75), (zf + 13.1, 1.75), (zf + 13.1, 1.62), (zf + 12.35, 1.62), (zf + 12.32, .9)], tr, 'plainpaint', 20, flat=True); drum(M, c, .98, zf + 12.3, zf + 15.6, 8, (.12, .80), tr, (*WHITE, 20), frames=False, op='arch')
        ring(M, c, 1.42, zf + 5., tr, .25, .12); ring(M, c, 1.3, zf + 9., tr, .2, .1); lathe(M, c, [(zf + 15.4, .95), (zf + 15.5, 1.95), (zf + 15.8, 1.86), (zf + 17.2, 1.02), (zf + 18.6, .42), (zf + 19.6, .06)], blue, 'seam', 20); crescent(M, c, zf + 19.6, .42, A.v)
    p = A(14.9, 0); M.wall(p - A.v * 1.6 + A.u * .05, p + A.v * 1.6 + A.u * .05, zf, zf + 3., (92, 58, 40), mat=MAT['wood'], op=OPEN['door'][0], fl=4); porch(M, s, p, A.u, float(s.c.z(*(p + A.u * 3))), zf, 4.6, 2.6, 'roof'); s.top = zf + 8.6


# ------------------------------------------------------------------ things that are single points on the map
# chimneys that OpenStreetMap lacks: x, z of the map, height by the length of the shadow, radii, painted bands
STACKS = [(-196.5, 117.5, 45., 2.5, 1.5, 0), (-222.5, 157., 45., 2.5, 1.5, 0), (-2565., 1118., 34., .75, .55, 0), (-2564., 1099.5, 20., .55, .42, 0), (-1257., 533., 36., 1.2, .9, 0)]
HEADFRAME = 1730., -1610.5, -20.                                           # mine shaft in the north: x, z, direction of the struts


def stack(M, hit, c, z, H, r0, r1, bands, frame_=False):
    """factory chimney, red and white at the top"""
    n = 9; h = np.linspace(0, H, n + 1); R = r0 + (r1 - r0) * (h / H) ** .8
    for i in range(n): lathe(M, c, [(z + h[i] - (i == 0) * 1.5, R[i]), (z + h[i + 1], R[i + 1])], ((176, 62, 46, 70) if (n - 1 - i) % 2 == 0 else (232, 228, 222, 90)) if i >= n - bands else (196, 190, 182, 110) if r0 > 2 or frame_ else (134, 122, 112, 160), 'concrete' if not frame_ and r0 > 2 else 'plainpaint', 22)
    lathe(M, c, [(z + H, r1 + .15), (z + H + .5, r1 + .15), (z + H + .5, r1 - .3), (z + H - 3, r1 - .3)], (60, 56, 54), 'concrete', 22, flat=True)
    if frame_:                                                             # steel stack inside a lattice tower
        for k in range(4):
            a = np.array([1, 1.]) if k == 0 else np.array([-1, 1.]) if k == 1 else np.array([-1, -1.]) if k == 2 else np.array([1, -1.]); b = np.array([-a[1], a[0]]); w = lambda t: (6.2 - 3.0 * t) * .72; T = np.linspace(0, .72, 7); L = [(*(np.asarray(c) + a * w(t)), z + H * t) for t in T]; Q = [(*(np.asarray(c) + b * w(t)), z + H * t) for t in T]; M.tube([L[0], L[-1]], .16, (46, 78, 138), 5, MAT['metal'])
            for i in range(6): M.tube([L[i], Q[i + 1]], .07, (46, 78, 138), 3, MAT['metal']); M.tube([Q[i], L[i + 1]], .07, (46, 78, 138), 3, MAT['metal']); M.tube([L[i + 1], Q[i + 1]], .08, (46, 78, 138), 3, MAT['metal'])
    hit.posts.append((c[0], c[1], z, r0 if not frame_ else 4.4, 30.))


def tank(M, hit, c, z, a):
    """a T-34-85 on a low plinth"""
    d = np.array([np.cos(a), np.sin(a)]); n = np.array([-d[1], d[0]]); G = (72, 88, 56, 40); mt = MAT['plainpaint']; P = lambda x, y, h: (*(np.asarray(c) + d * x + n * y), z + h); M.box(c, d, 8.2, 4.4, z - .6, z + .55, (176, 172, 166, 90), MAT['concrete'], faces='fblrt'); b = .55
    for sg in (1, -1):
        M.box(np.asarray(c) + n * sg * 1.25, d, 5.4, .5, z + b, z + b + .95, (52, 54, 50), mt); M.tube([P(2.7, sg * 1.02, b + .55), P(2.7, sg * 1.5, b + .55)], .42, (52, 54, 50), 10, mt, True); M.tube([P(-2.7, sg * 1.02, b + .55), P(-2.7, sg * 1.5, b + .55)], .42, (52, 54, 50), 10, mt, True)
        for i in range(5): x = 2.0 - i * 1.0; y0, y1 = sorted((sg * 1.45, sg * 1.56)); M.tube([P(x, sg * 1.40, b + .43), P(x, sg * 1.57, b + .43)], .41, G, 12, mt, True)
        q = [P(3.0, sg * .95, b + .75), P(2.2, sg * 1.35, b + 1.35), P(-2.4, sg * 1.35, b + 1.35), P(-3.0, sg * .95, b + .75)]; q = q if sg < 0 else q[::-1]; M.quad(*q[::-1] if sg < 0 else q[::-1], G, mat=mt)
    f = [P(3.0, -1.35, b + .75), P(3.0, 1.35, b + .75), P(1.7, 1.35, b + 1.55), P(1.7, -1.35, b + 1.55)]; M.quad(*f, G, mat=mt); g = [P(-3.0, 1.35, b + .75), P(-3.0, -1.35, b + .75), P(-2.3, -1.35, b + 1.55), P(-2.3, 1.35, b + 1.55)]; M.quad(*g, G, mat=mt); M.quad(P(1.7, -1.35, b + 1.55), P(1.7, 1.35, b + 1.55), P(-2.3, 1.35, b + 1.55), P(-2.3, -1.35, b + 1.55), G, mat=mt); M.quad(P(3.0, 1.35, b + .75), P(3.0, -1.35, b + .75), P(2.6, -1.0, b + .3), P(2.6, 1.0, b + .3), G, mat=mt)
    t = np.asarray(c) + d * .35; lathe(M, t, [(z + b + 1.5, 1.05), (z + b + 1.62, 1.18), (z + b + 2.1, 1.05), (z + b + 2.28, .82), (z + b + 2.3, .02)], G, 'plainpaint', 12); M.box(t - d * .75, d, .9, 1.3, z + b + 1.62, z + b + 2.15, G, mt); M.tube([(*(t + d * .9), z + b + 1.9), (*(t + d * 4.9), z + b + 1.98)], [.10, .075], G, 8, mt, True); M.tube([(*(t + d * .8), z + b + 1.9), (*(t + d * 1.35), z + b + 1.9)], .26, G, 8, mt, True); lathe(M, t - d * .35 + n * .35, [(z + b + 2.25, .34), (z + b + 2.5, .32), (z + b + 2.52, .02)], G, 'plainpaint', 10)
    hit.box(c, d, 8.2, 4.4, z - .6, z + .55); hit.box(c, d, 6.0, 3.0, z + .5, z + 2.6)


def headframe(M, hit, c, z, a):
    """headframe of a mine: a clad tower, inclined struts, two winding wheels on top"""
    A = Ax(c, np.radians(a)); st = (116, 108, 102, 90); mt = MAT['metal']; M.box(c, A.u, 8.4, 8.4, z - 1.5, z + 25, (142, 112, 92, 150), MAT['corrugated']); hit.box(c, A.u, 8.4, 8.4, z - 1.5, z + 25)
    for sg in (1, -1):
        M.tube([(*A(1., sg * 3.2), z + 34), (*A(15., sg * 4.8), z - .6)], .42, st, 6, mt); hit.posts.append((*A(15., sg * 4.8), z, .6, 3.))
        for x in (-3.4, 2.6): M.tube([(*A(x, sg * 3.2), z + 24.5), (*A(x * .7, sg * 3.), z + 34)], .26, st, 5, mt)
        M.tube([(*A(-3.4, sg * 3.2), z + 25), (*A(1.8, sg * 3.), z + 33.8)], .14, st, 4, mt); w = np.linspace(0, 2 * np.pi, 21); y = sg * 1.3; M.tube([(*A(2.3 * np.cos(t), y), z + 36.4 + 2.3 * np.sin(t)) for t in w], .16, st, 4, mt)
        for t in np.arange(4) * np.pi / 4: M.tube([(*A(2.3 * np.cos(t), y), z + 36.4 + 2.3 * np.sin(t)), (*A(-2.3 * np.cos(t), y), z + 36.4 - 2.3 * np.sin(t))], .06, st, 3, mt)
    for t in (.25, .5, .75): p, q = (np.array([*A(1. + 14 * t, y * (3.2 + 1.6 * t)), z + 34 - 34.6 * t]) for y in (1, -1)); M.tube([p, q], .2, st, 4, mt)
    M.box(c, A.u, 7.6, 7.4, z + 33.6, z + 34, st, mt, faces='fblrtu'); M.box(c, A.u, 1.2, 4.4, z + 36.1, z + 36.7, st, mt, faces='fblrtu')


def gallery(c, M, hit, a, b, w, h):
    """closed conveyor gallery on trestles; h = height of its floor above the ground at both ends"""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.hypot(*(b - a)); d = (b - a) / L; n = np.array([d[1], -d[0]]) * w / 2; za, zb = float(c.z(*a)) + h[0], float(c.z(*b)) + h[1]; zz = lambda t: za + (zb - za) * t; H = 3.; col, rc, st = (176, 184, 190, 110), (206, 212, 216, 90), (128, 122, 116, 120); mt = MAT['corrugated']; k = max(2, int(L / 15)); W = c.lW.near(LineString([a, b]), 6)
    for i in range(k):
        t0, t1 = i / k, (i + 1) / k; p, q = a + (b - a) * t0, a + (b - a) * t1; z0, z1 = zz(t0), zz(t1); s0, s1 = t0 * L, t1 * L
        for m, e, f, y, x in ((n, p, q, z0, z1), (-n, q, p, z1, z0)): M.quad((*(e + m), y), (*(f + m), x), (*(f + m), x + H), (*(e + m), y + H), col, (0, 0, max(1, round(L / k / 4)), 1), (s0, 0, s1, H), mat=mt, op=OPEN['ind'][0] if i % 2 else 0, seed=i)
        M.quad((*(p + n * 1.05), z0 + H), (*(q + n * 1.05), z1 + H), (*(q - n * 1.05), z1 + H), (*(p - n * 1.05), z0 + H), rc, uv2=(s0, 0, s1, w), mat=mt); M.quad((*(p - n), z0), (*(q - n), z1), (*(q + n), z1), (*(p + n), z0), st, mat=MAT['concrete'])
    for e, y, sg in ((a, za, -1), (b, zb, 1)): M.wall(*((e - n, e + n) if sg < 0 else (e + n, e - n)), y, y + H, col, mat=mt)
    for t in np.linspace(0, 1, max(2, int(round(L / 20)) + 1)):
        p = a + (b - a) * min(max(t, .03), .97); y = zz(t); g = float(c.z(*p))
        if any(q.line.distance(Point(p)) < (q.width / 2 if q.kind == 'road' else 2.2) + w / 2 + 1.2 for q in W if q.kind != 'foot') or y - g < 2.5: continue
        F = [p + n * 1.15, p - n * 1.15]
        for f, u in zip(F, (p + n * .8, p - n * .8)): M.tube([(*f, float(c.z(*f)) - .5), (*u, y)], .24, st, 5, MAT['metal']); hit.posts.append((*f, float(c.z(*f)), .35, 4.))
        M.tube([(*F[0], g + .6), (*(p - n * .8), y - .3)], .09, st, 3, MAT['metal']); M.tube([(*F[1], g + .6), (*(p + n * .8), y - .3)], .09, st, 3, MAT['metal'])


def extras(c, b, M, hit):
    """single objects of a chunk"""
    x0, y0, x1, y1 = b.bounds; ins = lambda x, y: x0 <= x < x1 and y0 <= y < y1
    for i, x, y, t in c.P[('man_made', 'chimney')]:
        if ins(x, y): stack(M, hit, (x, y), float(c.z(x, y)), *((100., 4.9, 2.7, 7) if i == 4628440689 else (48., 2.4, 2.1, 2, True)))
    for x, z, *k in STACKS:
        if ins(x, -z): stack(M, hit, (x, -z), float(c.z(x, -z)), *k)
    x, z, a = HEADFRAME
    if ins(x, -z): headframe(M, hit, (x, -z), float(c.z(x, -z)), a)
    if not hasattr(c, 'galleries'): c.galleries = footprints.traced()[2]
    for q in c.galleries:
        (x, z), (x2, z2) = q['axis']
        if ins((x + x2) / 2, -(z + z2) / 2): gallery(c, M, hit, (x, -z), (x2, -z2), q['w'], q['h'])
    for i, x, y, t in c.P[('tourism', 'attraction')]:
        if t.get('name') == 'T-34' and ins(x, y): tank(M, hit, (x - 1., y), float(c.z(x - 1., y)), np.radians(97))


houses.LAND.update({619066812: cathedral, 148929667: palace, 179580944: palace2, 619066809: seminary, 403048750: warrior, 478502006: stone_church, 403001286: sofrony, 619086596: cube_church, 303424225: mosque})
