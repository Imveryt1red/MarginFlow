#!/usr/bin/env python3
"""Measure the finished model against the dimensions printed on the drawing."""
import numpy as np
import build


def main(q='full'):
    P = build.collect(q, verbose=False)
    from w124 import meshkit as mk
    V = np.concatenate([p['V'] for p in P if not p['name'].startswith('Mirror')])
    wh = {p['name']: np.array(p['origin']) for p in P if p['name'].startswith('Tyre')}
    body = np.concatenate([p['V'] for p in P if p['mat'] in ('paint', 'cladding', 'rubber') and not p['name'].startswith('Mirror')])
    roof = np.concatenate([p['V'] for p in P if p['name'] == 'Roof'])
    got = dict(length=np.ptp(V[:, 0]), width=np.ptp(body[:, 1]), height=roof[:, 2].max() - min(p['V'][:, 2].min() for p in P if p['name'].startswith('Tyre')),
               wheelbase=wh['Tyre_RL'][0] - wh['Tyre_FL'][0])
    ok = True
    for k, t in mk.TARGET.items():
        d = got[k] - t; ok &= abs(d) <= 5
        print(f'{k:10s} drawing {t:6.0f}   model {got[k]:7.1f}   {d:+.1f} mm')
    F = sum(sum(len(f) - 2 for f in p['F']) for p in P)
    bad = [p['name'] for p in P if not np.isfinite(p['V']).all() or (p['N'] is not None and not np.isfinite(p['N']).all())]
    print(f'{len(P)} parts, {F} triangles, parts with NaN: {bad or "none"}')
    print('front-most x %.1f, rear-most x %.1f, widest y %.1f' % (V[:, 0].min(), V[:, 0].max(), np.abs(body[:, 1]).max()))
    io = inside_out(P)
    print('parts seen from the back of their faces:', io or 'none')
    return ok and not bad and not io


def inside_out(P, rays=4000):
    """Share of sight lines, per part, that meet the back of its faces. Engines hide such faces.
    Liners, wheel wells, door cards and the sheets behind the grille and the rims only back other parts; their backs may show from below.
    Looks at the car from a sphere of viewpoints outside and from a few seats inside; glass is ignored."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    P = [p for p in P if p['mat'] not in ('glass', 'lens')]
    V = np.concatenate([p['V'] for p in P]) * [1, -1, 1]            # the design system is left-handed
    k, T, who = 0, [], []
    for i, p in enumerate(P):
        t = [(f[0] + k, f[j + 1] + k, f[j] + k) for f in p['F'] for j in range(1, len(f) - 1)]
        T += t; who += [i] * len(t); k += len(p['V'])
    T = np.array(T); a = V[T]; n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    ok = np.linalg.norm(n, axis=1) > 1e-3
    T, n, who = T[ok], n[ok], np.array(who)[ok]
    bvh = BVHTree.FromPolygons([tuple(v) for v in V.tolist()], [tuple(t) for t in T.tolist()], all_triangles=True)
    rng = np.random.default_rng(1)
    g = np.arange(48) + .5; el, az = np.arcsin(1 - 2 * g / 48), g * np.pi * (3 - 5 ** .5)
    eyes = [np.array([2434, 0, 500]) + 7000 * np.array([np.cos(e) * np.cos(t), np.cos(e) * np.sin(t), np.sin(e)]) for e, t in zip(el, az)]
    seats = [np.array(e, float) for e in ((2250, 350, 1130), (2250, -350, 1130), (3000, 0, 1130), (2000, 0, 1000))]
    seen, back = np.zeros(len(P)), np.zeros(len(P))
    for e in eyes + seats:
        outside = np.linalg.norm(e - [2434, 0, 500]) > 5000
        for d in V[T[rng.integers(0, len(T), rays), 0]] - e if outside else rng.normal(size=(rays, 3)):
            h = bvh.ray_cast(Vector(e), Vector(d))
            if h[2] is not None:
                seen[who[h[2]]] += 1; back[who[h[2]]] += n[h[2]] @ d > 0
    return {p['name']: (int(b), int(s)) for p, b, s in zip(P, back, seen) if s > 3 and b > .6 * s and not p['name'].startswith(('Liner', 'WheelWell', 'GrilleBack', 'DoorCard', 'RimDisc'))}


if __name__ == '__main__':
    import sys
    raise SystemExit(0 if main(sys.argv[1] if len(sys.argv) > 1 else 'full') else 1)
