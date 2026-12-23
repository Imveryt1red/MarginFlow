"""Tables for the game: street graph with names and limits, traffic lights, start places, coarse heights."""
import sys, time
from city import *
from meshkit import enc, f32, V3
from chunk import write

CLS = ['service', 'living_street', 'track', 'unclassified', 'residential', 'tertiary', 'secondary', 'primary']
# label, target point (east, north), heading of the car in degrees (0 = north, clockwise), lowest road rank to snap to
PLACES = [('Мурманская улица, центр Байдаевки', -2500, -1870, 0, 5), ('Перекрёсток Мурманская — Разведчиков', -2560, -2040, 110, 5), ('Новобайдаевский микрорайон', -3900, -2330, 90, 3), ('Зыряновская улица', 540, -480, 70, 5), ('Абашево, улица Тузовского', 1720, 60, 20, 4),
          ('Собор Рождества Христова', 330, -1010, 90, 3), ('Кузнецкое шоссе', -5450, -2260, 120, 5), ('Байдаевский мост', -2255, -2430, 160, 5), ('Частный сектор Абашево', 1300, 130, 100, 3)]


def height(c, P, w):
    Q, z = c.prof[w.id]; l = LineString(Q); d = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]; t = shapely.line_locate_point(l, shapely.points(P)); return np.interp(t, d, z)


def graph(c):
    R = [w for w in c.W if w.kind == 'road']; cnt = collections.Counter(n for w in R for n in set(w.nodes)); use = {n for n, k in cnt.items() if k > 1}; node, pts, E, names = {}, [], [], {'': 0}
    for w in R:
        cut = [i for i, n in enumerate(w.nodes) if n in use or i in (0, len(w.nodes) - 1)]; xy = np.asarray(w.xy, float)
        for a, b in zip(cut[:-1], cut[1:]):
            l = LineString(xy[a:b + 1])
            if l.length < .5: continue
            t = np.unique(np.r_[shapely.line_locate_point(l, shapely.points(xy[a:b + 1])), np.linspace(0, l.length, max(2, int(l.length / 25) + 1))]); t = t[np.r_[True, np.diff(t) > .4]]; p = shapely.get_coordinates(shapely.line_interpolate_point(l, t)); z = height(c, p, w); f = [node.setdefault(w.nodes[k], len(node)) for k in (a, b)]; nm = names.setdefault(w.name or '', len(names)); ms = (w.tags.get('maxspeed') or ''); sp = int(ms) if ms.isdigit() else 90 if ms == 'RU:rural' else 20 if w.cls in ('service', 'living_street') else 40 if w.surface != 'asphalt' else 60
            E.append((*f, len(pts), len(p), nm, CLS.index(w.cls) if w.cls in CLS else 0, sp, int(bool(w.oneway)), {'asphalt': 0, 'gravel': 1, 'dirt': 2}[w.surface], int(bool(w.bridge)), round(w.width * 100))); pts += list(np.c_[p[:, 0], z, -p[:, 1]])
    return dict(points=f32(np.array(pts), 1 / 256), edges=np.array(E, np.int32).ravel(), stride=11, nodes=len(node), names=list(names), classes=CLS)


def lights(c):
    out = []; g = lambda q, h=0.: V3(float(q[0]), float(c.z(q[0], q[1])) + h, -float(q[1]))
    for J in c.lights:
        A = [dict(axis=a['axis'], stop=g(a['stop']), dir=V3(float(np.cos(a['heading'])), 0., -float(np.sin(a['heading']))), width=float(a['width']), pole=g(a['pole'], .12), street=a['name'], **({'far': g(a['far'], .12)} if a['far'] is not None else {})) for a in J['approaches']]
        C = [dict(group=x['group'], center=g(x['p']), across=V3(float(x['n'][0]), 0., -float(x['n'][1])), along=V3(float(x['v'][0]), 0., -float(x['v'][1])), width=float(x['w'])) for x in J['crossings']]
        out.append(dict(key=J['key'], name=J['name'], center=g((J['x'], J['y'])), green_a=float(J['green'][0]), green_b=float(J['green'][1]), offset=float(J['offset']), approaches=A, crossings=C))
    return out


def places(c):
    out = []
    for nm, x, y, h, rk in PLACES:
        d = np.array([np.sin(np.radians(h)), np.cos(np.radians(h))]); best = None
        for w in c.lW.near(Point(x, y), 160):
            if w.kind != 'road' or w.rank < rk or w.line.length < 30: continue
            t = w.line.project(Point(x, y)); t = float(np.clip(t, 6, w.line.length - 6)); a, b = (np.array(w.line.interpolate(t + k).coords[0]) for k in (-2, 2)); v = (b - a) / np.hypot(*(b - a)); s = 1 if w.oneway else np.sign(v @ d) or 1; p = np.array(w.line.interpolate(t).coords[0]); sc = np.hypot(*(p - [x, y])) + 60 * (1 - v @ d * s)
            if best is None or sc < best[0]: best = (sc, w, p, v * s)
        if best is None: print('no road for', nm); continue
        _, w, p, v = best; r = np.array([v[1], -v[0]]); q = p + r * (w.width / 4 if not w.oneway else 0); out.append(dict(name=nm, position=V3(float(q[0]), float(height(c, q[None], w)[0]) + .1, -float(q[1])), yaw=float(np.arctan2(-v[0], v[1])), street=w.name or '')); print(nm, '->', w.name, w.cls, np.round(q), 'yaw', round(np.degrees(np.arctan2(-v[0], v[1]))))
    return out


if __name__ == '__main__':
    c = City(); out = sys.argv[1]; G = graph(c); print('edges', len(G['edges']) // G['stride'], 'points', len(G['points']), 'nodes', G['nodes'], 'names', len(G['names'])); write(dict(name='roads', data=G), out); write(dict(name='lights', data=dict(junctions=lights(c))), out)
    k = 5; Z = np.array(c.Z[::k, ::k], float); W = np.array(c.WL[::k, ::k], float); Z = np.where(np.isnan(W) | (W < Z), Z, W); z0, z1 = float(Z.min()), float(Z.max()); q = np.ascontiguousarray(np.round((Z - z0) / (z1 - z0) * 65535).astype('<u2')); print('heights', Z.shape, z0, z1)
    write(dict(name='map', data=dict(places=places(c), heights=q.tobytes(), rows=Z.shape[0], cols=Z.shape[1], x0=X0, z0=-Y1, step=RES * k, low=z0, high=z1, lat0=LAT0, lon0=LON0, base_altitude=BASE_ALT, chunks=[int(v) for q in chunks(c) for v in q])), out)
