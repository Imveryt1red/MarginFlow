"""Private plots, fences and small outbuildings; rows of lock-up garages where the map only says "garages".

House positions are real. Plot borders are derived from them (nearest-house cells cut by the streets), because the open map has none.
"""
import random, sys
from scipy.spatial import cKDTree, Voronoi
from shapely.ops import linemerge
from city import *
from footprints import obb
import plan

BOARDS, SHEET, PICKET, MESH, RAIL, CONCRETE, GATE, PLANKS = range(8)          # cells of textures/fence.webp
TINT = [(196, 186, 172), (178, 150, 122), (150, 164, 146), (166, 128, 104), (142, 158, 172), (206, 200, 188)]
SHEETC = [(62, 104, 74), (112, 66, 50), (128, 48, 44), (58, 88, 134), (150, 154, 156), (180, 160, 120)]


def lines(g):
    if g.is_empty: return []
    if g.geom_type in ('LineString', 'LinearRing'): return [g]
    return [l for q in getattr(g, 'geoms', []) for l in lines(q)]


def panels(ln, step):
    """cut a polyline into panels that keep its corners"""
    out = []
    for a, b in zip(*(lambda c: (c[:-1], c[1:]))(np.array(ln.coords)[:, :2])):
        l = np.hypot(*(b - a)); n = max(1, int(round(l / step)))
        if l > .25: out += [(a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]
    return out


def garages(c):
    """rows of garages in the areas that are mapped only as an outline"""
    out = []; k = 0
    for p, t, i in c.garages.items:
        own = [o for o in c.lB.near(p) if o['poly'].centroid.within(p)]
        if sum(o['area'] for o in own) > .08 * p.area or p.area < 900: continue
        roads = unary_union([w.line.buffer(w.width / 2 + 1.2) for w in c.lW.near(p) if not w.bridge] + [o['poly'].buffer(3) for o in own]); g = p.buffer(-1.5).difference(roads); L, W, a = obb(p); u = np.array([np.cos(a), np.sin(a)]); v = np.array([-u[1], u[0]]); m = np.array(p.centroid.coords[0]); rng = random.Random(i); y = -W / 2 + 6 + rng.uniform(0, 3)
        while y < W / 2 - 3:
            q = LineString([m + v * y - u * L, m + v * y + u * L]).buffer(6.0, cap_style='flat').intersection(g)
            for r in getattr(q, 'geoms', [q]):
                if r.is_empty or r.area < 90: continue
                s = np.array(r.exterior.coords) @ u; x0, x1 = s.min(), s.max(); xs = np.arange(x0, x1, 1.75); ok = [r.contains(LineString([u * x + v * (m @ v + y - 5.6), u * x + v * (m @ v + y + 5.6)])) for x in xs]; st = None
                for x, f in list(zip(xs, ok)) + [(x1, False)]:
                    if f and st is None: st = x
                    if st is not None and (not f or x - st > 52):
                        if last - st > 7:                                  # last = the last cross-section that is free of roads
                            A, B = u * (st + .3) + v * (m @ v + y), u * (last - .3) + v * (m @ v + y); poly = LineString([A, B]).buffer(5.8, cap_style='flat'); k += 1; o = dict(id=-(i * 10 + k % 10), poly=poly, tags={}, kind='garage', floors=1, area=poly.area, L=float(np.hypot(*(B - A))), W=11.6, ang=a, thick=5, long=1, lv=None, half=1., roofc=None, nb=False, x=poly.centroid.x, y=poly.centroid.y, seed=rng.randrange(1 << 30), name='', zone=None, style='garage', roof='flat', color=rng.choice(['redbrick', 'silicate', 'concrete', 'concrete']), roofcol='bitumen', proc=True); o['plan'] = plan.edges(poly); o['doors'] = []; out.append(o)
                        st = None if not f else x + 5
                    if f: last = x
            y += 11.8 + 7.2
    return out


def plots(c):
    H = [o for o in c.B if o['kind'] in ('house', 'cottage')]; P, own = [], []
    for k, o in enumerate(H): l = o['poly'].exterior; n = max(6, int(l.length / 2.5)); q = shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(0, l.length, n, endpoint=False))); P.append(q); own += [k] * n
    P = np.concatenate(P); own = np.array(own); P += np.random.default_rng(1).normal(0, .01, P.shape); T = cKDTree(P)
    lim = unary_union([o['poly'].minimum_rotated_rectangle.buffer(21 if o['kind'] == 'house' else 9, join_style='mitre') for o in H])
    block = []
    for w in c.W:
        if w.bridge or w.tunnel: continue
        d = {'rail': 6.5, 'tram': 3.5}.get(w.kind, w.width / 2 + (.5 if w.kind == 'foot' else 4.5 if w.rank >= 4 else 2.4)); block.append(w.line.buffer(d, cap_style='flat' if w.kind != 'road' else 'round', quad_segs=3))
    for o in c.B:
        if o['kind'] not in ('house', 'cottage', 'shed'): block.append(o['poly'].buffer(3.5, quad_segs=2))
    for w in walkways(c):                                                 # the ground before a shop or a surgery belongs to nobody's garden
        x, y, nx, ny, d, o = w; block.append(corridor(w) if o['kind'] == 'service' else unary_union([o['poly'], shapely.affinity.translate(o['poly'], nx * d, ny * d)]).convex_hull)
    for L in (c.parking, c.pitch, c.garages, c.cemetery, c.substation, c.plaza, c.school, c.industry): block += L.g
    block += [c.water['river'].buffer(4)] + [p.buffer(2.5) for p, z in c.water['ponds']] + [c.urban]
    roads = unary_union([b for b in block]); G = lim.difference(roads); hs = STRtree([o['poly'] for o in H]); G = [g for g in getattr(G, 'geoms', [G]) if g.area > 60 and len(hs.query(g, predicate='intersects'))]
    street = unary_union([w.line.buffer(w.width / 2 + (4.5 if w.rank >= 4 else 2.4) + .6) for w in c.W if w.kind == 'road' and not w.bridge]); shapely.prepare(street); GT = STRtree(G); near = [o['poly'].buffer(.35, join_style='mitre') for o in H]; NT = STRtree(near); polys = np.array([o['poly'] for o in H], object); out = []
    def typ(k, st): r = random.Random(H[k]['seed'] ^ (3 if st else 5)); x = r.random(); t = (SHEET if x < .34 else BOARDS if x < .60 else PLANKS if x < .72 else PICKET if x < .92 else MESH) if st else (BOARDS if x < .34 else PLANKS if x < .48 else MESH if x < .72 else PICKET); h = r.uniform(1.65, 2.0) if t in (SHEET, BOARDS, PLANKS) else 1.45 if t == MESH else 1.25; return t, h, r.choice(SHEETC if t == SHEET else TINT), r
    gates = {}
    for g in G:                                                           # street and outer fences
        for l in lines(g.simplify(.7).boundary):
            pn = panels(l, 3.0)
            if not pn: continue
            m = np.array([(a + b) / 2 for a, b in pn]); _, j = T.query(m); st = shapely.contains_xy(street, m[:, 0], m[:, 1]); d = shapely.distance(polys[own[j]], shapely.points(m))
            for i, ((a, b), k, s, e) in enumerate(zip(pn, own[j], st, d)):
                if s and np.hypot(*(b - a)) > 2.4 and (k not in gates or e < gates[k][0]): gates[k] = (e, len(out))
                t, h, col, r = typ(int(k), bool(s)); out.append([*a, *b, t, h, *col, int(k), int(s)])
    for k, (e, i) in gates.items(): r = random.Random(H[k]['seed'] ^ 9); out[i][4] = GATE; out[i][5] = max(out[i][5], 1.8); out[i][6:9] = r.choice(SHEETC)
    V = Voronoi(P); pr = V.ridge_points; a_, b_ = own[pr[:, 0]], own[pr[:, 1]]; rv = np.array([v if len(v) == 2 and -1 not in v else (-1, -1) for v in V.ridge_vertices]); m = (a_ != b_) & (rv[:, 0] >= 0); A, B = V.vertices[rv[m, 0]], V.vertices[rv[m, 1]]; l = np.hypot(*(B - A).T); mid = (A + B) / 2; ok = (l < 40) & (l > 1e-6); key = np.sort(np.c_[a_[m], b_[m]], 1); by = collections.defaultdict(list)
    for a, b, k in zip(A[ok], B[ok], key[ok]): by[tuple(k)].append(LineString([a, b]))
    Gu = unary_union(G); shapely.prepare(Gu)
    for (p, q), segs in by.items():                                        # fences between neighbours
        g = linemerge(segs) if len(segs) > 1 else segs[0]; g = g.simplify(1.0)
        if not Gu.contains(g): g = g.intersection(unary_union([G[i] for i in GT.query(g, predicate='intersects')]))
        i = NT.query(g, predicate='intersects'); g = g.difference(unary_union([near[j] for j in i])) if len(i) else g
        t, h, col, r = typ(int(p if H[p]['seed'] > H[q]['seed'] else q), False)
        for l in lines(g):
            if l.length > 1.2: out += [[*a, *b, t, h, *col, int(p), 0] for a, b in panels(l, 3.0)]
    # sheds, greenhouses and privies behind the houses
    Gs = Gu.buffer(-.8); shapely.prepare(Gs); extra = []
    for k, o in enumerate(H):
        r = random.Random(o['seed'] ^ 21); u = np.array([np.cos(o['ang']), np.sin(o['ang'])]); placed = []
        for kind, sz, pb in (('shed', (r.uniform(3.2, 6.5), r.uniform(2.6, 3.8)), .72 if o['kind'] == 'house' else .35), ('green', (6.0, 3.0), .30), ('privy', (1.3, 1.3), .25), ('bed', (6.4, 5.4), .80), ('bed', (6.4, 5.4), .45 if o['kind'] == 'house' else .25)):
            if r.random() > pb: continue
            for _ in range(14 if kind != 'bed' else 30):
                q = np.array([o['x'], o['y']]) + np.array([r.uniform(-1, 1), r.uniform(-1, 1)]) * (21 if kind != 'bed' or o['kind'] == 'house' else 12); d = u if r.random() < .5 else np.array([-u[1], u[0]]); n = np.array([-d[1], d[0]]); cor = np.array([q + d * sx * sz[0] / 2 + n * sy * sz[1] / 2 for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1), (0, 0))]); dd, j = T.query(cor)
                if dd.min() < 2.2 or not (own[j] == k).all() or not shapely.contains_xy(Gs, cor[:, 0], cor[:, 1]).all() or any(np.hypot(*(q - z)) < (7.4 if kind == 'bed' else 6.5) for z in placed) or c.school.near(Point(q)): continue
                placed.append(q); extra.append((kind, float(q[0]), float(q[1]), float(np.arctan2(d[1], d[0])), sz, o['seed'] ^ len(placed))); break
    return out, extra


def public_fences(c):
    """railings of schools, concrete walls of works, mapped fences"""
    out = []; ways = unary_union([w.line.buffer(max(w.width / 2, 1.2) + 1.2) for w in c.W if not w.bridge] + [corridor(w) for w in walkways(c)]); bl = unary_union([o['poly'].buffer(.3) for o in c.B if not o.get('proc')])
    def put(g, t, h, col):
        for l in lines(g.difference(ways).difference(bl)):
            if l.length > 2: out.extend([*a, *b, t, h, *col, -1, 0] for a, b in panels(l, 3.0))
    for p, t, i in c.school.items: put(p.buffer(-.4).simplify(.4).boundary, RAIL, 1.6, [(70, 96, 82), (86, 92, 98), (62, 84, 120)][i % 3])
    for p, t, i in c.substation.items: put(p.buffer(-.3).boundary, CONCRETE, 2.4, (222, 220, 212))
    for p, t, i in c.industry.items:
        if p.area < 1.2e6: put(p.buffer(-1.0).simplify(1.0).boundary, CONCRETE, 2.5, (218, 215, 206))
    for p, t, i in c.cemetery.items: put(p.buffer(-.6).simplify(1.).boundary, RAIL, 1.4, (96, 100, 100))
    for p, t, i in c.garages.items: put(p.buffer(-.2).simplify(1.).boundary, CONCRETE if i % 3 == 0 else BOARDS, 2.2, (214, 210, 200)) if i % 2 == 0 else None
    seen = 0
    for i, (nd, t) in c.ways.items():
        if t.get('barrier') in ('fence', 'wall') and len(nd) > 1:
            l = LineString(np.c_[fwd([c.nodes[n][0] for n in nd], [c.nodes[n][1] for n in nd])])
            if l.intersects(c.core) and not any(p.boundary.distance(l.interpolate(.5, True)) < 3 for p, _, _ in c.school.near(l, 3)): seen += 1; put(l, CONCRETE if t['barrier'] == 'wall' else RAIL, 2.2 if t['barrier'] == 'wall' else 1.6, (206, 204, 198) if t['barrier'] == 'wall' else (80, 96, 90))
    return out, seen


if __name__ == '__main__':
    import time; t = time.time(); c = City(); base = [o for o in c.B if not o.get('proc')]
    if len(base) != len(c.B): c.B = base; c.lB = Layer([o['poly'] for o in base], base)
    g = garages(c); c.B = base + g; pickle.dump(c.B, open(BUILD + '/plans.pkl', 'wb')); print('garage rows', len(g), round(time.time() - t, 1), 's'); c.lB = Layer([o['poly'] for o in c.B], c.B)
    f, e = plots(c); print('plot panels', len(f), 'outbuildings', collections.Counter(q[0] for q in e), round(time.time() - t, 1), 's'); q, n = public_fences(c); print('public panels', len(q), 'mapped fences', n, round(time.time() - t, 1), 's')
    F = np.array(f + q, np.float32); pickle.dump((F, e), open(BUILD + '/yards.pkl', 'wb'))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.collections import LineCollection
    fig, ax = plt.subplots(1, 2, figsize=(22, 11))
    for a, (x0, y0) in zip(ax, ((float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (2100, 300), (-3900, 800))):
        b = box(x0, y0, x0 + 400, y0 + 400)
        for w in c.lW.near(b):
            if w.kind == 'road': p = w.line.buffer(w.width / 2); a.fill(*np.array(p.exterior.coords).T, color='#bbb')
        for o in c.lB.near(b): a.fill(*np.array(o['poly'].exterior.coords).T, color='#c66' if not o.get('proc') else '#66c')
        m = (F[:, 0] > x0 - 5) & (F[:, 0] < x0 + 405) & (F[:, 1] > y0 - 5) & (F[:, 1] < y0 + 405); cm = plt.cm.tab10(F[m, 4].astype(int)); a.add_collection(LineCollection(F[m, :4].reshape(-1, 2, 2), colors=cm, linewidths=1.6))
        for k, x, y, an, sz, sd in e:
            if x0 < x < x0 + 400 and y0 < y < y0 + 400: a.plot(x, y, 's' if k == 'shed' else '^', color='g', ms=5)
        a.set_xlim(x0, x0 + 400); a.set_ylim(y0, y0 + 400); a.set_aspect('equal'); a.axis('off')
    fig.savefig(WORK + '/ref/yards.png', dpi=60, bbox_inches='tight', pad_inches=0)
