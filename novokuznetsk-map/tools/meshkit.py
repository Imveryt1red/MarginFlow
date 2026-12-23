"""Small mesh builder. Local chunk frame: x east, y north, z up; converted to Godot axes when packed.

Vertex layout of the common "city" material:
  color   tint rgb + wear in alpha
  uv      opening cell coordinates (bays, storeys); uv2 metres for the wall material
  custom  material id, opening id, seed, flags      (each 0..255)
"""
import numpy as np, struct, shapely, mapbox_earcut as earcut

# wall and roof materials (layers of textures/city_mat_*)
MAT = {k: i for i, k in enumerate(['panel', 'plaster', 'stucco', 'redbrick', 'silicate', 'plank', 'log', 'siding', 'corrugated', 'concrete', 'cassette', 'tile', 'stone', 'block', 'boards', 'metal',
                                   'slate', 'metaltile', 'seam', 'bitumen', 'ribbed', 'shingle', 'rust', 'asphalt', 'ballast', 'wood', 'glassy', 'plainpaint'])}
# openings (first layer, number of variants) in textures/city_open_*
OPEN = {'none': (0, 1), 'win': (1, 7), 'balc': (8, 4), 'stair': (12, 2), 'vent': (14, 2), 'loggia': (16, 6), 'door': (22, 2), 'shop': (24, 4), 'shopdoor': (28, 1), 'school': (29, 3), 'ind': (32, 2),
        'carved': (34, 4), 'house': (38, 3), 'housedoor': (41, 2), 'gate': (43, 3), 'attic': (46, 1), 'arch': (47, 2), 'warm': (49, 2), 'glass': (51, 1), 'balcopen': (52, 3), 'round': (55, 1), 'sleeper': (56, 1), 'awning': (57, 1), 'gatewide': (58, 2), 'board': (60, 2), 'balcdoor': (62, 1), 'hatch': (63, 1)}
OPEN_VAR = {a: n for a, n in OPEN.values()}


def rgb(h):
    if isinstance(h, str): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in h[:3])


def cross2(a, b): return a[0] * b[1] - a[1] * b[0]


class Mesh:
    def __init__(s): s.p, s.n, s.c, s.u, s.v, s.k, s.i, s.m = [], [], [], [], [], [], [], 0

    def add(s, P, N, col, uv=None, uv2=None, cus=(0, 0, 0, 0), idx=None):
        """P (n,3); N one normal or (n,3); idx (m,3) defaults to a fan of quads"""
        P = np.asarray(P, float).reshape(-1, 3); n = len(P); s.p.append(P); N = np.asarray(N, float); s.n.append(np.broadcast_to(N, (n, 3)) if N.ndim == 1 else N)
        col = np.asarray(col, float); col = np.r_[col, 0] if col.ndim == 1 and len(col) == 3 else col; s.c.append(np.broadcast_to(col, (n, 4)))
        s.u.append(np.zeros((n, 2)) if uv is None else np.asarray(uv, float).reshape(-1, 2)); s.v.append(np.zeros((n, 2)) if uv2 is None else np.asarray(uv2, float).reshape(-1, 2)); cus = np.asarray(cus, float); s.k.append(np.broadcast_to(cus, (n, 4)))
        if idx is None: q = np.arange(0, n, 4)[:, None]; idx = np.concatenate([q + [0, 1, 2], q + [0, 2, 3]])
        s.i.append(np.asarray(idx, np.int64) + s.m); s.m += n

    def quad(s, a, b, c, d, col, uv=(0, 0, 0, 0), uv2=None, mat=0, op=0, seed=0, fl=0, n=None):
        """a b c d counter-clockwise seen from outside; uv = (u0, v0, u1, v1)"""
        a, b, c, d = (np.asarray(p, float) for p in (a, b, c, d))
        if n is None: n = np.cross(b - a, d - a); l = np.linalg.norm(n); n = n / l if l > 1e-9 else np.array([0, 0, 1.])
        if uv2 is None: L, H = np.linalg.norm(b - a), np.linalg.norm(d - a); uv2 = (0, 0, L, H)
        u0, v0, u1, v1 = uv; x0, y0, x1, y1 = uv2
        s.add([a, b, c, d], n, col, [[u0, v0], [u1, v0], [u1, v1], [u0, v1]], [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], (mat, op, seed, fl))

    def wall(s, a, b, z0, z1, col, u0=0, u1=1, v0=0, v1=1, s0=0., **k):
        """vertical quad from a to b (outside is on the right-hand side of a->b)"""
        L = float(np.hypot(b[0] - a[0], b[1] - a[1])); s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1), col, (u0, v0, u1, v1), (s0, z0 - k.pop('zb', 0), s0 + L, 0), **k) if False else \
            s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1), col, (u0, v0, u1, v1), (s0, z0, s0 + L, z1), **k)

    def box(s, c, d, h, w, z0, z1, col, mat=0, op=0, seed=0, faces='fblrt', uvs=None, fl=0):
        """box centred at c, axis d (unit), length h along d, width w across, faces: front/back (across), left/right, top, under"""
        c = np.asarray(c[:2], float); d = np.asarray(d, float); n = np.array([d[1], -d[0]]); A, B, C, D = c - d * h / 2 + n * w / 2, c + d * h / 2 + n * w / 2, c + d * h / 2 - n * w / 2, c - d * h / 2 - n * w / 2
        for f, a, b in (('f', A, B), ('r', B, C), ('b', C, D), ('l', D, A)):
            if f in faces: s.wall(a, b, z0, z1, col, mat=mat, op=op, seed=seed, fl=fl)
        if 't' in faces: s.quad((*A, z1), (*B, z1), (*C, z1), (*D, z1), col, uv2=(0, 0, h, w), mat=mat, seed=seed, fl=fl)
        if 'u' in faces: s.quad((*D, z0), (*C, z0), (*B, z0), (*A, z0), col, uv2=(0, 0, h, w), mat=mat, seed=seed, fl=fl)

    def poly(s, g, z, col, up=True, mat=0, seed=0, fl=0, d=(1, 0)):
        """flat polygon with holes; z number or function(xy)"""
        for p in getattr(g, 'geoms', [g]):
            if p.is_empty or p.geom_type != 'Polygon' or p.area < .01: continue
            p = shapely.geometry.polygon.orient(p, 1.0); rings = [np.array(r.coords)[:-1] for r in [p.exterior, *p.interiors]]; v = np.concatenate(rings); ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
            t = earcut.triangulate_float64(v, ends).reshape(-1, 3); a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; ar = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]; t[ar < 0] = t[ar < 0][:, ::-1]
            if not up: t = t[:, ::-1]
            zz = z(v) if callable(z) else np.full(len(v), float(z)); d = np.asarray(d, float); q = np.c_[v @ d, v @ np.array([-d[1], d[0]])]
            s.add(np.c_[v, zz], (0, 0, 1 if up else -1), col, None, q, (mat, 0, seed, fl), t)

    def tube(s, pts, r, col, sides=6, mat=0, cap=False, seed=0, fl=0):
        """round bar along a 3D polyline; r a number or one radius per point"""
        P = np.asarray(pts, float); n = len(P); r = np.broadcast_to(np.asarray(r, float), n); T = np.gradient(P, axis=0) if n > 2 else np.repeat((P[1] - P[0])[None], 2, 0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
        ref = np.where(np.abs(T[:, 2:3]) > .9, [[1., 0, 0]], [[0, 0, 1.]]); A = np.cross(T, ref); A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-12; B = np.cross(T, A); a = np.arange(sides + 1) / sides * 2 * np.pi
        N = A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]; V = P[:, None] + N * r[:, None, None]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing='ij'); k = (i * (sides + 1) + j).ravel(); w = sides + 1; t = np.concatenate([np.c_[k, k + w, k + 1], np.c_[k + 1, k + w, k + w + 1]])
        q = V.reshape(-1, 3)[t[0]]; g = np.cross(q[1] - q[0], q[2] - q[0]) @ N.reshape(-1, 3)[t[0][0]]
        if g < 0: t = t[:, ::-1]
        uv2 = np.stack([np.broadcast_to(a / 2 / np.pi * r[:, None] * 6.283, (n, w)), np.broadcast_to(l[:, None], (n, w))], -1); s.add(V.reshape(-1, 3), N.reshape(-1, 3), col, None, uv2.reshape(-1, 2), (mat, 0, seed, fl), t)
        if cap: e = V[-1][:-1]; s.add(e, T[-1], col, None, e[:, :2], (mat, 0, seed, fl), [[0, k, k + 1] if np.cross(e[k] - e[0], e[k + 1] - e[0]) @ T[-1] > 0 else [0, k + 1, k] for k in range(1, sides - 1)])

    def join(s, o, M=None, t=(0, 0, 0)):
        """append another mesh, rotated by the 3x3 matrix M and moved by t"""
        if not o.m: return
        P, N = np.concatenate(o.p), np.concatenate(o.n)
        if M is not None: P, N = P @ np.asarray(M).T, N @ np.asarray(M).T
        s.p.append(P + np.asarray(t, float)); s.n.append(N); s.c.append(np.concatenate(o.c)); s.u.append(np.concatenate(o.u)); s.v.append(np.concatenate(o.v)); s.k.append(np.concatenate(o.k)); s.i.append(np.concatenate(o.i) + s.m); s.m += o.m

    def carve(s, k0, m, d, l, w, zt):
        """cuts the inside of a gateway (axis d through m, half length l, half width w, below zt) out of everything added since part k0"""
        d = np.asarray(d, float); n = np.array([-d[1], d[0]]); m = np.asarray(m, float); out = []
        for k in range(k0, len(s.p)):
            P = s.p[k]; q = P[:, :2] - m; a, b = q @ d, q @ n; D = np.stack([l - a, l + a, w - b, w + b, zt - P[:, 2]], 1)          # > 0 inside
            if (D.max(0) <= 1e-6).any(): continue
            o = s.off(k); I = s.i[k] - o; t = D[I]; hit = (t.max(1) > 1e-6).all(1)                                                # not completely behind one of the planes
            if not hit.any(): continue
            V = np.concatenate([P, s.n[k], s.c[k], s.u[k], s.v[k], s.k[k]], 1); s.i[k] = s.i[k][~hit]
            for T in I[hit]:
                poly, dist = V[T], D[T]
                for h in range(5):
                    e = dist[:, h]
                    if (e <= 1e-6).all(): out.append(poly); poly = None; break
                    if (e >= -1e-6).all(): continue
                    A, B, dB = [], [], []
                    for i in range(len(poly)):
                        j = (i + 1) % len(poly); ei, ej = e[i], e[j]
                        if ei <= 0: A.append(poly[i])
                        if ei >= 0: B.append(poly[i]); dB.append(dist[i])
                        if ei * ej < 0: f = ei / (ei - ej); x = poly[i] + (poly[j] - poly[i]) * f; A.append(x); B.append(x); dB.append(dist[i] + (dist[j] - dist[i]) * f)
                    if len(A) > 2: out.append(np.array(A))
                    if len(B) < 3: poly = None; break
                    poly, dist = np.array(B), np.array(dB)
        for q in out: s.add(q[:, :3], q[:, 3:6], q[:, 6:10], q[:, 10:12], q[:, 12:14], q[:, 14:18], [[0, i, i + 1] for i in range(1, len(q) - 1)])

    def off(s, k): return sum(len(p) for p in s.p[:k])

    def arrays(s):
        if not s.m: return None
        return dict(p=np.concatenate(s.p), n=np.concatenate(s.n), c=np.concatenate(s.c), u=np.concatenate(s.u), v=np.concatenate(s.v), k=np.concatenate(s.k), i=np.concatenate(s.i))

    def quarters(s, b):
        """the mesh in up to four parts by the quarter of the box b each triangle lies in: the engine then leaves out what the camera or a shadow does not need"""
        A = s.arrays()
        if A is None or not len(A['i']): return {}
        t = A['p'][A['i']].mean(1); q = (t[:, 0] > (b[0] + b[2]) / 2) * 2 + (t[:, 1] > (b[1] + b[3]) / 2); out = {}
        for k in np.unique(q):
            i = A['i'][q == k]; use, j = np.unique(i, return_inverse=True); m = out[int(k)] = Mesh(); m.i, m.m = [j.reshape(i.shape)], len(use)
            for n in 'pncuvk': setattr(m, n, [A[n][use]])
        return out


# ------------------------------------------------------------------ Godot Variant encoding: bytes_to_var() reads a whole pack at once
class V3(tuple):
    """a single Vector3 for the pack files"""
    def __new__(cls, x, y, z): return tuple.__new__(cls, (x, y, z))


def enc(x):
    if isinstance(x, V3): return struct.pack('<Ifff', 9, *x)
    if isinstance(x, bool): return struct.pack('<II', 1, int(x))
    if isinstance(x, (int, np.integer)): return struct.pack('<Iq', 2 | 1 << 16, int(x))
    if isinstance(x, (float, np.floating)): return struct.pack('<Id', 3 | 1 << 16, float(x))
    if isinstance(x, str): b = x.encode(); return struct.pack('<II', 4, len(b)) + b + b'\0' * (-len(b) % 4)
    if isinstance(x, dict): return struct.pack('<II', 27, len(x)) + b''.join(enc(k) + enc(v) for k, v in x.items())
    if isinstance(x, (list, tuple)): return struct.pack('<II', 28, len(x)) + b''.join(enc(v) for v in x)
    if isinstance(x, (bytes, bytearray)): return struct.pack('<II', 29, len(x)) + bytes(x) + b'\0' * (-len(x) % 4)
    if isinstance(x, np.ndarray):
        if x.dtype == np.uint8: return enc(x.tobytes())
        if x.dtype == np.int32: return struct.pack('<II', 30, x.size) + x.tobytes()
        if x.dtype == np.float32:
            if x.ndim == 2 and x.shape[1] == 2: return struct.pack('<II', 35, len(x)) + x.tobytes()
            if x.ndim == 2 and x.shape[1] == 3: return struct.pack('<II', 36, len(x)) + x.tobytes()
            if x.ndim == 2 and x.shape[1] == 4: return struct.pack('<II', 37, len(x)) + x.tobytes()
            return struct.pack('<II', 32, x.size) + x.tobytes()
    raise TypeError(type(x))


def f32(a, step=None):
    a = np.asarray(a, np.float64)
    if step: a = np.round(a / step) * step
    return np.ascontiguousarray(a.astype(np.float32))


def godot(P): return np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1)


def weld(A):
    """merge identical vertices"""
    K = np.concatenate([np.round(A['p'] * 500), np.round(A['n'] * 100), np.round(A['c']), np.round(A['u'] * 200), np.round(A['v'] * 200), A['k']], 1).astype(np.int64)
    _, f, inv = np.unique(K, axis=0, return_index=True, return_inverse=True); i = inv.reshape(-1)[A['i']]; i = i[(i[:, 0] != i[:, 1]) & (i[:, 1] != i[:, 2]) & (i[:, 0] != i[:, 2])]
    return {**{k: A[k][f] for k in 'pncuvk'}, 'i': i}


def ident(K):
    """material, opening, seed and flags in one number: 24 bits fit a float exactly, and every renderer reads a float the same way"""
    k = np.clip(np.round(K), 0, [31, 63, 255, 31]).astype(np.int64); return f32(k[:, 0] | k[:, 1] << 5 | k[:, 2] << 11 | k[:, 3] << 19)
