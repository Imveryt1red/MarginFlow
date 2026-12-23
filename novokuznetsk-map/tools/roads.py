"""Everything that lies on or replaces the ground: ground mesh itself, markings, rails, bridges, water."""
from layout import *
from meshkit import *

LIFT = .022


class Tin:
    """exact heights on the triangulated ground"""
    def __init__(s, r):
        s.xy, s.T, s.lab = r['xy'], r['T'], r['lab']; s.z = r['z']; s.r = r; s.t = STRtree(shapely.polygons(s.xy[s.T])); s.off = None

    def at(s, p, c, surface=True):
        p = np.asarray(p, float).reshape(-1, 2); z = c.z(p[:, 0], p[:, 1]); i, j = s.t.query(shapely.points(p), predicate='intersects')
        if not len(i): return z
        _, f = np.unique(i, return_index=True); i, j = i[f], j[f]; a, b, d = s.xy[s.T[j, 0]], s.xy[s.T[j, 1]], s.xy[s.T[j, 2]]; q = p[i]; det = (b[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0])
        u = ((q[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (q[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0])) / det; v = ((b[:, 0] - a[:, 0]) * (q[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (q[:, 0] - a[:, 0])) / det
        Z = s.z[s.T[j]]
        if surface:
            for k in np.unique(s.lab[j]): m = s.lab[j] == k; Z[m] += s.offs(k)[s.T[j[m]]]
        z[i] = Z[:, 0] * (1 - u - v) + Z[:, 1] * u + Z[:, 2] * v; return z

    def offs(s, lab):
        if s.off is None: s.off = {'f': s.r['off'].raise_(s.xy)}
        if lab not in s.off: s.off[lab] = s.r['off'].at(lab, s.xy, s.off['f'])
        return s.off[lab]


def dist_to(p, g):
    """distance from points to the linework of a geometry"""
    if g.is_empty: return np.full(len(p), 99.)
    seg = []
    for l in getattr(g.boundary if g.geom_type in ('Polygon', 'MultiPolygon') else g, 'geoms', [g.boundary if g.geom_type in ('Polygon', 'MultiPolygon') else g]):
        co = np.array(l.coords); seg.append(np.stack([co[:-1], co[1:]], 1))
    t = STRtree(shapely.linestrings(np.concatenate(seg))); out = np.full(len(p), 99.); (i, j), d = t.query_nearest(shapely.points(p), return_distance=True, all_matches=False); out[i] = d; return out


def tint(c, xy):
    if not hasattr(c, '_tint'): c._tint = {k: v.astype(np.float32) for k, v in np.load(BUILD + '/tint.npz').items()}
    return {k: bilinear(c._tint[k], xy[:, 0], xy[:, 1], 10.) for k in ('bare', 'forest', 'red', 'green', 'conifer')}


def ground(c, r, tin):
    """ground mesh; colour = (edge distance or bare soil, wear or forest floor, brightness, surface id)"""
    xy, T, lab, L = r['xy'], r['T'], r['lab'], r['L']; out = Mesh(); g = 2.0
    nz = np.c_[-(c.z(xy[:, 0] + g, xy[:, 1]) - c.z(xy[:, 0] - g, xy[:, 1])) / (2 * g), -(c.z(xy[:, 0], xy[:, 1] + g) - c.z(xy[:, 0], xy[:, 1] - g)) / (2 * g), np.ones(len(xy))]; nz /= np.linalg.norm(nz, axis=1, keepdims=True)
    W = [w.line for w in c.lW.near(box(*r['b'].bounds).buffer(150)) if w.kind != 'foot']; near = np.interp(dist_to(xy, unary_union(W)) if W else np.full(len(xy), 999.), (45, 130), (1., .3))         # bare soil only under the dense woods by the roads
    tt = tint(c, xy); bright = np.clip(.5 + (tt['red'] * .5 + tt['green'] * .5 - 480) / 900, 0, 1)
    for k in range(12):
        m = lab == k
        if not m.any(): continue
        v, i = np.unique(T[m], return_inverse=True); i = i.reshape(-1, 3); z = r['z'][v] + tin.offs(k)[v]; col = np.zeros((len(v), 4)); col[:, 3] = k; p = xy[v]
        if k == GROUND: col[:, 0] = tt['bare'][v] * 255; col[:, 1] = np.clip(tt['forest'][v] * 1.15 - .1, 0, 1) * near[v] * 255; col[:, 2] = bright[v] * 255
        else:
            d = dist_to(p, L['firm'] if k in (GRAVEL, DIRT, PATH, SAND) else L['poly'][k]); col[:, 0] = np.clip(d / 2.55, 0, 1) * 255      # soft surfaces fade into the grass, not into the asphalt; col[:, 2] = bright[v] * 255
            if k == ASPH and L['roads']:
                rd = [w for w in L['roads'] if w.surface == 'asphalt']
                if rd: t = STRtree([w.line for w in rd]); a = t.nearest(shapely.points(p)); wear = np.array([{'primary': 40, 'secondary': 55, 'tertiary': 95, 'residential': 150, 'living_street': 200, 'service': 190}.get(w.cls, 150) for w in rd]); col[:, 1] = wear[a]
            elif k in (WALK, CONCRETE, PLAZA): col[:, 1] = 120
        out.add(np.c_[p, z], nz[v], col, idx=i)
    # vertical faces where neighbouring surfaces differ in height
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); tr = np.tile(np.arange(len(T)), 3); key = np.sort(E, 1); o = np.lexsort((key[:, 1], key[:, 0])); key, tr2, E2 = key[o], tr[o], E[o]
    s = np.where((key[1:] == key[:-1]).all(1))[0]; a, b = tr2[s], tr2[s + 1]; d = lab[a] != lab[b]; s, a, b = s[d], a[d], b[d]
    if len(s):
        e = E2[s]; ha = np.zeros((len(s), 2)); hb = np.zeros((len(s), 2))
        for k in range(12):
            f = tin.offs(k); m = lab[a] == k; ha[m] = f[e[m]]; m = lab[b] == k; hb[m] = f[e[m]]
        flip = ha.sum(1) > hb.sum(1); k = np.abs(ha - hb).max(1) > .012; e, ha, hb, a, b, flip = e[k], ha[k], hb[k], a[k], b[k], flip[k]
        # a's triangle runs e0->e1 counter-clockwise (its inside is on the left)
        p0, p1 = np.where(flip[:, None], e[:, 1:2], e[:, 0:1])[:, 0], np.where(flip[:, None], e[:, 0:1], e[:, 1:2])[:, 0]; lo = np.where(flip[:, None], hb, ha); hi = np.where(flip[:, None], ha, hb); up = np.where(flip, lab[a], lab[b])
        l0 = np.where(flip, lo[:, 1], lo[:, 0]); l1 = np.where(flip, lo[:, 0], lo[:, 1]); h0 = np.where(flip, hi[:, 1], hi[:, 0]); h1 = np.where(flip, hi[:, 0], hi[:, 1])
        A, B = xy[p0], xy[p1]; za, zb = r['z'][p0], r['z'][p1]; t = B - A; t /= np.hypot(*t.T)[:, None]; n = np.c_[-t[:, 1], t[:, 0], np.zeros(len(t))]      # towards the lower side
        P = np.stack([np.c_[A, za + l0], np.c_[B, zb + l1], np.c_[B, zb + h1], np.c_[A, za + h0]], 1)[:, ::-1].reshape(-1, 3); col = np.zeros((len(P), 4)); col[:, 3] = np.repeat(np.where(up == GROUND, GROUND, KERB), 4); col[:, 2] = 128; col[:, 0] = np.where(col[:, 3] == GROUND, 200, 255)
        out.add(P, np.repeat(n, 4, 0), col)
    return out


# ------------------------------------------------------------------ markings
WHITE, YELLOW = (236, 236, 230), (232, 186, 60)


def along(line, a, b, step=3.0):
    """points of a line between two chainages with directions"""
    n = max(1, int(np.ceil((b - a) / step))); t = np.linspace(a, b, n + 1); vx = shapely.line_locate_point(line, shapely.points(np.array(line.coords))); t = np.unique(np.r_[t, vx[(vx > a + .4) & (vx < b - .4)]]); p = shapely.get_coordinates(shapely.line_interpolate_point(line, t))
    d = np.gradient(p, axis=0) if len(p) > 2 else np.repeat((p[1] - p[0])[None], 2, 0); d /= np.hypot(*d.T)[:, None] + 1e-9; return p, d, t


def strip(mk, c, tin, b, line, a, e, off, w, col=WHITE, wear=0):
    if e - a < .25: return
    p, d, t = along(line, a, e); n = np.c_[-d[:, 1], d[:, 0]]; q = p + n * off
    k = (q[:, 0] >= b[0] - 3) & (q[:, 0] <= b[2] + 3) & (q[:, 1] >= b[1] - 3) & (q[:, 1] <= b[3] + 3)
    if not k.any(): return
    m = q.mean(0) if len(q) == 2 else None; l, r = q + n * w / 2, q - n * w / 2; cen = (q[:-1] + q[1:]) / 2; own = (cen[:, 0] >= b[0]) & (cen[:, 0] < b[2]) & (cen[:, 1] >= b[1]) & (cen[:, 1] < b[3])     # each piece belongs to the chunk of its middle
    if not own.any(): return
    zl, zr = tin.at(l, c) + LIFT, tin.at(r, c) + LIFT; i = np.where(own)[0]; P = np.stack([np.c_[r[i], zr[i]], np.c_[r[i + 1], zr[i + 1]], np.c_[l[i + 1], zl[i + 1]], np.c_[l[i], zl[i]]], 1).reshape(-1, 3)
    U = np.stack([np.c_[np.zeros(len(i)), t[i]], np.c_[np.zeros(len(i)), t[i + 1]], np.c_[np.full(len(i), w), t[i + 1]], np.c_[np.full(len(i), w), t[i]]], 1).reshape(-1, 2); mk.add(P, (0, 0, 1), (*col, wear), uv=U)


def quad_on(mk, c, tin, b, pts, col=WHITE, wear=0):
    pts = np.asarray(pts, float); m = pts.mean(0)
    if not (b[0] <= m[0] < b[2] and b[1] <= m[1] < b[3]): return
    a = pts[1] - pts[0]; f = pts[2] - pts[0]
    if a[0] * f[1] - a[1] * f[0] < 0: pts = pts[::-1]
    mk.add(np.c_[pts, tin.at(pts, c) + LIFT], (0, 0, 1), (*col, wear), uv=pts - np.floor(pts[0]), idx=None if len(pts) == 4 else [[0, 1, 2]])


def stop_at(ln, a):
    """stop line of an approach on its street: chainage, +1 if the traffic follows the line and -1 if it comes against it, offset to the left of the heading"""
    m = np.asarray(a['stop'], float); st = ln.project(Point(m)); q = lambda t: shapely.get_coordinates(ln.interpolate(min(max(t, 0), ln.length)))[0]; h = np.array([np.cos(a['heading']), np.sin(a['heading'])]); v = q(st + 1) - q(st - 1); d = m - q(st)
    return st, 1 if v @ h > 0 else -1, float(d @ [-h[1], h[0]])


def markings(c, r, tin):
    mk = Mesh(); b = r['b'].bounds; q = r['b'].buffer(12); L = r['L']; roads = [w for w in L['roads'] if w.surface == 'asphalt']
    main = [w for w in c.lW.near(q) if w.kind == 'road' and w.surface == 'asphalt' and not w.bridge and (w.cls in ('primary', 'secondary', 'tertiary') and w.width >= 6.4)]
    lights = [(np.array([J['x'], J['y']]), J) for J in c.lights if q.buffer(70).contains(Point(J['x'], J['y']))]; nodes = {j[0]: j for j in c.lJ.near(q.buffer(60))}
    for w in main:
        ln = w.line; T = ln.length; breaks = []; solid = []         # chainages where cross streets interrupt the lines; stretches before the lights with solid lines of their own
        for k, n in enumerate(w.nodes):
            j = nodes.get(n)
            if not j: continue
            cross = [o for o in j[3] if o.id != w.id and o.surface == 'asphalt' and o.cls not in ('service', 'living_street') and not (o.name == w.name and o.name)]
            if cross: s = ln.project(Point(j[1])); breaks.append((s, max(o.width for o in cross) / 2 + 5.5))
        for C, J in lights:
            s = ln.project(Point(C)); d = ln.distance(Point(C))
            if d < 22 and any(a['way'] == w.id for a in J['approaches']) or d < 14: breaks.append((s, 15))
            for a in J['approaches']:
                if a['way'] == w.id: st, sg, _ = stop_at(ln, a); solid.append((st - sg * 10.5, -sg))      # the approach lanes lie on the right of their heading
        for x in L['cross']:
            if ln.distance(Point(x['p'])) < 5: breaks.append((ln.project(Point(x['p'])), 3.4))
        def free(a, e, off, wd, col=WHITE, dash=None, wear=0, on=None):      # on: a line of its own with the chainages of its points
            seg = [(a, e)]; line, m = (ln, None) if on is None else (on[0], np.r_[0, np.cumsum(np.hypot(*np.diff(shapely.get_coordinates(on[0]), axis=0).T))])
            put = lambda x, y: strip(mk, c, tin, b, line, *((x, y) if on is None else np.interp((x, y), on[1], m)), off, wd, col, wear)
            for s, h in breaks + [(k, 10.8) for k, sd in solid if on is None and (abs(off) < .3 or off * sd > 0) and wd > .1]: seg = [q for x, y in seg for q in ((x, min(y, s - h)), (max(x, s + h), y)) if q[1] - q[0] > .3]
            for x, y in seg:
                if dash is None: put(x, y)
                else:
                    t = np.ceil(x / sum(dash)) * sum(dash)
                    while t < y: put(t, min(t + dash[0], y)); t += sum(dash)
        town = c.urban.distance(ln.interpolate(T / 2)) < 60; W = w.width; dash = (2.0, 6.0) if town else (3.0, 9.0)
        if w.oneway:
            tw = [o for o in c.lW.near(ln.buffer(12)) if o.id != w.id and o.kind == 'road' and (o.name or '').replace('Улица ', '').replace(' улица', '').strip() == (w.name or '').replace('Улица ', '').replace(' улица', '').strip() and o.oneway]
            k = max(2, int(T / 8) + 1); t = np.linspace(0, T, k); xy = lambda u: shapely.get_coordinates(shapely.line_interpolate_point(ln, np.clip(u, 0, T))); P = xy(t); V = xy(t + 1) - xy(t - 1); V /= np.hypot(*V.T)[:, None] + 1e-9; N = np.c_[-V[:, 1], V[:, 0]]; gap = np.full(k, np.nan); first = np.zeros(k, bool)
            for o in tw:                                      # the opposite carriageway on the left without a strip of lawn between them: one centre line for both, halfway
                D = shapely.get_coordinates(shapely.line_interpolate_point(o.line, shapely.line_locate_point(o.line, shapely.points(P)))) - P; g = (D * N).sum(1); ok = (g > 1) & (g < (W + o.width) / 2 + .3) & (np.abs((D * V).sum(1)) < 2) & ~(gap < g); gap[ok] = g[ok]; first[ok] = w.id < o.id
            own = np.isfinite(gap)
            for a, e in zip(*[np.flatnonzero(np.diff(np.r_[0, own, 0]) == x) for x in (1, -1)]):
                if first[a:e].mean() < .5 or e - a < 3: continue
                u = np.convolve(np.pad(gap[a:e], 2, mode='edge'), np.ones(5) / 5, 'valid') / 2; mid = LineString(P[a:e] + N[a:e] * u[:, None]); free(t[a], t[e - 1], 0, *((.15, WHITE) if w.rank >= 5 and town else (.13, WHITE, dash)), on=(mid, t[a:e]))
            if W >= 7.4:
                for a, e in zip(*[np.flatnonzero(np.diff(np.r_[0, ~own, 0]) == x) for x in (1, -1)]): free(t[a], t[e - 1], 0, .13, dash=dash)
        elif W >= 12.6: free(0, T, .13, .12); free(0, T, -.13, .12); free(0, T, W / 4, .12, dash=dash); free(0, T, -W / 4, .12, dash=dash)
        else: free(0, T, 0, .13, dash=dash)
        if not town and w.cls in ('primary', 'secondary'):
            for s in ((1, -1) if not w.oneway else (-1,)): free(0, T, s * (W / 2 - .3), .1)
    for x in L['cross']:                                      # zebras
        n = max(3, int((x['w'] - .5) / .95)); h = 2.0; s0 = -(n - 1) * .95 / 2
        for i in range(n): m = x['p'] + x['n'] * (s0 + i * .95); quad_on(mk, c, tin, b, [m - x['v'] * h - x['n'] * .21, m + x['v'] * h - x['n'] * .21, m + x['v'] * h + x['n'] * .21, m - x['v'] * h + x['n'] * .21], WHITE, 40)
    for C, J in lights:
        for a in J['approaches']:
            h = np.array([np.cos(a['heading']), np.sin(a['heading'])]); n = np.array([-h[1], h[0]]); m = np.asarray(a['stop']); e = a['width'] / 2 - .15; quad_on(mk, c, tin, b, [m - n * e - h * .2, m + n * e - h * .2, m + n * e + h * .2, m - n * e + h * .2])
            w = next((w for w in L['roads'] if w.id == a['way']), None)
            if w is None: continue
            st, sg, l0 = stop_at(w.line, a); lines = ([a['width'] / 2 + .15] if not w.oneway else []) + ([0] if a['width'] > 5.4 else [])
            seg = [(max(st - 21, 0), st - .6) if sg > 0 else (st + .6, min(st + 21, w.line.length))]
            for k in (w.line.project(Point(x['p'])) for x in L['cross'] if w.line.distance(Point(x['p'])) < 5): seg = [q for x, y in seg for q in ((x, min(y, k - 3.4)), (max(x, k + 3.4), y)) if q[1] - q[0] > .3]
            for s in lines:
                for x, y in seg: strip(mk, c, tin, b, w.line, x, y, sg * (l0 + s), .12)      # solid lines before the stop line follow the street and stop at the crossings
    # give-way teeth where a paved side street meets a main one
    for n, p, wd, ws in c.lJ.near(q):
        if any(np.hypot(*(p - C)) < 45 for C, J in lights): continue
        top = max((o for o in ws), key=lambda o: (o.rank, o.width))
        if top.rank < 4: continue
        for o in ws:
            if o.rank >= top.rank or o.surface != 'asphalt' or o.cls not in ('residential', 'tertiary', 'unclassified', 'secondary') or o.width < 5.4 or (o.oneway and o.nodes[0] == n): continue
            for end in ((0, 1) if o.nodes[0] == n else ()) + ((1, -1) if False else ()) or (((o.line.length, -1),) if o.nodes[-1] == n else ((0, 1),) if o.nodes[0] == n else ()):
                if not isinstance(end, tuple): end = (0, 1)
                s, sg = end; dd = top.width / 2 + 1.2; k = o.line.interpolate(s + sg * dd) if s == 0 else o.line.interpolate(s - dd); k2 = o.line.interpolate(s + sg * (dd + 2)) if s == 0 else o.line.interpolate(s - dd - 2)
                if o.line.length < dd + 4: break
                v = np.array([k.x - k2.x, k.y - k2.y]); v /= np.hypot(*v) + 1e-9; rt = np.array([v[1], -v[0]]); lo, hi = (.25, o.width / 2 - .2) if not o.oneway else (-o.width / 2 + .2, o.width / 2 - .2)
                for t in np.arange(lo, hi - .4, .75): m = np.array([k.x, k.y]) + rt * (t + .25); quad_on(mk, c, tin, b, [m - rt * .25 + v * .3, m + rt * .25 + v * .3, m - v * .3])
                break
    return mk


# ------------------------------------------------------------------ rails
def rails(c, r, tin, bl):
    b = r['b']; L = r['L']; hard = L['hard']; shapely.prepare(hard)
    for w in [w for w in c.lW.near(b) if w.kind in ('rail', 'tram') and not w.tunnel]:
        P, z = c.prof[w.id]; ln = LineString(P); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        n = max(2, int(np.ceil(ln.length / 6)) + 1); t = np.unique(np.r_[np.linspace(0, ln.length, n), shapely.line_locate_point(ln, shapely.points(w.xy))]); t = t[np.r_[True, np.diff(t) > .3]]; p = shapely.get_coordinates(shapely.line_interpolate_point(ln, t)); v = np.gradient(p, axis=0); v /= np.hypot(*v.T)[:, None] + 1e-9; nn = np.c_[-v[:, 1], v[:, 0]]
        zz = np.interp(t, d, z) if w.bridge else c.z(p[:, 0], p[:, 1]); m = (p[1:] + p[:-1]) / 2; own = np.where((m[:, 0] >= b.bounds[0]) & (m[:, 0] < b.bounds[2]) & (m[:, 1] >= b.bounds[1]) & (m[:, 1] < b.bounds[3]))[0]
        if not len(own): continue
        paved = shapely.contains_xy(hard, m[:, 0], m[:, 1]); top = zz + .018
        for s in (-.797, .797):
            for o0, h0, o1, h1, nrm in ((-.07, -.17, -.035, 0, -1), (-.035, 0, .035, 0, 0), (.035, 0, .07, -.17, 1)):
                A, B = p + nn * (s + o0), p + nn * (s + o1); i = own if nrm == 0 else own[~paved[own]]
                if not len(i): continue
                Q = np.stack([np.c_[A[i], top[i] + h0], np.c_[A[i + 1], top[i + 1] + h0], np.c_[B[i + 1], top[i + 1] + h1], np.c_[B[i], top[i] + h1]], 1).reshape(-1, 3); N = np.array([0, 0, 1.]) if nrm == 0 else np.repeat(np.c_[nn[i] * nrm * .95, np.full(len(i), .3)], 4, 0)
                bl.add(Q, N, (196, 196, 198) if nrm == 0 else (126, 106, 92), None, np.zeros((len(Q), 2)), (MAT['metal'], 0, 0, 0))
        i = own[~paved[own]]                                   # sleepers
        if len(i) and w.kind == 'rail' or len(i):
            A, B = p - nn * 1.35, p + nn * 1.35; h = zz - .135; Q = np.stack([np.c_[A[i], h[i]], np.c_[A[i + 1], h[i + 1]], np.c_[B[i + 1], h[i + 1]], np.c_[B[i], h[i]]], 1).reshape(-1, 3)
            u = t / 2.2; UV = np.stack([np.c_[np.zeros(len(i)), u[i]], np.c_[np.zeros(len(i)), u[i + 1]], np.c_[np.ones(len(i)), u[i + 1]], np.c_[np.ones(len(i)), u[i]]], 1).reshape(-1, 2); UM = np.stack([A[i], A[i + 1], B[i + 1], B[i]], 1).reshape(-1, 2) % 50
            bl.add(Q, (0, 0, 1), (150, 146, 140), UV, UM, (MAT['ballast'], OPEN['sleeper'][0], 0, 0))


# ------------------------------------------------------------------ bridges
def bridges(c, r, bl, hit=None):
    b = r['b'].bounds; inn = lambda m: b[0] <= m[0] < b[2] and b[1] <= m[1] < b[3]
    for w in [w for w in c.lW.near(r['b'].buffer(30)) if w.bridge]:
        P, z = c.prof[w.id]; ln = LineString(P); T = ln.length; d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; big = w.id == 31946291; step = 8.0 if big else 6.0; n = max(1, int(round(T / step))); t = np.linspace(0, T, n + 1)
        p = shapely.get_coordinates(shapely.line_interpolate_point(ln, t)); v = np.gradient(p, axis=0); v /= np.hypot(*v.T)[:, None] + 1e-9; nn = np.c_[-v[:, 1], v[:, 0]]; zz = np.interp(t, d, z); g = c.z(p[:, 0], p[:, 1])
        hw = w.width / 2 if w.kind == 'road' else 2.3 if w.kind == 'rail' else 1.3; walk = {31946291: (0, 1.6)}.get(w.id, (1.0, 1.0) if w.kind == 'road' and w.width > 6 else (.25, .25)); th = 1.3 if big else .9 if w.kind != 'foot' else .35; conc = (168, 164, 156); steel = (92, 104, 100)
        for i in range(n):
            a, e = p[i], p[i + 1]; m = (a + e) / 2
            if not inn(m): continue
            za, ze = zz[i] + .004, zz[i + 1] + .004; na, ne = nn[i], nn[i + 1]
            Q = lambda oa, ha, ob, hb, col, mat, **k: bl.quad((*(a + na * oa), za + ha), (*(e + ne * oa), ze + ha), (*(e + ne * ob), ze + hb), (*(a + na * ob), za + hb), col, uv2=(t[i], oa, t[i + 1], ob if abs(ob - oa) > .01 else oa + hb - ha), mat=mat, **k)
            lo, hi = -hw - walk[0], hw + walk[1]
            drop = -.19 if w.kind == 'rail' else 0
            Q(-hw, drop, hw, drop, (96, 96, 98) if w.kind != 'rail' else (120, 116, 110), MAT['asphalt'] if w.kind != 'rail' else MAT['ballast'])
            if walk[1] > .2: Q(hw, .22, hi, .22, conc, MAT['concrete']); Q(hw, 0, hw, .22, conc, MAT['concrete'])
            if walk[0] > .2: Q(lo, .22, -hw, .22, conc, MAT['concrete']); Q(-hw, .22, -hw, 0, conc, MAT['concrete'])
            if hit is not None:                                # deck and railings for the collision shapes
                kind = 0 if w.kind == 'road' else 1 if w.kind == 'rail' else 3
                for s0, s1, h, kd in ((-hw, hw, drop, kind), (lo, -hw, .22, 3), (hw, hi, .22, 3)):
                    if s1 - s0 < .2: continue
                    q = [(*(a + na * s0), za + h), (*(e + ne * s0), ze + h), (*(e + ne * s1), ze + h), (*(a + na * s1), za + h)]; hit.quad(*(q if cross2(np.subtract(q[1], q[0]), np.subtract(q[3], q[0])) > 0 else q[::-1]), kd)
                for s0 in (lo + .1, hi - .1): hit.wall(a + na * s0, e + ne * s0, min(za, ze) - .2, max(za, ze) + 1.35)
                for s0 in (-hw, hw): hit.wall(a + na * s0, e + ne * s0, min(za, ze) - .1, max(za, ze) + (.22 if walk[0] > .2 else .1))
            Q(hi, .22, hi, -th, conc, MAT['concrete']); Q(lo, -th, lo, .22, conc, MAT['concrete']); Q(hi, -th, lo, -th, (130, 128, 122), MAT['concrete'])
            for s in (lo + .1, hi - .1):                       # railings
                for h in (.45, .8, 1.12): bl.tube([(*(a + na * s), za + .2 + h), (*(e + ne * s), ze + .2 + h)], .028, (188, 190, 188), 4, MAT['metal'])
                for k in np.linspace(0, 1, max(2, int(round((t[i + 1] - t[i]) / 2))) + 1)[:-1]: q = a + (e - a) * k; nk = na + (ne - na) * k; zk = za + (ze - za) * k; bl.box(q + nk * s, v[i], .07, .07, zk + .2, zk + 1.34, (188, 190, 188), MAT['metal'], faces='fblr')
            if big:                                           # side trusses of the Baydaevsky bridge
                H = 6.6
                for s in (-hw - .45, hw + walk[1] + .0):
                    A0, E0, A1, E1 = (*(a + na * s), za + .3), (*(e + ne * s), ze + .3), (*(a + na * s), za + H), (*(e + ne * s), ze + H); end0, end1 = i == 0, i == n - 1
                    bl.tube([A0, E0], .26, steel, 4, MAT['metal']);
                    if not end0 and not end1: bl.tube([A1, E1], .26, steel, 4, MAT['metal'])
                    bl.tube([A0, E1] if i % 2 == 0 else [A1, E0], .19, steel, 4, MAT['metal'])
                    if not end0: bl.tube([A0, A1], .13, steel, 4, MAT['metal'])
            pier = (i % 5 == 0 and 0 < i) if big else (n > 3 and i % 3 == 0 and i > 0)
            if pier and za - g[i] > 2.0:
                wd = (hi - lo) * (.86 if not big else 1.0); o = (hi + lo) / 2; bl.box(a + na * o, na, wd, 1.6 if big else .9, g[i] - 2.5, za - th, conc, MAT['concrete'])
                bl.box(a + na * o, na, wd + 1.0, 2.2 if big else 1.2, za - th - .7, za - th, conc, MAT['concrete'], faces='fblru')
        for k, s in ((0, -1), (n, 1)):                          # abutments
            if inn(p[k]): bl.box(p[k] + v[k] * s * .6, nn[k], 2 * hw + sum(walk) + .8, 1.6, min(g[k], zz[k]) - 3.5, zz[k] - .02, conc, MAT['concrete'], faces='fblr')


# ------------------------------------------------------------------ water
def water(c, r):
    m = Mesh(); b = r['b']
    for p, lev in [(c.water['river'], None)] + c.water['ponds']:
        if not p.intersects(b): continue
        g = p.buffer(1.2).intersection(b)                         # tuck the edge under the bank
        for q in getattr(g, 'geoms', [g]):
            if q.geom_type != 'Polygon' or q.area < 1: continue
            if lev is not None: m.poly(q, lev, (70, 92, 84, 0))
            else:
                for i in range(10):
                    for j in range(10):
                        k = q.intersection(box(b.bounds[0] + i * 50, b.bounds[1] + j * 50, b.bounds[0] + i * 50 + 50, b.bounds[1] + j * 50 + 50))
                        if not k.is_empty and k.area > .5: m.poly(k, lambda v: level(c, v), (70, 92, 84, 0))
    return m


def level(c, v):
    if not hasattr(c, '_lvl'):
        from scipy import ndimage as ni
        w = np.array(c.WL[::25, ::25], np.float64); k = ~np.isnan(w); g = lambda a: ni.gaussian_filter(a, 6, mode='nearest'); rv = shapely.contains_xy(c.water['river'], *np.meshgrid(X0 + np.arange(w.shape[1]) * 50, Y1 - np.arange(w.shape[0]) * 50)); k &= rv
        c._lvl = np.where(k, w, g(np.where(k, w, 0)) / np.maximum(g(k.astype(float)), 1e-9))
    return bilinear(c._lvl, v[:, 0], v[:, 1], 50.0)


if __name__ == '__main__':
    import sys, time
    c = City(); cx, cy = int(sys.argv[1]), int(sys.argv[2]); t = time.time(); r = triangulate(c, cx, cy); print('tri', round(time.time() - t, 2)); tin = Tin(r)
    g = ground(c, r, tin); print('ground', g.m, round(time.time() - t, 2)); k = markings(c, r, tin); print('marks', k.m, round(time.time() - t, 2)); bl = Mesh(); rails(c, r, tin, bl); print('rails', bl.m); bridges(c, r, bl); print('+bridges', bl.m, round(time.time() - t, 2)); w = water(c, r); print('water', w.m, round(time.time() - t, 2))
    # marks drawn from above
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; fig, ax = plt.subplots(figsize=(15, 15)); A = k.arrays()
    ax.tripcolor(r['xy'][:, 0], r['xy'][:, 1], r['T'], facecolors=(r['lab'] == ASPH) * .3 + (r['lab'] == KERB) * .6 + (r['lab'] == WALK) * .45, cmap='gray', vmin=0, vmax=1)
    if A: ax.tripcolor(A['p'][:, 0], A['p'][:, 1], A['i'], facecolors=np.ones(len(A['i'])), cmap='gray', vmin=0, vmax=1)
    z = [float(a) for a in sys.argv[3:7]] if len(sys.argv) > 6 else (0, 500, 0, 500); b = r['b'].bounds; ax.set_xlim(b[0] + z[0], b[0] + z[1]); ax.set_ylim(b[1] + z[2], b[1] + z[3]); ax.set_aspect('equal'); ax.axis('off'); fig.savefig(WORK + '/ref/marks.png', dpi=90, bbox_inches='tight', pad_inches=0)
