"""Own house models: every footprint of the district becomes a building of its real type, storeys and roof."""
import random
from city import *
from meshkit import *
from plan import BAY, STOREY, BASE, ring
from footprints import obb
import conflicts

COL = dict(white=(231, 229, 223), grey=(198, 198, 194), sand=(214, 202, 176), blue=(164, 186, 204), mint=(180, 205, 191), silicate=(240, 238, 231), redbrick=(236, 234, 232), yellowbrick=(233, 207, 150), ochre=(224, 193, 134), pink=(222, 178, 162), cream=(235, 223, 194),
           green=(136, 162, 128), logbrown=(206, 166, 122), loggrey=(180, 174, 164), logdark=(134, 104, 80), brown=(134, 94, 68), weathered=(196, 188, 176), lightblue=(168, 196, 214), concrete=(228, 225, 217), rust=(232, 226, 220), red=(182, 54, 46), orange=(214, 140, 84), yellow=(228, 184, 66), steelblue=(112, 138, 166), steelgrey=(164, 170, 174))
ROOF = dict(slate=(232, 232, 226), darkslate=(150, 150, 148), grey=(158, 161, 162), steel=(186, 194, 200), white=(226, 229, 230), green=(80, 114, 88), teal=(58, 128, 124), red=(152, 64, 52), orange=(196, 112, 64), blue=(74, 104, 152),
            steelblue=(132, 156, 182), darkblue=(50, 64, 104), brown=(116, 78, 60), bitumen=(232, 230, 226))
WHITE_, GREY_, DARK, CONC, TIN = (236, 235, 230), (170, 170, 168), (70, 72, 74), (206, 203, 195), (178, 182, 184)


def jit(rng, c, a=7): return tuple(int(np.clip(v + rng.uniform(-a, a), 0, 255)) for v in c)


class Site:
    """drawing context of one building: heights, random generator and colours"""
    def __init__(s, c, o, M):
        s.c, s.o, s.M = c, o, M; s.rng = random.Random(o['seed'] ^ 0x3c6e); s.poly = o['poly']; s.ring = ring(s.poly); P = np.concatenate([s.ring, (s.ring + np.roll(s.ring, -1, 0)) / 2]); z = c.z(P[:, 0], P[:, 1])
        s.lo, s.hi, s.mid = float(z.min()), float(z.max()), float(np.percentile(z, 70)); s.seed = o['seed'] % 251; s.col = jit(s.rng, COL.get(o.get('color'), COL['white']), 5); s.wear = s.rng.uniform(30, 130)
        s.rc = jit(s.rng, ROOF.get(o.get('roofcol'), ROOF['grey']), 8); s.top, s.steps, s.hollow, s.gates, s.parts = None, [], False, [], None      # wall top, porches, open below: read by the collision shapes

    def tint(s, c, k=1.): return (*c[:3], s.wear * k)


def sloped(M, tri, col, mat, seed=0, op=0):
    """triangles (n,3,3) of a roof; metric coordinates follow the eaves"""
    t = np.asarray(tri, float).reshape(-1, 3, 3); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); l = np.linalg.norm(n, axis=1); k = l > 1e-5; t, n = t[k], n[k] / l[k][:, None]
    if not len(t): return
    f = n[:, 2] < 0; t[f] = t[f][:, ::-1]; n[f] *= -1; h = np.hypot(n[:, 0], n[:, 1]); s = np.where(h[:, None] > 1e-3, n[:, :2] / np.maximum(h, 1e-9)[:, None], [[0, 1.]]); e = np.c_[-s[:, 1], s[:, 0]]
    u = (t[:, :, :2] * e[:, None]).sum(2); v = -(t[:, :, :2] * s[:, None]).sum(2) / np.maximum(n[:, 2], .15)[:, None]; m = len(t) * 3; M.add(t.reshape(-1, 3), np.repeat(n, 3, 0), col, None, np.stack([u, v], -1).reshape(-1, 2), (mat, op, seed, 0), np.arange(m).reshape(-1, 3))


def eaves(M, base, z, col, t=.16, inner=None):
    """fascia and soffit under a roof edge"""
    for p in getattr(base, 'geoms', [base]):
        c = np.array(shapely.geometry.polygon.orient(p, 1.0).exterior.coords)
        for a, b in zip(c[:-1], c[1:]):
            if np.hypot(*(b - a)) > .05: M.wall(a, b, z - t, z + .01, col, mat=MAT['plainpaint'])
    g = base if inner is None else base.difference(inner.buffer(-.05))
    M.poly(g, z - t, col, up=False, mat=MAT['plainpaint'])


def hip(M, poly, z, slope, over, col, mat, trim=WHITE_, cap=None):
    """hipped roof of any plan from mitred inward offsets (the wavefront of the straight skeleton); returns the ridge height"""
    import triangle
    base = poly.buffer(over, join_style='mitre', mitre_limit=2.5).simplify(.12); base = max(getattr(base, 'geoms', [base]), key=lambda g: g.area); base = Polygon(base.exterior); eaves(M, base, z, trim, inner=poly); off = lambda d: base.buffer(-d, join_style='mitre', mitre_limit=8)
    lo, hi = 0., 40.
    for _ in range(30): m = (lo + hi) / 2; lo, hi = (m, hi) if off(m).area > .02 else (lo, m)
    top = lo if cap is None else min(lo, cap); lev = sorted({0., *np.linspace(0, top, 9)[1:-1], max(top - .03, 0), }); rings = []
    # keep only the levels where the outline changes its corners, plus the ends
    G = [off(d) for d in lev]; cnt = [sum(len(p.exterior.coords) for p in getattr(g, 'geoms', [g]) if not p.is_empty) for g in G]; keep = [0] + [i for i in range(1, len(lev) - 1) if cnt[i] != cnt[i - 1] or cnt[i] != cnt[i + 1]] + [len(lev) - 1]
    V, S, Z = [], [], []
    for i in keep:
        for p in getattr(G[i], 'geoms', [G[i]]):
            if p.is_empty: continue
            c = np.array(p.exterior.coords)[:-1]; c = c[np.r_[True, np.hypot(*(np.diff(c, axis=0)).T) > .004]] if len(c) > 3 else c; k = len(V); n = len(c); V += [tuple(q) for q in c]; Z += [lev[i]] * n; S += [(k + j, k + (j + 1) % n) for j in range(n)]
    V = np.array(V); u, f, inv = np.unique(np.round(V, 3), axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); S = np.unique(np.sort(inv[np.array(S)], 1), axis=0); S = S[S[:, 0] != S[:, 1]]
    t = triangle.triangulate(dict(vertices=u, segments=S), 'p'); P = t['vertices']; T = t['triangles']; zz = np.array(Z)[f]; zz = np.r_[zz, [0] * (len(P) - len(zz))]
    if len(P) > len(u):                                                   # crossing segments made new points: take the exact offset distance there
        for k in range(len(u), len(P)): zz[k] = min(base.exterior.distance(Point(P[k])), top)
    ce = P[T].mean(1); T = T[shapely.contains_xy(base, ce[:, 0], ce[:, 1])]; sloped(M, np.dstack([P[T], z + zz[T] * slope]), col, mat); return z + top * slope


def split(poly, depth=0):
    """cut a rectilinear plan into near-rectangles along the prolongations of its walls"""
    L, W, a = obb(poly)
    if poly.area > .9 * L * W or depth > 3 or poly.area < 30: return [poly]
    c = ring(poly, .5); n = len(c); best = None
    for i in range(n):
        u, v = c[i] - c[i - 1], c[(i + 1) % n] - c[i]
        if u[0] * v[1] - u[1] * v[0] > -.15 * np.hypot(*u) * np.hypot(*v): continue                 # convex corner
        for d in (u / np.hypot(*u), -v / np.hypot(*v)):
            q = shapely.ops.split(poly, LineString([c[i] - d * .02, c[i] + d * 200])); g = [p for p in q.geoms if p.area > 6]
            if len(g) < 2: continue
            s = min(p.area / max(obb(p)[0] * obb(p)[1], 1) for p in g) + .1 * (len(g) == 2) + .15 * min(p.area for p in g) / poly.area
            if best is None or s > best[0]: best = (s, g)
    if best is None: return [poly]
    return [r for p in best[1] for r in split(p, depth + 1)]


def frame(poly):
    """centre, axis of the long side, length, width of the best rectangle"""
    L, W, a = obb(poly); r = poly.minimum_rotated_rectangle; c = np.array(r.centroid.coords[0]); u = np.array([np.cos(a), np.sin(a)]); co = np.array(r.exterior.coords)[:4]; e = np.ptp(co @ u), np.ptp(co @ np.array([-u[1], u[0]]))
    if e[0] < e[1]: u = np.array([-u[1], u[0]]); e = e[::-1]
    return c, u, float(e[0]), float(e[1])


def gable(M, s, c, u, L, W, z, h, kind, wallmat, wallcol, col, mat, over=.45, trim=WHITE_, attic=True, gablemat=None, gablecol=None):
    """pitched roof over a rectangle: gable, mansard or shed, with verges, soffits and gable walls"""
    v = np.array([-u[1], u[0]]); P = lambda x, y, zz: (*(c + u * x + v * y), zz); l, w = L / 2, W / 2; og = over * .8
    if kind == 'shed': prof = [(-w - over, z - over * h / W), (w + over, z + h + over * h / W)]; wallp = [(-w, z), (w, z + h)]
    elif kind == 'mansard': k = min(.9, w * .3); y1 = 2.1; prof = [(-w - over * .6, z - .35), (-w + k, z + y1), (0, z + y1 + h), (w - k, z + y1), (w + over * .6, z - .35)]; wallp = [(-w, z), (-w + k, z + y1), (0, z + y1 + h), (w - k, z + y1), (w, z)]
    else: sl = h / w; prof = [(-w - over, z - over * sl), (0, z + h), (w + over, z - over * sl)]; wallp = [(-w, z), (0, z + h), (w, z)]
    tp = .07
    for (y0, a0), (y1, a1) in zip(prof[:-1], prof[1:]):
        A, B, C, D = P(l + og, y0, a0 + tp), P(l + og, y1, a1 + tp), P(-l - og, y1, a1 + tp), P(-l - og, y0, a0 + tp); sloped(M, [[A, B, C], [A, C, D]], col, mat, s.seed)
        E = [P(l + og, y0, a0 - .05), P(l + og, y1, a1 - .05), P(-l - og, y1, a1 - .05), P(-l - og, y0, a0 - .05)]; M.quad(E[3], E[2], E[1], E[0], (*trim[:3], 60), mat=MAT['boards'])
        M.quad(E[0], E[1], B, A, trim, mat=MAT['plainpaint']); M.quad(E[2], E[3], D, C, trim, mat=MAT['plainpaint'])
    for (y, a), sg in ((prof[0], -1), (prof[-1], 1)):
        a_, b_ = P(l + og, y, 0)[:2], P(-l - og, y, 0)[:2]; a_, b_ = (a_, b_) if sg > 0 else (b_, a_); M.wall(a_, b_, a - .05, a + tp, trim, mat=MAT['plainpaint'])
    gm, gc = gablemat if gablemat is not None else wallmat, gablecol or wallcol
    if kind == 'shed':
        for sg in (1, -1): Q = np.array([P(sg * l, -w, z), P(sg * l, w, z), P(sg * l, w, z + h)]); M.add(Q, np.array([*(u * sg), 0]), gc, None, np.array([[0, z], [W, z], [W, z + h]]), (gm, 0, s.seed, 0), [[0, 1, 2]] if sg > 0 else [[0, 2, 1]])
        M.wall(P(l, w, 0)[:2], P(-l, w, 0)[:2], z, z + h, gc, mat=gm); return
    for sg in (1, -1):                                                    # gable walls
        pts = [(sg * y, a) for y, a in wallp]; pts = pts if sg > 0 else pts[::-1]; pts = sorted(pts, key=lambda q: q[0]); Q = np.array([P(sg * l, sg * y, a) for y, a in pts]); n = np.array([*(u * sg), 0]); y = np.array([p[0] for p in pts]); zz = Q[:, 2]
        # fan from the first point; the outline is convex
        idx = [[0, k + 1, k] for k in range(1, len(pts) - 1)]; q0 = np.cross(Q[idx[0][1]] - Q[0], Q[idx[0][2]] - Q[0]) @ n; idx = idx if q0 > 0 else [[a, c_, b] for a, b, c_ in idx]
        M.add(Q, n, gc, None, np.c_[y, zz], (gm, 0, s.seed, 0), idx)
        top = max(p[1] for p in pts) - z
        if attic and top > 1.9:
            hw, hh = (.95, .83) if top < 3 else (1.25, 1.1); zc = z + (min(top * .40, top - hh * 1.15) if kind != 'mansard' else 1.15); a_, b_ = c + u * sg * (l + .03) - v * sg * hw, c + u * sg * (l + .03) + v * sg * hw; M.wall(a_, b_, zc - hh, zc + hh, gc, 0, 1, 0, 1, s0=-hw, mat=gm, op=OPEN['attic'][0], seed=s.seed, fl=2)


def flat(M, s, z, para, col, wallmat, roofcol=(232, 230, 226), roofmat=None, thick=.28, poly=None, cap=TIN):
    """flat roof behind a parapet; the outer face of the parapet is part of the facade"""
    poly = s.poly if poly is None else poly; r = MAT['bitumen'] if roofmat is None else roofmat; ins = poly.buffer(-thick, join_style='mitre')
    if ins.is_empty or para < .05: M.poly(poly, z, roofcol, mat=r); return
    M.poly(ins, z, roofcol, mat=r); M.poly(poly.buffer(.05, join_style='mitre').difference(ins), z + para, cap, mat=MAT['metal'])
    for p in getattr(ins, 'geoms', [ins]):
        q = np.array(shapely.geometry.polygon.orient(p, 1.0).exterior.coords)
        for a, b in zip(q[:-1], q[1:]):
            if np.hypot(*(b - a)) > .05: M.wall(b, a, z, z + para, col, mat=wallmat)


def runs(b):
    """'WWBW' -> [('W', 0, 2), ('B', 2, 3), ('W', 3, 4)]"""
    out, i = [], 0
    while i < len(b):
        j = i
        while j < len(b) and b[j] == b[i]: j += 1
        out.append((b[i], i, j)); i = j
    return out


def cornice(M, poly, z, col, out=.35, h=.28, mat=None):
    b = poly.buffer(out, join_style='mitre', mitre_limit=2.5); b = max(getattr(b, 'geoms', [b]), key=lambda g: g.area); eaves(M, b, z + h, col, t=h, inner=poly); M.poly(b.difference(poly.buffer(-.1)), z + h, col, mat=MAT['metal'])


def band(M, s, z, col, out=.08, h=.16):
    for a, b in zip(s.ring, np.roll(s.ring, -1, 0)):
        d = (b - a) / (np.hypot(*(b - a)) + 1e-9); n = np.array([d[1], -d[0]]); a2, b2 = a + n * out - d * out, b + n * out + d * out; M.wall(a2, b2, z, z + h, col, mat=MAT['plainpaint']); M.quad((*a2, z + h), (*b2, z + h), (*b, z + h), (*a, z + h), col, mat=MAT['plainpaint']); M.quad((*a, z), (*b, z), (*b2, z), (*a2, z), col, mat=MAT['plainpaint'])


def porch(M, s, p, n, zg, zf, w=2.4, d=1.5, canopy='slab', col=CONC, height=2.35):
    """steps, landing and canopy at a door; p on the wall, n outwards"""
    t = np.array([-n[1], n[0]]); steps = max(0, int(np.ceil((zf - zg) / .17)) - 1); s.steps.append((p + n * d / 2, t, w, d, zg - .5, zf - .02)); M.box(p + n * d / 2, t, w, d, zg - .5, zf - .02, col, MAT['concrete'], faces='fblrt')
    for k in range(steps): M.box(p + n * (d + .3 * (k + .5)), t, w, .3, zg - .5, zf - .02 - .17 * (k + 1), col, MAT['concrete'], faces='fblrt')
    zc = zf + height
    if canopy == 'slab':
        M.box(p + n * (d * .55), t, w + .3, d * 1.1 + .2, zc, zc + .16, col, MAT['concrete'], faces='fblrtu')
        for k in (-1, 1): q = p + n * (d - .05) + t * k * (w / 2 - .05); M.tube([(*q, zf - .02), (*q, zc)], .045, TIN, 4, MAT['metal'])
    elif canopy == 'walls':
        M.box(p + n * (d * .5), t, w + .5, d + .1, zc, zc + .2, col, MAT['concrete'], faces='fblrtu')
        for k in (-1, 1): M.box(p + n * (d * .5) + t * k * (w / 2 + .12), n, d, .16, zg - .3, zc, s.col, MAT['panel'])
    elif canopy == 'roof':
        a, b = p + t * (w / 2 + .15), p - t * (w / 2 + .15); q = [(*(a + n * (d + .2)), zc - .05), (*(b + n * (d + .2)), zc - .05), (*b, zc + .45), (*a, zc + .45)]; sloped(M, [[q[0], q[1], q[2]], [q[0], q[2], q[3]]], s.rc, MAT['corrugated']); M.quad(q[0], q[3], q[2], q[1], (180, 176, 168), mat=MAT['boards'])
        for k in (-1, 1): r = p + n * (d + .02) + t * k * (w / 2 - .03); M.tube([(*r, zf - .1), (*r, zc)], .05, TIN, 4, MAT['metal'])


# ------------------------------------------------------------------ apartment blocks
def flats(s):
    o, M, rng = s.o, s.M, s.rng; st = o['style']; H, n = STOREY[st], o['floors']; zf = s.mid + BASE[st]; top = zf + n * H; col = s.tint(s.col); acc = jit(rng, rng.choice([(206, 126, 92), (120, 150, 176), (150, 172, 140), (196, 176, 140), (222, 218, 206), (222, 218, 206)]), 6)
    wm = {'panel9': 'panel', 'panel5': 'panel', 'brick5': 'redbrick' if o['color'] == 'redbrick' else 'silicate', 'stalin': 'stucco' if rng.random() < .5 else 'plaster', 'plaster2': 'stucco' if rng.random() < .6 else 'plaster'}[st]; wm = 'silicate' if o['color'] == 'yellowbrick' else wm; mt = MAT[wm]; joints = 8 if wm == 'panel' else 0
    win = OPEN['warm' if st in ('stalin', 'plaster2') else 'win'][0]; attic = 1.75 if st == 'panel9' else .55 if o['roof'] == 'flat' else .35; s.top = top + attic; plinth = (188, 184, 176, 90) if st != 'stalin' else (196, 188, 172, 80); pm = MAT['concrete'] if st in ('panel9', 'panel5') else MAT['plaster']
    shops = o.get('pois') or []
    for k, e in enumerate(o['plan']):
        a, d, L, N = e.a, e.dir, e.len, len(e.bays); w = L / N; q = lambda i: a + d * (i * w); sd = (s.seed + 37 * k) % 251; out = e.n
        if e.party and L > 2: M.wall(e.a, e.b, s.lo - .6, top + attic, col, 0, N, 0, n, mat=mt, seed=sd, fl=joints); continue
        M.wall(e.a, e.b, s.lo - .6, zf, plinth, mat=pm, seed=sd); M.wall(e.a, e.b, top, top + attic, col, 0, N, 0, 1, s0=0, mat=mt, op=OPEN['vent'][0] if st == 'panel9' and not e.end else 0, seed=sd, fl=joints | 4)
        endcol = (*acc, s.wear) if e.end and st == 'panel9' and s.seed % 3 == 0 else col
        for ch, i0, i1 in runs(e.bays):
            A, B = q(i0), q(i1); kw = dict(s0=i0 * w, mat=mt, seed=sd)
            if ch == '.': M.wall(A, B, zf, top, endcol, i0, i1, 0, n, fl=joints, **kw)
            elif ch == 'W': M.wall(A, B, zf, top, col, i0, i1, 0, n, op=win, fl=joints, **kw)
            elif ch == 'S':
                for i in range(i0, i1):
                    A, B = q(i), q(i + 1); m = (A + B) / 2; zg = float(s.c.z(*(m + out * 1.2))); zd = max(zg + .16, s.lo - .3); kw['s0'] = i * w; hd = 2.62; M.wall(A, B, zd, zd + hd, col, i, i + 1, 0, 1, op=OPEN['door'][0], fl=4, **kw); M.wall(A, B, s.lo - .6, zd, plinth, mat=pm, seed=sd)
                    z1 = zf + H * 1.5
                    while z1 < zd + hd + .05: z1 += H / 2
                    M.wall(A, B, zd + hd, z1, col, i, i + 1, 0, .6, fl=joints, **kw); m2 = int(round((top - z1) / H - .25)); z2 = z1 + m2 * H; M.wall(A, B, z1, z2, col, i, i + 1, 0, m2, op=OPEN['stair'][0], fl=2 if s.seed % 4 else 0, **kw); M.wall(A, B, z2, top, col, i, i + 1, 0, .5, fl=joints, **kw)
                    porch(M, s, m, out, zg, zd, 2.5, 1.9 if st == 'panel9' else 1.35, 'walls' if st == 'panel9' and s.seed % 2 else 'slab')
            elif ch == 'L':
                for i in range(i0, i1):
                    A, B = q(i) + d * .06, q(i + 1) - d * .06; dp = .85; A2, B2 = A + out * dp, B + out * dp; z0, z1 = zf, zf + n * H; side = (*(acc if s.seed % 2 else s.col), s.wear); M.wall(q(i), q(i + 1), zf, top, col, i, i + 1, 0, n, **kw)
                    M.wall(A2, B2, z0, z1, (255, 255, 255, 40), i, i + 1, 0, n, s0=i * w, mat=mt, op=OPEN['loggia'][0], seed=sd)
                    M.wall(A, A2, z0, z1 + .1, side, mat=mt); M.wall(B2, B, z0, z1 + .1, side, mat=mt); M.quad((*A, z0), (*B, z0), (*B2, z0), (*A2, z0), CONC, mat=MAT['concrete']); M.quad((*A2, z1 + .1), (*B2, z1 + .1), (*B, z1 + .1), (*A, z1 + .1), CONC, mat=MAT['concrete']); M.wall(A2, B2, z1, z1 + .1, CONC, mat=MAT['concrete'])
            elif ch == 'B':
                for i in range(i0, i1):
                    A, B = q(i), q(i + 1); m = (A + B) / 2; kw['s0'] = i * w; M.wall(A, B, zf, zf + H, col, i, i + 1, 0, 1, op=win, fl=joints, **kw); M.wall(A, B, zf + H, top, col, i, i + 1, 1, n, op=OPEN['balc'][0], fl=joints, **kw)
                    for f in range(1, n): balcony(M, s, m, d, out, zf + f * H, H, min(w * .92, 2.95) if st != 'stalin' else 2.3, .85 if st != 'stalin' else 1.0, st, sd + i * 7 + f * 3)
        # shop on the ground floor of the street side
        for P in [x for x in shops if x['edge'] == k]: storefront(s, e, P, zf, H, w, N)
    P = o['poly']
    if o['roof'] == 'flat' or o['roof'] == 'ribbed':
        para = .55 if st == 'panel9' else .28; flat(M, s, top + attic - para, para, col, mt, roofmat=MAT['bitumen' if o['roof'] == 'flat' else 'ribbed'], roofcol=(232, 230, 226) if o['roof'] == 'flat' else (222, 220, 214)); rooftop(s, top + attic - para, st)
        if st != 'panel9': cornice(M, P, top + attic - .02, CONC, .3, .1)
    else:
        z = top + attic; mat = {'slate': 'slate', 'darkslate': 'slate'}.get(o['roofcol'], 'seam' if s.seed % 3 else 'corrugated')
        if st == 'stalin': cornice(M, P, top + .02, jit(rng, (236, 230, 214), 3), .55, .34); band(M, s, zf + H - .12, (236, 230, 214)); band(M, s, zf - .08, (190, 182, 168), .06, .12)
        elif st == 'plaster2': band(M, s, zf + H - .1, jit(rng, (236, 230, 214), 3), .06, .12)
        c, u, L, W = frame(P)
        if o['roof'] == 'gable_low' and P.area > .93 * L * W and s.seed % 6 == 0: h = min(W / 2 * .30, 2.3); gable(M, s, c, u, L, W, z, h, 'gable', mt, col, s.tint(s.rc, .5), MAT[mat], .5, attic=False); zr = z + h
        else: zr = hip(M, P, z, {'gable_low': .30, 'stalin': .46, 'plaster2': .50}.get(o['roof'] if o['roof'] == 'gable_low' else st, .4), .6 if st == 'plaster2' else .7, s.tint(s.rc, .5), MAT[mat])
        chimneys(s, zr, z, 3 if st != 'plaster2' else 2)
    if st in ('stalin', 'plaster2'):                                       # drainpipes at the corners
        for i, p in enumerate(s.ring):
            a, b = s.ring[i - 1], s.ring[(i + 1) % len(s.ring)]; v = (p - a) / np.hypot(*(p - a)) - (b - p) / np.hypot(*(b - p)); l = np.hypot(*v)
            if l > .5: r = p + v / l * .14; M.tube([(*r, s.lo), (*r, top + attic - .1)], .055, TIN, 5, MAT['metal'])


def balcony(M, s, m, d, out, z, H, w, dp, st, sd):
    """one balcony: slab with an open or a glazed parapet"""
    r = random.Random(sd * 7919 + s.o['id']); x = r.random(); c = m + out * dp / 2; M.box(c, d, w, dp, z - .14, z, CONC, MAT['concrete'], faces='flrtu'); A, B = m - d * w / 2 + out * dp, m + d * w / 2 + out * dp; A0, B0 = m - d * w / 2, m + d * w / 2; ps = [(214, 210, 200), (206, 126, 92), (120, 150, 176), (150, 172, 140), (190, 186, 178), (232, 230, 224)]
    if st == 'stalin': x = .95 if x < .8 else .1
    if x < .42:                                                            # glazed by the owners
        k = r.choice([0, 1, 3, 4, 0]); L0 = OPEN['loggia'][0]; h = H - .16
        for a, b, f in ((A, B, 1.), (A0, A, dp / w), (B, B0, dp / w)): M.wall(a, b, z, z + h, (255, 255, 255, 40), 0, f, .06, .97, mat=MAT['metal'], op=L0, seed=k, fl=2)
        M.quad((*A, z + h), (*B, z + h), (*B0, z + h + .1), (*A0, z + h + .1), TIN, mat=MAT['corrugated'])
    elif x < .82:                                                          # solid parapet of painted sheets
        pc = ps[r.randrange(len(ps))] if r.random() < .5 else ps[s.seed % len(ps)]; op = OPEN['balcopen'][0]; k = (s.seed + (sd % 3 == 0)) % 3
        for a, b in ((A, B), (A0, A), (B, B0)):
            l = np.hypot(*(b - a)); M.wall(a, b, z - .02, z + 1.05, (*pc, 90), mat=MAT['corrugated' if k == 1 else 'plainpaint'] if k else MAT['concrete']); M.wall(b, a, z, z + 1.05, (*pc, 110), mat=MAT['plainpaint'])
        M.tube([(*A0, z + 1.07), (*A, z + 1.07), (*B, z + 1.07), (*B0, z + 1.07)], .03, TIN, 4, MAT['metal'])
    else:                                                                  # bars or balusters
        cc = (74, 78, 80) if st != 'stalin' else (232, 228, 216); g = .02 if st != 'stalin' else .07; n = int(w / (.16 if st != 'stalin' else .28))
        for h in (.08, 1.05): M.tube([(*A0, z + h), (*A, z + h), (*B, z + h), (*B0, z + h)], .028 if st != 'stalin' else .06, cc, 4, MAT['metal'])
        for i in range(n + 1): p = A + (B - A) * i / n; M.box(p, d, g, g, z, z + 1.05, cc, MAT['metal'], faces='fb' if st != 'stalin' else 'fblr')
        for a, b in ((A0, A), (B, B0)):
            for i in range(1, 4): p = a + (b - a) * i / 4; M.box(p, d, g, g, z, z + 1.05, cc, MAT['metal'], faces='lr')


def rooftop(s, z, st):
    """lift rooms, vent stacks, aerials, hatches on a flat roof"""
    M, rng, P = s.M, s.rng, s.poly; c, u, L, W = frame(P); v = np.array([-u[1], u[0]]); n = max(1, int(round(L / (22 if st == 'panel9' else 18)))); inn = P.buffer(-1.6)
    for i in range(n):
        p = c + u * ((i + .5) / n - .5) * L
        if not inn.contains(Point(p)):
            q = shapely.ops.nearest_points(inn, Point(p))[0] if not inn.is_empty else None
            if q is None: continue
            p = np.array(q.coords[0])
        if st == 'panel9' and P.buffer(-3).contains(Point(p)): M.box(p, u, 5.2, 3.6, z, z + 2.9, s.tint(s.col), MAT['panel'], faces='fblr'); M.box(p, u, 5.6, 4.0, z + 2.9, z + 3.05, CONC, MAT['concrete'], faces='fblrtu'); a = p + v * -1.83; M.wall(p + u * -1.0 - v * 1.83, p + u * .3 - v * 1.83, z, z + 2.5, DARK, mat=MAT['metal'])
        for k in range(3 if st == 'panel9' else 2):
            q = p + u * (k * 3.4 - 5.5) + v * rng.choice((-1, 1)) * min(W * .22, 2.6)
            if inn.contains(Point(q)): M.box(q, u, 1.3, .55, z, z + 1.15, (196, 190, 180, 90), MAT['silicate'], faces='fblr'); M.box(q, u, 1.5, .75, z + 1.15, z + 1.23, TIN, MAT['metal'], faces='fblrtu')
        if rng.random() < .6:
            q = p + u * 2.2 + v * 1.4
            if inn.contains(Point(q)): M.tube([(*q, z), (*q, z + 2.7)], .03, GREY_, 3, MAT['metal']); M.tube([(*(q - u * .6), z + 2.45), (*(q + u * .6), z + 2.45)], .02, GREY_, 3, MAT['metal']); M.tube([(*(q - u * .4), z + 2.15), (*(q + u * .4), z + 2.15)], .02, GREY_, 3, MAT['metal'])


def chimneys(s, zr, z, k, size=(.9, .6), brick=True):
    M, rng, P = s.M, s.rng, s.poly; c, u, L, W = frame(P); inn = P.buffer(-W * .22)
    for i in range(k if L < 60 else k * 2):
        p = c + u * ((i + .5) / (k if L < 60 else k * 2) - .5) * L * .86 + np.array([-u[1], u[0]]) * rng.uniform(-.9, .9)
        if inn.contains(Point(p)): M.box(p, u, *size, z + .2, zr + .75, (232, 226, 220, 70) if brick else CONC, MAT['redbrick' if brick else 'plaster'], faces='fblr'); M.box(p, u, size[0] + .16, size[1] + .16, zr + .75, zr + .85, CONC, MAT['concrete'], faces='fblrtu')


SIGN = [None]                                                              # set by the chunk builder: Mesh of the sign surface


def storefront(s, e, P, zf, H, w, N):
    """shop windows, a door of its own and a name board on an apartment block"""
    M = s.M; i = min(max(int(P['t'] / w), 0), N - 1); i0, i1 = max(0, i - 1), min(N, i + 2); A, B = e.a + e.dir * i0 * w + e.n * .12, e.a + e.dir * i1 * w + e.n * .12; k = i1 - i0; z1 = zf + H - .25; col = (224, 221, 214, 40); m = MAT['cassette']
    d = i0 + k // 2; zg = float(s.c.z(*((A + B) / 2 + e.n * 2)))
    for j in range(i0, i1): a, b = e.a + e.dir * j * w + e.n * .12, e.a + e.dir * (j + 1) * w + e.n * .12; M.wall(a, b, zf, z1, col, j, j + 1, 0, .97, mat=m, op=OPEN['shopdoor' if j == d else 'shop'][0], seed=(s.seed + i) % 4, fl=2)
    M.wall(A, B, s.lo - .4, zf, (120, 118, 114), mat=MAT['tile']); M.wall(A - e.n * .12, A, s.lo - .4, z1 + .6, col, mat=m); M.wall(B, B - e.n * .12, s.lo - .4, z1 + .6, col, mat=m); M.quad((*(A - e.n * .12), z1 + .6), (*A, z1 + .6), (*B, z1 + .6), (*(B - e.n * .12), z1 + .6), TIN, mat=MAT['metal'])
    M.wall(A, B, z1, z1 + .6, P.get('back', (226, 224, 218)), mat=MAT['plainpaint']); sign(P, (A + B) / 2 + e.n * .06, e.dir, z1 + .3, min(k * w * .92, 5.6), .56); porch(M, s, e.a + e.dir * (d + .5) * w + e.n * .12, e.n, zg, zf, 2.6, 1.4, None)


def sign(P, m, d, z, w, h):
    """name board: a quad with coordinates in the sign atlas"""
    if SIGN[0] is None or P.get('uv') is None: return
    u0, v0, u1, v1 = P['uv']; asp = P['aspect']; w = min(w, h * asp); h = w / asp; a, b = m - d * w / 2, m + d * w / 2; n = np.array([d[1], -d[0], 0]); SIGN[0].add([(*a, z - h / 2), (*b, z - h / 2), (*b, z + h / 2), (*a, z + h / 2)], n, (255, 255, 255, P.get('glow', 0)), [[u0, v1], [u1, v1], [u1, v0], [u0, v0]])


# ------------------------------------------------------------------ public buildings
def public(s):
    o, M, rng = s.o, s.M, s.rng; k = o['kind']; n = o['floors']; H = STOREY.get(k, 3.3); small = k in ('shop', 'service') and o['area'] < 260; H = 3.0 if small else H; zf = s.mid + BASE.get(k, .4) * (.6 if small else 1); top = zf + n * H; P = o['poly']
    wm = {'silicate': 'silicate', 'redbrick': 'redbrick', 'yellowbrick': 'silicate'}.get(o['color'], 'cassette' if k == 'mall' else rng.choice(['plaster', 'plaster', 'siding' if small else 'tile'])); mt = MAT[wm]; col = s.tint(s.col); win = OPEN[{'kinder': 'school', 'school': 'school', 'hospital': 'school', 'seminary': 'arch'}.get(k, 'win')][0]
    pl = (184, 180, 172, 80); para = .45 if o['roof'] == 'flat' else .25; s.top = top + para; poi = (o.get('pois') or [None])[0]; acc = COL[rng.choice(['red', 'blue', 'green', 'yellow', 'steelblue'])] if k in ('mall', 'shop') else (222, 214, 196)
    for i, e in enumerate(o['plan']):
        N, L = len(e.bays), e.len; w = L / N; sd = (s.seed + 31 * i) % 251; q = lambda j: e.a + e.dir * j * w; M.wall(e.a, e.b, s.lo - .6, zf, pl, mat=MAT['plaster'], seed=sd); M.wall(e.a, e.b, top, top + para, col, 0, N, 0, 1, mat=mt); front = e.side == 'yard'
        for ch, a, b in runs(e.bays or '.' * N):
            kw = dict(s0=a * w, mat=mt, seed=sd)
            if ch == '.' : M.wall(q(a), q(b), zf, top, col, a, b, 0, n, **kw)
            elif ch == 'W':
                if k == 'mall': op = OPEN['shop'][0] if front else 0; M.wall(q(a), q(b), zf, zf + H, col, a, b, 0, 1, op=op, fl=2, **kw); n > 1 and M.wall(q(a), q(b), zf + H, top, col, a, b, 1, n, op=OPEN['glass'][0] if front and s.seed % 2 and b - a > 2 else 0, **kw)
                elif k == 'shop': M.wall(q(a), q(b), zf, zf + H, col, a, b, 0, 1, op=OPEN['shop'][0] if front else (OPEN['win'][0] if s.seed % 3 == 0 else 0), fl=2, **kw); n > 1 and M.wall(q(a), q(b), zf + H, top, col, a, b, 1, n, op=win, **kw)
                elif k == 'service':
                    M.wall(q(a), q(b), zf, top, col, a, b, 0, n, op=OPEN['vent'][0] if s.seed % 2 else 0, fl=4, **kw)
                else: M.wall(q(a), q(b), zf, top, col, a, b, 0, n, op=win, **kw)
            elif ch == 'D':
                A, B = q(a), q(b); m = (A + B) / 2; zg = float(s.c.z(*(m + e.n * 2.2))); dop = OPEN['shopdoor'][0] if k in ('shop', 'mall', 'school', 'hospital', 'public', 'dk2') and not small else (OPEN['gate'][0] if k == 'service' and s.seed % 3 == 0 else OPEN['door'][0]); zd = zf if k != 'service' else max(zg + .1, s.lo)
                if zd < zf: M.wall(A, B, zd, zf, pl, mat=MAT['plaster'])
                M.wall(A, B, zd, zd + min(H, 2.9), col, a, b, 0, 1, op=dop, fl=2, **kw)
                if zd + min(H, 2.9) < zf + H - .01: M.wall(A, B, zd + min(H, 2.9), zf + H, col, a, b, 0, .3, **kw)
                n > 1 and M.wall(A, B, zf + H, top, col, a, b, 1, n, op=win if k not in ('mall',) else OPEN['glass'][0], **kw)
                if k != 'service': porch(M, s, m, e.n, zg, zd, 3.0 if not small else 2.2, 2.0 if not small else 1.2, 'slab' if not small else 'roof')
        if front and k in ('mall', 'shop') and not small:                    # coloured fascia with the name
            a, b = e.a + e.n * .15, e.b + e.n * .15; zb = zf + H - .1; hb = 1.1 if k == 'mall' else .75; M.wall(a, b, zb, zb + hb, (*acc, 20), mat=MAT['cassette']); M.quad((*a, zb + hb), (*b, zb + hb), (*e.b, zb + hb), (*e.a, zb + hb), TIN, mat=MAT['metal']); M.quad((*e.a, zb), (*e.b, zb), (*b, zb), (*a, zb), TIN, mat=MAT['metal']); M.wall(e.a, a, zb, zb + hb, acc, mat=MAT['metal']); M.wall(b, e.b, zb, zb + hb, acc, mat=MAT['metal'])
            if poi: sign(poi, (e.a + e.b) / 2 + e.n * .2, e.dir, zb + hb / 2, min(L * .8, 11), hb * .9)
        elif front and poi: j = N // 2; sign(poi, q(j) + e.dir * w / 2 + e.n * .1, e.dir, min(zf + H - .1, zf + 3.2) + (.35 if k != 'service' else 0), min(L * .8, 5), .6)
    if o['roof'] in ('hip', 'gable_low'):
        c, u, L, W = frame(P); mat = MAT['slate' if o['roofcol'] in ('slate', 'darkslate') else 'seam' if s.seed % 2 else 'metaltile']; z = top + para
        if P.area > .93 * L * W and o['roof'] == 'gable_low': gable(M, s, c, u, L, W, z, min(W / 2 * .35, 2.6), 'gable', mt, col, s.tint(s.rc, .4), mat, .5, attic=False)
        else: zr = hip(M, P, z, .46 if k != 'seminary' else .7, .6, s.tint(s.rc, .4), mat); (k in ('public', 'seminary', 'school')) and chimneys(s, zr, z, 2, (.7, .7), False)
    else:
        flat(M, s, top, para, col, mt)
        if o['area'] > 260: rooftop(s, top, 'low')
        if k in ('school', 'kinder', 'hospital', 'public') and wm != 'cassette': cornice(M, P, top + para - .02, CONC, .25, .1)


# ------------------------------------------------------------------ industry and garages
def industrial(s):
    o, M, rng = s.o, s.M, s.rng; P = o['poly']; big = o['area'] > 500; H = o.get('h') or (7.2 if o['area'] > 1500 else 5.4 if big else 3.6) * (1.25 if o['floors'] > 1 else 1); zf = s.mid + .12; top = zf + H
    wm = {'concrete': 'concrete', 'silicate': 'silicate', 'redbrick': 'redbrick'}.get(o['color'], 'corrugated'); mt = MAT[wm]; col = s.tint(s.col, 1.3); E = o['plan']; lg = max(range(len(E)), key=lambda i: E[i].len); gm = OPEN['gatewide'][0]; rows = 1 if H <= 7 else 2 if H < 13 else int(H / 4.5); para = .5 if o['roof'] == 'flat' else 0; s.top = top + para
    for i, e in enumerate(E):
        N = max(1, int(round(e.len / 6))); w = e.len / N; sd = (s.seed + 29 * i) % 251; M.wall(e.a, e.b, s.lo - .6, zf + .9, (150, 146, 138, 120), mat=MAT['concrete']); z0 = zf + .9
        gates = {j for j in range(N) if (rng.random() < (.34 if i == lg else .12) or (i == lg and j == N // 2))} if e.len > 5 and not e.party else set()
        if e.len < 4 or e.party: M.wall(e.a, e.b, z0, top + para, col, mat=mt, seed=sd); continue
        zs = z0 + (H - .9) * (.42 if H < 13 else .22); ze = min(zs + 2.2 * rows, top - .3)
        M.wall(e.a, e.b, z0, zs, col, 0, 1, 0, 1, mat=mt, seed=sd)
        ws = rng.random() < (.85 if wm != 'corrugated' else .4)
        M.wall(e.a, e.b, zs, ze, col, 0, N * 2, 0, rows, mat=mt, op=OPEN['ind'][0] if ws else 0, seed=sd); M.wall(e.a, e.b, ze, top + para, col, 0, 1, 0, 1, mat=mt, seed=sd)
        for j in gates: m = e.a + e.dir * (j + .5) * w + e.n * .06; gw, gh = min(4.2, w * .8), min(4.2, H * .72); zg = float(s.c.z(*(m + e.n))); a, b = m - e.dir * gw / 2, m + e.dir * gw / 2; M.wall(a, b, zg - .1, zg + gh, (200, 200, 198), 0, 1, 0, 1, mat=MAT['metal'], op=gm, seed=s.seed, fl=6)
    if o['roof'] == 'flat': flat(M, s, top, para, col, mt)
    else:
        c, u, L, W = frame(P)
        if P.area > .9 * L * W: gable(M, s, c, u, L, W, top, W / 2 * .18, 'gable', mt, col, s.tint(s.rc, 1), MAT['corrugated' if o['roofcol'] not in ('slate', 'darkslate') else 'slate'], .4, attic=False)
        else: hip(M, P, top, .2, .4, s.tint(s.rc, 1), MAT['corrugated'])
    if big and o['roof'] == 'flat': rooftop(s, top, 'low')


def garage(s, poly=None, gate_sides=None):
    """row of lock-up garages: one gate per ~3.4 m on the long sides"""
    o, M, rng = s.o, s.M, s.rng; P = o['poly']; c, u, L, W = frame(P); wm = {'silicate': 'silicate', 'redbrick': 'redbrick', 'rust': 'rust'}.get(o['color'], 'concrete'); mt = MAT[wm]; col = s.tint(s.col, 1.5); E = o['plan']; H = 2.75; s.top = s.mid + H + .16
    for i, e in enumerate(E):
        N = max(1, int(round(e.len / 3.5))); gates = e.len > 2.6 and not e.party and (abs(e.dir @ u) > .8 if L > W * 1.35 else e is max(E, key=lambda q: q.len)) and (W > 9 or i == int(np.argmax([q.len * (1 + .001 * ((q.n @ np.array([.3, 1])) > 0)) for q in E])) or L > 60 and False)
        za, zb = float(s.c.z(*(e.a + e.n * .5))), float(s.c.z(*(e.b + e.n * .5)))
        for j in range(N):
            a, b = e.a + e.dir * e.len * j / N, e.a + e.dir * e.len * (j + 1) / N; zg = za + (zb - za) * (j + .5) / N; top = s.mid + H; z1 = min(zg + 2.45, top - .15); lo = min(zg, s.lo) - .5
            if gates: M.wall(a, b, zg, z1, col, j, j + 1, 0, .9, mat=mt, op=OPEN['gate'][0], seed=(s.seed + i * 17) % 251, fl=4); M.wall(a, b, lo, zg, (150, 146, 138), mat=MAT['concrete']); M.wall(a, b, z1, top, col, mat=mt, s0=j * 3.4)
            else: M.wall(a, b, lo, top, col, mat=mt, s0=j * 3.4)
    b = P.buffer(.18, join_style='mitre', mitre_limit=2.5); b = max(getattr(b, 'geoms', [b]), key=lambda g: g.area); eaves(M, b, s.mid + H + .16, CONC, .16, P); M.poly(b, s.mid + H + .16, (226, 224, 218, 120), mat=MAT['bitumen'], d=u)


# ------------------------------------------------------------------ private houses
def house(s):
    o, M, rng = s.o, s.M, s.rng; P = o['poly']; st = o['style']; cot = o['kind'] == 'cottage'; n = o['floors']; H = 2.75 if st != 'brick' else 2.9; H = 2.45 if cot else H; zf = max(s.mid + (.55 if not cot else .3), s.hi + .12); top = zf + n * H + .15; mt = MAT[{'log': 'log', 'plank': 'plank', 'plaster': 'plaster', 'siding': 'siding'}.get(st, 'redbrick' if o['color'] == 'redbrick' else 'silicate')]; col = s.tint(s.col, .8)
    if o['color'] == 'weathered': mt = MAT['boards']
    s.top = top; win = OPEN['carved' if st in ('log', 'plank') else 'house'][0]; trim = jit(rng, rng.choice([(236, 235, 230), (236, 235, 230), (120, 84, 60), (96, 130, 104), (110, 138, 168)]), 5); pl = rng.choice([(176, 172, 164, 60), (206, 202, 192, 40), (150, 108, 88, 50)])
    fac = [e for e in o['plan'] if e.len > 2.6 and not e.party]; E = o['plan']; door = None
    if fac: road = o.get('road'); door = max(fac, key=lambda e: e.len - (6 if road is not None and e.n @ road > .6 else 0) + rng.uniform(0, 2))
    for i, e in enumerate(E):
        N = max(1, int(round(e.len / (3.1 if e.len > 5 else 3.6)))); M.wall(e.a, e.b, s.lo - .5, zf, pl, mat=MAT['plaster' if s.seed % 3 else 'stone']); w = e.len / N
        if e.party or e.len < 2.2: M.wall(e.a, e.b, zf, top, col, mat=mt); continue
        dj = N - 1 if e is door else -1
        for j in range(N):
            a, b = e.a + e.dir * j * w, e.a + e.dir * (j + 1) * w; op = win if not (cot and (i + j) % 2) else 0; kw = dict(s0=j * w, mat=mt, seed=s.seed, fl=2)
            if j == dj: M.wall(a, b, zf, zf + H, col, 0, 1, 0, 1, op=OPEN['housedoor'][0], **kw)
            else: M.wall(a, b, zf, zf + H, col, 0, 1, 0, 1, op=op, **kw)
            if n > 1: M.wall(a, b, zf + H, zf + 2 * H, col, 0, 1, 0, 1, op=win, **kw)
        M.wall(e.a, e.b, zf + n * H, top, col, mat=mt)
    if st == 'log':                                                        # log ends at the corners
        for p in s.ring: M.box(p, E[0].dir, .30, .30, zf - .02, top - .05, col, mt, faces='fblr')
    mat = {'slate': 'slate'}.get(o['roofcol'], ('metaltile', 'corrugated', 'metaltile', 'seam', 'shingle')[s.seed % 5]); rc = s.tint(s.rc, .7); sl = rng.uniform(.62, .92) if not cot else rng.uniform(.7, 1.0); gmat, gcol = (mt, col) if st in ('siding', 'brick', 'plaster') and rng.random() < .5 else (MAT[rng.choice(['boards', 'plank', 'siding', 'corrugated'])], s.tint(jit(rng, rng.choice([s.col, (206, 190, 160), (150, 118, 92), (190, 200, 204)]), 6), .8))
    if P.area < 26 or o['roof'] == 'shed': parts = [P]
    else: parts = split(P)
    zr = top
    if o['roof'] == 'hip' and len(parts) < 4 and P.area > 30: zr = hip(M, P, top, sl * .8, .5, rc, MAT[mat], trim)
    else:
        parts.sort(key=lambda p: -p.area)
        for k, p in enumerate(parts):
            c, u, L, W = frame(p)
            if k == 0 and L / W < 1.25 and s.seed % 2: u = np.array([-u[1], u[0]]); L, W = W, L
            kind = o['roof'] if o['roof'] in ('gable', 'mansard', 'shed') else 'gable'
            if kind == 'mansard' and (W < 5 or k): kind = 'gable'
            if kind == 'gable' and p.area < 14: kind = 'shed'
            h = {'shed': W * .16, 'mansard': W * .16}.get(kind, min(W / 2 * sl, 3.9)); z = top - (k > 0) * .02; gable(M, s, c, u, L, W, z, h, kind, mt, col, rc, MAT[mat], .5 if not cot else .35, trim, attic=k == 0 and kind != 'shed', gablemat=gmat, gablecol=gcol)
            if k == 0: zr = z + h + (2.1 if kind == 'mansard' else 0)
            if len(parts) > 1 and k: pass
    # filling between the wall top and the roof where the plan is not a rectangle
    if len(parts) > 1 or P.area < .97 * frame(P)[2] * frame(P)[3]: M.poly(P, top - .01, trim, up=True, mat=MAT['boards'])
    if not cot or rng.random() < .5:
        c, u, L, W = frame(parts[0]); p = c + u * rng.uniform(-.3, .3) * L + np.array([-u[1], u[0]]) * rng.uniform(-.5, .5)
        if P.buffer(-.8).contains(Point(p)): M.box(p, u, .55, .55, top - .1, zr + .7, (228, 220, 214, 90), MAT['redbrick'], faces='fblr'); M.box(p, u, .7, .7, zr + .7, zr + .78, CONC, MAT['concrete'], faces='fblrtu')
    if door is not None:
        N = max(1, int(round(door.len / (3.1 if door.len > 5 else 3.6)))); p = door.a + door.dir * (N - .5) * door.len / N; porch(M, s, p, door.n, float(s.c.z(*(p + door.n * 1.6))), zf, 1.7, 1.3, 'roof', (190, 184, 172), 2.3)


def shed(s):
    o, M, rng = s.o, s.M, s.rng; P = o['poly']; mt = MAT[{'rust': 'rust'}.get(o['color'], 'boards')]; col = s.tint(s.col if o['color'] != 'weathered' else (196, 188, 176)); zf = s.lo; top = s.hi + 2.2; s.top = top; c, u, L, W = frame(P); fac = max(o['plan'], key=lambda e: e.len)
    for e in o['plan']: M.wall(e.a, e.b, s.lo - .4, top, col, 0, 1, 0, 1, mat=mt)
    m = (fac.a + fac.b) / 2 + fac.n * .03; w = min(3.0, fac.len * .9); M.wall(m - fac.dir * w / 2, m + fac.dir * w / 2, s.mid, s.mid + 2.15, col, 0, 1, 0, .92, mat=mt, op=OPEN['housedoor'][0], seed=s.seed, fl=6)
    gable(M, s, c, u, L, W, top, W * (.32 if o['roof'] == 'gable' else .15), o['roof'] if o['roof'] in ('gable', 'shed') else 'gable', mt, col, s.tint(s.rc), MAT['slate' if o['roofcol'] == 'slate' else 'corrugated' if s.seed % 3 else 'bitumen'], .25, (170, 160, 146), attic=False)


def canopy(s):
    """petrol station roof on columns"""
    M, P = s.M, s.poly; c, u, L, W = frame(P); v = np.array([-u[1], u[0]]); z = s.hi + 4.8; s.hollow = True; M.poly(P, z + .7, (210, 208, 204), mat=MAT['metal']); M.poly(P, z, (236, 236, 236), up=False, mat=MAT['cassette'])
    for a, b in zip(s.ring, np.roll(s.ring, -1, 0)): M.wall(a, b, z, z + .7, (216, 60, 48) if s.seed % 2 else (60, 110, 180), mat=MAT['plainpaint'])
    n = max(2, int(L // 7)); road = [w for w in s.c.lW.near(P) if w.kind == 'road']; put = []
    for i in range(n):
        for k in ((-.25, .25) if W > 8 else (0,)):
            p = c + u * ((i + .5) / n - .5) * L + v * k * W
            for w in road:                                                 # columns and pumps stand beside the lane
                q = np.array(w.line.interpolate(w.line.project(Point(p))).coords[0]); r = p - q; l = np.hypot(*r); need = w.width / 2 + .9
                if l < need: r = r / l if l > .05 else v; p = max((q + r * need, q - r * need), key=lambda g: min(P.exterior.distance(Point(g)), 1.2) * P.contains(Point(g)) - .1 * np.hypot(*(g - p)))
            if not P.contains(Point(p)) or any(np.hypot(*(p - g)) < 2.4 for g in put) or any(w.line.distance(Point(p)) < w.width / 2 + .75 for w in road): continue
            put.append(p); M.box(p, u, .4, .4, s.lo - .3, z, WHITE_, MAT['cassette'], faces='fblr'); M.box(p, u, 1.0, .6, s.lo - .2, s.hi + 1.75, (222, 222, 220), MAT['plainpaint']); s.steps.append((p, u, 1.0, .6, s.lo - .3, z))


def watertower(s):
    M, P = s.M, s.poly; c = np.array(P.centroid.coords[0]); r = max(2.2, (P.area / np.pi) ** .5); a = np.linspace(0, 2 * np.pi, 15)[:-1]
    H = 26. if s.o['id'] == 1514576395 else 15.; M.tube([(*c, s.lo - .5), (*c, s.hi + H)], [r * .72, r * .62], (232, 226, 220, 90), 18, MAT['redbrick']); M.tube([(*c, s.hi + H), (*c, s.hi + H + 1), (*c, s.hi + H + 6)], [r * .62, r * 1.08, r * 1.08], (214, 196, 184, 120), 18, MAT['redbrick']); M.tube([(*c, s.hi + H + 6), (*c, s.hi + H + 8)], [r * 1.16, .1], (120, 124, 126), 18, MAT['seam'])


def gateway(s, k0, p):
    """a yard road through the building: opening, side walls, ceiling and a plain surround on both faces"""
    M, P = s.M, s.poly; m, d, l, w = np.asarray(p['m']), np.asarray(p['d']), p['l'], p['w']; n = np.array([-d[1], d[0]]); t = np.linspace(-l, l, 9); zr = s.c.z(m[0] + d[0] * t, m[1] + d[1] * t); lo, zt = float(zr.min()) - .5, float(zr.max()) + conflicts.GATE; M.carve(k0, m, d, l, w, zt)
    col = (*s.col, 120); mt = MAT['plaster']; g = P.intersection(conflicts.strip(p)); M.poly(g, zt, (206, 204, 198, 90), up=False, mat=MAT['concrete'])
    for sg in (1, -1):
        x = LineString([m + n * sg * w - d * l, m + n * sg * w + d * l]).intersection(P)
        for q in getattr(x, 'geoms', [x]):
            if q.geom_type != 'LineString' or q.length < .1: continue
            a, b = np.array(q.coords[0]), np.array(q.coords[-1]); a, b = (a, b) if (b - a) @ d * sg < 0 else (b, a); M.wall(b, a, lo, zt, (206, 204, 198, 130), mat=mt)
    for e in s.o['plan']:                                                  # the surround hides half-cut windows
        x = LineString([e.a, e.b]).intersection(conflicts.strip(p, .001)); f = abs(e.n @ d)
        if x.is_empty or x.length < 1 or f < .5: continue
        N = max(len(e.bays or '.'), 1); bw = e.len / N; ts = sorted((np.array(c) - e.a) @ e.dir for c in (x.coords[0], x.coords[-1])); a0, a1 = max(np.floor((ts[0] - .15) / bw) * bw, 0), min(np.ceil((ts[1] + .15) / bw) * bw, e.len); q = lambda t, o=.05: e.a + e.dir * t + e.n * o; top = zt + .38
        for u0, u1, z0, z1 in ((a0, ts[0], lo, top), (ts[1], a1, lo, top), (ts[0], ts[1], zt, top)):
            if u1 - u0 > .02: M.wall(q(u0), q(u1), z0, z1, col, mat=mt, s0=u0)
        M.quad((*q(a0, 0), top), (*q(a0), top), (*q(a1), top), (*q(a1, 0), top), TIN, mat=MAT['metal'], n=(0, 0, 1)); M.wall(q(a0, 0), q(a0), lo, top, col, mat=mt); M.wall(q(a1), q(a1, 0), lo, top, col, mat=mt)
        for u, sg in ((ts[0], 1), (ts[1], -1)): a, b = q(u, 0), q(u); M.wall(*((b, a) if sg > 0 else (a, b)), lo, zt, col, mat=mt)
        M.quad((*q(ts[0], 0), zt), (*q(ts[1], 0), zt), (*q(ts[1]), zt), (*q(ts[0]), zt), col, mat=mt, n=(0, 0, -1))
    s.gates.append((conflicts.strip(p), lo, zt))


def build(c, o, M):
    s = Site(c, o, M); k = o['kind']; k0 = len(M.p)
    if o['id'] in LAND: LAND[o['id']](s); return s
    {'flats': flats, 'house': house, 'cottage': house, 'shed': shed, 'garage': garage, 'industrial': industrial, 'canopy': canopy, 'watertower': watertower}.get(k, public)(s)
    for p in o.get('pass', ()): gateway(s, k0, p)
    return s


def address(s, uv):
    """street name and number on the wall that faces the street"""
    E = [e for e in s.o['plan'] if not e.party and e.len > 6 and not e.end] or s.o['plan']; st = [e for e in E if e.side != 'yard'] or E; e = max(st, key=lambda q: q.len); h = .38; w = h * uv[4]; sign(dict(uv=uv[:4], aspect=uv[4]), e.a + e.dir * (w / 2 + .5) + e.n * .05, e.dir, s.mid + 3.1 if s.o['kind'] == 'flats' else s.mid + 2.75, w, h)


LAND = {}                                                                  # hand-made landmarks: OSM id -> function (see landmarks.py)
