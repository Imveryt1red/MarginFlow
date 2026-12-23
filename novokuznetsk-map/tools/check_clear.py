"""Finds solid things that leave too little room on a carriageway of the chunk that was built last."""
from chunk import *

FREE = 2.7                                                                 # metres a car needs


def room(g, w, line):
    """widest free strip of the cross-section where g stands on the carriageway of w"""
    q = np.array(g.exterior.coords if g.geom_type == 'Polygon' else g.coords if g.geom_type != 'Point' else [g.coords[0]])[:, :2]; m = line.project(shapely.centroid(g)); a, b = (np.array(line.interpolate(min(max(m + e, 0), line.length)).coords[0]) for e in (-.5, .5)); v = (b - a) / (np.hypot(*(b - a)) + 1e-9); y = (q - (a + b) / 2) @ np.array([-v[1], v[0]]); h = w.width / 2
    return max(float(y.min()) + h, h - float(y.max()), 0.)


def check(c, cx, cy, n, ex):
    hit, P = c.last; rails = [w for w in c.lW.near(cbox(cx, cy)) if w.kind in ('rail', 'tram') and not w.bridge and not w.tunnel]
    if rails and len(P.posts):                                               # nothing may stand on a track
        Q = np.array(P.posts).reshape(-1, 5); T = STRtree([w.line.buffer(1.6 if w.kind == 'tram' else 1.75) for w in rails])
        for a, k in zip(*T.query(shapely.points(Q[:, :2]), predicate='within')): n['post', rails[k].kind] += 1; ex['post', rails[k].kind].append((rails[k].id, round(Q[a][0], 1), round(-Q[a][1], 1)))
    rd = [w for w in c.lW.near(cbox(cx, cy)) if w.kind == 'road' and not w.tunnel]
    if not rd: return
    T = STRtree([w.line.buffer(max(w.width / 2 - .3, .8), cap_style='flat') for w in rd])

    def look(geoms, tags, z0, z1):
        for a, k in zip(*T.query(geoms, predicate='intersects')):
            w = rd[k]; f = geoms[a].intersection(T.geometries[k]); q = f.centroid
            if w.bridge: P_, z = c.prof[w.id]; h = float(np.interp(LineString(P_).project(q), np.r_[0, np.cumsum(np.hypot(*np.diff(P_, axis=0).T))], z))
            else: h = float(c.z(q.x, q.y))
            if z1[a] < h + .25 or z0[a] > h + 3.2 or tags[a] == '': continue
            n['touching the edge'] += 1; f = f if f.geom_type in ('Polygon', 'LineString') else max(f.geoms, key=lambda g: g.length); r = room(f, w, w.line)
            if r >= min(FREE, w.width - .5): continue
            key = (tags[a].split(' ')[0] + (' porch' if 'porch' in tags[a] else ''), w.cls); n[key] += 1; ex[key].append((tags[a], w.id, round(q.x, 1), round(-q.y, 1), round(r, 1), round(w.width, 1)))
    W = np.array(hit.walls).reshape(-1, 6)
    if len(W): look(shapely.linestrings(np.stack([W[:, :2], W[:, 2:4]], 1)), hit.tags, W[:, 4], W[:, 5])
    Q = np.array(P.posts).reshape(-1, 5)
    if len(Q): look(shapely.buffer(shapely.points(Q[:, :2]), Q[:, 3]), ['post'] * len(Q), Q[:, 2], Q[:, 2] + Q[:, 4])
