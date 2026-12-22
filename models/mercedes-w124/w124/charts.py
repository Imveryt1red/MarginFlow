"""Charts: 2-D parametrisations that land on the zero set of a field by ray casting."""
import numpy as np


def solve(F, O, D, lo, hi, n=9, m=9):
    """Root of F along the rays O + t D: a few bisections, then Illinois false position."""
    a = np.full(len(O), float(lo)); b = np.full(len(O), float(hi))
    f = lambda t: F(*(O + D * t[:, None]).T)
    for _ in range(n):
        c = .5 * (a + b)
        out = f(c) > 0
        b = np.where(out, c, b); a = np.where(out, a, c)
    fa, fb = f(a), f(b)
    fa, fb = np.where(fa > 0, -1e-9, fa), np.where(fb < 0, 1e-9, fb)
    side = np.zeros(len(a))
    for _ in range(m):
        c = np.clip((a * fb - b * fa) / np.where(fb - fa == 0, 1, fb - fa), a, b)
        fc = f(c)
        out = fc > 0
        fa = np.where(out & (side == 1), fa * .5, fa); fb = np.where(~out & (side == -1), fb * .5, fb)
        b, fb = np.where(out, c, b), np.where(out, fc, fb)
        a, fa = np.where(out, a, c), np.where(out, fa, fc)
        side = np.where(out, 1, -1)
    t = np.where(np.abs(fa) < np.abs(fb), a, b)
    return O + D * t[:, None]


def grad(F, P, h=.6):
    P = np.asarray(P, float)
    g = np.empty_like(P)
    for i in range(3):
        a, b = P.copy(), P.copy()
        a[:, i] += h; b[:, i] -= h
        g[:, i] = F(*a.T) - F(*b.T)
    return g / np.linalg.norm(g, axis=1, keepdims=True)


class PlaneY:                       # side view (x, z) -> y
    def __init__(s, lo=300, hi=1100): s.lo, s.hi = lo, hi
    def rays(s, uv): return np.c_[uv[:, 0], 0 * uv[:, 0], uv[:, 1]], np.tile([0., 1, 0], (len(uv), 1))
    def inv(s, P): return P[:, [0, 2]]


class PlaneZ:                       # top view (x, y) -> z
    def __init__(s, lo=600, hi=1600): s.lo, s.hi = lo, hi
    def rays(s, uv): return np.c_[uv, 0 * uv[:, 0]], np.tile([0., 0, 1], (len(uv), 1))
    def inv(s, P): return P[:, :2]


class PlaneX:                       # front (sgn=-1) or rear (sgn=+1) view (y, z) -> x
    def __init__(s, sgn, x0, lo=0, hi=1500): s.g, s.x0, s.lo, s.hi = sgn, x0, lo, hi
    def rays(s, uv): return np.c_[0 * uv[:, 0] + s.x0, uv], np.tile([float(s.g), 0, 0], (len(uv), 1))
    def inv(s, P): return P[:, 1:]


class Capsule:
    """Cylinder around an x-parallel axis, closed by spherical fans in front of xa and behind xb."""
    def __init__(s, xa, xb, y0, z0, R=520., lo=20, hi=1500): s.xa, s.xb, s.y0, s.z0, s.R, s.lo, s.hi = xa, xb, y0, z0, R, lo, hi

    def rays(s, uv):
        u, th = uv[:, 0], uv[:, 1] / s.R
        c = np.clip(u, s.xa, s.xb); ph = (u - c) / s.R
        return (np.c_[c, 0 * u + s.y0, 0 * u + s.z0],
                np.c_[np.sin(ph), np.cos(ph) * np.cos(th), np.cos(ph) * np.sin(th)])

    def inv(s, P):
        c = np.clip(P[:, 0], s.xa, s.xb)
        d = P - np.c_[c, 0 * c + s.y0, 0 * c + s.z0]
        ph = np.arctan2(d[:, 0], np.hypot(d[:, 1], d[:, 2]))
        return np.c_[c + ph * s.R, np.arctan2(d[:, 2], d[:, 1]) * s.R]


class CylY:
    """Around a y-parallel axis: (y, angle). Used for the boot lid, which bends from deck to tail."""
    def __init__(s, x0, z0, R=450., lo=20, hi=1500): s.x0, s.z0, s.R, s.lo, s.hi = x0, z0, R, lo, hi

    def rays(s, uv):
        th = uv[:, 1] / s.R
        return np.c_[0 * th + s.x0, uv[:, 0], 0 * th + s.z0], np.c_[np.cos(th), 0 * th, np.sin(th)]

    def inv(s, P): return np.c_[P[:, 1], np.arctan2(P[:, 2] - s.z0, P[:, 0] - s.x0) * s.R]


def onto(chart, F, uv):
    uv = np.asarray(uv, float).reshape(-1, 2)
    O, D = chart.rays(uv)
    return solve(F, O, D, chart.lo, chart.hi)


side, top = PlaneY(), PlaneZ()
S = lambda F, pts: onto(side, F, pts)       # side-view points -> 3-D
T = lambda F, pts: onto(top, F, pts)        # top-view points  -> 3-D
