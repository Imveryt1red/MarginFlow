"""Geometry kit for the G63 build. All inputs are millimetres.

Axes: x = car's left (+), y = rearwards (front axle at 0), z = up from the ground.
Every part becomes a Blender object tagged with a group; build.py joins them.
"""
import math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from scipy.interpolate import PchipInterpolator
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.prepared import prep

MM = 0.001
_n = [0]


# ------------------------------------------------------------------ basics
def pch(pts):
    a = np.array(pts, float)
    f = PchipInterpolator(a[:, 0], a[:, 1], extrapolate=False)
    lo, hi, y0, y1 = a[0, 0], a[-1, 0], a[0, 1], a[-1, 1]
    return lambda x: np.where(np.asarray(x) <= lo, y0, np.where(np.asarray(x) >= hi, y1,
                              f(np.clip(x, lo, hi))))


def sstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n < 1e-9, 1, n)


def rnd(pts, closed=True, n=6, r=0):
    """Polyline with rounded corners. pts: (x, y) or (x, y, radius)."""
    P = [(p[0], p[1], p[2] if len(p) > 2 else r) for p in pts]
    out, m = [], len(P)
    for i, (x, y, rr) in enumerate(P):
        if (not closed and i in (0, m - 1)) or rr <= 0:
            out.append((x, y)); continue
        a, b, c = np.array(P[i - 1][:2]), np.array((x, y)), np.array(P[(i + 1) % m][:2])
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        u, v = u / lu, v / lv
        ang = math.acos(np.clip(u @ v, -1, 1))
        if ang > math.pi - 1e-3:                       # straight: keep the point count constant
            h = min(rr * .1, lu * .3, lv * .3)
            out += [tuple(b + (u * (1 - 2 * k / n) if k * 2 < n else v * (2 * k / n - 1)) * h) for k in range(n + 1)]; continue
        t = min(rr / math.tan(ang / 2), lu * .499, lv * .499)
        rr = t * math.tan(ang / 2)
        ctr = b + unit(u + v) * rr / math.sin(ang / 2)
        p0, p1 = b + u * t - ctr, b + v * t - ctr
        a0 = math.atan2(p0[1], p0[0])
        d = (math.atan2(p1[1], p1[0]) - a0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(n + 1):
            q = a0 + d * k / n
            out.append((ctr[0] + rr * math.cos(q), ctr[1] + rr * math.sin(q)))
    return out


def rrect(cx, cy, w, h, r, n=6):
    a, b = w / 2, h / 2
    return rnd([(cx - a, cy - b, r), (cx + a, cy - b, r), (cx + a, cy + b, r), (cx - a, cy + b, r)], n=n)


def circ(cx, cy, r, n=48, a0=0.0):
    return [(cx + r * math.cos(a0 + 2 * math.pi * k / n), cy + r * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]


def densify(loop, step, closed=True):
    out, m = [], len(loop)
    for i in range(m if closed else m - 1):
        a, b = np.array(loop[i][:2], float), np.array(loop[(i + 1) % m][:2], float)
        k = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        out += [tuple(a + (b - a) * j / k) for j in range(k)]
    if not closed:
        out.append(tuple(loop[-1][:2]))
    return out


def clean(loop, eps=.05):
    out = []
    for p in loop:
        if not out or math.dist(p, out[-1]) > eps:
            out.append((float(p[0]), float(p[1])))
    if len(out) > 1 and math.dist(out[0], out[-1]) <= eps:
        out.pop()
    return out


def area(loop):
    a = np.array(loop); b = np.roll(a, -1, 0)
    return .5 * float(np.sum(a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]))


def polys(g):
    if g.is_empty: return []
    if isinstance(g, Polygon): return [g]
    return [p for p in g.geoms if isinstance(p, Polygon) and p.area > 1]


def fillet(g, r_in, r_out=0):
    """Round concave corners by r_in and convex ones by r_out."""
    g = g.buffer(r_in, 12).buffer(-r_in, 12)
    return g.buffer(-r_out, 12).buffer(r_out, 12) if r_out else g


# ------------------------------------------------------------------ object creation
def add(V, F, mat, group='body', N=None, angle=35, uv=None, mirror=False, name=None, bevel=0, bseg=2, scale=MM):
    """V in mm. N = per-vertex normals (exact shading) or None for smooth-by-angle."""
    V = np.asarray(V, float).reshape(-1, 3)
    objs = []
    for sgn in ((1, -1) if mirror else (1,)):
        v = V * (sgn, 1, 1)
        f = [tuple(q[::-1]) for q in F] if sgn < 0 else [tuple(q) for q in F]
        _n[0] += 1
        me = bpy.data.meshes.new(name or f'{mat}_{_n[0]}')
        me.from_pydata((v * scale).tolist(), [], f)
        me.materials.append(bpy.data.materials[mat])
        if uv is not None:
            lay = me.uv_layers.new(name='UVMap')
            vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi)
            lay.data.foreach_set('uv', np.asarray(uv, float)[vi].ravel())
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        if N is not None:
            me.normals_split_custom_set_from_vertices((unit(N) * (sgn, 1, 1)).tolist())
        elif not bevel:
            me.set_sharp_from_angle(angle=math.radians(angle))
        g = group
        if mirror and '{s}' in group: g = group.format(s='L' if sgn > 0 else 'R')
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob['group'] = g
        if bevel:
            m = ob.modifiers.new('b', 'BEVEL'); m.width = bevel * scale; m.segments = bseg
            m.limit_method = 'ANGLE'; m.angle_limit = math.radians(angle); m.harden_normals = True
        objs.append(ob)
    return objs


def panel(outer, surf, mat, group='body', holes=(), prof=None, grid=70, lines=(), flip=False, mirror=False,
          r=3., t=18., back=None, uvs=None, name=None, step=None):
    """Sheet part: 2D outline with holes mapped through surf(u, v)->xyz with a rolled edge.

    prof: [(outset, depth)] from the face to the end of the edge wall.
    """
    if prof is None:
        prof = [(-r, 0), (-r * .617, r * .076), (-r * .293, r * .293), (-r * .076, r * .617), (0, r), (0, t)]
    st = step or grid
    loops = [clean(densify(outer, st))] + [clean(densify(h, st)) for h in holes]
    loops = loops[:1] + [h for h in loops[1:] if len(h) > 2 and abs(area(h)) > 4]
    if area(loops[0]) < 0: loops[0].reverse()
    for h in loops[1:]:
        if area(h) > 0: h.reverse()
    L, O = [], []
    for lp in loops:
        a = np.array(lp)
        e0, e1 = unit(a - np.roll(a, 1, 0)), unit(np.roll(a, -1, 0) - a)
        n0, n1 = np.stack([e0[:, 1], -e0[:, 0]], 1), np.stack([e1[:, 1], -e1[:, 0]], 1)
        b = unit(n0 + n1)
        c = np.clip(np.sum(b * n0, 1), .45, 1)
        L.append(a); O.append(b / c[:, None])
    A, OA = np.concatenate(L), np.concatenate(O)
    ring0 = A + OA * prof[0][0]
    poly = Polygon(ring0[:len(L[0])])
    s = len(L[0]); edges = [(i, (i + 1) % s) for i in range(s)]; hp = []
    for a in L[1:]:
        k = len(a); edges += [(s + i, s + (i + 1) % k) for i in range(k)]; hp.append(ring0[s:s + k]); s += k
    region = Polygon(ring0[:len(L[0])], hp)
    if not region.is_valid: region = region.buffer(0)
    pts = [tuple(p) for p in ring0]
    inner = region.buffer(-min(grid * .3, 12)); pin = prep(inner)
    for ln in lines:
        g = LineString(ln).intersection(region.buffer(-.6))
        for q in getattr(g, 'geoms', [g]):
            if q.is_empty or q.geom_type != 'LineString': continue
            d = densify(list(q.coords), grid, False); i0 = len(pts)
            pts += d; edges += [(i0 + i, i0 + i + 1) for i in range(len(d) - 1)]
    lset = [LineString(ln).buffer(grid * .22) for ln in lines]
    x0, y0, x1, y1 = region.bounds
    for i in range(1, int((x1 - x0) / grid) + 1):
        for j in range(1, int((y1 - y0) / grid) + 1):
            p = Point(x0 + i * grid + (j % 2) * grid * .5 - grid * .25, y0 + j * grid)
            if pin.contains(p) and not any(q.contains(p) for q in lset): pts.append((p.x, p.y))
    cv, _, cf, ov, _, _ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-4)
    C = np.array([tuple(v) for v in cv])
    pr = prep(region.buffer(1e-3))
    F = [f for f in cf if pr.contains(Point(C[list(f)].mean(0)))]
    m = len(A); idx = {}
    for k, o in enumerate(ov):
        for q in o:
            if q < m: idx[q] = k

    def ev(uv):
        h = .4
        P = surf(uv[:, 0], uv[:, 1])
        Pu = (surf(uv[:, 0] + h, uv[:, 1]) - surf(uv[:, 0] - h, uv[:, 1])) / (2 * h)
        Pv = (surf(uv[:, 0], uv[:, 1] + h) - surf(uv[:, 0], uv[:, 1] - h)) / (2 * h)
        nn = unit(np.cross(Pu, Pv)) * (-1 if flip else 1)
        return P, Pu, Pv, nn

    P, _, _, nn = ev(C)
    P = P - nn * prof[0][1]
    V, NN, UV = [P], [nn], [C]
    base = len(C); prev = [idx.get(i, 0) for i in range(m)]
    seg = [np.array((prof[k + 1][1] - prof[k][1], prof[k + 1][0] - prof[k][0])) for k in range(len(prof) - 1)]
    for k in range(1, len(prof)):
        a = seg[k - 1]; b = seg[k] if k < len(seg) else a
        w = unit(unit(a) + unit(b))
        uv = A + OA * prof[k][0]
        P, Pu, Pv, nn = ev(uv)
        od = unit(OA[:, :1] * Pu + OA[:, 1:] * Pv)
        V.append(P - nn * prof[k][1]); NN.append(unit(od * w[0] + nn * w[1])); UV.append(uv)
        s = 0
        for a_ in L:
            n_ = len(a_)
            for i in range(n_):
                j = (i + 1) % n_
                F.append((prev[s + i], base + s + i, base + s + j, prev[s + j]))
            s += n_
        prev = list(range(base, base + m)); base += m
    if flip: F = [tuple(f[::-1]) for f in F]
    V, NN, UV = np.concatenate(V), np.concatenate(NN), np.concatenate(UV)
    # drop unused CDT vertices
    used = np.zeros(len(V), bool)
    for f in F: used[list(f)] = True
    re = np.cumsum(used) - 1
    F = [tuple(int(re[i]) for i in f) for f in F]
    uv = None
    if uvs is not None: uv = uvs(UV[used])
    o = add(V[used], F, mat, group, NN[used], uv=uv, mirror=mirror, name=name)
    if back:
        q = [tuple(p) for p in (A + OA * prof[-1][0])]
        k = len(L[0]); hs = []; s = k
        for a_ in L[1:]: hs.append(q[s:s + len(a_)]); s += len(a_)
        d = prof[-1][1]
        panel(q[:k], lambda u, v: surf(u, v) - ev(np.stack([u, v], 1))[3] * d, back, group, hs,
              prof=[(0, 0)], grid=grid, flip=not flip, mirror=mirror)
    return o


# ------------------------------------------------------------------ structured surfaces
def gridmesh(P, mat, group='body', closed_u=False, closed_v=False, flip=False, rim=None, mirror=False, uv=None,
             angle=None, **k):
    """P[nu][nv][3] -> quad mesh, smooth normals from the grid."""
    P = np.asarray(P, float)
    if rim:
        r, dep = rim
        def ext(P, ax, end):
            Q = np.moveaxis(P, ax, 0)
            if end: Q = Q[::-1]
            o = unit(Q[0] - Q[1])
            side = unit(np.gradient(Q[0], axis=0))
            n = np.cross(o, side)
            if (ax == 0) == bool(end): n = -n
            if flip: n = -n
            rows = [Q[0] + o * r * math.sin(a) - n * r * (1 - math.cos(a)) for a in (.52, 1.05, 1.57)]
            rows.append(rows[-1] - n * dep)
            Q = np.concatenate([np.stack(rows[::-1]), Q])
            if end: Q = Q[::-1]
            return np.moveaxis(Q, 0, ax)
        for e in (0, 1): P = ext(P, 0, e)
        for e in (0, 1): P = ext(P, 1, e)
    nu, nv = P.shape[:2]
    def grad(a, ax, cl):
        if cl: return np.roll(a, -1, ax) - np.roll(a, 1, ax)
        return np.gradient(a, axis=ax)
    N = unit(np.cross(grad(P, 0, closed_u), grad(P, 1, closed_v)))
    F = []
    for i in range(nu if closed_u else nu - 1):
        for j in range(nv if closed_v else nv - 1):
            a, b = i * nv + j, ((i + 1) % nu) * nv + j
            c, d = ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv
            F.append((d, c, b, a) if flip else (a, b, c, d))
    if flip: N = -N
    return add(P, F, mat, group, None if angle else N.reshape(-1, 3), mirror=mirror, uv=uv, angle=angle or 35, **k)


def revolve(prof, mat, group='body', o=(0, 0, 0), axis='x', seg=64, flip=False, a0=0, a1=2 * math.pi, angle=30, mirror=False, **k):
    """prof: [(radius, axial)]. Sharp corners split by angle."""
    prof = np.array(prof, float); full = abs(a1 - a0 - 2 * math.pi) < 1e-6
    th = np.linspace(a0, a1, seg + (0 if full else 1), endpoint=not full)
    c, s = np.cos(th)[:, None], np.sin(th)[:, None]
    r, h = prof[None, :, 0], np.repeat(prof[None, :, 1], len(th), 0)
    if axis == 'x': P = np.stack([h, r * c, r * s], -1)
    elif axis == 'y': P = np.stack([r * s, h, r * c], -1)
    else: P = np.stack([r * c, r * s, h], -1)
    P = P + np.array(o)
    nu, nv = P.shape[:2]; V = P.reshape(-1, 3); F = []
    for i in range(nu if full else nu - 1):
        for j in range(nv - 1):
            a, b = i * nv + j, ((i + 1) % nu) * nv + j
            q = [a, b, b + 1, a + 1]
            if prof[j, 0] < 1e-6: q = [a, b + 1, a + 1]
            elif prof[j + 1, 0] < 1e-6: q = [a, b, a + 1]
            F.append(tuple(q[::-1]) if flip else tuple(q))
    return add(V, F, mat, group, angle=angle, mirror=mirror, **k)


def loft(rings, mat, group='body', cap=(True, True), flip=False, angle=35, mirror=False, closed=True, **k):
    R = np.asarray(rings, float); m, n = R.shape[:2]; F = []
    for i in range(m - 1):
        for j in range(n if closed else n - 1):
            a, b = i * n + j, i * n + (j + 1) % n
            F.append((a, b, b + n, a + n))
    if cap[0]: F.append(tuple(range(n))[::-1])
    if cap[1]: F.append(tuple((m - 1) * n + j for j in range(n)))
    if flip: F = [f[::-1] for f in F]
    return add(R, F, mat, group, angle=angle, mirror=mirror, **k)


def sweep(path, sec, mat, group='body', up=(0, 0, 1), closed=False, cap=True, mirror=False, angle=35, scale_fn=None, **k):
    """Sweep a 2D section [(side, up)] along a 3D path."""
    P = np.asarray(path, float); S = np.asarray(sec, float)
    if closed: T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    else: T = unit(np.gradient(P, axis=0))
    U = np.asarray(up, float)
    if U.ndim == 1: U = np.repeat(U[None], len(P), 0)
    B = unit(np.cross(T, U)); U2 = np.cross(B, T)
    sc = np.ones(len(P)) if scale_fn is None else np.array([scale_fn(i / (len(P) - 1)) for i in range(len(P))])
    R = P[:, None] + (S[None, :, :1] * B[:, None] + S[None, :, 1:] * U2[:, None]) * sc[:, None, None]
    if closed: R = np.concatenate([R, R[:1]])
    if area(sec) > 0: R = R[:, ::-1]
    return loft(R, mat, group, cap=(cap and not closed,) * 2, angle=angle, mirror=mirror, **k)


def tube(path, r, mat, group='body', seg=12, **k):
    P = np.asarray(path, float)
    t = unit(P[-1] - P[0]) if not k.get('closed') else np.array([0, 0, 0])
    up = k.pop('up', (0, 0, 1) if abs(t[2]) < .9 else (0, 1, 0))
    return sweep(P, circ(0, 0, r, seg), mat, group, up=up, angle=60, **k)


def smooth3(pts, n=40, closed=False):
    """Catmull-Rom through 3D points."""
    P = np.asarray(pts, float); m = len(P); out = []
    segs = m if closed else m - 1
    for i in range(segs):
        p1, p2 = P[i], P[(i + 1) % m]
        p0 = P[i - 1] if closed or i else 2 * p1 - p2
        p3 = P[(i + 2) % m] if closed or i + 2 < m else 2 * p2 - p1
        for t in np.linspace(0, 1, max(2, n // segs), endpoint=False):
            out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    if not closed: out.append(P[-1])
    return np.array(out)


def frame(o, x, y):
    """Affine map for local (a, b, c) coordinates: o + a*x + b*y + c*(x cross y)."""
    o, x, y = np.array(o, float), unit(x), unit(y)
    y = unit(y - x * (x @ y)); z = np.cross(x, y)
    M = np.stack([x, y, z])
    return lambda p: np.asarray(p, float) @ M + o


def plane(o, x, y):
    f = frame(o, x, y)
    return lambda u, v: f(np.stack([np.asarray(u, float), np.asarray(v, float), np.zeros_like(np.asarray(u, float))], -1))


def rbox(c, size, r, mat, group='body', seg=3, M=None, mirror=False, **k):
    """Box with rounded edges; M maps local coordinates to the world."""
    a = np.array(size, float) / 2; r = min(r, a.min() * .98)
    sg = [-1, 1]; V, N, F = [], [], []
    # each face as a grid extended over the rounded border
    ang = np.linspace(0, math.pi / 4, seg + 1)
    for ax in range(3):
        for s in sg:
            u, v = (ax + 1) % 3, (ax + 2) % 3
            def ticks(h): return [(-(h - r), -t) for t in ang[::-1]] + [((h - r), t) for t in ang]
            tu, tv = ticks(a[u]), ticks(a[v]); b0 = len(V)
            for (pu, au) in tu:
                for (pv, av) in tv:
                    d = np.zeros(3); d[ax] = 1; d[u] = math.tan(au); d[v] = math.tan(av); d = unit(d)
                    p = np.zeros(3); p[ax] = a[ax] - r; p[u] = pu; p[v] = pv
                    q = p + d * r; q[ax] *= s; d[ax] *= s
                    V.append(q); N.append(d)
            nu, nv = len(tu), len(tv)
            for i in range(nu - 1):
                for j in range(nv - 1):
                    f = (b0 + i * nv + j, b0 + (i + 1) * nv + j, b0 + (i + 1) * nv + j + 1, b0 + i * nv + j + 1)
                    F.append(f if s > 0 else f[::-1])
    V, N = np.array(V), np.array(N)
    if M is not None: N = M(N) - M(np.zeros(3)); V = M(V)
    else: V = V + np.array(c)
    return add(V, F, mat, group, N, mirror=mirror, **k)


# ------------------------------------------------------------------ lettering and emblem
_tp = {}


def text_polys(s, size, bold=True, slant=0., font=None, stretch=1.):
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    fp = FontProperties(family=font or 'DejaVu Sans', weight='bold' if bold else 'normal')
    g = Polygon()
    for q in TextPath((0, 0), s, size=size, prop=fp).to_polygons(closed_only=True):
        if len(q) > 3: g = g.symmetric_difference(Polygon(q).buffer(0))
    x0, y0, x1, y1 = g.bounds
    from shapely import affinity as af
    g = af.translate(g, -(x0 + x1) / 2, -(y0 + y1) / 2)
    return af.affine_transform(g, [stretch, slant, 0, 1, 0, 0])


def emboss(g, surf, mat, group='body', h=2.5, r=.5, flip=False, grid=40, mirror=False):
    """Raise 2D polygons h mm above a surface."""
    for p in polys(g):
        panel(list(p.exterior.coords)[:-1], surf, mat, group, [list(i.coords)[:-1] for i in p.interiors],
              prof=[(-r, -h), (0, -h + r), (0, 1)], grid=grid, flip=flip, mirror=mirror)


def amg_polys(h):
    """Slanted bars followed by the letters."""
    from shapely import affinity as af
    from shapely.ops import unary_union
    t = text_polys('AMG', h * 1.36, slant=.25, stretch=1.25)
    x0, y0, x1, y1 = t.bounds; hh = y1 - y0; bars = []
    for k, w in enumerate((.42, .34, .26, .18)):
        x = x0 - h * .55 - k * h * .52
        bars.append(af.affine_transform(Polygon([(x - w * h, y0), (x, y0), (x, y1), (x - w * h, y1)]), [1, .55, 0, 1, 0, 0]))
    g = unary_union([t] + bars); x0, _, x1, _ = g.bounds
    return af.translate(g, -(x0 + x1) / 2, 0)


def star(R, M, mat, group='body', depth=None, ring=.085, w=.125, mirror=False):
    """Three-pointed star in a ring; M maps local (right, up, out) mm to the world."""
    d = depth or R * .16; ri = R * (1 - ring * 1.1); V, F = [], []
    V.append((0, 0, d))
    for k in range(3):
        a = math.pi / 2 + k * 2 * math.pi / 3
        V.append((ri * math.cos(a), ri * math.sin(a), d * .35))
        b = a + math.pi / 3
        V.append((R * w * math.cos(b), R * w * math.sin(b), 0))
    for k in range(3):
        t, n0, p0 = 1 + 2 * k, 2 + 2 * k, 2 + 2 * ((k - 1) % 3)
        F += [(0, t, n0), (0, p0, t)]
    add(M(V), F, mat, group, angle=5, mirror=mirror)
    th = np.linspace(0, 2 * math.pi, 73)[:-1]; ph = np.linspace(0, 2 * math.pi, 13)[:-1]
    rr = R * ring / 2; P = np.stack([np.stack([(R - rr + rr * np.cos(p)) * np.cos(th), (R - rr + rr * np.cos(p)) * np.sin(th),
                                              d * .5 + rr * 1.3 * np.sin(p) * np.ones_like(th)], -1) for p in ph], 1)
    gridmesh(M(P), mat, group, closed_u=True, closed_v=True, mirror=mirror)
