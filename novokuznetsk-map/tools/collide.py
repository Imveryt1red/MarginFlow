"""Compact collision data of a chunk. The map script turns it into shapes, one 125 m cell at a time, only around the viewer.

vertices   uint16 x, z in centimetres from -75 m, y between y0 and y0 + 65535 * ys
triangles  per cell and surface type: uint16 triples
walls      per cell: uint16 ax az bx bz (2 cm from -400 m) and bottom, top (same scale as y); seen from outside a -> b runs to the right
posts      per cell: uint16 x z (2 cm), y, radius (cm), height (cm)
"""
from layout import *

ASPHALT_, GRAVEL_, DIRT_, PAVEMENT_, GRASS_, SOLID_ = range(6)
TYPE = {ASPH: ASPHALT_, GRAVEL: GRAVEL_, BALLAST: GRAVEL_, DIRT: DIRT_, PATH: DIRT_, SAND: DIRT_, KERB: PAVEMENT_, WALK: PAVEMENT_, PLAZA: PAVEMENT_, CONCRETE: PAVEMENT_, PITCH: GRASS_, GROUND: GRASS_}
CELLS, CW = 4, CHUNK / 4
u16 = lambda a: np.ascontiguousarray(np.clip(np.round(a), 0, 65535).astype('<u2')).tobytes()


class Solids:
    """collects everything a vehicle can hit, in local metres"""
    def __init__(s): s.tri, s.kind, s.walls, s.posts, s.tags, s.tag = [], [], [], [], [], ''
    def quad(s, a, b, c, d, kind): s.tri += [(a, b, c), (a, c, d)]; s.kind += [kind] * 2
    def fan(s, P, T, z, kind=SOLID_): s.tri += [tuple((*P[k], z) for k in t) for t in T]; s.kind += [kind] * len(T)
    def wall(s, a, b, z0, z1): s.walls.append((a[0], a[1], b[0], b[1], z0, z1)); s.tags.append(s.tag)

    def box(s, c, d, w, dp, z0, z1, cap=True):
        """d along the width w"""
        c, d = np.asarray(c, float)[:2], np.asarray(d, float); n = np.array([d[1], -d[0]]); q = [c - d * w / 2 + n * dp / 2, c + d * w / 2 + n * dp / 2, c + d * w / 2 - n * dp / 2, c - d * w / 2 - n * dp / 2]
        for i in range(4): s.wall(q[i], q[(i + 1) % 4], z0, z1)
        if cap: s.quad(*[(*k, z1) for k in q], SOLID_)

    def block(s, poly, z0, z1):
        import mapbox_earcut as earcut
        for p in getattr(poly, 'geoms', [poly]):
            c = np.array(shapely.geometry.polygon.orient(p, 1.0).exterior.coords)[:-1]
            for a, b in zip(c, np.roll(c, -1, 0)): s.wall(a, b, z0, z1)
            t = earcut.triangulate_float64(c, np.array([len(c)], np.uint32)).reshape(-1, 3); s.fan(c, t, z1)


def pack(o, G, S):
    A = G.arrays(); P, I, K = [], [], []; n = 0
    if A is not None: P.append(A['p']); I.append(A['i']); K.append(np.array([TYPE[k] for k in range(12)])[np.round(A['c'][A['i'][:, 0], 3]).astype(int)]); n = len(A['p'])
    if S.tri: Q = np.array(S.tri, float).reshape(-1, 3); P.append(Q); I.append(np.arange(len(Q)).reshape(-1, 3) + n); K.append(np.array(S.kind))
    P, I, K = np.concatenate(P), np.concatenate(I), np.concatenate(K); X, Z = P[:, 0] - o[0], o[1] - P[:, 1]; W = np.array(S.walls, float).reshape(-1, 6); T = np.array(S.posts, float).reshape(-1, 5); ys = np.r_[P[:, 2], W[:, 4], W[:, 5], T[:, 2]]; y0 = float(ys.min()) - .01; st = max((float(ys.max()) + .01 - y0) / 65535, 1e-5)
    q = np.c_[np.round((X + 75) * 100), np.round((P[:, 2] - y0) / st), np.round((Z + 75) * 100)].astype(np.int64); u, inv = np.unique(q, axis=0, return_inverse=True); T3 = inv.reshape(-1)[I]; k = (T3[:, 0] != T3[:, 1]) & (T3[:, 1] != T3[:, 2]) & (T3[:, 0] != T3[:, 2]); T3, K, I = T3[k], K[k], I[k]
    if len(u) > 65535: raise ValueError(f'too many collision vertices {len(u)}')
    cell = lambda x, z: np.clip(z // CW, 0, 3).astype(int) * 4 + np.clip(x // CW, 0, 3).astype(int); ct = cell(X[I].mean(1), Z[I].mean(1)); T3 = T3[:, [0, 2, 1]]                 # clockwise, as Godot wants it
    d = dict(y0=y0, ys=st, v=u16(u), t=[{int(k): u16(T3[(ct == c) & (K == k)]) for k in np.unique(K[ct == c])} for c in range(16)])
    if len(W): cw = cell((W[:, 0] + W[:, 2]) / 2 - o[0], o[1] - (W[:, 1] + W[:, 3]) / 2); w = np.c_[(W[:, 0] - o[0] + 400) * 50, (o[1] - W[:, 1] + 400) * 50, (W[:, 2] - o[0] + 400) * 50, (o[1] - W[:, 3] + 400) * 50, (W[:, 4] - y0) / st, (W[:, 5] - y0) / st]; d['w'] = [u16(w[cw == c]) for c in range(16)]
    if len(T): cp = cell(T[:, 0] - o[0], o[1] - T[:, 1]); t = np.c_[(T[:, 0] - o[0] + 400) * 50, (o[1] - T[:, 1] + 400) * 50, (T[:, 2] - y0) / st, T[:, 3] * 100, T[:, 4] * 100]; d['p'] = [u16(t[cp == c]) for c in range(16)]
    return d
