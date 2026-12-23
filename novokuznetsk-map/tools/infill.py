"""Private houses and dachas that OpenStreetMap lacks.

Half of the private sector and nearly all allotments are only drawn as streets. Here every street side gets its missing houses:
they stand on the building line of the houses that are mapped in the same street, and along the street they take the places where
Sentinel-2 (summer 2024, 10 m) sees roofs and yards rather than greenery. Sizes, roofs and colours are invented.
"""
import random, sys
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from scipy import ndimage as ni
from city import *
from footprints import obb
import classify, plan

STEP, FIRST = 2.0, 9200000000                    # candidates every 2 m; numbers of invented houses start here
GAP = {'house': (16, 19), 'cottage': (17, 21)}   # smallest distance between neighbours along a street, metres
ROWS = {'house': (12.5,), 'cottage': (9.0, 35.0)}         # distance of the house from the road edge, rows of plots


def greenness(res=5.0):
    """NDVI of the summer scene on a 5 m grid, returns a sampler"""
    w, h = int((X1 - X0) / res), int((Y1 - Y0) / res); dst = from_origin(X0, Y1, res, res); B = {}
    for b in ('red', 'nir'):
        f = np.load(RAW + f'/s2_WV_20240823_0_L2A_{b}.npz', allow_pickle=True); o = np.zeros((h, w), np.float32); import affine
        reproject(f['a'].astype(np.float32), o, src_transform=affine.Affine(*np.asarray(f['t'], float).ravel()[:6]), src_crs=str(f['crs']), dst_transform=dst, dst_crs=CRS.to_wkt(), resampling=Resampling.bilinear); B[b] = o
    nd = (B['nir'] - B['red']) / np.maximum(B['nir'] + B['red'], 1)
    return lambda p: ni.map_coordinates(nd, [(Y1 - p[:, 1]) / res - .5, (p[:, 0] - X0) / res - .5], order=1, mode='nearest')


def zones(c):
    """land open to houses, land open to dachas"""
    out = [w.line.buffer({'rail': 9., 'tram': 6.}.get(w.kind, w.width / 2 + (1.5 if w.kind == 'foot' else 3.0)), quad_segs=3) for w in c.W if not w.tunnel]
    for L, d in ((c.parking, 2), (c.pitch, 4), (c.play, 4), (c.garages, 4), (c.cemetery, 6), (c.substation, 6), (c.plaza, 2), (c.school, 5), (c.industry, 6), (c.park, 2), (c.wood, 0), (c.fuel, 6), (c.platform, 3)): out += [p.buffer(d, quad_segs=2) for p in L.g]
    out += [c.water['river'].buffer(8)] + [p.buffer(5) for p, z in c.water['ponds']] + [c.urban]; no = unary_union(out); al = unary_union(c.allot.g)
    return unary_union(c.resid.g).intersection(c.core).difference(al).difference(no), al.intersection(c.core).difference(no)


def spots(P, score, gap):
    """indices of the best spots of one street side that keep the gap (dynamic programming)"""
    n = len(P); g = int(np.ceil(gap / STEP)); best = np.zeros(n + 1); take = np.zeros(n, bool)
    for i in range(n):
        a = best[max(0, i - g + 1)] + score[i]
        take[i] = score[i] > 0 and a > best[i]; best[i + 1] = a if take[i] else best[i]
    out = []; i = n - 1
    while i >= 0:
        if take[i]: out.append(i); i -= g
        else: i -= 1
    return out[::-1]


def outline(kind, rng, m, u, v):
    """footprint: a rectangle square to the street, often with a porch or a lean-to; u runs along the street, v away from it"""
    if kind == 'house': a, b = rng.uniform(7.2, 11.0), rng.uniform(7.8, 12.0)
    else: a, b = rng.uniform(4.6, 7.0), rng.uniform(4.8, 7.6)
    t = np.deg2rad(rng.gauss(0, 1.2 if kind == 'house' else 3.5)); u, v = u * np.cos(t) + v * np.sin(t), v * np.cos(t) - u * np.sin(t)
    q = lambda x0, x1, y0, y1: Polygon([m + u * x + v * y for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]); g = q(-a / 2, a / 2, -b / 2, b / 2)
    if rng.random() < (.45 if kind == 'house' else .3):
        w, d = rng.uniform(2.4, 3.6) * (1 if kind == 'house' else .75), rng.uniform(3.0, 5.0) * (1 if kind == 'house' else .7); s = rng.choice((-1, 1)); y = rng.uniform(-b / 2, b / 2 - d) if rng.random() < .7 else -b / 2
        g = g.union(q(a / 2 - .01, a / 2 + w, y, y + d) if s > 0 else q(-a / 2 - w, -a / 2 + .01, y, y + d))
    return shapely.geometry.polygon.orient(g if g.geom_type == 'Polygon' else g.convex_hull)


def main():
    c = City(); base = [o for o in c.B if not o.get('proc') and not o.get('fill')]; nd = greenness(); Z = dict(zip(('house', 'cottage'), zones(c)))
    chm = ni.uniform_filter((np.load(BUILD + '/crown2.npy').astype(np.float32) > 4).astype(np.float32), 5); T = STRtree([o['poly'] for o in base]); new = []; cen = []; cells = collections.defaultdict(list)
    private = [o for o in base if o['kind'] == 'house']; ph = STRtree([Point(o['x'], o['y']) for o in private])
    def free(g, m, gap):
        """keeps away from every mapped building and from the houses already set"""
        k = (int(m[0] // 40), int(m[1] // 40)); near = [q for i in (-1, 0, 1) for j in (-1, 0, 1) for q in cells[k[0] + i, k[1] + j]]
        return not len(T.query(g, predicate='dwithin', distance=6.0 if gap else 5.0)) and all(np.hypot(*(q[0] - m)) > gap and q[1].distance(g) > 4.5 for q in near)
    rank = lambda w: (w.cls in ('service', 'track'), w.cls == 'living_street', w.id)
    for kind in ('house', 'cottage'):
        zone = Z[kind]; shapely.prepare(zone); near = zone.buffer(40); shapely.prepare(near)
        for row, dist in enumerate(ROWS[kind]):
            for w in sorted((w for w in c.W if w.kind == 'road' and not w.bridge and near.intersects(w.line)), key=rank):
                if w.cls == 'service' and w.line.length < 50 or w.cls == 'track' and kind == 'house': continue
                L = w.line.length; s = np.arange(3., L - 1, STEP)
                if len(s) < 3: continue
                p = shapely.get_coordinates(w.line.interpolate(s)); d = shapely.get_coordinates(w.line.interpolate(np.minimum(s + 4, L))) - shapely.get_coordinates(w.line.interpolate(np.maximum(s - 4, 0))); d /= np.hypot(*d.T)[:, None] + 1e-9
                for side in (1, -1):
                    rng = random.Random(w.id * 4 + (side > 0) + 2 * row); n = np.c_[-d[:, 1], d[:, 0]] * side; off = dist + rng.uniform(-1.0, 1.5)
                    if kind == 'house':                                # building line of the mapped houses on this side
                        q = [private[j] for j in ph.query(w.line.buffer(34, cap_style='flat', single_sided=False), predicate='intersects')]
                        e = [w.line.distance(Point(o['x'], o['y'])) - w.width / 2 for o in q for k in [int(np.clip(w.line.project(Point(o['x'], o['y'])) / STEP, 0, len(s) - 1))] if (np.array([o['x'], o['y']]) - p[k]) @ n[k] > 0]
                        if len(e) >= 2: off = float(np.clip(np.median(e), 8.5, 17.))
                    m = p + n * (w.width / 2 + off); x = nd(m) * .6 + nd(m + n * 4) * .4; tall = bilinear(chm, m[:, 0], m[:, 1]); ok = shapely.contains_xy(zone, m[:, 0], m[:, 1])
                    lim = (.70, .30) if kind == 'house' else (.80, .26); score = np.clip((lim[0] - x) / lim[1], -.2, 1.) + np.array([rng.uniform(-.06, .10) for _ in s]) - np.clip(tall - .45, 0, 1) * .8; score[~ok] = -1
                    gap = rng.uniform(*GAP[kind])
                    # places taken by mapped houses
                    pts = shapely.points(m); i, dd = T.query_nearest(pts, return_distance=True, all_matches=False); far = np.full(len(m), 99.); far[i[0]] = dd; score[far < 9] = -1
                    for i in spots(m, score, gap):
                        r = random.Random(f'{w.id} {side} {row} {i}'); q = m[i] + d[i] * r.uniform(-1, 1) + n[i] * r.gauss(0, .5 if kind == 'house' else 1.6)
                        for _ in range(3):
                            g = outline(kind, r, q, d[i], n[i])
                            if zone.contains(g) and free(g, q, gap * .82): break
                        else: continue
                        z = c.z(*np.array(g.exterior.coords)[:-1].T)
                        if z.max() - z.min() > (1.7 if kind == 'house' else 1.4): continue
                        cells[int(q[0] // 40), int(q[1] // 40)].append((q, g)); new.append((kind, g))
    out = []
    for k, (kind, g) in enumerate(new):
        i = FIRST + k; L, W, a = obb(g); p = g.centroid; r = random.Random(f'{p.x:.0f} {p.y:.0f}')
        o = dict(id=i, chk={}, poly=g, thick=2 * g.area / g.length, long=L, lv=None, tags={}, kind=kind, floors=None, area=g.area, L=L, W=W, ang=a, half=1., roofc=None, nb=False, x=p.x, y=p.y, seed=r.randrange(1 << 30), name='', zone=None, fill=True)
        classify.finish(o); o['plan'], o['doors'] = plan.edges(g), []; out.append(o)
    pickle.dump(base + out, open(BUILD + '/plans.pkl', 'wb')); return c, base, out


if __name__ == '__main__':
    import time; t = time.time(); c, base, out = main(); n = collections.Counter(o['kind'] for o in out); ins = [o for o in out if c.D.contains(Point(o['x'], o['y']))]
    print('mapped', len(base), 'added', dict(n), 'inside the district', dict(collections.Counter(o['kind'] for o in ins)), round(time.time() - t, 1), 's')
