"""Height field of the district: bare ground from the surface model, water levels, levelled roads and rails.

Writes build/zfield.npy  (2 m grid: ground level at road surface height, metres above BASE_ALT)
       build/water.pkl   (water polygons with levels), build/wlevel.npy, build/ways.pkl (ways with solved profiles)
"""
import time, sys
from scipy import ndimage as ni, sparse as sp
from scipy.sparse.linalg import spsolve, cg
from shapely.geometry import box
import network
from geo import *

T0 = time.time()
def log(*a): print(f'[{time.time() - T0:5.1f}s]', *a, flush=True)


# ------------------------------------------------------------------ water polygons
def water_polygons():
    nodes, ways, rels = load_osm(); ext = box(X0, Y0, X1, Y1); wc = np.load(BUILD + '/wcov10.npy')
    line = lambda i: LineString(np.c_[fwd([nodes[n][0] for n in ways[i][0]], [nodes[n][1] for n in ways[i][0]])])
    out = []
    used = set()
    for i, (m, t) in rels.items():
        if t.get('natural') != 'water': continue
        wl = [(x[1], x[2]) for x in m if x[0] == 'way' and x[1] in ways]; used |= {a for a, _ in wl}
        complete = len(wl) == sum(x[0] == 'way' for x in m)
        outer = [line(a) for a, r in wl if r != 'inner']; inner = [line(a) for a, r in wl if r == 'inner']
        if complete:
            o = unary_union(list(polygonize(unary_union(outer)))); h = unary_union(list(polygonize(unary_union(inner)))) if inner else None
            out.append((o.difference(h) if h else o, t.get('water') == 'river', t.get('name')))
        else:                                              # river reaches past the download: close it with the frame, keep wet cells
            fr = box(*unary_union(outer).envelope.intersection(ext).bounds)
            for p in polygonize(unary_union(outer + inner + [fr.exterior])):
                q = p.representative_point(); s = []
                b = p.bounds
                xs = np.linspace(b[0], b[2], 25); ys = np.linspace(b[1], b[3], 25); X, Y = np.meshgrid(xs, ys)
                k = shapely.contains_xy(p, X.ravel(), Y.ravel()); v = wc[np.clip(((Y1 - Y.ravel()[k]) / 10).astype(int), 0, wc.shape[0] - 1), np.clip(((X.ravel()[k] - X0) / 10).astype(int), 0, wc.shape[1] - 1)]
                if k.sum() and (v == 80).mean() > .55: out.append((p, True, t.get('name')))
    for i, (nd, t) in ways.items():
        if (t.get('natural') == 'water' or t.get('landuse') == 'reservoir') and i not in used and len(nd) > 3 and nd[0] == nd[-1]:
            p = Polygon(line(i).coords).buffer(0); out.append((p, t.get('water') == 'river', t.get('name')))
    river = unary_union([p for p, r, _ in out if r]).intersection(ext).buffer(0)
    ponds = [p.difference(river).buffer(0) for p, r, _ in out if not r and p.intersects(ext)]
    return river, [q for p in ponds for q in getattr(p, 'geoms', [p]) if q.geom_type == 'Polygon' and q.area > 60]


def raster(geoms, res, vals=None, dtype=np.uint8, fill=0, touched=False):
    from rasterio.features import rasterize; from rasterio.transform import from_origin
    shp = (int((Y1 - Y0) / res) + 1, int((X1 - X0) / res) + 1)
    g = [(x, 1 if vals is None else v) for x, v in zip(geoms, vals if vals is not None else geoms)]
    return rasterize(g, out_shape=shp, transform=from_origin(X0 - res / 2, Y1 + res / 2, res, res), fill=fill, dtype=dtype, all_touched=touched) if g else np.full(shp, fill, dtype)


# ------------------------------------------------------------------ bare earth on the 10 m grid
def bare_earth(river, ponds):
    d = np.load(BUILD + '/dsm10.npy').astype(np.float64); chm = np.load(BUILD + '/chm2.npy').astype(np.float32)
    c = ni.uniform_filter(chm, 15)[::5, ::5][:d.shape[0], :d.shape[1]]          # canopy averaged over the 30 m radar cell
    d -= np.interp(c, [0, .5, 1.75, 4.5, 7.5, 10.5, 14, 18, 25], [0, .02, .28, .95, 2.02, 3.25, 4.74, 5.66, 7.5])
    nodes, ways, rels = load_osm(); big = []
    for w in ways.values():
        if 'building' in w[1] and len(w[0]) > 4:
            p = Polygon(np.c_[fwd([nodes[n][0] for n in w[0]], [nodes[n][1] for n in w[0]])])
            if p.is_valid and p.area > 250: big.append(p)
    dens = ni.uniform_filter(raster(big, 10, touched=True).astype(np.float32), 5)
    w = 1 / (1 + (c / 4) ** 2) * np.exp(-(dens / .10) ** 1.5) + 1e-4                # tall blocks and dense forest hardly vote
    wet = raster([river] + ponds, 10); g = ni.gaussian_filter
    z = g(d * w, 9) / g(w, 9)
    for s, eps in ((5, .06), (3, .10), (1.9, .16)):
        z = z + g((d - z) * w, s) / (g(w, s) + eps)
    wl = np.zeros_like(z)
    rv = raster([river], 10).astype(bool)                                          # river surface: smooth fall along the valley
    low = np.where(rv, np.load(BUILD + '/dsm10.npy'), np.nan); m = ~np.isnan(low); l0 = np.where(m, low, 0)
    wl = g(l0, 22) / np.maximum(g(m.astype(float), 22), 1e-9)
    return z, wl, wet


# ------------------------------------------------------------------ road and rail profiles
def solve_profiles(W, z10, water_u, wl10):
    """least squares heights along every line: follow the ground, stay smooth, share junction nodes, clear what a bridge spans"""
    samp = lambda p: bilinear(z10, p[:, 0], p[:, 1], 10.0)
    idx, pos = {}, []
    def node(key, p):
        if key not in idx: idx[key] = len(pos); pos.append(p)
        return idx[key]
    ids = []
    for w in W:
        step = 7.0 if w.kind == 'road' else 9.0; L = []
        for k in range(len(w.xy) - 1):
            a, b = w.xy[k], w.xy[k + 1]; n = max(1, int(np.ceil(np.hypot(*(b - a)) / step)))
            for s in range(n): L.append(node(w.nodes[k] if s == 0 else (w.id, k, s), a + (b - a) * s / n))
        L.append(node(w.nodes[-1], w.xy[-1])); ids.append(np.array(L))
    P = np.array(pos); N = len(P); zd = samp(P); wd = np.zeros(N); rows, cols, vals, rhs = [], [], [], []; r = 0
    lam = {'road': 26.0, 'foot': 12.0, 'rail': 170.0, 'tram': 60.0}; nb = {}
    onbridge = np.zeros(N, bool); lift = np.full(N, -1e9)
    for w, L in zip(W, ids):
        s = np.hypot(*np.diff(P[L], axis=0).T); ds = np.r_[s[:1], (s[1:] + s[:-1]) / 2, s[-1:]] if len(s) > 1 else np.r_[s, s] / 2
        if not w.bridge: wd[L] = np.maximum(wd[L], ds * (1.0 if w.kind == 'road' else .3 if w.kind == 'foot' else .12))
        else: onbridge[L[1:-1]] = True
        Lm = lam[w.kind] * (1.9 if w.cls in ('primary', 'secondary') else 1.3 if w.cls == 'tertiary' else 1.0) * (2.2 if w.bridge else 1)
        for k in range(1, len(L) - 1):
            a, b = s[k - 1], s[k]; f = Lm ** 2 / ((a + b) / 2) ** .5; rows += [r] * 3; cols += [L[k - 1], L[k], L[k + 1]]; vals += [f / a / 1, -f / a - f / b, f / b]; rhs.append(0); r += 1
        for e, o in ((L[0], L[1]), (L[-1], L[-2])): nb.setdefault(e, []).append((o, Lm, w.kind))
    for e, arms in nb.items():                            # keep the grade continuous where one street is split into several lines
        for i in range(len(arms)):
            for j in range(i + 1, len(arms)):
                u, v = P[arms[i][0]] - P[e], P[arms[j][0]] - P[e]; a, b = np.hypot(*u), np.hypot(*v)
                if a < .1 or b < .1 or arms[i][2] != arms[j][2] or (u @ v) / a / b > -.85: continue
                f = min(arms[i][1], arms[j][1]) ** 2 / ((a + b) / 2) ** .5; rows += [r] * 3; cols += [arms[i][0], e, arms[j][0]]; vals += [f / a, -f / a - f / b, f / b]; rhs.append(0); r += 1
    A = sp.csr_matrix((vals, (rows, cols)), shape=(r, N)); S = (A.T @ A).tocsr()
    from shapely.strtree import STRtree
    low = [w for w in W if not w.bridge and w.kind != 'foot']; tree = STRtree([w.line for w in low]); info = []
    z = spsolve((S + sp.diags(wd + 1e-7)).tocsc(), (wd + 1e-7) * zd)
    for it in range(3):
        wx, zx = wd.copy(), zd.copy()
        for w, L in zip(W, ids):
            if not w.bridge: continue
            need = -1e9
            for q in tree.query(w.line, predicate='crosses'):
                o = low[q]; p = w.line.intersection(o.line).centroid; k = int(np.argmin(np.hypot(*(P[ids[W.index(o)]] - [p.x, p.y]).T))); c = z[ids[W.index(o)][k]] + (7.6 if o.kind == 'rail' else 6.0) + (1.2 if w.width > 6 else .8)
                need = max(need, c)
                if it == 0: info.append((w.name or w.cls, w.id, 'over', o.kind, o.name))
            if water_u.intersects(w.line):
                p = w.line.interpolate(w.line.length / 2); need = max(need, float(bilinear(wl10, p.x, p.y, 10.0)) + (8.5 if w.line.length > 150 else 2.2))
            ends = max(z[L[0]], z[L[-1]]); need = max(need, ends if need > -1e8 else -1e9)
            if need > -1e8:
                inner = L; wx[inner] = 60.0; zx[inner] = np.maximum(need, z[inner])
        z = spsolve((S + sp.diags(wx + 1e-7)).tocsc(), (wx + 1e-7) * zx)
    # ease grades that are steeper than a car road: relax the pull to the ground where it happens and smooth harder
    limit = {'primary': .07, 'secondary': .085, 'tertiary': .10, 'unclassified': .13, 'residential': .14, 'living_street': .16, 'service': .15, 'track': .20}
    for it in range(14):
        rr, cc, vv, bb = [], [], [], []; q = 0; worst = 0
        for w, L in zip(W, ids):
            gm = limit.get(w.cls, .16 if w.kind == 'road' else .035 if w.kind == 'rail' else .06 if w.kind == 'tram' else .4); s = np.hypot(*np.diff(P[L], axis=0).T); g = np.diff(z[L]) / np.maximum(s, .5)
            k = np.where(np.abs(g) > gm * .97)[0]; worst = max(worst, (np.abs(g) / gm).max())
            for j in k: f = 9.0 / max(s[j], .5); rr += [q, q]; cc += [L[j + 1], L[j]]; vv += [f, -f]; bb.append(np.sign(g[j]) * gm * .93 * max(s[j], .5) * f); q += 1
        if not q: break
        C = sp.csr_matrix((vv, (rr, cc)), shape=(q, N)); acc = (C.T @ C) if it == 0 else acc * .8 + C.T @ C; arhs = C.T @ np.array(bb) if it == 0 else arhs * .8 + C.T @ np.array(bb)
        z = spsolve((S + acc * 4 ** min(it / 4, 2) + sp.diags(wx + 1e-7)).tocsc(), (wx + 1e-7) * zx + arhs * 4 ** min(it / 4, 2))
    log('grade limiter: worst ratio', round(float(worst), 2))
    for i in info: log('   bridge', *i)
    out = []
    for w, L in zip(W, ids): out.append((P[L], z[L]))
    return out


def main():
    river, ponds = water_polygons(); log('river km2', river.area / 1e6, 'ponds', len(ponds))
    z10, wl10, wet = bare_earth(river, ponds); log('bare earth', z10.min(), z10.max())
    lev = []
    dsm = np.load(BUILD + '/dsm10.npy')
    for p in ponds:                                       # a pond is flat: take the low part of the surface model inside it
        b = p.buffer(-4) if not p.buffer(-4).is_empty else p; X, Y = np.meshgrid(np.linspace(b.bounds[0], b.bounds[2], 14), np.linspace(b.bounds[1], b.bounds[3], 14)); k = shapely.contains_xy(b, X, Y)
        v = bilinear(dsm, X[k], Y[k], 10.0) if k.any() else bilinear(dsm, [p.centroid.x], [p.centroid.y], 10.0); lev.append(float(np.percentile(v, 25)))
    core = district().buffer(400); W = network.load(core.buffer(300)); log('ways', len(W))
    W = [w for w in W if not (w.tunnel and w.tags.get('tunnel') == 'culvert')]
    prof = solve_profiles(W, z10, unary_union([river] + ponds), wl10); log('profiles solved')

    # height field at 2 m
    xs, ys = grid_xy(); r5 = ni.zoom(z10, 1, order=1)
    Z = ni.map_coordinates(z10, np.meshgrid(np.arange(NY) * RES / 10, np.arange(NX) * RES / 10, indexing='ij'), order=1, mode='nearest', output=np.float32); log('upsampled')
    seed = np.zeros((NY, NX), np.float32); cnt = np.zeros((NY, NX), np.float32); half = np.zeros((NY, NX), np.float32)
    order = sorted(range(len(W)), key=lambda i: W[i].rank)
    for i in order:
        w = W[i]; P, z = prof[i]
        if w.bridge or w.tunnel and w.tags.get('layer', '0').startswith('-'): continue
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; t = np.arange(0, d[-1] + 1e-6, 1.0); px, py, pz = (np.interp(t, d, v) for v in (P[:, 0], P[:, 1], z))
        c, r = np.round((px - X0) / RES).astype(int), np.round((Y1 - py) / RES).astype(int); k = (c >= 0) & (c < NX) & (r >= 0) & (r < NY)
        f = {'road': 1.0, 'rail': 3.0, 'tram': 1.5, 'foot': .02}[w.kind] * (1 + w.rank)
        np.add.at(seed, (r[k], c[k]), pz[k] * f); np.add.at(cnt, (r[k], c[k]), f); np.maximum.at(half, (r[k], c[k]), w.width / 2 if w.kind != 'foot' else .8)
    m = cnt > 0; seed[m] /= cnt[m]; log('seeded', m.sum())
    # blend tile by tile to keep memory small
    out = Z.copy(); guard = np.zeros((NY, NX), np.float16); TS, PAD = 1000, 30
    for r0 in range(0, NY, TS):
        for c0 in range(0, NX, TS):
            a, b, c, e = max(r0 - PAD, 0), min(r0 + TS + PAD, NY), max(c0 - PAD, 0), min(c0 + TS + PAD, NX); mm = m[a:b, c:e]
            if not mm.any(): continue
            dist, (ir, ic) = ni.distance_transform_edt(~mm, return_indices=True); dist *= RES
            zn, hw = seed[a:b, c:e][ir, ic], half[a:b, c:e][ir, ic]; edge = dist - hw                       # metres outside the carriageway
            near = (dist < 45).astype(np.float32); G = lambda v, s: ni.gaussian_filter(v, s, truncate=3)
            zs = G(zn * near, 1.3) / np.maximum(G(near, 1.3), 1e-3)
            zb = G(zn * near, 5) / np.maximum(G(near, 5), 1e-3); k = np.clip((edge - 1) / 5, 0, 1); zs = zs * (1 - k) + zb * k
            base = Z[a:b, c:e]; reach = np.clip(np.abs(zs - base) * 2.2, 5, 28)                               # side slopes near 1:2
            u = np.clip((edge - 1.4) / reach, 0, 1); u = u * u * (3 - 2 * u); zz = zs * (1 - u) + base * u
            sr, sc = slice(r0 - a, r0 - a + min(TS, NY - r0)), slice(c0 - c, c0 - c + min(TS, NX - c0)); out[r0:r0 + TS, c0:c0 + TS] = np.where(near > 0, zz, base)[sr, sc]
            g = np.clip(1 - (edge - 1.6) / 7, 0, 1) * (hw > 1.2); guard[r0:r0 + TS, c0:c0 + TS] = (g * g * (3 - 2 * g))[sr, sc]
    log('roads blended')
    # water: bed below the level, banks above it
    wl2 = ni.map_coordinates(wl10, np.meshgrid(np.arange(NY) * RES / 10, np.arange(NX) * RES / 10, indexing='ij'), order=1, mode='nearest', output=np.float32)
    lid = raster(ponds, RES, [i + 1 for i in range(len(ponds))], np.int32); pl = np.r_[0, np.array(lev, np.float32)]
    # keep pond level under the lowest solved road next to it
    for i, p in enumerate(ponds):
        q = p.buffer(8); b = q.bounds; X, Y = np.meshgrid(np.arange(b[0], b[2], 4), np.arange(b[1], b[3], 4)); k = shapely.contains_xy(q, X, Y) & ~shapely.contains_xy(p, X, Y)
        if k.any(): lev[i] = min(lev[i], float(np.percentile(bilinear(out, X[k], Y[k]), 12)) - .35)
    pl = np.r_[0, np.array(lev, np.float32)]
    rv = raster([river], RES).astype(bool); wetp = lid > 0; wet2 = rv | wetp; lvl = np.where(rv, wl2, pl[lid]).astype(np.float32)
    TS, PAD = 1000, 40
    fin = out.copy()
    for r0 in range(0, NY, TS):
        for c0 in range(0, NX, TS):
            a, b, c, e = max(r0 - PAD, 0), min(r0 + TS + PAD, NY), max(c0 - PAD, 0), min(c0 + TS + PAD, NX); ww = wet2[a:b, c:e]
            if not ww.any(): continue
            din = ni.distance_transform_edt(ww) * RES; dout, (ir, ic) = ni.distance_transform_edt(~ww, return_indices=True); dout *= RES; L = lvl[a:b, c:e][ir, ic]
            v = out[a:b, c:e]; depth = np.minimum(din * .28, 3.5) + .25; bank = L + np.minimum(.25 + dout * .10, 1.2)
            vv = np.where(ww, np.minimum(v, L - depth), np.where(dout < 40, np.maximum(v, bank), v))
            near = np.clip(1 - dout / 14, 0, 1) * ~ww; tgt = L + .3 + dout * .22; vv = np.where((~ww) & (vv > tgt), vv * (1 - near) + tgt * near, vv)     # soften cliffs at the waterline
            gd = guard[a:b, c:e].astype(np.float32); vv = vv * (1 - gd) + v * gd
            sr, sc = slice(r0 - a, r0 - a + min(TS, NY - r0)), slice(c0 - c, c0 - c + min(TS, NX - c0)); fin[r0:r0 + TS, c0:c0 + TS] = vv[sr, sc]
    fin -= BASE_ALT; lvl -= BASE_ALT
    np.save(BUILD + '/zfield.npy', fin.astype(np.float32)); np.save(BUILD + '/wlevel.npy', np.where(wet2, lvl, np.nan).astype(np.float32))
    pickle.dump(dict(river=river, ponds=[(p, l - BASE_ALT) for p, l in zip(ponds, lev)]), open(BUILD + '/water.pkl', 'wb'))
    pickle.dump([(w.id, P, z - BASE_ALT) for w, (P, z) in zip(W, prof)], open(BUILD + '/profiles.pkl', 'wb'))
    log('saved', fin.min(), fin.max())


if __name__ == '__main__': main()
