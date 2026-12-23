"""Signalled junctions: arms, stop lines, poles, pedestrian crossings and phase plans, derived from the street geometry.

The junction list comes from the traffic_signals nodes of OSM; the way ids per axis were checked by hand on imagery.
"""
from city import *

# id: name, nodes, axis A ways, axis B ways, green times (A, B) in seconds, offset of the cycle
JUNCTIONS = [
    ('murmanskaya_magnitogorskaya', 'Мурманская — Магнитогорская', [357816844], [74860541, 37321255], [160557006, 31946288], (32, 24), 0),
    ('murmanskaya_razvedchikov', 'Мурманская — Разведчиков', [381999471], [148282072, 783055686, 319575080], [165175615, 148432695, 1126970572, 160557006], (34, 26), 11),
    ('razvedchikov_gertsena', 'Разведчиков — Герцена', [480704114], [36991148, 1423842374, 1303403035, 1423842373], [149100607, 36991145], (32, 20), 27),
    ('zyryanovskaya_duzenko', 'Зыряновская — Дузенко', [430190779], [1303403036, 703332272], [40001244, 36991151], (34, 18), 5),
    ('zyryanovskaya_tolbukhina', 'Зыряновская — Толбухина', [430190840], [1303403036, 36991152, 410145957], [36991149, 40001246], (30, 22), 38),
    ('kuznetskoe_obnorskogo', 'Кузнецкое шоссе — Обнорского', [357816889, 9138858588], [133360576, 148651318, 37030506], [988747249, 988747248], (36, 24), 0),
    ('kuznetskoe_razvyazka', 'Кузнецкое шоссе — съезд с Байдаевского шоссе', [381999455], [133360576], [33510093], (38, 20), 19)]
CENTRE = {'murmanskaya_razvedchikov': (4.5, -8.0), 'razvedchikov_gertsena': (1.0, -6.5), 'zyryanovskaya_duzenko': (0, -1.8), 'zyryanovskaya_tolbukhina': (0, -1), 'kuznetskoe_obnorskogo': (-2, -4)}
unit = lambda v: v / (np.hypot(*v) + 1e-12)


def build(c):
    node = {i: (x, y) for i, x, y, t in c.P[('highway', 'traffic_signals')]}; W = {w.id: w for w in c.W}; out = []
    for key, name, nodes, wa, wb, green, offset in JUNCTIONS:
        C = np.mean([node[n] for n in nodes], 0) if key == 'kuznetskoe_obnorskogo' else np.array(node[nodes[0]]); C = C + np.array(CENTRE.get(key, (0, 0))); arms = []
        R = 30.0; ring = Point(C).buffer(R, quad_segs=48).exterior
        for ax, ids in (('A', wa), ('B', wb)):
            for i in ids:
                w = W[i]
                for q in shapely.get_coordinates(w.line.intersection(ring)):
                    d = w.line.project(Point(q)); a, b = w.line.interpolate(max(d - 1.5, 0)), w.line.interpolate(min(d + 1.5, w.line.length)); v = unit(np.array([b.x - a.x, b.y - a.y])); r = q - C; o = 1 if v @ r > 0 else -1
                    arms.append(dict(way=w, axis=ax, q=q, u=v * o, inn=(not w.oneway) or o < 0, outw=(not w.oneway) or o > 0, ang=np.degrees(np.arctan2(*(v * o)[::-1]))))
        groups = []                                            # carriageways that leave the junction side by side form one arm
        for a in sorted(arms, key=lambda a: a['ang']):
            for g in groups:
                if g[0]['axis'] == a['axis'] and abs((g[0]['ang'] - a['ang'] + 180) % 360 - 180) < 38 and abs((np.degrees(np.arctan2(*(g[0]['q'] - C)[::-1])) - np.degrees(np.arctan2(*(a['q'] - C)[::-1])) + 180) % 360 - 180) < 60: g.append(a); break
            else: groups.append([a])
        J = dict(key=key, name=name, x=float(C[0]), y=float(C[1]), green=green, offset=offset, approaches=[], crossings=[])
        near = Point(C).buffer(60); allw = {ax: U_([W[i].line.intersection(near).buffer(W[i].width / 2) for i in ids]) for ax, ids in (('A', wa), ('B', wb))}
        roads = U_([w.line.intersection(near).buffer(w.width / 2) for w in c.lW.near(near) if w.kind in ('road', 'tram') and not w.bridge])
        for g in groups:
            u = unit(sum(a['u'] for a in g)); n = np.array([-u[1], u[0]]); ax = g[0]['axis']; other = allw['B' if ax == 'A' else 'A']; own = allw[ax].intersection(Polygon([C - np.array([-u[1], u[0]]) * 70, C - np.array([-u[1], u[0]]) * 70 + u * 70, C + np.array([-u[1], u[0]]) * 70 + u * 70, C + np.array([-u[1], u[0]]) * 70]))
            m = sum((a['q'] - C) @ n for a in g) / len(g); base = C + n * m; s = 6.0
            half = max(abs((a['q'] - base) @ n) + a['way'].width / 2 for a in g)
            while s < 34:                                      # move out until the cross street is behind
                l = LineString([base + u * s - n * (half - .5), base + u * s + n * (half - .5)])
                if other.distance(l) > 1.6: break
                s += .5
            if s >= 34: s = 14.0
            zc, sl = s + 2.6, s + 2.6 + 2.0 + 1.0                # zebra centre and stop line, metres from the junction centre
            line = LineString([base + u * zc - n * (half + 6), base + u * zc + n * (half + 6)]).intersection(own); parts = [p for p in getattr(line, 'geoms', [line]) if p.length > 2]
            parts.sort(key=lambda p: (np.array(p.coords[0]) - base) @ n)
            for p in parts:
                e = np.array(p.coords); mid = e.mean(0); J['crossings'].append(dict(p=mid, v=u, n=n, w=p.length, group='B' if ax == 'A' else 'A', way=g[0]['way'], signal=True, id=f'{key}_{len(J["crossings"])}'))
            for a in g:
                if not a['inn']: continue
                w = a['way']; ln = w.line; pt = ln.intersection(LineString([base + u * sl - n * 30, base + u * sl + n * 30])); cand = shapely.get_coordinates(pt)
                if not len(cand): cand = [base + u * sl + n * ((a['q'] - base) @ n)]
                q = min(cand, key=lambda k: np.hypot(*(k - a['q']))); r = np.array([-u[1], u[0]])    # seen by the arriving driver (heading -u) the kerb is on the +r side
                lo, hi = (0, w.width / 2) if not w.oneway else (-w.width / 2, w.width / 2)
                if w.oneway and own.distance(Point(q - r * (w.width / 2 + .4))) > .2 or not w.oneway: pass
                if key.startswith('zyryanovskaya') and w.oneway: lo = -1.9                         # the two lines of Zyryanovskaya overlap: stop at the shared centre line
                far = C - u * (s + 3.5) + n * (m + hi + 1.4); k = 0
                while k < 12 and roads.distance(Point(far)) < .9: far = far + n * .5; k += .5         # keep the second pole off the carriageway
                if k >= 12: far = None
                J['approaches'].append(dict(axis=ax, heading=float(np.arctan2(-u[1], -u[0])), stop=(q + r * (lo + hi) / 2), width=hi - lo, pole=q + r * (hi + 1.3) + u * .2, far=far, way=w.id, name=w.name or '', speed=60))
        out.append(J)
    return out


def U_(g): return unary_union([x for x in g if not x.is_empty])


if __name__ == '__main__':
    import sys; sys.path.insert(0, WORK + '/tools')
    c = City(); L = build(c); pickle.dump(L, open(BUILD + '/lights.pkl', 'wb'))
    for J in L: print([(a['way'], round(np.degrees(a['heading']))) for a in J['approaches']], J['key'], round(J['x']), round(J['y']), 'approaches', len(J['approaches']), 'crossings', len(J['crossings']))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(2, 4, figsize=(20, 10))
    for J, a in zip(L, axs.ravel()):
        for w in c.lW.near(Point(J['x'], J['y']).buffer(60)):
            if w.kind == 'road': p = w.line.buffer(w.width / 2); a.fill(*p.exterior.xy, color='#888', alpha=.6)
            if w.kind == 'tram': a.plot(*w.line.xy, 'm-', lw=1)
        for x in J['crossings']: q = np.array([x['p'] - x['n'] * x['w'] / 2, x['p'] + x['n'] * x['w'] / 2]); a.plot(q[:, 0], q[:, 1], color='lime' if x['group'] == 'A' else 'cyan', lw=5)
        for s in J['approaches']:
            h = np.array([np.cos(s['heading']), np.sin(s['heading'])]); r = np.array([h[1], -h[0]]); q = np.array([s['stop'] - r * s['width'] / 2, s['stop'] + r * s['width'] / 2]); a.plot(q[:, 0], q[:, 1], 'w-', lw=3); a.arrow(*(s['stop'] - h * 12), *(h * 9), head_width=2, color='red' if s['axis'] == 'A' else 'blue'); a.plot(*s['pole'], 'ro', ms=6); a.plot(*s['far'], 'k^', ms=6) if s['far'] is not None else 0
        a.set_xlim(J['x'] - 50, J['x'] + 50); a.set_ylim(J['y'] - 50, J['y'] + 50); a.set_aspect('equal'); a.set_title(J['key']); a.set_facecolor('#bcd8a0')
    fig.tight_layout(); fig.savefig(WORK + '/ref/lights.png', dpi=80)
