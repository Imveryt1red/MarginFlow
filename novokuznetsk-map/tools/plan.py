"""Facade plans: which wall is an end, which faces the yard, where the entrances and balcony columns are.

The ground (paths, porches) and the building meshes both read these plans, so doors always meet their paths.
"""
import random
from shapely.strtree import STRtree
from geo import *
import conflicts

BAY = {'panel9': 3.25, 'panel5': 3.2, 'brick5': 3.1, 'stalin': 3.3, 'plaster2': 3.0}
SECTION = {'panel9': 7, 'panel5': 6, 'brick5': 6, 'stalin': 6, 'plaster2': 6}
STOREY = {'panel9': 2.8, 'panel5': 2.75, 'brick5': 2.8, 'stalin': 3.25, 'plaster2': 3.05, 'kinder': 3.2, 'school': 3.6, 'hospital': 3.3, 'public': 3.3, 'shop': 3.6, 'mall': 4.6,
          'dk': 4.2, 'dk2': 4.5, 'seminary': 3.5}
BASE = {'panel9': .9, 'panel5': .8, 'brick5': .8, 'stalin': .9, 'plaster2': .6, 'kinder': .5, 'school': .7, 'hospital': .7, 'public': .6, 'shop': .3, 'mall': .15, 'dk': 1.0, 'dk2': .8, 'seminary': 1.0}


def ring(p, eps=.35):
    """outer ring, counter-clockwise, without collinear points and tiny jogs; returns an open Nx2 array"""
    q = p.simplify(eps); q = p if q.is_empty or q.geom_type != 'Polygon' or len(q.exterior.coords) < 4 else q
    c = np.array(shapely.geometry.polygon.orient(q, 1.0).exterior.coords)[:-1]
    keep = []
    for i in range(len(c)):
        a, b, d = c[i - 1], c[i], c[(i + 1) % len(c)]; u, v = b - a, d - b
        if abs(u[0] * v[1] - u[1] * v[0]) > .02 * (np.hypot(*u) * np.hypot(*v)) or u @ v < 0: keep.append(b)
    return np.array(keep) if len(keep) > 2 else c


class Edge:
    __slots__ = ('a', 'b', 'len', 'dir', 'n', 'end', 'side', 'bays', 'depth', 'party')


def edges(poly, others=()):
    """walls of the footprint; .n points outwards, .depth is how far the building reaches behind the wall, .party marks walls glued to a neighbour"""
    c = ring(poly); E = []; shapely.prepare(poly)
    for i in range(len(c)):
        a, b = c[i], c[(i + 1) % len(c)]; e = Edge(); e.a, e.b = a, b; v = b - a; e.len = float(np.hypot(*v))
        if e.len < 1e-3: continue
        e.dir = v / e.len; e.n = np.array([e.dir[1], -e.dir[0]]); m = (a + b) / 2
        ray = LineString([m - e.n * .3, m - e.n * 200]); x = ray.intersection(poly.boundary); pts = shapely.get_coordinates(x)
        e.depth = float(np.min(np.hypot(*(pts - m).T))) if len(pts) else 0.; e.end = False; e.side = 'front'; e.bays = None
        o = m + e.n * .8; e.party = any(q.contains(Point(o)) or q.distance(Point(o)) < .15 for q in others); E.append(e)
    return E


def flats(o, yard_tree, yard_lines, main_tree, main_lines, others):
    """fills o['plan'] = list of edges with bay strings; o['doors'] = [(x, y, nx, ny)]"""
    st = o['style']; rng = random.Random(o['seed'] ^ 77); E = edges(o['poly'], others); th = o['thick']; bay = BAY[st]
    for e in E: e.end = e.depth > max(1.7 * th, 17) and e.len < max(1.9 * th, 19) or e.len < 2.2
    fac = [e for e in E if not e.end and not e.party]
    if not fac: fac = [max(E, key=lambda e: e.len)]; fac[0].end = False
    # split the ring into chains between end walls and choose the chain that faces the yard
    chains, cur = [], []; start = next((i for i, e in enumerate(E) if e.end), None)
    if start is None: chains = [[e] for e in E if not e.end]
    else:
        for e in E[start:] + E[:start]:
            if e.end:
                if cur: chains.append(cur); cur = []
            else: cur.append(e)
        if cur: chains.append(cur)
    def score(ch):
        s = w = 0
        for e in ch:
            m = (e.a + e.b) / 2 + e.n * 1.0; p = Point(m); far = LineString([m, m + e.n * 45]); dy = min([p.distance(yard_lines[j].intersection(far.buffer(9))) for j in yard_tree.query(far.buffer(9), predicate='intersects')] or [60]); dm = min([p.distance(main_lines[j].intersection(far.buffer(9))) for j in main_tree.query(far.buffer(9), predicate='intersects')] or [60])
            s += e.len * (dy - .55 * dm); w += e.len
        return s / w
    long_ch = [c for c in chains if sum(e.len for e in c) > 9] or chains; best = min(long_ch, key=score) if long_ch else []
    if start is None and len(long_ch) > 1: best = min([c for c in long_ch if c[0].len > .6 * max(e.len for e in fac)], key=score)      # towers: the door is on a long side
    for e in best: e.side = 'yard'
    doors = []; sec = SECTION[st]
    for e in E:
        n = max(1, int(round(e.len / bay)))
        if e.end or e.party or e.len < 2.2:
            e.bays = '.' * n if (e.party or e.len < 5 or st in ('panel9', 'panel5', 'brick5') and rng.random() < .72) else ('.' + 'W' * (n - 2) + '.' if n > 2 else 'W' * n)
            if e.end and not e.party and st in ('panel9', 'panel5', 'brick5') and 'W' in e.bays: k = n // 2; e.bays = '.' * k + 'W' + '.' * (n - k - 1)
            continue
        ns = max(1, int(round(n / sec))) if n >= 4 else 0; b = ['W'] * n; cut = [round(i * n / max(ns, 1)) for i in range(ns + 1)] if ns else []
        for k in range(ns):
            s, t = cut[k], cut[k + 1]; m = t - s; c = s + m // 2
            if e.side == 'yard': b[c] = 'S'
            B = 'L' if st == 'panel9' else 'B'
            if st in ('panel9', 'panel5', 'brick5'):
                if e.side == 'yard':
                    if m >= 5: b[c - 1] = b[min(c + 1, t - 1)] = B
                    if m >= 7 and st == 'panel9': b[s] = B
                else:
                    if m >= 6: b[s + 1] = b[t - 2] = B
                    elif m >= 4: b[s + 1] = B
                    if m >= 7 and st == 'panel9': b[s + m // 2] = B
            elif st == 'stalin':
                if e.side == 'front' and m >= 4: b[s + m // 2] = 'B'
            elif e.side == 'front' and m >= 5 and rng.random() < .7: b[s + m // 2] = 'B'
        if e.side == 'yard' and ns == 0 and n >= 1 and e is max(best, key=lambda q: q.len): b[n // 2] = 'S'
        e.bays = ''.join(b); w = e.len / n
        for i, ch in enumerate(e.bays):
            if ch == 'S': q = e.a + e.dir * (i + .5) * w; doors.append((float(q[0]), float(q[1]), float(e.n[0]), float(e.n[1])))
    if not doors:
        e = max(best or fac, key=lambda q: q.len); n = len(e.bays); k = n // 2; e.bays = e.bays[:k] + 'S' + e.bays[k + 1:]; q = e.a + e.dir * (k + .5) * e.len / n; doors.append((float(q[0]), float(q[1]), float(e.n[0]), float(e.n[1]))); e.side = 'yard'
    o['plan'], o['doors'] = E, doors


def public(o, road_tree, road_lines, others):
    """schools, shops, offices: windows all round, one main door on the side of the nearest road"""
    E = edges(o['poly'], others); rng = random.Random(o['seed'] ^ 78); best = None
    for e in E:
        n = max(1, int(round(e.len / 3.2))); e.bays = '.' * n if e.party or e.len < 2.4 else 'W' * n
        if e.party or e.len < 4: continue
        m = (e.a + e.b) / 2 + e.n * .8; far = LineString([m, m + e.n * 70]).buffer(6); d = min([Point(m).distance(road_lines[j].intersection(far)) for j in road_tree.query(far, predicate='intersects')] or [80]); s = d - min(e.len, 40) * .7
        if best is None or s < best[0]: best = (s, e)
    e = best[1] if best else max(E, key=lambda q: q.len); n = len(e.bays); k = n // 2; e.bays = e.bays[:k] + 'D' + e.bays[k + 1:]; e.side = 'yard'; q = e.a + e.dir * (k + .5) * e.len / n
    o['plan'], o['doors'] = E, [(float(q[0]), float(q[1]), float(e.n[0]), float(e.n[1]))]


def make(B, W):
    yard = [w.line for w in W if w.kind == 'road' and w.cls in ('service', 'living_street')]; main = [w.line for w in W if w.kind == 'road' and w.cls in ('primary', 'secondary', 'tertiary', 'residential')]; allr = yard + main
    yt, mt, at = STRtree(yard), STRtree(main), STRtree(allr); T = STRtree([o['poly'] for o in B])
    for k, o in enumerate(B):
        oth = [B[j]['poly'] for j in T.query(o['poly'].buffer(1.2)) if j != k]
        if o['kind'] == 'flats': flats(o, yt, yard, mt, main, oth)
        elif o['kind'] in ('kinder', 'school', 'hospital', 'public', 'shop', 'mall', 'dk', 'dk2', 'seminary', 'service'): public(o, at, allr, oth)
        else: o['plan'] = edges(o['poly'], oth); o['doors'] = []
        conflicts.doors(o)
    return B


if __name__ == '__main__':
    import network, collections, plan
    B = pickle.load(open(BUILD + '/buildings.pkl', 'rb')); W = network.load(district().buffer(700)); fix = conflicts.clear(B, W); plan.make(B, W); pickle.dump(fix, open(BUILD + '/fixes.pkl', 'wb'))
    pickle.dump(B, open(BUILD + '/plans.pkl', 'wb')); F = [o for o in B if o['kind'] == 'flats']
    print('flats', len(F), 'doors', collections.Counter(len(o['doors']) for o in F)); print('ends per block', collections.Counter(sum(e.end for e in o['plan']) for o in F))
    for o in F[:6]: print(o['style'], o['floors'], round(o['L']), round(o['W']), [(e.side[0] + ('E' if e.end else 'P' if e.party else ''), e.bays) for e in o['plan']])
