"""Working planes for the cockpit: buttons, wheels, slats and flat printed marks are laid out as seen from the seat."""
import numpy as np
from shapely.geometry import Polygon, LineString, box as sbox
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from .meshkit import *
from .meshkit import _hand
from .signs import text, icon

IN = dict(group='interior')
MARKS = {}
unit = lambda a: np.asarray(a, float) / np.linalg.norm(a)
polys = lambda g: [p for p in getattr(g, 'geoms', [g]) if not p.is_empty and p.geom_type == 'Polygon']
rr = lambda w, h, r=0., u=0., v=0., n=4: Polygon(rrect(w, h, r, n, (u, v)))


def outward(V, F, c=(0, 0, 0)):
    """Turn the faces of a shell that is star-shaped around c to the outside (in a right-handed local system)."""
    a = np.asarray(V, float) - c
    vol = sum(a[f[0]] @ np.cross(a[f[j]], a[f[j + 1]]) for f in F for j in range(1, len(f) - 1))
    return F if vol > 0 else [f[::-1] for f in F]


class Face:
    """u to the viewer's right, v up, n towards the viewer. The design system is left-handed, hence en = ey x ex."""
    def __init__(s, o, up, right=(0, -1, 0)):
        s.o = np.asarray(o, float); s.ex = unit(right)
        up = np.asarray(up, float); s.ey = unit(up - (up @ s.ex) * s.ex); s.en = np.cross(s.ey, s.ex)

    @classmethod
    def tilted(cls, o, deg):
        a = np.radians(deg)
        return cls(o, (-np.sin(a), 0, np.cos(a)))

    def p(s, u, v, n=0.): return s.o + u * s.ex + v * s.ey + n * s.en
    def at(s, u, v, n=0., turn=0., lean=0.):
        """Shifted plane; turn rotates it in itself (counter-clockwise), lean tips its top away from the viewer."""
        t, l = np.radians(turn), np.radians(lean)
        ex, ey = np.cos(t) * s.ex + np.sin(t) * s.ey, np.cos(t) * s.ey - np.sin(t) * s.ex
        return Face(s.p(u, v, n), np.cos(l) * ey - np.sin(l) * s.en, ex)

    def place(s, V): return s.o + V[:, :1] * s.ex + V[:, 1:2] * s.ey + V[:, 2:] * s.en
    def put(s, name, mat, V, F, **kw): add(name, mat, s.place(np.asarray(V, float)), _hand(F, s.ex, s.ey, s.en), **{**IN, **kw})

    def solid(s, name, mat, g, h, n=0., bevel=0., nb=2, grid=None, dome=None, **kw):
        """Raised shape; dome(u, v) adds to the height of its top."""
        V, F = extrude(g, h, bevel, nb, grid)
        if dome is not None: V[:, 2] += np.where(V[:, 2] >= h - bevel - 1e-6, dome(V[:, 0], V[:, 1]), 0)
        V[:, 2] += n
        s.put(name, mat, V, F, **kw)

    def slab(s, name, mat, u, v, w, h, d, n=0., r=1.5, bevel=.6, **kw): s.solid(name, mat, rr(w, h, r, u, v), d, n, min(bevel, d * .6), **kw)

    def prism(s, name, mat, prof, u0, u1, bevel=0., nb=1, **kw):
        """Outline in (v, n) drawn out along u, both ends finished."""
        V, F = extrude(Polygon(prof), abs(u1 - u0) / 2, bevel, nb)
        c = (u0 + u1) / 2; k = len(V)
        A, B = np.c_[c + V[:, 2], V[:, :2]], np.c_[c - V[:, 2], V[:, :2]]
        s.put(name, mat, np.r_[A, B], list(F) + [tuple(i + k for i in f[::-1]) for f in F], **kw)

    def turned(s, name, mat, prof, u=0., v=0., n=0., seg=28, ribs=0, depth=0., c=None, **kw):
        """Turned part on an axis along n; prof = (radius, height) points."""
        V, F = lathe(prof, seg, 'z')
        if ribs and not Q.get('light'):
            q = np.hypot(V[:, 0], V[:, 1]); a = np.arctan2(V[:, 1], V[:, 0]); lim = max(p[0] for p in prof) * .8
            V[:, :2] *= np.where(q > lim, 1 - depth / np.maximum(q, 1) * (np.cos(a * ribs) < 0), 1)[:, None]
        F = outward(V, F, c or (0, 0, min(p[1] for p in prof)))
        s.put(name, mat, V + [u, v, n], F, **kw)

    def wheel(s, name, mat, u, v, r, w, out, ribs=0, seg=48, **kw):
        """Thumb wheel turning about u that stands `out` mm proud of the plane."""
        V, F = lathe([(0, -w / 2), (r - 1, -w / 2), (r, 1 - w / 2), (r, w / 2 - 1), (r - 1, w / 2), (0, w / 2)], seg, 'z')
        if ribs and not Q.get('light'):
            i = np.arange(len(V)) // 6
            V[:, :2] *= np.where((i % 2 == 0) & (np.hypot(V[:, 0], V[:, 1]) > 1), 1 - .9 / r, 1)[:, None]
        W = np.c_[u + V[:, 2], v + V[:, 0], out - r + V[:, 1]]
        s.put(name, mat, W, outward(W, F, (u, v, out - r)), **kw)

    def band(s, name, mat, u0, u1, v, r, out, a, b, lift=.25, n=8, **kw):
        """Coloured strip on the rim of a thumb wheel between the angles a and b (degrees from the top)."""
        t = np.radians(np.linspace(a, b, n)); q = np.c_[v + (r + lift) * np.cos(t), out - r + (r + lift) * np.sin(t)]
        V = np.r_[np.c_[0 * t + u0, q], np.c_[0 * t + u1, q]]
        F = [(i, i + 1, i + 1 + n, i + n) for i in range(n - 1)]
        s.put(name, mat, V, outward(V, F, (u0, v, out - r)), **kw)

    def mark(s, name, mat, g, n=.3, f=None):
        """Flat print, collected by name and colour. f(u, v) gives the height of a surface that is not flat."""
        if Q.get('light'): g = g.simplify(.12)
        for p in polys(g):
            p = orient(p)
            vo, T, _ = fill([np.array(p.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in p.interiors], 0)
            z = np.full(len(vo), n) if f is None else f(vo[:, 0], vo[:, 1]) + n
            MARKS.setdefault((name, mat), []).append((s.place(np.c_[vo, z]), _hand([tuple(t) for t in T], s.ex, s.ey, s.en)))

    def print(s, name, txt, h, u=0., v=0., mat='print', n=.3, stroke=.15, align=0, f=None, wide=1., gap=.26):
        s.mark(name, mat, text(txt, h, (u, v), stroke, gap, align, wide), n, f)

    def sign(s, name, what, h, u=0., v=0., mat='print', n=.3, f=None): s.mark(name, mat, icon(what, h, (u, v)), n, f)

    def rocker(s, name, u, v, w, h, d=5., t=1.6, mat='switch', what=None, size=8.5, ink='print', led=None, marks='SwitchSigns', n=0.):
        """Two-plane rocker switch with a pictogram on the upper half and, if wanted, a pilot lamp on the lower."""
        s.prism(name, mat, [(v - h / 2, n), (v - h / 2 + .8, n + d + t), (v - h / 2 + 1.8, n + d + t), (v, n + d), (v + h / 2 - 1.8, n + d + t), (v + h / 2 - .8, n + d + t), (v + h / 2, n)], u - w / 2, u + w / 2, .8)
        f = lambda a, b: n + d + t * np.abs(b - v) / (h / 2 - 1.8)
        if what: s.sign(marks, what, size, u, v + h * .24, ink, .25, f)
        if led: s.mark(marks, led, Polygon(circ(1.5, 10, (u, v - h * .2))), .25, f)
        return f


def flush():
    """Turn the collected prints into one part per name and colour."""
    for (name, mat), L in MARKS.items():
        k, V, F = 0, [], []
        for v, f in L:
            V.append(v); F += [tuple(i + k for i in t) for t in f]; k += len(v)
        add(f'{name}_{mat}', mat, np.concatenate(V), F, **IN)
    MARKS.clear()


def limb(name, mat, path, a, b, up=(0, 0, 1), m=16, n=None, power=1., **kw):
    """Closed body through a curve with elliptic sections: half axis a sideways, b along `up` (values per given point)."""
    P = np.asarray(path, float); n = n or 4 * len(P)
    if Q.get('light'): n, m = max(4, n // 2), 8
    t = np.linspace(0, 1, len(P)); s = np.linspace(0, 1, n)
    C = np.array([PchipInterpolator(t, P[:, i])(s) for i in range(3)]).T
    A, B = PchipInterpolator(t, np.broadcast_to(a, len(P)))(s), PchipInterpolator(t, np.broadcast_to(b, len(P)))(s)
    d = np.gradient(C, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True)
    e2 = np.asarray(up, float) - (d @ np.asarray(up, float))[:, None] * d; e2 /= np.linalg.norm(e2, axis=1, keepdims=True)
    e1 = np.cross(e2, d)
    q = np.linspace(0, 2 * np.pi, m, endpoint=False); cq, sq = np.cos(q), np.sin(q)
    cq, sq = np.sign(cq) * np.abs(cq) ** power, np.sign(sq) * np.abs(sq) ** power
    V = np.concatenate([C[i] + np.outer(A[i] * cq, e1[i]) + np.outer(B[i] * sq, e2[i]) for i in range(n)])
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
    F += [tuple(range(m - 1, -1, -1)), tuple(range((n - 1) * m, n * m))]
    add(name, mat, V, outward(V, F, C.mean(0)), **{**IN, **kw})


def ellipsoid(name, mat, c, s, R=np.eye(3), n=18, m=14, power=1., **kw):
    if Q.get('light'): n, m = 10, 7
    q, w = np.linspace(0, 2 * np.pi, n, endpoint=False), np.linspace(-np.pi / 2, np.pi / 2, m)
    g = lambda x: np.sign(x) * np.abs(x) ** power
    V = np.array([[g(np.cos(b)) * g(np.cos(a)) * s[0], g(np.cos(b)) * g(np.sin(a)) * s[1], g(np.sin(b)) * s[2]] for b in w for a in q])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
    V = V @ np.asarray(R, float).T + np.asarray(c, float)
    add(name, mat, V, outward(V, F, np.asarray(c, float)), **{**IN, **kw})
