"""Everything the chunk builders share: ways, buildings, areas and lookup trees, loaded once per process."""
import collections
from shapely.strtree import STRtree
from shapely.geometry import box
import network, conflicts
from geo import *


class Layer:
    """geometries with an index; .near(g) returns the items touching g"""
    def __init__(s, geoms, items=None): s.g = list(geoms); s.items = list(items) if items is not None else s.g; s.t = STRtree(s.g) if s.g else None
    def near(s, g, d=0.): return [s.items[i] for i in sorted(s.t.query(g, predicate='dwithin', distance=d) if d else s.t.query(g, predicate='intersects'))] if s.t is not None else []


class City:
    def __init__(s):
        s.D = district(); s.core = s.D.buffer(400); s.Z = np.load(BUILD + '/zfield.npy', mmap_mode='r'); s.WL = np.load(BUILD + '/wlevel.npy', mmap_mode='r')
        s.prof = {i: (P, z) for i, P, z in pickle.load(open(BUILD + '/profiles.pkl', 'rb'))}
        s.W = [w for w in network.load(s.core.buffer(300)) if w.id in s.prof]
        conflicts.apply(s.W, pickle.load(open(BUILD + '/fixes.pkl', 'rb')))
        s.B = pickle.load(open(BUILD + '/plans.pkl', 'rb')); s.water = pickle.load(open(BUILD + '/water.pkl', 'rb'))
        s.nodes, s.ways, s.rels = load_osm()
        # a road counts as a deck only where it really hangs over something
        for w in s.W:
            if w.bridge:
                P, z = s.prof[w.id]; gap = z - bilinear(s.Z, P[:, 0], P[:, 1])
                if gap.max() < 1.5 and w.kind != 'foot': w.bridge = False
        s.lW = Layer([w.line for w in s.W], s.W); s.lB = Layer([o['poly'] for o in s.B], s.B)
        apt = [o for o in s.B if o['kind'] in ('flats', 'kinder', 'school', 'hospital', 'mall', 'dk', 'dk2', 'seminary') or (o['kind'] == 'public' and o['area'] > 300)]
        s.urban = unary_union([o['poly'].centroid.buffer(max(o['L'] / 2 + 28, 62), quad_segs=5) for o in apt]).buffer(26, quad_segs=4).buffer(-30, quad_segs=4).simplify(2); shapely.prepare(s.urban)
        s.urban_parts = Layer(list(getattr(s.urban, 'geoms', [s.urban])))
        # junctions: nodes with three or more drivable arms
        arms = collections.Counter(); wid = {}; cls = collections.defaultdict(list)
        for w in s.W:
            if w.kind != 'road' or w.bridge: continue
            for k, n in enumerate(w.nodes): arms[n] += 1 + (0 < k < len(w.nodes) - 1); wid[n] = max(wid.get(n, 0), w.width); cls[n].append(w)
        xy = {}
        for w in s.W:
            for n, p in zip(w.nodes, w.xy): xy[n] = p
        s.junc = [(n, xy[n], wid[n], cls[n]) for n, c in arms.items() if c >= 3]; s.lJ = Layer([Point(j[1]) for j in s.junc], s.junc)
        s.areas(); f = BUILD + '/lights.pkl'; s.lights = pickle.load(open(f, 'rb')) if os.path.exists(f) else []; s.light_cross = [x for J in s.lights for x in J['crossings']]

    def poly(s, nd):
        p = Polygon(np.c_[fwd([s.nodes[n][0] for n in nd], [s.nodes[n][1] for n in nd])])
        return p if p.is_valid else p.buffer(0)

    def areas(s):
        A = collections.defaultdict(list)
        for i, (nd, t) in s.ways.items():
            if len(nd) < 4 or nd[0] != nd[-1]: continue
            for k in ('landuse', 'leisure', 'amenity', 'natural', 'power', 'man_made', 'highway', 'railway', 'public_transport'):
                if k in t and (k != 'highway' or t.get('area') == 'yes' or t[k] in ('platform',)):
                    p = s.poly(nd)
                    if p.area > 3 and p.intersects(s.core): A[(k, t[k])].append((p, t, i))
        s.A = A; L = lambda *ks: Layer([p for k in ks for p, t, i in A.get(k, [])], [(p, t, i) for k in ks for p, t, i in A.get(k, [])])
        s.parking = L(('amenity', 'parking')); s.plaza = L(('highway', 'pedestrian'), ('highway', 'footway'), ('highway', 'service')); s.pitch = L(('leisure', 'pitch'), ('leisure', 'track'), ('leisure', 'ice_rink')); s.play = L(('leisure', 'playground'))
        s.garages = L(('landuse', 'garages')); s.industry = L(('landuse', 'industrial')); s.resid = L(('landuse', 'residential')); s.allot = L(('landuse', 'allotments')); s.cemetery = L(('landuse', 'cemetery'))
        s.fuel = L(('amenity', 'fuel')); s.substation = L(('power', 'substation')); s.platform = L(('railway', 'platform'), ('public_transport', 'platform')); s.school = L(('amenity', 'school'), ('amenity', 'kindergarten'), ('amenity', 'hospital'))
        s.wood = L(('natural', 'wood')); s.park = L(('leisure', 'park'))
        # point features
        s.P = collections.defaultdict(list)
        inside = s.core
        for i, (lo, la, t) in s.nodes.items():
            if not t: continue
            for k in ('highway', 'railway', 'power', 'barrier', 'natural', 'traffic_sign', 'man_made', 'tourism', 'historic', 'amenity', 'shop'):
                if k in t:
                    x, y = fwd(lo, la)
                    if inside.contains(Point(x, y)): s.P[(k, t[k])].append((i, x, y, t))

    def z(s, x, y): return bilinear(s.Z, x, y)


def chunks(city):
    """indices (cx, cy) of all chunks that touch the detailed zone; Godot-style axes: cy grows to the south"""
    out = []; shapely.prepare(city.core)
    b = city.core.bounds
    for cx in range(int(np.floor(b[0] / CHUNK)), int(np.floor(b[2] / CHUNK)) + 1):
        for cy in range(int(np.floor(-b[3] / CHUNK)), int(np.floor(-b[1] / CHUNK)) + 1):
            if city.core.intersects(cbox(cx, cy)): out.append((cx, cy))
    return out


def cbox(cx, cy): return box(cx * CHUNK, -(cy + 1) * CHUNK, (cx + 1) * CHUNK, -cy * CHUNK)


if __name__ == '__main__':
    import time; t = time.time(); c = City(); print('loaded in', round(time.time() - t, 1), 's'); print('chunks', len(chunks(c)), 'urban km2', round(c.urban.area / 1e6, 2), 'junctions', len(c.junc))
    print({k: len(v) for k, v in c.A.items()}); print({k: len(v) for k, v in c.P.items()}); print('decks', [(w.kind, w.cls, w.name, w.id, round(w.line.length)) for w in c.W if w.bridge])


def walkways(c):
    """entrances of everything but private houses that look at a street: door, outward normal, way to the carriageway, building"""
    if not hasattr(c, '_walks'):
        W = [w for w in c.W if w.kind == 'road' and not w.bridge and not w.tunnel]; R = [w.line.buffer(w.width / 2) for w in W]; T = STRtree(R); c._walks = []
        for o in c.B:
            if o['kind'] in ('house', 'cottage', 'shed', 'garage', 'garages', 'canopy'): continue
            for x, y, nx, ny in o['doors']:
                ray = LineString([(x, y), (x + nx * 45, y + ny * 45)]); d = min((Point(x, y).distance(ray.intersection(R[i])) for i in T.query(ray, predicate='intersects')), default=None)
                if d is not None: c._walks.append((x, y, nx, ny, d, o))
    return c._walks


def corridor(w, half=1.7): x, y, nx, ny, d, o = w; return LineString([(x + nx * .4, y + ny * .4), (x + nx * d, y + ny * d)]).buffer(half, cap_style='flat')
