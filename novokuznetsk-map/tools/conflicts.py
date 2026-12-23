"""Clears the footprints off the carriageways.

The open map is exact to a metre or two; a wall half a metre inside the lane is a crash. Houses are nudged away from the road
(never more than a few metres, which is how far off the outlines are), lanes squeezed between houses become narrower, and yard roads that run under a building get an archway.
"""
import collections
from shapely import affinity
from shapely.ops import nearest_points, substring
from shapely.strtree import STRtree
from footprints import obb
from geo import *

SHIFT = 2.6
SPLIT = {149332855: 149318114}                                             # drawn as one block, on the imagery two wings with the yard road between them
NUDGE = {195122911: (3.0, .2), 585639846: (3.8, 1.2), 318341012: (0., 1.9), 1240256930: (1.6, -2.9)}     # outlines that are clearly off on the imagery
GATE = 4.2                                                                 # clear height of an archway


def corridor(w, q, half, far=1.5):
    """the straight strip a road needs inside the footprint q: mid point, axis, half length, half width"""
    x = w.line.intersection(q); c = np.concatenate([np.array(g.coords) for g in getattr(x, 'geoms', [x]) if g.geom_type == 'LineString']); a, b = c[0], c[-1]; d = (b - a) / np.hypot(*(b - a)); return dict(m=(a + b) / 2, d=d, l=float(np.hypot(*(b - a)) / 2 + far), w=half)


def strip(p, grow=0.): m, d = np.asarray(p['m']), np.asarray(p['d']); return LineString([m - d * p['l'], m + d * p['l']]).buffer(p['w'] + grow, cap_style='flat')


def shorten(q, lines):
    """cuts the end of a block that reaches into a lane, square to its long axis"""
    for cut in np.arange(0, 6.1, .5):
        for l, need in lines:
            if l.distance(q) >= need - .02 or l.intersection(q).length > 3: continue
            L_, W_, a = obb(q); u = np.array([np.cos(a), np.sin(a)]); v = np.array([-u[1], u[0]]); m = np.array(q.centroid.coords[0]); p = np.array(nearest_points(l, q)[0].coords[0]); u = u if (p - m) @ u > 0 else -u; e = max((np.array(k) - m) @ u for k in q.exterior.coords) - .5
            q = max(getattr(k := q.intersection(Polygon([m - u * 500 - v * 99, m + u * e - v * 99, m + u * e + v * 99, m - u * 500 + v * 99])), 'geoms', [k]), key=lambda g: g.area)
    return q


def clear(B, W):
    """moves and marks buildings in place; returns the corrections for the ways: {'width': {id: m}, 'end': {id: (index, (x, y))}}"""
    R = [w for w in W if w.kind == 'road' and not w.bridge]; RT = STRtree([w.line for w in R]); BT = STRtree([o['poly'] for o in B]); deg = collections.Counter(n for w in R for n in set(w.nodes)); fix = dict(width={}, end={}); log = collections.Counter(); new = []
    for o in B:
        if o['id'] in NUDGE: v = NUDGE[o['id']]; o['poly'] = affinity.translate(o['poly'], *v); o['x'] += v[0]; o['y'] += v[1]
    BT = STRtree([o['poly'] for o in B])
    for w in R:                                                            # driveways drawn right into the house
        for k in (0, -1):
            p = Point(w.xy[k])
            if deg[w.nodes[k]] > 1: continue
            for i in BT.query(p, predicate='dwithin', distance=1.):
                q = B[i]['poly']
                if B[i]['kind'] == 'canopy' or w.line.intersection(q).length < 2.5: continue
                l = w.line if k == 0 else LineString(w.line.coords[::-1]); e = l.intersection(q.boundary); e = max((l.project(g) for g in getattr(e, 'geoms', [e]) if g.geom_type == 'Point'), default=0.); s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(l.coords), axis=0).T))]
                if 0 < e + 1.2 < s[1]: fix['end'][w.id] = (k, tuple(l.interpolate(e + 1.2).coords[0]))
                elif len(s) > 2: fix['end'][w.id] = (k, tuple(np.array(l.coords)[1] + (np.array(l.coords)[0] - np.array(l.coords)[1]) * .05))
    apply(R, fix); log['cut ends'] = len(fix['end'])
    for o in list(B):
        if o['kind'] == 'canopy': continue
        P = o['poly']; o.pop('pass', None); near = [R[i] for i in RT.query(P, predicate='dwithin', distance=9)]; through = []
        for w in near:
            x = w.line.intersection(P).length
            if x > 3.5 or w.tunnel and x > 1: through.append(w)
        if o['id'] in SPLIT:                                               # two separate wings
            w = next(w for w in near if w.id == SPLIT[o['id']]); k = corridor(w, P, w.width / 2 + .9, 6); g = sorted([g for g in P.difference(strip(k)).geoms if g.area > 60], key=lambda g: -g.area); log['split'] += 1
            for i, q in enumerate(g):
                q = shorten(q, [(z.line, z.width / 2 + .35) for z in near if z is not w])
                t = o if i == 0 else dict(o, id=-o['id'] * 10 - i, seed=o['seed'] ^ 0x1234, tags={k_: v for k_, v in o['tags'].items() if k_ != 'name'}); L_, W_, a = obb(q); t.update(poly=q, L=L_, W=W_, ang=a, area=q.area, thick=2 * q.area / q.length, x=q.centroid.x, y=q.centroid.y)
                if i: new.append(t)
            continue
        for w in through: o.setdefault('pass', []).append(corridor(w, P, max(w.width, 3.6) / 2 + .45)); log['archways'] += 1
        rest = [w for w in near if w not in through]; tot = np.zeros(2); q = P
        lines = []
        for w in rest:                                                     # a driveway may end at the wall
            l = w.line; need = w.width / 2 + (.7 if w.rank >= 4 else .35)
            for k in (0, -1):
                if deg[w.nodes[k]] == 1 and Point(w.xy[k]).distance(P) < need + 1.5: l = substring(l, need + 2, l.length) if k == 0 else substring(l, 0, max(l.length - need - 2, .1))
            if l.length > .2: lines.append((l, need, w))
        if not any(l.distance(P) < need - .02 for l, need, w in lines): continue
        glued = any(B[j] is not o and B[j]['poly'].distance(P) < .3 for j in BT.query(P, predicate='dwithin', distance=.3))
        if not through and not glued:
            for it in range(6):
                mv = np.zeros(2)
                for l, need, w in lines:
                    d = l.distance(q)
                    if d > need - .02: continue
                    a, b = (np.array(g.coords[0]) for g in nearest_points(l, q)); v = b - a
                    if d < .05: t = l.project(Point(a)); u = np.array(l.interpolate(min(t + .5, l.length)).coords[0]) - np.array(l.interpolate(max(t - .5, 0)).coords[0]); v = np.array([-u[1], u[0]]); v = v if v @ (np.array(q.centroid.coords[0]) - a) > 0 else -v
                    mv += v / np.hypot(*v) * (need - d + .03)
                if np.hypot(*mv) < .02: break
                tot += mv; q = affinity.translate(P, *tot)
            ok = np.hypot(*tot) <= (SHIFT if o['kind'] not in ('house', 'cottage') else 3.6) and not any(l.distance(q) < need - .1 for l, need, w in lines) and not any(B[j] is not o and B[j]['poly'].distance(q) < min(.6, B[j]['poly'].distance(P)) for j in BT.query(q, predicate='dwithin', distance=.6))
            if ok: o['poly'] = q; o['x'] += float(tot[0]); o['y'] += float(tot[1]); log['nudged'] += 1; continue
        for l, need, w in lines:                                           # no room to move: the lane gives way
            d = l.distance(P)
            if d < need - .02 and w.rank < 4 and d > 1.35: fix['width'][w.id] = min(fix['width'].get(w.id, 99), max(2 * (d - .2), 2.6)); log['narrowed'] += 1
            elif d < need - .02: log['left'] += 1; print('  left:', o['kind'], o['id'], w, round(d, 2), round(o['x']), round(-o['y']))
    B += new; apply(R, dict(width=fix['width'], end={})); print('conflicts', dict(log)); return fix


def apply(W, fix):
    for w in W:
        if w.id in fix['width']: w.width = min(w.width, fix['width'][w.id])
        if w.id in fix['end']: k, p = fix['end'][w.id]; w.xy = np.array(w.xy, float); w.xy[k] = p; w.line = LineString(w.xy)


def doors(o):
    """no entrance, balcony or loggia over an archway; the entrance moves to the next free bay"""
    for p in o.get('pass', ()):
        g = strip(p, .25)
        for e in o['plan']:
            if not e.bays or not LineString([e.a, e.b]).intersects(g): continue
            n = len(e.bays); w = e.len / n; hit = [i for i in range(n) if LineString([e.a + e.dir * (i * w + .1), e.a + e.dir * ((i + 1) * w - .1)]).intersects(g)]; b = list(e.bays)
            for i in hit:
                if b[i] in 'SD':
                    j = min((j for j in range(n) if j not in hit and b[j] in 'W.'), key=lambda j: abs(j - i), default=None)
                    old = e.a + e.dir * (i + .5) * w; k = min(range(len(o['doors'])), key=lambda k: np.hypot(*(np.array(o['doors'][k][:2]) - old)), default=None)
                    if j is not None: b[j] = b[i]; c = e.a + e.dir * (j + .5) * w; o['doors'][k] = (float(c[0]), float(c[1]), *o['doors'][k][2:])
                    elif k is not None: o['doors'].pop(k)
                if b[i] != '.': b[i] = 'W'
            e.bays = ''.join(b)
