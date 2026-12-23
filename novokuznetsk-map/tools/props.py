"""Things standing along the streets and in the yards: lamps, poles, wires, signs, stops, fences, parked cars, trees."""
import random
from scipy import ndimage as ni
from scipy.spatial import cKDTree
from roads import *
from houses import SIGN, sign
from models import SPECIES
import houses

GATE = 6                                         # kind of a yard gate among the fence panels, see yards.py
TREE_H = dict(birch=14, poplar=18, maple=9, apple=4.6, pine=17, spruce=15, shrub=2.4); TREE_R = dict(birch=2.6, poplar=3.5, maple=3.7, apple=2.1, pine=3.3, spruce=3.1, shrub=1.5); CELLS = 4; CW = CHUNK / CELLS
# how far from the player each thing is still drawn, metres; the size of its group is added in multis()
FAR = dict(lamp=300, woodpole=300, trampole=300, shelter_a=300, shelter_b=300, bench=70, dump=130, playground=170, greenhouse=230, bed=130, barrier=220, wires=200, lines=1500, tower=1500, signs=230, sign=170, car=190, fence=330)
CAR = [(4.25, 1.72, 1.43)] * 2 + [(4.15, 1.74, 1.52)] * 2 + [(4.45, 1.86, 1.74)] * 2 + [(5.5, 2., 2.2), (4.25, 1.72, 1.43)]      # length, width, height of car0 to car7


class Props:
    def __init__(s, c, r, tin):
        s.c, s.r, s.tin, s.b = c, r, tin, r['b'].bounds; s.I = collections.defaultdict(list); s.lights = []; s.posts = []; s.wire = Mesh(); s.solid = Mesh(); s.sign = Mesh(); s.fence = Mesh(); s.lab = None

    def inside(s, x, y): return s.b[0] <= x < s.b[2] and s.b[1] <= y < s.b[3]

    def label(s, P):
        """ground label under points, -1 outside"""
        P = np.asarray(P, float).reshape(-1, 2); out = np.full(len(P), -1); i, j = s.tin.t.query(shapely.points(P), predicate='intersects'); _, f = np.unique(i, return_index=True); out[i[f]] = s.r['lab'][j[f]]; return out

    def put(s, name, x, y, d=None, yaw=None, sc=1., z=None):
        if not s.inside(x, y): return False
        z = float(s.tin.at([[x, y]], s.c)[0]) if z is None else z; yaw = float(np.arctan2(-d[0], d[1])) if d is not None else yaw or 0.; s.I[name].append((x, y, z, yaw, sc, sc)); return z


def fits(c, h, d, l=4.4, w=1.9):
    """a parked car may stand on the edge of a lane as long as another car gets past"""
    n = np.array([-d[1], d[0]]); q = Polygon([h + d * i * l / 2 + n * j * w / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return not any(o.kind in ('road', 'tram', 'rail') and o.line.distance(q) < (max(o.width / 2 - (.5 if o.width < 6.4 else 1.95), 1.) if o.kind == 'road' else 2.2) for o in c.lW.near(q, 6))


def free(p, s, bad=(ASPH, GRAVEL, DIRT, BALLAST, KERB, CONCRETE, PLAZA)): return s.label([p])[0] not in bad and not s.c.lB.near(Point(p), .8)


def catenary(M, a, b, sag, r=.012, n=8, col=(40, 42, 44)): t = np.linspace(0, 1, n + 1)[:, None]; P = np.asarray(a) * (1 - t) + np.asarray(b) * t; P[:, 2] -= sag * 4 * (t * (1 - t))[:, 0]; M.tube(P, r, (*col, r * 1000), 3)


def gates(s, m):
    """middles and directions of the yard gates in the chunk and m metres around it"""
    F = s.c.yards[0]; F = F[F[:, 4] == GATE]; p = np.c_[F[:, 0] + F[:, 2], F[:, 1] + F[:, 3]] / 2; k = (p[:, 0] > s.b[0] - m) & (p[:, 0] < s.b[2] + m) & (p[:, 1] > s.b[1] - m) & (p[:, 1] < s.b[3] + m); d = F[k, 2:4] - F[k, :2]
    return p[k].astype(float), (d / (np.hypot(*d.T)[:, None] + 1e-9)).astype(float)


def corners(s):
    """wedges between the carriageways that meet at a junction, where cars cut the turn: no poles and trees here"""
    if not hasattr(s, '_corner'):
        L = []
        for n, p, wd, ws in s.c.lJ.near(box(*s.b).buffer(70)):
            p = Point(p); near = p.buffer(34); R = unary_union([w.line.intersection(near).buffer(w.width / 2) for w in ws]); g = R.buffer(9, quad_segs=5).buffer(-9, quad_segs=5).difference(R).buffer(-.1).buffer(1.)
            if not g.is_empty: L.append(g.intersection(p.buffer(14 + wd / 2)))
        s._corner = unary_union(L) if L else Polygon(); shapely.prepare(s._corner)
    return s._corner


def street_poles(s):
    """lamp posts along lit streets, timber poles with wires along the private ones"""
    c = s.c; A = unary_union([s.r['L']['poly'][k] for k in (ASPH, GRAVEL)]); shapely.prepare(A); q = box(*s.b).buffer(60); gt = np.concatenate([gates(s, 60)[0], np.array([(x + nx * d, y + ny * d) for x, y, nx, ny, d, o in walkways(c) if q.contains(Point(x, y))]).reshape(-1, 2)])      # yard gates and the walkways of the entrances
    for w in c.lW.near(q):
        if w.kind != 'road' or w.bridge or w.tunnel or w.line.length < 24 or w.surface == 'dirt' and w.cls in ('track',): continue
        T = w.line.length; urb = c.urban.contains(w.line.interpolate(T / 2)); lit = w.surface == 'asphalt' and ((w.rank >= 4 and (urb or len(c.lB.near(w.line.interpolate(T / 2), 90)) > 1)) or urb and w.cls in ('residential', 'unclassified', 'service', 'living_street') and T > 40); priv = not lit and not urb and w.cls in ('residential', 'unclassified', 'living_street') and len(c.lB.near(w.line.interpolate(T / 2), 60)) > 1
        if not (lit or priv): continue
        st = 34. if lit else 36.; n = max(1, int(T / st)); rng = random.Random(w.id); side = 1 if w.oneway or rng.random() < .5 else -1; prev = None; off = w.width / 2 + (.75 if w.kerb else 1.35)
        for i in range(n):
            t = (i + .5) * T / n; p = np.array(w.line.interpolate(t).coords[0]); v = np.array(w.line.interpolate(min(t + 1, T)).coords[0]) - np.array(w.line.interpolate(max(t - 1, 0)).coords[0]); v /= np.hypot(*v) + 1e-9; nn = np.array([v[1], -v[0]]) * side; g = p + nn * off; ok = None
            if not (s.b[0] - 45 < g[0] < s.b[2] + 45 and s.b[1] - 45 < g[1] < s.b[3] + 45): prev = None; continue
            for a_, e in ((a_, e) for a_ in (0, 3, -3, 5.5, -5.5, 8, -8) for e in (0, .6, 1.4, 2.4)):                   # aside along the road if a gate or an entrance is behind
                h = g + nn * e + v * a_
                if len(gt) and ((np.abs((gt - h) @ v) < 2.3) & (np.abs((gt - h) @ nn) < 6)).any(): continue
                if shapely.contains_xy(corners(s), *h) or shapely.contains_xy(A, *h) or any(o.kind in ('road', 'rail', 'tram') and not o.bridge and o.line.distance(Point(h)) < (o.width / 2 if o.kind == 'road' else 1.6) + (.35 if o.id != w.id else .2) for o in c.lW.near(Point(h), 14)) or c.lB.near(Point(h), .8) or c.parking.near(Point(h)): continue
                ok = h; break
            if ok is None: prev = None; continue
            z = float(c.z(*ok)) + (.15 if w.kerb else 0.); name = 'lamp' if lit else 'woodpole'
            if s.inside(*ok): s.put(name, *ok, d=-nn, z=z); f = 2.15 if lit else 1.05; s.lights.append((*(ok - nn * f), z + (8.9 if lit else 7.7), 1. if lit else .55)); s.posts.append((*ok, z, .13, 8.5))
            if priv and prev is not None and s.inside(*((ok + prev[0]) / 2)):
                a, b = prev[:2]; ta, tb = np.array([-b[1], b[0]]), np.array([-nn[1], nn[0]])
                for x in (-.55, -.2, .2, .55): catenary(s.wire, (*(a + ta * x), prev[2] + 8.42), (*(ok + tb * x), z + 8.42), .55)
            prev = (ok, nn, z) if priv else None


def tram(s):
    """poles and contact wire of the tram line"""
    c = s.c; T_ = [w for w in c.lW.near(box(*s.b).buffer(50)) if w.kind == 'tram']; allt = c.lW
    for w in T_:
        P, z = c.prof[w.id]; ln = LineString(P); T = ln.length; d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; H = lambda t: float(np.interp(t, d, z)) if w.bridge else float(c.z(*ln.interpolate(t).coords[0]))
        n = max(1, int(np.ceil(T / 11))); t = np.linspace(0, T, n + 1); Q = np.array([(*ln.interpolate(k).coords[0], H(k) + 5.75) for k in t]); m = (Q[:-1] + Q[1:]) / 2
        for i in range(n):
            if s.inside(*m[i][:2]): s.wire.tube(Q[i:i + 2], .011, (52, 46, 40, 11), 3)
        if w.tags.get('service') == 'yard': continue
        k = max(1, int(round(T / 33)))
        for i in range(k):
            t0 = (i + .5) * T / k; p = np.array(ln.interpolate(t0).coords[0]); v = np.array(ln.interpolate(min(t0 + 1, T)).coords[0]) - np.array(ln.interpolate(max(t0 - 1, 0)).coords[0]); v /= np.hypot(*v) + 1e-9; nr = np.array([v[1], -v[0]])
            if not s.inside(*p): continue
            other = [o for o in c.lW.near(Point(p), 6.5) if o.kind == 'tram' and o.id != w.id and abs(o.line.distance(Point(p))) > 2]; sd = 1
            if other: k2 = np.array(other[0].line.interpolate(other[0].line.project(Point(p))).coords[0]) - p; sd = -1 if k2 @ nr > 0 else 1
            far = other[0].line.distance(Point(p)) if other else 0                                        # outside of the track, else beyond the other one
            for off in (3.3, 2.6, 2.2, 1.95, 4.2, 5.2, -far - 2.2, -far - 2.8, -far - 1.95, -far - 3.6):
                h = p + nr * sd * off
                if s.label([h])[0] not in (ASPH, GRAVEL, KERB) and not c.lB.near(Point(h), .5) and not any(o.kind in ('road', 'tram', 'rail') and o.line.distance(Point(h)) < (o.width / 2 + .3 if o.kind == 'road' else 1.85) for o in c.lW.near(Point(h), 10)): break
            else: continue
            zh = float(c.z(*h)); dr = -nr * np.sign((h - p) @ nr); s.put('trampole', *h, d=dr, z=zh); s.posts.append((*h, zh, .13, 8.)); s.wire.tube([(*h, zh + 6.3), (*(p), H(t0) + 5.75)], .01, (52, 46, 40, 10), 3)


def beside(c, p, r=2.2):
    """a pylon mapped on a carriageway steps aside"""
    p = np.array(p, float)
    for w in c.lW.near(Point(p), 9):
        need = w.width / 2 + r; d = w.line.distance(Point(p))
        if w.kind != 'road' or d >= need: continue
        t = w.line.project(Point(p)); a = np.array(w.line.interpolate(t).coords[0]); v = np.array(w.line.interpolate(min(t + 1, w.line.length)).coords[0]) - np.array(w.line.interpolate(max(t - 1, 0)).coords[0]); n = p - a if d > .05 else np.array([-v[1], v[0]]); p = a + n / (np.hypot(*n) + 1e-9) * need
    return p


def power(s):
    """lattice towers with their conductors along the mapped lines"""
    c = s.c; tw = {i for i, x, y, t in c.P[('power', 'tower')]}
    if not hasattr(c, '_lines'):
        c._lines = []; c._yaw = {}
        for i, (nd, t) in c.ways.items():
            if t.get('power') != 'line': continue
            xy = np.array([beside(c, q) for q in np.c_[fwd([c.nodes[n][0] for n in nd], [c.nodes[n][1] for n in nd])]])
            for k in range(len(nd)):
                a, b = xy[max(k - 1, 0)], xy[min(k + 1, len(nd) - 1)]; d = (b - a) / (np.hypot(*(b - a)) + 1e-9); c._yaw.setdefault(nd[k], (xy[k], d))
            c._lines += [(xy[k], xy[k + 1], c._yaw[nd[k]][1], c._yaw[nd[k + 1]][1], nd[k] in tw or True) for k in range(len(nd) - 1)]
    for i, x, y, t in c.P[('power', 'tower')]:
        x, y = beside(c, (x, y))
        if s.inside(x, y): d = c._yaw.get(i, ((x, y), np.array([0, 1.])))[1]; s.put('tower', x, y, d=d, z=float(c.z(x, y))); s.posts.append((x, y, float(c.z(x, y)), 1.6, 20.))
    for a, b, da, db, _ in c._lines:
        m = (a + b) / 2; L = np.hypot(*(b - a))
        if not s.inside(*m) or L > 700: continue
        na, nb = np.array([-da[1], da[0]]), np.array([-db[1], db[0]]); za, zb = float(c.z(*a)), float(c.z(*b))
        for z, l in ((17.6, 3.6), (20.6, 4.6), (23.8, 3.4)):
            for q in (-1, 1): catenary(s.wire2, (*(a + na * q * l), za + z - 1.3), (*(b + nb * q * l), zb + z - 1.3), L * L / 11000, .035, 14, (96, 98, 100))
        catenary(s.wire2, (*a, za + 27), (*b, zb + 27), L * L / 14000, .03, 14, (96, 98, 100))


def stops(s):
    """shelters with the real stop names, yellow plates"""
    c = s.c
    for i, x, y, name, kind in c.stops:
        if not s.inside(x, y) and not box(*s.b).buffer(20).contains(Point(x, y)): continue
        p = np.array([x, y]); rd = [w for w in c.lW.near(Point(p), 32) if w.kind == 'road' and w.rank >= 3 and not w.bridge]
        if not rd: continue
        if kind == 'bus':
            w = min(rd, key=lambda w: w.line.distance(Point(p)) - w.width / 2); t = w.line.project(Point(p)); a = np.array(w.line.interpolate(t).coords[0]); v = np.array(w.line.interpolate(min(t + 1, w.line.length)).coords[0]) - np.array(w.line.interpolate(max(t - 1, 0)).coords[0]); v /= np.hypot(*v) + 1e-9; r = np.array([v[1], -v[0]]); sd = 1 if (p - a) @ r > -.5 else -1; r = r * sd; base = a + r * (w.width / 2 + 2.9); go = v * sd
        else:
            w = min((w for w in c.lW.near(Point(p), 12) if w.kind == 'tram'), key=lambda w: w.line.distance(Point(p)), default=None)
            if w is None: continue
            t = w.line.project(Point(p)); a = np.array(w.line.interpolate(t).coords[0]); v = np.array(w.line.interpolate(min(t + 1, w.line.length)).coords[0]) - np.array(w.line.interpolate(max(t - 1, 0)).coords[0]); v /= np.hypot(*v) + 1e-9; r = np.array([v[1], -v[0]]); base, go = a + r * 3.6, v
        def clear(h):                                                      # the whole shelter stands beside the rails and the carriageway
            g = LineString([h - v * 2.4, h + v * 2.4]).buffer(.95, cap_style='flat'); return not c.lB.near(g, .5) and not any(o.kind in ('road', 'tram', 'rail') and not o.bridge and o.line.distance(g) < (o.width / 2 + .35 if o.kind == 'road' else 1.45) for o in c.lW.near(g, 9))
        opt = [(r * sd, a + v * al + r * sd * (o + (w.width / 2 if kind == 'bus' else 0)), v * sd) for al in (0, -5, 5, -10, 10) for o in ((2.9, 2.0, 4.0, 5.5, 7.5) if kind == 'bus' else (3.0, 3.6, 5.2, 7.0, 9.5)) for sd in ((1,) if kind == 'bus' else (1, -1))]
        k = next((q for q in opt if clear(q[1])), None)
        if k is None: continue
        r, base, go = k
        if not s.inside(*base): continue
        z = float(c.z(*base)) + .02; s.put('shelter_a' if i % 2 else 'shelter_b', *base, d=-r, z=z); q = base - go * 4.0 - r * 1.7; s.put('stop_a' if kind == 'bus' else 'stop_t', *q, d=go); uv = c.uv.get(('t', name)); tl = np.array([r[1], -r[0]]); tl = tl if np.cross([*tl, 0], [0, 0, 1])[:2] @ -r > 0 else -tl
        if uv: houses.SIGN[0] = s.sign; sign(dict(uv=uv[:4], aspect=uv[4], glow=40), base - r * 1.28, tl, z + 2.72, 3.6, .36)
        s.boxes.append((*base, z, float(np.arctan2(tl[1], tl[0])), 4.6, 1.7, 2.5))


def signs(s):
    c = s.c; q = box(*s.b).buffer(25); L = s.r['L']
    def right(w, t, sg, off=1.0): p = np.array(w.line.interpolate(float(np.clip(t, 0, w.line.length))).coords[0]); v = np.array(w.line.interpolate(float(np.clip(t + 1, 0, w.line.length))).coords[0]) - np.array(w.line.interpolate(float(np.clip(t - 1, 0, w.line.length))).coords[0]); v = v / (np.hypot(*v) + 1e-9) * sg; return p + np.array([v[1], -v[0]]) * (w.width / 2 + off), v
    def ok(p): return not any(o.kind in ('road', 'tram', 'rail') and not o.bridge and o.line.distance(Point(p)) < (o.width / 2 if o.kind == 'road' else 1.5) + .25 for o in c.lW.near(Point(p), 9)) and not c.lB.near(Point(p), .4)
    def stand(w, t, sg, off=1.0):
        """a spot for a sign beside the carriageway, never on asphalt or gravel: further off the edge or a little earlier if need be. The chunk that holds the first choice decides"""
        if not s.inside(*right(w, t, sg, off)[0]): return None
        for u in (t, t - sg * 3, t - sg * 6, t - sg * 10):
            if not 0 < u < w.line.length: continue
            for e in (0, .5, 1.1, 1.8, 2.6):
                h, v = right(w, u, sg, off + e)
                if s.inside(*h) and ok(h) and s.label([h])[0] not in (ASPH, GRAVEL, KERB): return h, v
    for x in L['cross']:                                                   # crossing signs on both approaches
        if x.get('signal'): continue
        for sg in (1, -1):
            v = np.asarray(x['v']) * sg; r = np.array([v[1], -v[0]]); p = np.asarray(x['p']) - v * 2.6 + r * (x['w'] / 2 + .8)
            if ok(p) and s.inside(*p): s.put('sign_cross_r', *p, d=v)
    for n, p, wd, ws in c.lJ.near(q):                                      # priority signs where paved side streets join
        if any(np.hypot(p[0] - J['x'], p[1] - J['y']) < 45 for J in c.lights): continue
        top = max(ws, key=lambda o: (o.rank, o.width))
        if top.rank < 4: continue
        side = 0
        for o in ws:
            if o.rank >= top.rank or o.cls not in ('residential', 'tertiary', 'unclassified', 'secondary') or o.width < 4.5: continue
            for end in ([-1] if o.nodes[-1] == n else []) + ([1] if o.nodes[0] == n else []):
                if o.oneway and end == 1 or o.line.length < 22: continue
                t = top.width / 2 + 5; f = stand(o, o.line.length - t if end < 0 else t, 1 if end < 0 else -1); side = 1
                if f: s.put('sign_yield', *f[0], d=f[1])
        if side and top.surface == 'asphalt':
            for w in {top.id: top}.values():
                k = w.line.project(Point(p))
                for sg in (1, -1) if not w.oneway else (1,):
                    if 24 < k - sg * 22 < w.line.length - 2 or (sg < 0 and k + 22 < w.line.length):
                        f = stand(w, k - sg * 22, sg)
                        if f: s.put('sign_main', *f[0], d=f[1])
    for i, x, y, t in c.P[('railway', 'level_crossing')]:                  # level crossings
        if not q.buffer(30).contains(Point(x, y)): continue
        for w in c.lW.near(Point(x, y), 1.0):
            if w.kind != 'road': continue
            k = w.line.project(Point(x, y)); rl = [o for o in c.lW.near(Point(x, y), 9) if o.kind == 'rail']
            for sg in (1, -1):
                far = max([w.line.project(w.line.intersection(o.line)) * 0 + abs(w.line.project(o.line.interpolate(o.line.project(Point(x, y)))) - k) for o in rl] or [0]); t0 = k - sg * (6.5 + min(far, 9))
                if not 0 < t0 < w.line.length: continue
                f = stand(w, t0, sg, .9)
                if f: h, v = f; s.put('sign_andreas', *h, d=v); w.rank >= 4 and s.put('barrier', *(h + np.array([v[1], -v[0]]) * .4), d=v)
                f = stand(w, k - sg * 50, sg, .9) if 0 < k - sg * 50 < w.line.length else None
                if f: s.put('sign_rail', *f[0], d=f[1])
    for p, t, i in c.school.near(q):
        if t.get('amenity') == 'hospital': continue
        for w in c.lW.near(p, 25):
            if w.kind == 'road' and w.rank >= 2 and w.surface == 'asphalt' and w.line.length > 60:
                k = w.line.project(p.centroid)
                for sg in (1, -1) if not w.oneway else (1,):
                    f = stand(w, k - sg * 45, sg)
                    if f: s.put('sign_children', *f[0], d=f[1])
                break
    for p, t, i in c.parking.near(q):
        if p.area < 250 or not s.inside(*p.exterior.interpolate(.5).coords[0]): continue
        T = p.exterior.length                                              # beside the lot, facing away from it
        for t in np.r_[.5, np.linspace(.5, T + .5, 24) % T]:
            a, b = (np.array(p.exterior.interpolate(float(k % T)).coords[0]) for k in (t - .3, t + .3)); n = np.array([b[1] - a[1], a[0] - b[0]]) / (np.hypot(*(b - a)) + 1e-9); m = (a + b) / 2; n = -n if p.contains(Point(m + n * .3)) else n; h = m + n * .8
            if s.inside(*h) and ok(h) and s.label([h])[0] not in (ASPH, GRAVEL, KERB) and not p.contains(Point(h)): s.put('sign_parking', *h, d=-n); break


def yards(s):
    c = s.c; q = box(*s.b).buffer(20); rng = random.Random(int(s.b[0]) * 7 + int(s.b[1])); used = []
    for o in c.lB.near(q):
        if o['kind'] != 'flats': continue
        for k, (x, y, nx, ny) in enumerate(o['doors']):
            t = np.array([-ny, nx]); p = np.array([x, y]) + np.array([nx, ny]) * 2.3 + t * 2.6
            if s.inside(*p) and free(p, s): s.put('bench', *p, d=(nx, ny))
        if o['seed'] % 3 == 0:                                            # container pad near the yard road
            for w in sorted([w for w in c.lW.near(o['poly'], 26) if w.kind == 'road' and w.cls == 'service' and w.line.length > 20], key=lambda w: w.id)[:3]:
                t = w.line.length * (.3 + .4 * (o['seed'] % 7) / 7); a = np.array(w.line.interpolate(t).coords[0]); b = np.array(w.line.interpolate(min(t + 1, w.line.length)).coords[0]); v = (b - a) / (np.hypot(*(b - a)) + 1e-9); n = np.array([v[1], -v[0]]); ok = False
                for sg in (1, -1):
                    h = a + n * sg * (w.width / 2 + 2.0)
                    if all(free(h + v * dx + n * dy, s) for dx in (-2.8, 0, 2.8) for dy in (-1, 1)) and all(np.hypot(*(h - u)) > 60 for u in used):
                        if s.inside(*h): s.put('dump', *h, d=-n * sg); s.boxes.append((*h, float(c.z(*h)), float(np.arctan2(v[1], v[0])), 5.6, 2.2, 1.7))
                        used.append(h); ok = True; break
                if ok: break
    for p, t, i in c.play.near(q):
        h = np.array(p.representative_point().coords[0]) if not p.contains(p.centroid) else np.array(p.centroid.coords[0]); L_, W_, a = obb_(p)
        if s.inside(*h) and p.area > 60: s.put('playground', *h, yaw=a, sc=min(1., W_ / 9))
    # parked cars: along yard roads and on parking lots
    for w in c.lW.near(q):
        if w.kind != 'road' or w.cls not in ('service', 'living_street', 'residential') or w.surface != 'asphalt' or w.line.length < 18 or not c.urban.contains(w.line.interpolate(.5, True)) or w.bridge: continue
        r = random.Random(w.id ^ 5); t = 6.; side = r.choice((1, -1)); busy = w.cls == 'residential'          # one side only, the other half stays free to drive
        while t < w.line.length - 6:
            t += r.uniform(5.2, 19) * (2.2 if busy else 1)
            if t > w.line.length - 6: break
            a = np.array(w.line.interpolate(t).coords[0]); b = np.array(w.line.interpolate(t + .5).coords[0]); v = (b - a) / (np.hypot(*(b - a)) + 1e-9); n = np.array([v[1], -v[0]]) * side; h = a + n * (w.width / 2 - (.95 if w.width > 6.4 else -.55)); k = r.randrange(8)
            if s.inside(*h) and not any(o.id != w.id and o.kind in ('road', 'foot') and o.line.distance(Point(h)) < o.width / 2 + 2.8 for o in c.lW.near(Point(h), 9)) and not c.lB.near(Point(h), 2.6) and fits(c, h, v, CAR[k][0] + .15, CAR[k][1] + .15) and all(np.hypot(h[0] - x['p'][0], h[1] - x['p'][1]) > 9 for x in s.r['L']['cross']): s.put(f'car{k}', *h, yaw=float(np.arctan2(v[1], v[0])) + (np.pi if r.random() < .5 else 0)); s.boxes.append((*h, float(c.z(*h)), float(np.arctan2(v[1], v[0])), *CAR[k]))
    for p, t, i in c.parking.near(q):
        if p.area < 120: continue
        r = random.Random(i); L_, W_, a = obb_(p); m = np.array(p.centroid.coords[0]); u = np.array([np.cos(a), np.sin(a)]); n = np.array([-u[1], u[0]]); y = -W_ / 2 + 2.9; flip = 0; g = p.buffer(-.4); shapely.prepare(g)
        while y < W_ / 2 - 2:
            for x in np.arange(-L_ / 2 + 1.8, L_ / 2 - 1.5, 2.7):
                h = m + u * x + n * y
                if r.random() < .42 and s.inside(*h) and g.contains(LineString([h - n * 2.3, h + n * 2.3])) and fits(c, h, n, 5.65, 2.15): k = r.randrange(8); s.put(f'car{k}', *h, yaw=float(np.arctan2(n[1], n[0])) + (np.pi if r.random() < .5 else 0)); s.boxes.append((*h, float(c.z(*h)), float(np.arctan2(n[1], n[0])), *CAR[k]))
            y += 5.6 if flip % 2 else 11.8; flip += 1


def obb_(p):
    from footprints import obb
    return obb(p)


def fences(s):
    F, extra = s.c.yards; m = (F[:, 0] + F[:, 2]) / 2, (F[:, 1] + F[:, 3]) / 2; k = (m[0] >= s.b[0]) & (m[0] < s.b[2]) & (m[1] >= s.b[1]) & (m[1] < s.b[3]); f = F[k].astype(float); s.fpan = f
    if len(f):
        a, b = f[:, :2], f[:, 2:4]; za, zb = s.tin.at(a, s.c), s.tin.at(b, s.c); h = f[:, 5]; P = np.stack([np.c_[a, za - .06], np.c_[b, zb - .06], np.c_[b, zb + h], np.c_[a, za + h]], 1); t = b - a; t /= np.hypot(*t.T)[:, None] + 1e-9; N = np.c_[t[:, 1], -t[:, 0], np.zeros(len(t))]; jt = np.random.default_rng(3).uniform(.93, 1.05, (len(f), 1)); C = np.c_[np.clip(f[:, 6:9] * jt, 0, 255), f[:, 4]]
        # short leftovers show only a part of the panel
        u = np.clip(np.hypot(*(b - a).T) / 3.0, .15, 1.); U = np.stack([np.c_[np.zeros(len(f)), np.ones(len(f))], np.c_[u, np.ones(len(f))], np.c_[u, np.zeros(len(f))], np.zeros((len(f), 2))], 1); s.fence.add(P.reshape(-1, 3), np.repeat(N, 4, 0), np.repeat(C, 4, 0), U.reshape(-1, 2)); s.fz = np.c_[a, za, b, zb, h]
    for kind, x, y, an, sz, seed in extra:
        if not s.inside(x, y): continue
        if kind == 'green': s.put('greenhouse', x, y, yaw=an - np.pi / 2); continue
        if kind == 'bed': s.put(f'bed{(0, 0, 1, 1, 2)[seed % 5]}', x, y, yaw=an); continue
        r = random.Random(seed); u = np.array([np.cos(an), np.sin(an)]); v = np.array([-u[1], u[0]]); q = np.array([x, y]); cor = [q + u * i * sz[0] / 2 + v * j * sz[1] / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; poly = Polygon(cor)
        o = dict(id=-1, poly=poly, tags={}, kind='shed', floors=1, area=poly.area, L=sz[0], W=sz[1], x=x, y=y, seed=seed, color=r.choice(['weathered', 'weathered', 'brown', 'green', 'rust']), roofcol=r.choice(['slate', 'slate', 'grey', 'bitumen', 'red']), roof='shed' if kind == 'privy' or r.random() < .5 else 'gable', plan=__import__('plan').edges(poly)); houses.shed(houses.Site(s.c, o, s.solid)); s.walls.append((poly, float(s.c.z(x, y)) + 2.6))


# ------------------------------------------------------------------ trees
def noise(i, j):
    """the same random number for a grid cell in every chunk, 0..1"""
    h = (i.astype(np.uint64) * np.uint64(73856093) ^ j.astype(np.uint64) * np.uint64(19349663)) & np.uint64(0xffffffff)
    for k in (1274126177, 2654435761): h = ((h ^ (h >> np.uint64(15))) * np.uint64(k)) & np.uint64(0xffffffff)
    return ((h ^ (h >> np.uint64(16))) & np.uint64(0xffffff)).astype(np.float32) / 2 ** 24


def stems(H, U):
    """cells with a tree: the tops of the measured canopy first, then the room between them until the crowns close"""
    G = ni.gaussian_filter(H, .6); score = G * 1.5 + U * 1.2; busy = np.zeros(H.shape, bool)
    for lo, hi, r in ((13., 99., 5.8), (6.5, 13., 4.4), (2.1, 6.5, 3.4)):                                 # height of the canopy, spacing of the stems
        k = int(np.ceil(r / RES)); y, x = np.mgrid[-k:k + 1, -k:k + 1]; disc = np.hypot(x, y) * RES < r; zone = (H > lo) & (H <= hi)
        for it in range(9):
            free = zone & (ni.distance_transform_edt(~busy) * RES >= r) if busy.any() else zone
            if not free.any(): break
            q = np.where(free, score if it == 0 else U, -1.); busy |= free & (q >= ni.maximum_filter(q, footprint=disc))
    return np.nonzero(busy)


def trees(s):
    """trees stand where the measured canopy is; species follow the conifer map"""
    c = s.c
    if not hasattr(c, 'crown'): c.crown = np.load(BUILD + '/crown2.npy', mmap_mode='r')
    x0, y0, x1, y1 = s.b; m = 12; j0, j1 = int((x0 - X0) / RES) - m, int((x1 - X0) / RES) + m; i0, i1 = int((Y1 - y1) / RES) - m, int((Y1 - y0) / RES) + m; ii, jj = np.clip(np.arange(i0, i1), 0, c.crown.shape[0] - 1), np.clip(np.arange(j0, j1), 0, c.crown.shape[1] - 1)
    H = np.nan_to_num(np.array(c.crown[ii[0]:ii[-1] + 1, jj[0]:jj[-1] + 1], np.float32)); I, J = np.meshgrid(np.arange(ii[0], ii[-1] + 1), np.arange(jj[0], jj[-1] + 1), indexing='ij'); rs = np.random.default_rng(abs(int(x0) * 31 + int(y0))); deep = ni.distance_transform_edt(ni.binary_closing(H > 3, iterations=2)) * RES; a, b = stems(H, noise(I, J)); top = ni.maximum_filter(H, 3)
    x = X0 + (b + jj[0]) * RES + (noise(I[a, b] + 7, J[a, b]) - .5) * 1.8; y = Y1 - (a + ii[0]) * RES + (noise(I[a, b], J[a, b] + 7) - .5) * 1.8; h = (H[a, b] + top[a, b]) / 2; dp = deep[a, b]; k = (x >= x0) & (x < x1) & (y >= y0) & (y < y1); x, y, h, dp = x[k], y[k], h[k], dp[k]
    if not len(x): return
    W = [w for w in c.lW.near(box(*s.b).buffer(270)) if w.kind != 'foot']; dr = dist_to(np.c_[x, y], unary_union([w.line for w in W])) if W else np.full(len(x), 999.)
    # woods far from any road and the inside of a wood are thinned out, with wider crowns
    keep = np.interp(dr, (30, 60, 130, 260), (1., .55, .24, .12)) * np.where(dr < 30, 1., np.interp(dp, (9, 16, 30), (1., .7, .45))); ok = rs.random(len(x)) < keep
    lab = s.label(np.c_[x, y]); ok &= ~np.isin(lab, (ASPH, GRAVEL, DIRT, BALLAST, KERB, WALK, PLAZA, CONCRETE, PITCH, PATH)) & (dr >= 2.) & ~shapely.contains_xy(corners(s), x, y)
    if s.posts: ok &= cKDTree(np.array([q[:2] for q in s.posts], float)).query(np.c_[x, y])[0] > 1.6                      # not into a pole or a sign
    for u in ([o['poly'].buffer(1.3) for o in c.lB.near(box(*s.b))], [w.line.buffer(w.width / 2 + .9 if w.kind == 'road' else 3.) for w in W if w.line.distance(box(*s.b)) < 12]):
        if u: u = unary_union(u); shapely.prepare(u); ok &= ~shapely.contains_xy(u, x, y)
    # not through parked cars, shelters, sheds, greenhouses and vegetable beds
    for px, py, an, l, w in [(q[1], q[2], q[3], q[4][0], q[4][1]) for q in c.yards[1] if x0 - 6 < q[1] < x1 + 6 and y0 - 6 < q[2] < y1 + 6] + [(q[0], q[1], q[3], q[4], q[5]) for q in s.boxes]:
        u, v = (x - px) * np.cos(an) + (y - py) * np.sin(an), (y - py) * np.cos(an) - (x - px) * np.sin(an); ok &= (np.abs(u) > l / 2 + .7) | (np.abs(v) > w / 2 + .7)
    for p, d in zip(*gates(s, 6)): u, v = (x - p[0]) * d[0] + (y - p[1]) * d[1], (y - p[1]) * d[0] - (x - p[0]) * d[1]; ok &= (np.abs(u) > 2.) | (np.abs(v) > 5)
    x, y, h, dp, keep = x[ok], y[ok], h[ok], dp[ok], keep[ok]; P = np.c_[x, y]
    if not len(x): return
    z = s.tin.at(P, c); con = tint(c, P)['conifer']; urb = shapely.contains_xy(c.urban, x, y); wood = dp > 8; q = rs.random(len(x)); sp = np.zeros(len(x), int); idx = {k: i for i, k in enumerate(SPECIES)}
    pick = lambda tab: np.searchsorted(np.cumsum([w for _, w in tab]) / sum(w for _, w in tab), q, side='right').clip(0, len(tab) - 1); arr = lambda tab: np.array([idx[k] for k, _ in tab])
    def use(mask, tab): sp[mask] = arr(tab)[pick(tab)][mask]
    use(np.ones(len(x), bool), [('birch', 5), ('poplar', 3), ('maple', 2.2)]); use(wood, [('birch', 5.5), ('poplar', 3.6), ('maple', .8), ('spruce', .6)]); use(wood & (con > .35), [('spruce', 5), ('pine', 3), ('birch', 2)]); use(wood & (con > .65), [('pine', 5), ('spruce', 4), ('birch', .6)]); use(urb, [('poplar', 4), ('birch', 2.6), ('maple', 2.4), ('spruce', .5), ('apple', .6)]); low = h < 5.2; use(low, [('maple', 3), ('apple', 4), ('birch', 1.4), ('shrub', 1.6), ('spruce', .4)]); use(h < 2.8, [('shrub', 7), ('apple', 2)])
    HM = np.array([TREE_H[k] for k in SPECIES]); RM = np.array([TREE_R[k] for k in SPECIES]); sc = np.clip(h / HM[sp], .42, 1.65); wd = sc * rs.uniform(.9, 1.22, len(sc)) * np.interp(keep, (.05, .12, .3, .6, 1.), (1.8, 1.6, 1.4, 1.2, 1.)) * np.where(wood, 1.08, 1.); yaw = rs.integers(0, 64, len(sc)) / 64 * 2 * np.pi
    bush = np.nonzero(np.isin(sp, (idx['shrub'], idx['apple'])))[0]; near = unary_union([w.line.buffer(w.width / 2) for w in W if w.kind == 'road' and w.line.distance(box(*s.b)) < 9]) if W else Polygon()
    if len(bush) and not near.is_empty: k = np.ones(len(x), bool); k[bush] = shapely.distance(near, shapely.points(P[bush])) > RM[sp[bush]] * wd[bush] * .8; x, y, z, h, dp, sp, sc, wd, yaw = (q[k] for q in (x, y, z, h, dp, sp, sc, wd, yaw))      # low crowns do not hang over the road
    s.T = dict(x=x, y=y, z=z - .12, sp=sp, sc=sc, wd=wd, yaw=yaw, size=np.maximum(HM, 2 * RM)[sp] * 1.06)
    for i in np.nonzero((h > 4.5) & (dp < 30))[0]: s.posts.append((x[i], y[i], z[i], .10 + .012 * h[i], 5.))


def buffer(x, y, z, yaw, wd, sc, o, custom=None, up=None):
    """MultiMesh buffer: rows of the basis with the origin, in Godot axes; up = terrain normals to lie on a slope"""
    c, s_ = np.round(np.cos(yaw) * wd * 128) / 128, np.round(np.sin(yaw) * wd * 128) / 128; n = len(x); B = np.zeros((n, 12 if custom is None else 16), np.float32); q = lambda v, k: np.round(v * k) / k
    B[:, 0] = c; B[:, 2] = s_; B[:, 3] = q(x - o[0], 32); B[:, 5] = q(sc, 64); B[:, 7] = q(z, 32); B[:, 8] = -s_; B[:, 10] = c; B[:, 11] = q(-(y + 0) + o[1], 32)
    if custom is not None: B[:, 12] = custom
    if up is not None:
        N = np.c_[up[:, 0], up[:, 2], -up[:, 1]]; X = np.c_[np.cos(yaw), np.zeros(n), -np.sin(yaw)]; X -= N * (X * N).sum(1, keepdims=True); X /= np.linalg.norm(X, axis=1, keepdims=True); Y = np.cross(X, N); B[:, [0, 4, 8]], B[:, [1, 5, 9]], B[:, [2, 6, 10]] = q(X, 256), q(N, 256), q(Y, 256)
    return B.ravel()


def build(c, r, tin, solid):
    s = Props(c, r, tin); s.solid = solid; s.wire2 = Mesh(); s.boxes = []; s.walls = []; s.T = None; s.fz = np.zeros((0, 7))
    street_poles(s); tram(s); power(s); stops(s); signs(s); yards(s); fences(s); trees(s); return s


def multis(s, o):
    """instance lists of the chunk. Godot measures the drawing distance to the middle of a whole group, so the reach of the group is added to it"""
    out = []; name = lambda n: 'car' if n.startswith('car') else 'bed' if n.startswith('bed') else n if not n.startswith(('sign_', 'stop_')) else 'sign'
    def group(k, a, far, near=0., model=None, shadow=True, up=None):
        p = a[:, :3]; r = float(np.linalg.norm(p - (p.min(0) + p.max(0)) / 2, axis=1).max()); out.append(dict(name=k, model=(model or k) + '.res', count=len(a), far=far + r, shadow=shadow, **({'near': near + r} if near else {}), buffer=buffer(*a.T[:6], o, up=up)))
    for k, L in s.I.items():
        a = np.array(L)
        if k == 'tower': group(k, a, float(FAR[k]), shadow=False)
        elif k.startswith('bed'):                                          # four groups per chunk, they are the heaviest small things
            g = 2.5; z = s.c.z; x, y = a[:, 0], a[:, 1]; up = np.c_[-(z(x + g, y) - z(x - g, y)) / (2 * g), -(z(x, y + g) - z(x, y - g)) / (2 * g), np.ones(len(a))]; up /= np.linalg.norm(up, axis=1, keepdims=True); q = (x > (s.b[0] + s.b[2]) / 2) * 2 + (y > (s.b[1] + s.b[3]) / 2)
            for i in np.unique(q): group(f'{k}_{i}', a[q == i], float(FAR['bed']), model=k, shadow=False, up=up[q == i])
        else: group(k, a, float(FAR[name(k)]))
    T = s.T
    if T is not None:
        cx, cy = ((T['x'] - s.b[0]) // CW).astype(int).clip(0, 3), ((s.b[3] - T['y']) // CW).astype(int).clip(0, 3); cell = cy * 4 + cx
        for k in np.unique(cell):
            m = cell == k; g = lambda n, q=m: T[n][q]; z0 = float(T['z'][m].min()); bb = np.array([s.b[0] + k % 4 * CW - o[0] - 8, z0 - 2, o[1] - s.b[3] + k // 4 * CW - 8, CW + 16, float(T['z'][m].max()) - z0 + 30, CW + 16], np.float32)      # one box for all trees of the cell: near and far models swap at the same moment
            out.append(dict(name=f'far{k}', model='impostor.res', count=int(m.sum()), near=175., far=900., shadow=False, custom=True, aabb=bb, buffer=buffer(g('x'), g('y'), g('z'), g('yaw'), g('wd') * g('size'), g('sc') * g('size'), o, g('sp').astype(float))))
            for q in np.unique(T['sp'][m]): e = m & (T['sp'] == q); out.append(dict(name=f'{SPECIES[q]}{k}', model=SPECIES[q] + '.res', count=int(e.sum()), far=175., shadow=True, aabb=bb, buffer=buffer(*(T[n][e] for n in ('x', 'y', 'z', 'yaw', 'wd', 'sc')), o)))
    return out
