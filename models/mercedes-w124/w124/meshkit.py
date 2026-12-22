"""Panel, sweep, lathe and extrusion builders. Everything returns/collects plain numpy meshes."""
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from scipy.interpolate import PchipInterpolator, CubicSpline
import shapely
from shapely.geometry import Polygon
from .charts import onto, grad

PARTS = []            # dicts: name, group, mat, V, N (or None), faces, wheel flag
Q = dict(h=19., ds=13., bevel=3, seg=1.0, light=False)       # quality; build.py overrides it for the light version
# details the light version does without
SKIP = ('HeaterWire', 'Flute', 'GrilleFins', 'CowlLouvre', 'JackCover', 'FuelFlap', 'HeadrestPost', 'BrakeDisc', 'HandleInlay', 'BeltSeal', 'LockCylinder', 'RimDisc',
        'GrilleBadge', 'HeadlampCap', 'HeadlampBulb', 'WasherJet', 'FrontArm', 'RearArm', 'PropShaft', 'TailPipeInner', 'IndicatorBezel',
        'BootGripTrim', 'WiperClaw', 'WiperYoke', 'WiperSpine', 'WiperPin', 'Aerial', 'BootLock', 'IntakeSlat1', 'IntakeSlat3', 'ExhaustPipe', 'Differential', 'VentVane', 'VentBack', 'VentTab', 'RadioGrille', 'PedalRibs', 'FloorMat', 'LeverSigns', 'BuckleText', 'BuckleStalk', 'RecliningCover', 'MapPocket', 'PocketGap', 'BeltAnchor', 'ShelfSpeaker', 'FirstAidLid', 'Vanity', 'SunVisorRod',
        'SunVisorClip', 'ReadingLamp', 'DomeLampRim', 'LockPin', 'DoorHandleRim', 'SelectorBoot', 'Demister', 'PadLines', 'VentWheelSlot', 'MirrorSwitchFrame', 'RearAshtrayLid', 'SteeringStarRing', 'PedalArm')


def rdp(P, tol):
    """Indices kept by Ramer-Douglas-Peucker on an open 3-D polyline."""
    keep = np.zeros(len(P), bool); keep[[0, -1]] = True
    st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        d = P[b] - P[a]; L = np.linalg.norm(d)
        q = P[a + 1:b] - P[a]
        e = np.linalg.norm(q, axis=1) if L < 1e-9 else np.linalg.norm(q - np.outer(q @ d / L ** 2, d), axis=1)
        i = int(np.argmax(e))
        if e[i] > tol:
            keep[a + 1 + i] = True; st += [(a, a + 1 + i), (a + 1 + i, b)]
    return np.where(keep)[0]

# dimensions printed on the customer's drawing
TARGET = dict(length=4868., width=1786., height=1425., wheelbase=2831.)
_ov = (TARGET['length'] - TARGET['wheelbase']) / (4740. - 2800.)
XK = np.array([0, 815, 3615, 4740.])
XV = np.array([0, 815 * _ov, 815 * _ov + TARGET['wheelbase'], TARGET['length']])
KY, KZ = TARGET['width'] / 1740., TARGET['height'] / 1428.


def warp(P):
    P = np.asarray(P, float)
    x = P[:, 0]
    X = np.interp(x, XK, XV)
    X = X + np.where(x < 0, x * _ov, 0) + np.where(x > 4740, (x - 4740) * _ov, 0)
    return np.c_[X, P[:, 1] * KY, P[:, 2] * KZ]


def add(name, mat, V, F, N=None, group='body', raw=False, smooth=35., mirror=False, turn=False):
    """mirror=True also adds the part reflected to the car's right side; turn=True swaps the front and back of the faces."""
    if Q.get('light') and any(k in name for k in SKIP):
        return
    V = np.asarray(V, float)
    N = None if N is None else np.asarray(N, float)
    if turn:
        F = [f[::-1] for f in F]; N = None if N is None else -N
    if not raw:
        W = warp(V)
        if N is not None:
            jx = (np.interp(V[:, 0] + 1, XK, XV) - np.interp(V[:, 0] - 1, XK, XV)) / 2
            jx = np.where(jx < .5, 1, jx)
            N = N / np.c_[jx, 0 * jx + KY, 0 * jx + KZ]
            N /= np.linalg.norm(N, axis=1, keepdims=True)
        V = W
    PARTS.append(dict(name=name + ('_L' if mirror else ''), mat=mat.replace('@', 'l'),              # @ in a material = side of the car
                       V=V, F=F, N=N, group=group, smooth=smooth))
    if mirror:
        m = np.array([1, -1, 1.])
        PARTS.append(dict(name=name + '_R', mat=mat.replace('@', 'r'), V=V * m, F=[f[::-1] for f in F], N=None if N is None else N * m, group=group, smooth=smooth))


# ------------------------------------------------------------------- polylines
def curve(pts, n=24, closed=False):
    """Smooth curve through points (chord-length parametrised)."""
    p = np.asarray(pts, float)
    if closed:
        p = np.r_[p, p[:1]]
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    f = CubicSpline(t, p, bc_type='periodic') if closed else PchipInterpolator(t, p)
    s = np.linspace(0, t[-1], n + (1 if closed else 0))
    r = f(s)
    return r[:-1] if closed else r


def dens(p, ds, closed=True):
    p = np.asarray(p, float)
    keep = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-6]
    p = p[keep]
    if closed and np.linalg.norm(p[0] - p[-1]) < 1e-6:
        p = p[:-1]
    out = []
    n = len(p)
    for i in range(n if closed else n - 1):
        a, b = p[i], p[(i + 1) % n]
        k = max(1, int(np.ceil(np.linalg.norm(b - a) / ds)))
        out += [a + (b - a) * j / k for j in range(k)]
    if not closed:
        out.append(p[-1])
    return np.array(out)


def rounded(poly, r, n=6):
    """Round the corners of a closed 2-D polygon (convex or concave) with radius r (scalar or per vertex)."""
    p = np.asarray(poly, float)
    m = len(p)
    r = np.broadcast_to(r, m)
    out = []
    for i in range(m):
        a, b, c = p[i - 1], p[i], p[(i + 1) % m]
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        u, v = u / lu, v / lv
        ang = np.arccos(np.clip(u @ v, -1, 1))
        if r[i] <= 0 or ang > 3.05:
            out.append(b); continue
        d = min(r[i] / np.tan(ang / 2), .48 * lu, .48 * lv)
        t = np.linspace(0, 1, n)[:, None]
        A, C = b + u * d, b + v * d
        out += list((1 - t) ** 2 * A + 2 * t * (1 - t) * b + t ** 2 * C)
    return np.array(out)


def area2(p):
    q = np.roll(p, -1, axis=0)
    return (p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum() / 2


# ---------------------------------------------------------------------- panels
def fill(loops, h, extra=None):
    """Triangulate a 2-D region (outer loop + holes) with regular interior points. Returns pts, tris."""
    outer, holes = loops[0], loops[1:]
    poly = Polygon(outer, holes)
    if not poly.is_valid:
        poly = poly.buffer(0)
    pts = np.concatenate(loops)
    edges, k = [], 0
    for l in loops:
        n = len(l)
        edges += [(k + i, k + (i + 1) % n) for i in range(n)]
        k += n
    if h:
        x0, y0, x1, y1 = poly.bounds
        gx, gy = np.meshgrid(np.arange(np.floor(x0 / h) * h, x1 + h, h), np.arange(np.floor(y0 / h) * h, y1 + h, h))
        g = np.c_[gx.ravel(), gy.ravel()]
        inner = poly.buffer(-.55 * h)
        if not inner.is_empty:
            g = g[shapely.contains_xy(inner, g[:, 0], g[:, 1])]
            pts = np.r_[pts, g]
        if extra is not None and len(extra):
            pts = np.r_[pts, extra]
    vo, _, fo, ov, _, _ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-5, True)
    vo = np.array([v[:] for v in vo])
    T = np.array([f for f in fo if len(f) == 3])
    c = vo[T].mean(1)
    # keep triangles inside; slivers on the rim are resolved by a hair-thin shrink
    T = T[shapely.contains_xy(poly, c[:, 0], c[:, 1])]
    a = vo[T]
    ar = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1])
    T = T[np.abs(ar) > 1e-6]; ar = ar[np.abs(ar) > 1e-6]
    T[ar < 0] = T[ar < 0][:, ::-1]
    # map original boundary vertices to output indices
    idx = np.full(len(pts), -1)
    for i, src in enumerate(ov):
        for s in src:
            idx[s] = i
    return vo, T, idx


def panel(name, mat, F, chart, loops, gap=2., r=3., depth=13., h=None, ds=None, group='body', mirror=False, offset=0., fine=1.):
    """Sheet-metal panel: loops are closed 2-D polygons in chart coordinates (outer first, then holes).
    `fine` scales the point spacing of the light version, which ignores h and ds."""
    if Q.get('light'):
        h, ds = 0 if h == 0 else Q['h'] * fine, Q['ds'] * fine
        if r < 2.5: r, depth = .5, min(depth, 6)
    h = Q['h'] if h is None else h; ds = ds or Q['ds']
    F0 = F
    if offset:
        F = lambda x, y, z: F0(x, y, z) - offset
    nb = Q['bevel']
    rings, base = [], []
    V, N, faces, k = [], [], [], 0
    chart_loops = []
    for li, L in enumerate(loops):
        if Q.get('light'):
            L = np.array(Polygon(L).simplify(2.2).exterior.coords)[:-1]
        L = dens(L, ds)
        ccw = area2(L) > 0
        if (li == 0) != ccw:
            L = L[::-1]                          # outer CCW, holes CW -> material always to the left
        P = onto(chart, F, L)
        n = grad(F, P)
        d = np.roll(P, -1, axis=0) - P
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        # orientation of the chart relative to the outward normal
        O, D = chart.rays(L)
        e = 1e-2
        pu, pv = onto(chart, F, L + [e * 50, 0]) - P, onto(chart, F, L + [0, e * 50]) - P
        flip = np.sign((np.cross(pu, pv) * n).sum(1).mean())
        b1 = np.cross(n, d) * flip                # in-surface, towards the material
        b0 = np.roll(b1, 1, axis=0)
        c = (b0 * b1).sum(1, keepdims=True)
        b = (b0 + b1) / np.maximum(1 + c, .45)
        proj = lambda e: onto(chart, F, chart.inv(P + b * e))
        bn = b / np.linalg.norm(b, axis=1, keepdims=True)
        R0 = proj(gap + r)
        R = [(R0, grad(F, R0))]
        for j in range(1, nb + 1):
            f = np.pi / 2 * j / nb
            q = proj(gap + r * (1 - np.sin(f)))
            R.append((q - n * r * (1 - np.cos(f)), n * np.cos(f) - bn * np.sin(f)))
        if depth:
            q = proj(gap)
            R.append((q - n * (r + depth), -bn))
        m = len(L)
        idx = []
        for (p, nn) in R:
            V.append(p); N.append(nn); idx.append(np.arange(k, k + m)); k += m
        for a, bb in zip(idx[:-1], idx[1:]):
            for i in range(m):
                j = (i + 1) % m
                f = (a[i], bb[i], bb[j], a[j])
                faces.append(f if flip > 0 else f[::-1])
        chart_loops.append(chart.inv(R0)); base.append(idx[0])
        rings.append(flip)
    vo, T, idx = fill(chart_loops, h)
    nB = sum(map(len, chart_loops))
    P = onto(chart, F, vo)
    extra = np.zeros((0, 2))
    for _ in range(3 if h and not Q.get('light') else 0):      # halve edges where the chart is stretched or the skin bends sharply
        e = np.unique(np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], axis=1), axis=0)
        rim = np.zeros(len(vo), bool); rim[idx[:nB][idx[:nB] >= 0]] = True
        L, g = np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1), grad(F, P)
        bend = (g[e[:, 0]] * g[e[:, 1]]).sum(1) < .9925                # 7 degrees
        e = e[((L > 1.8 * h) | (bend & (L > .4 * h))) & ~(rim[e[:, 0]] & rim[e[:, 1]])]
        if not len(e): break
        extra = np.r_[extra, vo[e].mean(1)]
        vo, T, idx = fill(chart_loops, h, extra)
        P = onto(chart, F, vo)
    gn = grad(F, P)
    mp = np.arange(len(vo)) + k
    flat = np.concatenate(base)
    for s in range(nB):
        if idx[s] >= 0:
            mp[idx[s]] = flat[s]
    V.append(P); N.append(gn)
    T = mp[T]
    if rings[0] < 0:
        T = T[:, ::-1]
    V, N = np.concatenate(V), np.concatenate(N)
    T = drop_slivers(V, N, T)
    faces += [tuple(t) for t in T]
    V, N, faces = compact(V, N, faces)
    add(name, mat, V, faces, N, group=group, mirror=mirror)
    return chart_loops


def drop_slivers(V, N, T):
    """Rim points that are collinear in the chart but not in space can leave triangles standing on edge: remove them."""
    a = V[T]
    fn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    return T[np.abs((fn * N[T].mean(1)).sum(1)) > .2]


def compact(V, N, faces):
    used = np.zeros(len(V), bool)
    for f in faces:
        used[list(f)] = True
    m = np.cumsum(used) - 1
    return V[used], (None if N is None else N[used]), [tuple(int(m[i]) for i in f) for f in faces]


# ------------------------------------------------------- sweeps and primitives
def sweep(name, mat, path, prof, normals=None, closed=False, caps=True, up=(0, 0, 1), group='body', mirror=False, smooth=35., raw=False):
    """prof: closed CCW (b, n) outline; b = lateral, n = along the surface normal."""
    P = np.asarray(path, float)
    prof = np.asarray(prof, float)
    if Q.get('light'):
        i = rdp(np.r_[P, P[:1]] if closed else P, 2.0)
        i = i[i < len(P)]
        P = P[i]; normals = None if normals is None else np.asarray(normals, float)[i]
        if len(prof) > 6:
            prof = prof[::max(1, len(prof) // 6)] if len(prof) > 9 else np.array(Polygon(prof).simplify(1.6).exterior.coords)[:-1]
    if closed:
        d = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    n = np.tile(np.asarray(up, float), (len(P), 1)) if normals is None else np.asarray(normals, float)
    n = n - (n * d).sum(1, keepdims=True) * d
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    b = np.cross(n, d)
    # miter so that corners keep their width
    if closed:
        e = P - np.roll(P, 1, 0)
    else:
        e = np.r_[np.diff(P, axis=0)[:1], np.diff(P, axis=0)]
    e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9)
    c = np.maximum((e * d).sum(1), .5)[:, None]
    m, k = len(prof), len(P)
    V = (P[:, None] + (b / c)[:, None] * prof[None, :, :1] + n[:, None] * prof[None, :, 1:]).reshape(-1, 3)
    F = []
    for i in range(k if closed else k - 1):
        for j in range(m):
            a, bb = i * m + j, i * m + (j + 1) % m
            cc, dd = ((i + 1) % k) * m + (j + 1) % m, ((i + 1) % k) * m + j
            F.append((a, bb, cc, dd))
    if caps and not closed:
        F.append(tuple(range(m - 1, -1, -1))); F.append(tuple(range((k - 1) * m, k * m)))
    if area2(prof) < 0:
        F = [f[::-1] for f in F]
    add(name, mat, V, F, group=group, mirror=mirror, smooth=smooth, raw=raw)


def circ(r, n=10, c=(0, 0)):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]


def rrect(w, h, r=0., n=4, c=(0, 0)):
    p = np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]) + np.array(c)
    return rounded(p, r, n) if r > 0 else p


def tube(name, mat, path, r, n=10, **kw):
    P = np.asarray(path, float)
    d = P[-1] - P[0]
    up = (0, 0, 1) if abs(d[2]) < .9 * np.linalg.norm(d) else (0, 1, 0)
    sweep(name, mat, P, circ(r, n), up=up, **kw)


def lathe(prof, n, axis='y', a0=0.):
    """Revolve (radius, h) points; h runs along +axis. Returns V, faces with normals outwards for CCW prof."""
    prof = np.asarray(prof, float)
    if Q.get('light'): n = min(n, 32)
    a = a0 + np.linspace(0, 2 * np.pi, n, endpoint=False)
    V, m = [], len(prof)
    for t in a:
        r, h = prof[:, 0], prof[:, 1]
        c, s = r * np.cos(t), r * np.sin(t)
        V.append({'y': np.c_[c, h, s], 'x': np.c_[h, c, s], 'z': np.c_[c, s, h]}[axis])
    V = np.concatenate(V)
    F = []
    for i in range(n):
        for j in range(m - 1):
            A, B = i * m + j, i * m + j + 1
            C, D = ((i + 1) % n) * m + j + 1, ((i + 1) % n) * m + j
            q = [A, B, C, D]
            if prof[j, 0] < 1e-6: q = [A, B, C]
            elif prof[j + 1, 0] < 1e-6: q = [A, B, D]
            F.append(tuple(q))
    return V, F


def extrude(poly, h, bevel=0., nb=2, grid=None):
    """Extrude a shapely (multi)polygon from n=0 to n=h with a rounded top edge. Returns (u, v, n) verts and faces."""
    if Q.get('light'): poly, nb = poly.simplify(.8), 1
    polys = list(poly.geoms) if hasattr(poly, 'geoms') else [poly]
    V, F, k = [], [], 0
    for p in polys:
        p = shapely.geometry.polygon.orient(p)
        loops = [np.array(p.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in p.interiors]
        tops = []
        base = []
        for L in loops:
            d = np.roll(L, -1, 0) - L
            d /= np.linalg.norm(d, axis=1, keepdims=True)
            b1 = np.c_[-d[:, 1], d[:, 0]]
            b0 = np.roll(b1, 1, 0)
            b = (b0 + b1) / np.maximum(1 + (b0 * b1).sum(1, keepdims=True), .35)
            rows = [(L, 0.), (L, h - bevel)]
            for j in range(1, nb + 1) if bevel else ():
                f = np.pi / 2 * j / nb
                rows.append((L + b * bevel * (1 - np.cos(f)), h - bevel + bevel * np.sin(f)))
            ids = []
            for q, z in rows:
                V.append(np.c_[q, np.full(len(q), z)]); ids.append(np.arange(k, k + len(q))); k += len(q)
            m = len(L)
            for a, c in zip(ids[:-1], ids[1:]):
                F += [(a[i], a[(i + 1) % m], c[(i + 1) % m], c[i]) for i in range(m)]
            tops.append(rows[-1][0]); base.append(ids[-1])
        vo, T, idx = fill(tops, grid)
        mp = np.arange(len(vo)) + k
        flat = np.concatenate(base)
        for s in range(len(flat)):
            if idx[s] >= 0: mp[idx[s]] = flat[s]
        V.append(np.c_[vo, np.full(len(vo), h)]); k += len(vo)
        F += [tuple(t) for t in mp[T]]
    V = np.concatenate(V)
    V, _, F = compact(V, None, F)
    return V, F


def frame(V, o, ex, ey, en):
    ex, ey, en = (np.asarray(a, float) / np.linalg.norm(a) for a in (ex, ey, en))
    return np.asarray(o, float) + V[:, :1] * ex + V[:, 1:2] * ey + V[:, 2:] * en


def _hand(F, ex, ey, en):
    return F if np.dot(np.cross(ex, ey), en) > 0 else [f[::-1] for f in F]


def solid(name, mat, poly, h, o, ex, ey, en, bevel=0., nb=2, grid=None, **kw):
    """Extrusion placed in space: poly lies in ex/ey, grows along en."""
    V, F = extrude(poly, h, bevel, nb, grid)
    add(name, mat, frame(V, o, ex, ey, en), _hand(F, ex, ey, en), **kw)


def decal(name, mat, poly, h, F, chart, to_uv, bevel=0., nb=2, grid=None, base=0., **kw):
    """Extrusion that follows a curved surface. to_uv maps (u, v) of the polygon to chart coordinates."""
    V, Fc = extrude(poly, h, bevel, nb, grid)
    uv = to_uv(V[:, 0], V[:, 1])
    P = onto(chart, F, np.c_[uv[0], uv[1]])
    n = grad(F, P)
    P = P + n * (V[:, 2:] + base)
    f = np.array([t[:3] for t in Fc[-200:]])
    fn = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
    if (fn * n[f[:, 0]]).sum() < 0:
        Fc = [t[::-1] for t in Fc]
    add(name, mat, P, Fc, **kw)


def loft(name, mat, rows, flip=False, close_v=False, **kw):
    """Grid through equally sampled 3-D polylines."""
    R = np.asarray(rows, float)
    k, m = R.shape[:2]
    if Q.get('light') and not close_v and k > 1:                      # drop samples that add no shape
        keep = np.zeros(m, bool)
        for row in R: keep[rdp(row, 2.5)] = True
        if keep.sum() > .6 * m: keep[:] = False; keep[::2] = True; keep[-1] = True
        R = R[:, keep]; m = R.shape[1]
        kr = rdp(R.reshape(k, -1), 6.0); R = R[kr]; k = len(kr)
    F = []
    for i in range(k if close_v else k - 1):
        for j in range(m - 1):
            q = (i * m + j, i * m + j + 1, ((i + 1) % k) * m + j + 1, ((i + 1) % k) * m + j)
            F.append(q[::-1] if flip else q)
    add(name, mat, R.reshape(-1, 3), F, **kw)


def softbox(name, mat, c, s, r, n=6, rot=None, shear=None, **kw):
    """Box with truly round edges. rot: 3x3 matrix, shear: callable on local coordinates."""
    n = 3 if Q.get('light') else n
    half = np.asarray(s, float) / 2
    r = min(r, half.min() * .999)
    V, N, F, k = [], [], [], 0
    for ax in range(3):
        for sg in (-1, 1):
            a, b = [i for i in range(3) if i != ax]
            def ticks(h):
                e = r * (1 - np.cos(np.linspace(0, np.pi / 2, n)))
                t = np.r_[-h + e, h - e[::-1]]
                return np.unique(np.round(t, 6))
            A, B = np.meshgrid(ticks(half[a]), ticks(half[b]), indexing='ij')
            p = np.zeros((A.size, 3)); p[:, a] = A.ravel(); p[:, b] = B.ravel(); p[:, ax] = sg * half[ax]
            q = np.clip(p, -(half - r), half - r)
            d = p - q; d /= np.linalg.norm(d, axis=1, keepdims=True)
            V.append(q + r * d); N.append(d)
            m0, m1 = A.shape
            pos = np.dot(np.cross(np.eye(3)[a], np.eye(3)[b]), np.eye(3)[ax]) * sg > 0
            for i in range(m0 - 1):
                for j in range(m1 - 1):
                    f = (k + i * m1 + j, k + (i + 1) * m1 + j, k + (i + 1) * m1 + j + 1, k + i * m1 + j + 1)
                    F.append(f if pos else f[::-1])
            k += A.size
    V, N = np.concatenate(V), np.concatenate(N)
    if shear is not None:
        V = shear(V); N = None
    if rot is not None:
        V = V @ np.asarray(rot).T; N = None if N is None else N @ np.asarray(rot).T
    add(name, mat, V + np.asarray(c, float), F, N, **kw)


def rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def star_polygon(R, k=.165):
    a = np.radians(90 + np.arange(6) * 60)
    r = np.where(np.arange(6) % 2 == 0, R, R * k)
    return np.c_[r * np.cos(a), r * np.sin(a)]


def star(name, mat, R, h, o, ex, ey, en, k=.165, two=False, base=0., **kw):
    """Three-pointed star with ridged arms (relief height h)."""
    p = star_polygon(R, k)
    V = np.r_[np.c_[p, np.zeros(6) + base], [[0, 0, base + h]], [[0, 0, base - h if two else base]]]
    F = [(i, (i + 1) % 6, 6) for i in range(6)] + [((i + 1) % 6, i, 7) for i in range(6)]
    add(name, mat, frame(V, o, ex, ey, en), _hand(F, ex, ey, en), smooth=1., **kw)


def torus(name, mat, R, r, o, ex, ey, n=64, m=12, squash=1., **kw):
    n, m = (max(16, n // 3), 6) if Q.get('light') else (n, m)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ex, ey = np.asarray(ex, float) / np.linalg.norm(ex), np.asarray(ey, float) / np.linalg.norm(ey)
    P = np.asarray(o, float) + R * (np.cos(a)[:, None] * ex + np.sin(a)[:, None] * ey)
    p = circ(r, m); p[:, 1] *= squash
    sweep(name, mat, P, p, normals=np.tile(np.cross(ex, ey), (n, 1)), closed=True, **kw)


def box(name, mat, c, s, r=0., **kw):
    """Axis-aligned slab with rounded plan corners and a soft top edge."""
    p = Polygon(rrect(s[0], s[1], r, 5))
    b = min(r * .6, s[2] * .4)
    V, F = extrude(p, s[2], b, 3)
    F.append(tuple(range(len(p.exterior.coords) - 2, -1, -1)))
    add(name, mat, V + np.array(c, float) - [0, 0, s[2] / 2], F, **kw)
