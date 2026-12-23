"""Ground of one chunk: planar partition (asphalt, kerbs, pavements, gravel, rails, lawns...) and its triangulation.

Every triangle vertex takes its height from the levelled height field, so the carriageway is as smooth as the solved profile.
"""
import triangle as tri
from city import *

ASPH, GRAVEL, DIRT, BALLAST, KERB, WALK, PATH, PLAZA, CONCRETE, PITCH, SAND, GROUND = range(12)
YARD = {619066812: 9.0, 403048750: .01}                      # paved yards round the churches: the footprint grown by so many metres
KH = .15                                                      # kerb height
M = 42.0                                                      # how far outside the chunk the geometry is still taken into account
G = .01                                                       # everything snaps to 1 cm
STRIP = {'primary': (3.0, 2.6), 'secondary': (2.6, 2.4), 'tertiary': (1.8, 2.0), 'residential': (1.2, 1.7)}     # lawn between kerb and pavement, pavement width
EMPTY = Polygon()


def U(gs):
    gs = [g for g in gs if g is not None and not g.is_empty]
    return shapely.union_all(np.array(gs), grid_size=G) if gs else EMPTY


def areal(g):
    """only the polygons of a result"""
    if g.is_empty: return EMPTY
    if g.geom_type in ('Polygon', 'MultiPolygon'): return g
    p = [q for q in getattr(g, 'geoms', []) if q.geom_type in ('Polygon', 'MultiPolygon')]; return U(p)


def sub(a, b): return areal(shapely.difference(a, b, grid_size=G)) if not a.is_empty and not b.is_empty else a
def cut(a, b): return areal(shapely.intersection(a, b, grid_size=G)) if not a.is_empty and not b.is_empty else EMPTY


def tidy(g, amin=.25, w=.045):
    """drop slivers thinner than two snaps"""
    if g.is_empty: return g
    g = areal(shapely.set_precision(g.buffer(-w, join_style='mitre').buffer(w, join_style='mitre'), G)); ps = [p for p in getattr(g, 'geoms', [g]) if p.area > amin]
    return MultiPolygon(ps) if ps else EMPTY


def closed(g, w=.2):
    """the same area without the hairline gaps between neighbouring surfaces"""
    return areal(g.buffer(w, join_style='mitre').buffer(-w, join_style='mitre'))


def layers(c, q):
    """raw polygons of every surface inside q (chunk box grown by M)"""
    W = c.lW.near(q); L = {}; roads = [w for w in W if w.kind == 'road' and not w.bridge and w.tags.get('layer', '0')[:1] != '-']
    seg = lambda w, e=12: w.line.intersection(q.buffer(e))
    buf = lambda w, d: shapely.buffer(seg(w), d, quad_segs=4)
    by = {s: U([buf(w, w.width / 2) for w in roads if w.surface == s]) for s in ('asphalt', 'gravel', 'dirt')}
    urban = c.urban.intersection(q) if c.urban.intersects(q) else EMPTY
    park = U([p.intersection(q) for p, t, i in c.parking.near(q) if t.get('parking') not in ('underground', 'multi-storey')] + [p.intersection(q) for p, t, i in c.fuel.near(q)] + [o['poly'].buffer(5.5, join_style='mitre').intersection(q) for o in c.lB.near(q.buffer(8)) if o['kind'] == 'canopy' and o['area'] < 900] + [p.intersection(q) for p, t, i in c.plaza.near(q) if t.get('surface') in ('asphalt',) and t['highway'] == 'service'])
    A = U([by['asphalt'], park]); J = [(Point(j[1]), j) for j in c.lJ.near(q)]
    if J and not A.is_empty:                                 # rounded corners, junction by junction, so that medians between separate carriageways survive
        r = 6.0; add = []
        for p, j in J:
            ws = [w for w in j[3] if w.surface == 'asphalt']
            if not ws: continue
            disc = p.buffer(11 + j[2], quad_segs=6); loc = unary_union([shapely.buffer(w.line.intersection(p.buffer(30 + j[2])), w.width / 2, quad_segs=4) for w in ws]); add.append(loc.buffer(r, quad_segs=5).buffer(-r, quad_segs=5).intersection(disc))
        A = U([A] + add)
    Gv = by['gravel']; allr = U([A, Gv])
    if J and not Gv.is_empty: Gv = U([Gv, cut(sub(allr.buffer(3.5, quad_segs=3).buffer(-3.5, quad_segs=3), A), U([p.buffer(5 + j[2]) for p, j in J if any(w.surface != 'asphalt' for w in j[3])]))])
    A = tidy(A, 2); Gv = tidy(sub(Gv, A), 1.5); D = tidy(sub(by['dirt'], U([A, Gv])), 1.5); hard = U([A, Gv, D])
    K = cut(A, urban)                                         # kerbs only in the built-up quarters
    BU = U([o['poly'] for o in c.lB.near(q)])
    ring = sub(K.buffer(.16, quad_segs=3, join_style='round'), hard) if not K.is_empty else EMPTY
    # pavements: one band round the whole street network, so that corners join up by themselves
    outer, inner = [], []
    for w in roads:
        if w.cls in STRIP and w.surface == 'asphalt' and not w.tags.get('junction'): g, s = STRIP[w.cls]; outer.append(buf(w, w.width / 2 + g + s)); inner.append(buf(w, w.width / 2 + g))
    band = cut(sub(U(outer), U(inner)), urban) if outer else EMPTY
    track = U([buf(w, 2.9 if w.kind == 'rail' else 2.1) for w in W if w.kind in ('rail', 'tram') and not w.bridge]); band = sub(band, track) if not track.is_empty else band
    foot = [w for w in W if w.kind == 'foot' and not w.bridge and not w.tunnel]
    F = U([buf(w, w.width / 2) for w in foot if w.surface != 'dirt']); P = U([buf(w, w.width / 2) for w in foot if w.surface == 'dirt'])
    X = []                                                     # links between the pavement and the kerb at the crossings
    L['cross'] = crossings(c, q)
    for x in L['cross']: X.append(LineString([x['p'] - x['n'] * (x['w'] / 2 + 6.5), x['p'] + x['n'] * (x['w'] / 2 + 6.5)]).buffer(1.9, cap_style='flat'))
    E = []; near_hard = hard
    for o in c.lB.near(q):
        for x, y, nx, ny in o['doors']:
            if o['kind'] in ('service',): continue
            ray = LineString([(x, y), (x + nx * 34, y + ny * 34)]); hit = ray.intersection(near_hard)
            if hit.is_empty: E.append(LineString([(x, y), (x + nx * 3, y + ny * 3)]).buffer(1.3, cap_style='flat')); continue
            d = Point(x, y).distance(hit); E.append(LineString([(x, y), (x + nx * (d + .3), y + ny * (d + .3))]).buffer(1.2 if o['kind'] == 'flats' else 1.8, cap_style='flat'))
    S = U([band, F] + E + ([cut(U(X), U([sub(U(outer), hard).buffer(3), F.buffer(2)]))] if X else []))
    S = sub(S, U([hard, ring, BU])); S = tidy(S, .8, .12)
    if not S.is_empty:                                         # scraps of lawn shut in between the pavements and the kerb are paved over
        z = S.buffer(4, quad_segs=2); rest = sub(z, U([hard, ring, S, BU, track])); add = [p for p in getattr(rest, 'geoms', [rest]) if p.area < 10 and p.distance(z.boundary) > .02]
        if add: S = tidy(sub(U([S] + add), U([hard, ring, BU])), .8)
    rail = [w for w in W if w.kind == 'rail' and not w.bridge]; tram = [w for w in W if w.kind == 'tram']
    T = U([buf(w, 2.4) for w in rail] + [buf(w, 1.75) for w in tram]); T = T.buffer(1.1, quad_segs=2).buffer(-1.1, quad_segs=2) if not T.is_empty else T; T = tidy(sub(T, U([hard, ring, S])), 1)
    top = U([hard, ring, S, T]); plaza = tidy(sub(U([p.intersection(q) for p, t, i in c.plaza.near(q) if t['highway'] != 'service'] + [p.intersection(q) for p, t, i in c.platform.near(q)] + [o['poly'].buffer(YARD[o['id']], quad_segs=3).intersection(q) for o in c.lB.near(q.buffer(10)) if o['id'] in YARD]), top)); top = U([top, plaza])
    P = tidy(sub(P, top), .8); top = U([top, P])
    big = [o['poly'] for o in c.lB.near(q) if o['kind'] not in ('house', 'cottage', 'shed', 'garage', 'canopy', 'industrial')]
    BL = tidy(sub(sub(U(big).buffer(.95, join_style='mitre', mitre_limit=2), U(big)), top), .3) if big else EMPTY; top = U([top, BL])
    pitch = tidy(sub(U([p.intersection(q) for p, t, i in c.pitch.near(q)]), U([top, BU])), 4); top = U([top, pitch]); play = tidy(sub(U([p.intersection(q) for p, t, i in c.play.near(q) if p.area < 3000]), U([top, BU])), 4)
    L['poly'] = {ASPH: A, GRAVEL: Gv, DIRT: D, KERB: tidy(ring, .02, .02), WALK: S, BALLAST: T, PLAZA: plaza, PATH: P, CONCRETE: BL, PITCH: pitch, SAND: play}
    L['kerbed'] = K; L['soft'] = U([Gv, D, sub(A, urban.buffer(.5)) if not urban.is_empty else A]); L['roads'] = roads; L['path'] = [w for w in foot if w.surface == 'dirt']; L['rail'] = rail; L['tram'] = tram; L['hard'] = hard; L['BU'] = BU; L['urban'] = urban
    return L


def crossings(c, q):
    """marked pedestrian crossings: point, street direction, width"""
    out = []
    for i, x, y, t in c.P[('highway', 'crossing')] + c.P[('highway', 'traffic_signals')]:
        p = Point(x, y)
        if not q.contains(p) or t.get('crossing') == 'unmarked': continue
        if any(np.hypot(*(l['p'] - [x, y])) < 15 for l in c.light_cross): continue
        near = [w for w in c.lW.near(p, 1.5) if w.kind == 'road' and not w.bridge and w.surface == 'asphalt']
        if not near: continue
        w = max(near, key=lambda w: w.rank)
        if t.get('highway') == 'traffic_signals': continue      # zebras at the lights are placed per approach (see lights.py)
        if any(np.hypot(*(o['p'] - [x, y])) < 5.5 for o in out): continue
        d = w.line.project(p); a, b = w.line.interpolate(max(d - 2, 0)), w.line.interpolate(min(d + 2, w.line.length)); v = np.array([b.x - a.x, b.y - a.y]); v /= np.hypot(*v) + 1e-9
        n = np.array([-v[1], v[0]]); o = np.array([x, y]); full = unary_union([k.line.intersection(p.buffer(30)).buffer(k.width / 2) for k in near + [k for k in c.lW.near(p, 6) if k.kind == 'road' and k.name == w.name and not k.bridge]])
        l = LineString([o - n * 16, o + n * 16]).intersection(full); l = min(getattr(l, 'geoms', [l]), key=lambda g: g.distance(p)); e = np.array(l.coords)      # whole carriageway, also where a street is drawn as two lines
        if len(e) > 1: out.append(dict(id=i, p=e.mean(0), v=v, n=n, w=float(np.hypot(*(e[-1] - e[0]))), way=w, signal=False))
    for x in c.light_cross:
        if q.contains(Point(x['p'])): out.append(x)
    return out


class Offset:
    """height of each surface above the road level"""
    def __init__(s, L):
        s.K = L['kerbed']; s.soft = L['soft']; s.X = L['cross']; shapely.prepare(s.K); shapely.prepare(s.soft); s.rails = U([w.line.buffer(.1) for w in L['rail'] + L['tram']]); shapely.prepare(s.rails)

    def raise_(s, xy):
        """0..1: how much of the kerb height applies here"""
        n = len(xy)
        if s.K.is_empty or not n: return np.zeros(n)
        P = shapely.points(xy); dk = shapely.distance(P, s.K); f = np.clip(1 - (dk - 14) / 14, 0, 1); f = f * f * (3 - 2 * f)
        if not s.soft.is_empty: f = f * np.clip((shapely.distance(P, s.soft) - .1) / 2.6, 0, 1)
        if not s.rails.is_empty: f = f * np.clip((shapely.distance(P, s.rails) - 1.6) / 2, 0, 1)
        for x in s.X:
            d = np.abs((xy - x['p']) @ x['v']); a = np.abs((xy - x['p']) @ x['n']); k = a < x['w'] / 2 + 1.2; f = np.where(k, f * np.clip((d - 1.7) / 1.3, .14, 1), f)
        return f

    def at(s, lab, xy, f=None):
        if lab in (ASPH, GRAVEL, DIRT): return np.zeros(len(xy))
        f = s.raise_(xy) if f is None else f
        if lab in (KERB, WALK, GROUND, CONCRETE, PLAZA, PATH, SAND): return KH * f + (.02 if lab in (CONCRETE,) else 0)
        if lab == PITCH: return KH * f
        if lab == BALLAST: return KH * f * .5 - .17
        return KH * f


def refine_points(c, b, road_near):
    """grid points of the lawns: 20 m where the ground is even, down to 5 m on slopes and banks"""
    pts = []; x0, y0, x1, y1 = b.bounds
    def cells(xs, ys, h):
        X, Y = np.meshgrid(xs, ys); X, Y = X.ravel(), Y.ravel(); z = lambda dx, dy: c.z(X + dx * h, Y + dy * h)
        zc = (z(0, 0) + z(1, 0) + z(0, 1) + z(1, 1)) / 4; e = np.zeros(len(X))
        for dx in (.25, .5, .75):
            for dy in (.25, .5, .75):
                bi = z(0, 0) * (1 - dx) * (1 - dy) + z(1, 0) * dx * (1 - dy) + z(0, 1) * (1 - dx) * dy + z(1, 1) * dx * dy; e = np.maximum(e, np.abs(z(dx, dy) - bi))
        return X, Y, e
    X, Y, e = cells(np.arange(x0, x1, 20.), np.arange(y0, y1, 20.), 20.); pts.append(np.c_[X, Y])
    for h, tol in ((10., .16), (5., .24)):
        k = e > tol
        if not k.any(): break
        X, Y = X[k], Y[k]; new = np.concatenate([np.c_[X + dx * h, Y + dy * h] for dx in (0, 1, 2) for dy in (0, 1, 2)]); pts.append(new)
        X = np.concatenate([X + dx * h for dx in (0, 1) for dy in (0, 1)]); Y = np.concatenate([Y + dy * h for dx in (0, 1) for dy in (0, 1)]); z = lambda dx, dy: c.z(X + dx * h, Y + dy * h); e = np.zeros(len(X))
        for dx in (.25, .5, .75):
            for dy in (.25, .5, .75):
                bi = z(0, 0) * (1 - dx) * (1 - dy) + z(1, 0) * dx * (1 - dy) + z(0, 1) * (1 - dx) * dy + z(1, 1) * dx * dy; e = np.maximum(e, np.abs(z(dx, dy) - bi))
    p = np.unique(np.round(np.concatenate(pts), 2), axis=0); return p[(p[:, 0] > x0 + .5) & (p[:, 0] < x1 - .5) & (p[:, 1] > y0 + .5) & (p[:, 1] < y1 - .5)]


def triangulate(c, cx, cy, L=None):
    """returns dict: xy (n,2), z, tris (m,3), label (m,), offset object and layers"""
    b = cbox(cx, cy); q = b.buffer(M, join_style='mitre'); L = L or layers(c, q); inb = {k: cut(p, b) for k, p in L['poly'].items()}
    lines = [b.exterior] + [p.boundary for p in inb.values() if not p.is_empty]
    R = L['poly']; unp = U([R[GRAVEL], R[DIRT]]); L['firm'] = firm = closed(U([R[k] for k in range(12) if k in R and k != PITCH]))
    mouth = lambda own, w: firm.buffer(-w).intersection(own.buffer(.3)); lane = mouth(unp, .7); trail = mouth(R[PATH], .3)
    for w in L['roads']:                                      # the street axis keeps the crown and the soft edges of unpaved lanes, which run right up to the asphalt
        g = w.line.intersection(b).simplify(.05); dom = R[ASPH].buffer(-.7) if w.surface == 'asphalt' else lane
        if not g.is_empty and not dom.is_empty: lines.append(cut_lines(g, dom))
    for w in L['path']:
        g = w.line.intersection(b).simplify(.05)
        if not g.is_empty and not trail.is_empty: lines.append(cut_lines(g, trail))
    if not R[SAND].is_empty: lines.append(cut_lines(R[SAND].buffer(-1).boundary, b))
    for w in L['rail'] + L['tram']:
        g = w.line.intersection(b)
        if not g.is_empty and not R[BALLAST].is_empty: lines.append(g.intersection(R[BALLAST].buffer(-.6)))
    ks = U([R[KERB], R[WALK]])
    if not ks.is_empty:                                       # breaks for lowered kerbs
        cuts = [LineString([x['p'] + x['v'] * d + x['n'] * s * (x['w'] / 2 - .4), x['p'] + x['v'] * d + x['n'] * s * (x['w'] / 2 + 1.1)]) for x in L['cross'] for d in (-3, -1.7, 1.7, 3) for s in (-1, 1)]
        if cuts: lines.append(cut_lines(unary_union(cuts), R[KERB].intersection(b)))
        if not L['soft'].is_empty: lines.append(cut_lines(L['soft'].buffer(2.7).boundary, R[KERB].intersection(b)))
    lw = shapely.union_all(np.array([g for g in lines if not g.is_empty]), grid_size=G); lw = shapely.segmentize(lw, 7.0) if True else lw
    # border points at round positions weld the neighbours together
    x0, y0, x1, y1 = b.bounds; s = np.arange(0, CHUNK + 1, 10.); brd = np.concatenate([np.c_[x0 + s, np.full(51, y0)], np.c_[x0 + s, np.full(51, y1)], np.c_[np.full(51, x0), y0 + s], np.c_[np.full(51, x1), y0 + s]])
    seg = []
    for g in getattr(lw, 'geoms', [lw]):
        if g.geom_type != 'LineString': continue
        co = np.array(g.coords); seg.append(np.stack([co[:-1], co[1:]], 1))
    seg = np.concatenate(seg); seg = split_border(seg, brd, (x0, y0, x1, y1)); I = np.round(seg * 100).astype(np.int64); I = I[(I[:, 0] != I[:, 1]).any(1)]
    V, inv_ = np.unique(I.reshape(-1, 2), axis=0, return_inverse=True); S = np.unique(np.sort(inv_.reshape(-1, 2), 1), axis=0); S = S[S[:, 0] != S[:, 1]]
    P = V / 100.0; st = STRtree(shapely.linestrings(P[S]))
    X = [refine_points(c, b, None)]
    for w in L['rail'][:0]: pass
    X = np.concatenate(X); hit = np.zeros(len(X), bool); hit[np.unique(st.query(shapely.points(X), predicate='dwithin', distance=1.6)[0])] = True; X = X[~hit]
    try: r = tri.triangulate(dict(vertices=np.concatenate([P, X]), segments=S), 'p')
    except RuntimeError:                                      # rounding made two lines cross: node them once more on the same grid
        g = shapely.union_all(shapely.linestrings(P[S]), grid_size=.01); q = np.array([k for l in g.geoms for k in zip(l.coords[:-1], l.coords[1:])])
        V, inv_ = np.unique(np.round(q * 100).astype(np.int64).reshape(-1, 2), axis=0, return_inverse=True); S = np.unique(np.sort(inv_.reshape(-1, 2), 1), axis=0); S = S[S[:, 0] != S[:, 1]]; P = V / 100.; r = tri.triangulate(dict(vertices=np.concatenate([P, X]), segments=S), 'p')
    xy, T = r['vertices'], r['triangles']
    a, b_, c_ = xy[T[:, 0]], xy[T[:, 1]], xy[T[:, 2]]; ar = ((b_ - a)[:, 0] * (c_ - a)[:, 1] - (b_ - a)[:, 1] * (c_ - a)[:, 0]) / 2; T[ar < 0] = T[ar < 0][:, ::-1]; T = T[np.abs(ar) > 1e-5]
    m = xy[T].mean(1); lab = np.full(len(T), GROUND, np.int8); un = np.ones(len(T), bool)
    for k in (ASPH, GRAVEL, DIRT, KERB, WALK, BALLAST, PLAZA, PATH, CONCRETE, PITCH, SAND):
        g = inb[k]
        if g.is_empty: continue
        shapely.prepare(g); h = un & shapely.contains_xy(g, m[:, 0], m[:, 1]); lab[h] = k; un &= ~h
    return dict(xy=xy, z=c.z(xy[:, 0], xy[:, 1]), T=T, lab=lab, off=Offset(L), L=L, b=b)


def cut_lines(l, g):
    r = l.intersection(g); return r if r.geom_type in ('LineString', 'MultiLineString') else unary_union([p for p in getattr(r, 'geoms', []) if p.geom_type in ('LineString', 'MultiLineString')] or [LineString()])


def split_border(seg, brd, bb):
    x0, y0, x1, y1 = bb; out = []; on = np.zeros(len(seg), bool)
    for ax, v, o in ((0, x0, 1), (0, x1, 1), (1, y0, 0), (1, y1, 0)):
        k = (np.abs(seg[:, 0, ax] - v) < .005) & (np.abs(seg[:, 1, ax] - v) < .005) & ~on; on |= k; B = np.unique(brd[np.abs(brd[:, ax] - v) < .005][:, o])
        for s in seg[k]:
            a, b = s[0, o], s[1, o]; lo, hi = min(a, b), max(a, b); m = B[(B > lo + .3) & (B < hi - .3)]; t = np.r_[lo, m, hi]; p = np.zeros((len(t), 2)); p[:, ax] = v; p[:, o] = t; out.append(np.stack([p[:-1], p[1:]], 1))
    return np.concatenate([seg[~on]] + out)


if __name__ == '__main__':
    import sys, time
    c = City(); t = time.time(); cx, cy = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (-6, 3)
    r = triangulate(c, cx, cy); print('chunk', cx, cy, 'verts', len(r['xy']), 'tris', len(r['T']), np.bincount(r['lab'], minlength=12), round(time.time() - t, 2), 's')
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    col = np.array([[90, 90, 95], [170, 160, 140], [150, 120, 80], [110, 100, 100], [255, 60, 60], [205, 200, 195], [180, 150, 100], [230, 200, 170], [190, 190, 200], [200, 110, 80], [235, 220, 140], [120, 165, 90]]) / 255
    fig, ax = plt.subplots(figsize=(15, 15)); xy = r['xy']; ax.tripcolor(xy[:, 0], xy[:, 1], r['T'], facecolors=r['lab'].astype(float), cmap=matplotlib.colors.ListedColormap(col), vmin=-.5, vmax=11.5, edgecolors='k', linewidth=.12)
    for o in c.lB.near(r['b']): ax.plot(*o['poly'].exterior.xy, 'b-', lw=.8)
    z = [float(a) for a in sys.argv[3:7]] if len(sys.argv) > 6 else None; b = r['b'].bounds; ax.set_xlim(b[0], b[2]); ax.set_ylim(b[1], b[3])
    if z: ax.set_xlim(b[0] + z[0], b[0] + z[1]); ax.set_ylim(b[1] + z[2], b[1] + z[3])
    ax.set_aspect('equal'); ax.axis('off'); fig.savefig(WORK + '/ref/lay.png', dpi=95, bbox_inches='tight', pad_inches=0)
