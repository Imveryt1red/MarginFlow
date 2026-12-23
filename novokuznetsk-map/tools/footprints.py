"""All building footprints of the area with tags, in metres. Overlaps removed, multipolygons assembled.

Halls, shops and depots that OpenStreetMap lacks or shows as a small square were measured by eye on imagery: data/traced.json.
"""
import collections, warnings; warnings.filterwarnings('ignore')
from geo import *
from shapely.strtree import STRtree
from shapely import affinity


def traced():
    """ids to leave out, {id: rows}, conveyor galleries; coordinates are those of the finished map (x east, z south)"""
    T = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/data/traced.json')); by = collections.defaultdict(list)
    for q in T['shapes']: by[q['id']].append(q)
    return set(T['absent']), by, [q for q in T['shapes'] if q['kind'] == 'gallery']


def load():
    nodes, ways, rels = load_osm(); core = district().buffer(350); shapely.prepare(core); B = []; used = set()
    xy = lambda i: np.c_[fwd([nodes[n][0] for n in ways[i][0]], [nodes[n][1] for n in ways[i][0]])]
    for i, (m, t) in rels.items():
        if 'building' in t and t.get('type') == 'multipolygon':
            o = [LineString(xy(a)) for k, a, r in m if k == 'way' and a in ways and r != 'inner']; h = [LineString(xy(a)) for k, a, r in m if k == 'way' and a in ways and r == 'inner']
            po = unary_union(list(polygonize(unary_union(o)))) if o else Polygon()
            if h: po = po.difference(unary_union(list(polygonize(unary_union(h)))))
            tt = dict(t); used |= {a for k, a, r in m if k == 'way'}
            for k, a, r in m:
                if k == 'way' and a in ways: tt = {**ways[a][1], **tt} if r != 'inner' else tt
            for g in getattr(po, 'geoms', [po]):
                if g.area > 8: B.append((i, g, tt))
    for i, (nd, t) in ways.items():
        if 'building' in t and i not in used and len(nd) > 3 and nd[0] == nd[-1]:
            p = Polygon(xy(i))
            if not p.is_valid: p = p.buffer(0)
            for g in getattr(p, 'geoms', [p]):
                if g.geom_type == 'Polygon' and g.area > 6: B.append((i, g, t))
    absent, T, _ = traced(); tags = {i: t for i, g, t in sorted(B, key=lambda b: b[1].area)}; B = [b for b in B if b[0] not in absent and b[0] not in T]; new = 9100000000
    for i, rows in T.items():
        for k, q in enumerate(q for q in rows if 'shape' in q):
            g = Polygon([(x, -z) for x, z in q['shape']]); new += k > 0; B.append((i if k == 0 else new, g if g.is_valid else g.buffer(0), {'building': 'yes', **(tags.get(i, {}) if k == 0 else {}), 'traced': q}))
    B = [(i, g.simplify(.12), t) for i, g, t in B if core.contains(g.centroid)]
    # drop duplicates drawn on top of each other
    B.sort(key=lambda b: -b[1].area); tree = STRtree([b[1] for b in B]); drop = set()
    for a, (i, g, t) in enumerate(B):
        for b in tree.query(g, predicate='intersects'):
            if b > a and b not in drop and a not in drop and B[b][1].intersection(g).area > .6 * B[b][1].area: drop.add(b)
    # a measured flat roof ends at the wall of the bigger neighbour
    for a, (i, g, t) in enumerate(B):
        for b in tree.query(g, predicate='intersects'):
            q = B[b][2].get('traced')
            if b > a and q and not {a, b} & drop and q.get('roof') == 'flat' and not q.get('h') and B[b][1].intersection(g).area > 3:
                r = B[b][1].difference(g.buffer(.03, join_style='mitre')); B[b] = (B[b][0], max(getattr(r, 'geoms', [r]), key=lambda p: p.area), B[b][2])
    return [b for k, b in enumerate(B) if k not in drop]


def obb(p):
    """length, width, angle of the long side (radians, east = 0)"""
    r = p.minimum_rotated_rectangle
    if r.geom_type != 'Polygon': return 1, 1, 0.
    c = np.array(r.exterior.coords); a, b = c[1] - c[0], c[2] - c[1]; la, lb = np.hypot(*a), np.hypot(*b)
    return (la, lb, np.arctan2(a[1], a[0])) if la >= lb else (lb, la, np.arctan2(b[1], b[0]))


if __name__ == '__main__':
    B = load(); A = np.array([b[1].area for b in B]); print(len(B), 'buildings; over 200 m2:', (A > 200).sum(), 'over 330:', (A > 330).sum()); print(np.percentile(A, [1, 10, 25, 50, 75, 90, 99]))
    c = [b[1].centroid for b in B if b[1].area > 200]; T = {tuple(np.floor(np.array(inv(p.x, p.y)) / [360 / 2 ** 17, 1]).astype(int)[:1]) for p in c}; print(len(T))
