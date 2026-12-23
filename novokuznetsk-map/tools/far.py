"""Distant view: terrain, woods and simple house volumes of the whole map, kept in memory all the time.

One tile per 500 m chunk (hidden while the detailed chunk is loaded) and larger tiles outside the detailed zone.
"""
import sys, time
from scipy import ndimage as ni
from PIL import Image, ImageDraw
from city import *
from meshkit import *
from chunk import surf, write
from houses import COL, ROOF, frame
import plan

TW, TH = 4096, 4096
OUT = 4                                                       # outer tiles are 4 x 4 chunks


def fields(c):
    """grids at 12.5 m: surface height including tree crowns and water, tone maps"""
    if not hasattr(c, 'chm'): c.chm = np.load(BUILD + '/crown2.npy', mmap_mode='r')
    Z = np.array(c.Z[::2, ::2], np.float32); H = np.nan_to_num(np.array(c.chm[::2, ::2], np.float32))[:Z.shape[0], :Z.shape[1]]; W = np.array(c.WL[::2, ::2], np.float32); Z = np.where(np.isnan(W) | (W < Z - .4), Z, W)
    tall = ni.uniform_filter((H > 4).astype(np.float32), 9); can = ni.uniform_filter(H, 9) * np.clip((tall - .45) / .3, 0, 1); return ni.uniform_filter(Z, 3), can, tall                              # 4 m grids


def texture(c, tall, out):
    t = {k: v.astype(np.float32) for k, v in np.load(BUILD + '/tint.npz').items()}; xs, ys = X0 + (np.arange(TW) + .5) * (X1 - X0) / TW, Y1 - (np.arange(TH) + .5) * (Y1 - Y0) / TH; X, Y = np.meshgrid(xs, ys); g = lambda k: bilinear(t[k], X, Y, 10.).astype(np.float32)
    rng = np.random.default_rng(4); n = ni.gaussian_filter(rng.random((TH, TW)).astype(np.float32), 1.2); n = (n - n.mean()) / n.std(); n2 = ni.gaussian_filter(rng.random((TH // 8, TW // 8)).astype(np.float32), 2.); n2 = ni.zoom((n2 - n2.mean()) / n2.std(), 8, order=1)
    bare, con, br = np.clip((g('bare') - .42) / .5, 0, 1), g('conifer'), np.clip(.5 + (g('red') * .5 + g('green') * .5 - 480) / 900, 0, 1); f = bilinear(tall, X, Y, 4.).astype(np.float32); f = np.clip((f - .35) / .3, 0, 1); C = lambda *v: np.array(v, np.float32)
    grass = C(.285, .330, .150) * (1 + .10 * n2 + .05 * n)[..., None]; soil = C(.47, .42, .35) * (1 + .10 * n)[..., None]; wood = (C(.175, .235, .085) * (1 - con)[..., None] + C(.105, .165, .085) * con[..., None]) * (1 + .20 * n + .10 * n2)[..., None]
    im = grass * (1 - bare)[..., None] + soil * bare[..., None]; im = im * (.72 + .56 * br)[..., None]; im = im * (1 - f)[..., None] + wood * f[..., None]; px = lambda x, y: ((np.asarray(x) - X0) / (X1 - X0) * TW, (Y1 - np.asarray(y)) / (Y1 - Y0) * TH); I = Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)); wm = Image.new('L', I.size, 0); S = 3
    # roads and yards drawn at three times the resolution and laid over
    lay = Image.new('L', (TW, TH), 0); parts = []
    for a in range(0, TH, 1024):
        big = Image.new('RGBA', (TW * S, 1024 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(big); zone = box(X0, Y1 - (a + 1024) * (Y1 - Y0) / TH, X1, Y1 - a * (Y1 - Y0) / TH); q = lambda co: [(float(u) * S, float(v - a) * S) for u, v in zip(*px(co[:, 0], co[:, 1]))]
        for w in sorted(c.lW.near(zone), key=lambda w: w.rank):
            col = {'rail': (104, 98, 92), 'tram': (112, 106, 98), 'foot': (138, 132, 120)}.get(w.kind) or {'asphalt': (112, 110, 108), 'gravel': (150, 140, 122), 'dirt': (134, 118, 92)}[w.surface]; h = {'rail': 4.4, 'tram': 3.4}.get(w.kind, w.width)
            if w.kind == 'foot' and w.width < 1.4: continue
            for l in getattr(w.line.buffer(h / 2 + .3, quad_segs=2), 'geoms', [w.line.buffer(h / 2 + .3, quad_segs=2)]): d.polygon(q(np.array(l.exterior.coords)), fill=(*col, 235))
        for p, t_, i in c.parking.near(zone): d.polygon(q(np.array(p.exterior.coords)), fill=(118, 116, 112, 235))
        for o in c.lB.near(zone): d.polygon(q(np.array(o['poly'].exterior.coords)), fill=(96, 92, 88, 235))
        parts.append(big.resize((TW, 1024), Image.BOX))
    for k, p in enumerate(parts): I.paste(p, (0, k * 1024), p)
    d = ImageDraw.Draw(wm)
    for p in [c.water['river']] + [p for p, z in c.water['ponds']]:
        for g_ in getattr(p, 'geoms', [p]):
            d.polygon(list(zip(*[v.tolist() for v in px(*np.array(g_.exterior.coords)[:, :2].T)])), fill=255)
            for h in g_.interiors: d.polygon(list(zip(*[v.tolist() for v in px(*np.array(h.coords)[:, :2].T)])), fill=0)
    A = np.asarray(I).copy(); m = np.asarray(wm) / 255.; A = (A * (1 - m)[..., None] + np.array([62, 78, 68]) * m[..., None]).astype(np.uint8); im = np.dstack([A, (255 - m * 255).astype(np.uint8)])
    from texkit import save
    save(im, out + '/far.webp', hq=False); Image.fromarray(A).resize((1024, 1180)).save(WORK + '/tex/prev_far.jpg', quality=88); return im


def box_house(M, o, z, zt):
    """a few polygons per building: walls with a window grid, pitched or flat roof"""
    P = o['poly']; k = o['kind']; pitched = o['roof'] not in ('flat', 'ribbed'); col = np.array(COL.get(o.get('color'), COL['white']), float) * .93; rc = np.array(ROOF.get(o.get('roofcol'), ROOF['grey']), float) * (.62 if o.get('roofcol') in ('bitumen', None) else .9); win = k in ('flats', 'school', 'kinder', 'hospital', 'public', 'mall', 'dk', 'dk2', 'seminary', 'house', 'cottage'); n = max(o['floors'], 1); rect = P.area > .86 * P.minimum_rotated_rectangle.area
    if rect: c, u, L, W = frame(P); v = np.array([-u[1], u[0]]); R = np.array([c + u * a * L / 2 + v * b * W / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    else: R = plan.ring(P, .8)
    for a, b in zip(R, np.roll(R, -1, 0)):
        l = np.hypot(*(b - a)); m = max(1, round(l / (3.2 if k != 'house' else 3.4))); d = (b - a) / (l + 1e-9); nn = (d[1], -d[0], 0); M.add([(*a, z - 1.5), (*b, z - 1.5), (*b, zt), (*a, zt)], nn, (*np.clip(col, 0, 255), 85 if win else 170), uv2=[[0, -1.5 / 3], [m, -1.5 / 3], [m, n], [0, n]])
    if pitched and rect:
        h = min(W / 2 * (.7 if k in ('house', 'cottage') else .42), 4.2); r = (0 if o['roof'] in ('gable', 'mansard', 'shed', 'gable_low') else min(W / 2, L / 2 - .1)); g0, g1 = c - u * (L / 2 - r), c + u * (L / 2 - r); e = .4; Q = np.array([c + u * a * (L / 2 + e) + v * b * (W / 2 + e) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); T = lambda *p: M.add(p, (lambda q: q / np.linalg.norm(q) * (1 if q[2] >= 0 else -1))(np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0]))), (*np.clip(rc, 0, 255), 170), idx=[[0, 1, 2]] if len(p) == 3 else None)
        T((*Q[0], zt - .1), (*Q[1], zt - .1), (*g1, zt + h), (*g0, zt + h)); T((*Q[2], zt - .1), (*Q[3], zt - .1), (*g0, zt + h), (*g1, zt + h))
        for a, b, g in ((R[1], R[2], g1), (R[3], R[0], g0)): p = [(*a, zt), (*b, zt), (*g, zt + h)]; q = np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0])); M.add(p, q / (np.linalg.norm(q) + 1e-9), (*np.clip(col if r == 0 else rc, 0, 255), 170), idx=[[0, 1, 2]])
    else: M.poly(P.simplify(.6), zt, np.r_[np.clip(rc, 0, 255), 170])


def height(o):
    k = o['kind']; n = o['floors']
    if o['id'] in (619066812, 1514576395): return 13.5 if k == 'church' else 32.
    if o.get('h'): return o['h']
    return {'house': 3.0 + 2.75 * (n - 1), 'cottage': 2.7, 'garage': 2.9, 'shed': 2.4, 'canopy': 5.4, 'church': 9., 'watertower': 16.}.get(k) or (n * plan.STOREY.get(o['style'], 2.8) + 1.6 if k == 'flats' else (7.2 if o['area'] > 1500 else 5.0 if o['area'] > 500 else 3.7) if k == 'industrial' else n * plan.STOREY.get(k, 3.3) + .8)


GOLD, SNOW, NIGHT, WINE = (238, 182, 84), (232, 228, 224), (84, 90, 98), (170, 110, 112)


def spin(M, c, prof, col, n=9):
    """coarse tower or dome"""
    a = np.arange(n + 1) / n * 2 * np.pi; ca, sa = np.cos(a), np.sin(a)
    for (z0, r0), (z1, r1) in zip(prof[:-1], prof[1:]):
        nr, nz = z1 - z0, r0 - r1; l = np.hypot(nr, nz) + 1e-9
        for i in range(n): m = (a[i] + a[i + 1]) / 2; M.add([(c[0] + r0 * ca[i], c[1] + r0 * sa[i], z0), (c[0] + r0 * ca[i + 1], c[1] + r0 * sa[i + 1], z0), (c[0] + r1 * ca[i + 1], c[1] + r1 * sa[i + 1], z1), (c[0] + r1 * ca[i], c[1] + r1 * sa[i], z1)], (np.cos(m) * nr / l, np.sin(m) * nr / l, nz / l), (*col, 170))


def dome(M, c, z, R, h, r=None, col=GOLD): r = r or R * .86; spin(M, c, [(z, r), (z + h, r)], SNOW); q = z + h; spin(M, c, [(q, r), (q + R * .3, R), (q + R * .75, R * .78), (q + R * 1.2, R * .34), (q + R * 1.9, .05)], col)


def landmarks(c, M, o, g):
    """domes and towers that are seen from far away"""
    from landmarks import Ax
    A = lambda a: Ax(o['poly'].minimum_rotated_rectangle.centroid.coords[0], np.radians(a)); i = o['id']
    if i == 619066812:
        q = A(212.045); dome(M, q(-4.2, 0), g + 14, 7.1, 11, 6.3); dome(M, q(20.1, -.7), g + 8, 3.6, 23, 3.3)
        for a in (-13.8, 5.4):
            for b in (-9.2, 9.3): dome(M, q(a, b), g + 13, 1.5, 8.5, 1.7)
    elif i == 403048750: dome(M, A(154.)(2, 0), g + 7, 4.6, 7.5, 4., NIGHT)
    elif i == 619086596: dome(M, A(0.)(0, 0), g + 8, 3.9, 6, 3.5, NIGHT)
    elif i in (478502006, 403001286): dome(M, A(0.)(0, 0), g + 6, 1.3, 4.5, 1.)


def tile(c, F, x0, y1, size, step, skip=(), houses=True):
    """terrain grid with skirts, heights include tree crowns; skip = chunk cells left out"""
    Z, can, tall = F; n = int(size / step); xs, ys = x0 + np.arange(n + 1) * step, y1 - np.arange(n + 1) * step; X, Y = np.meshgrid(xs, ys); z = bilinear(Z, X, Y, 4.); h = bilinear(can, X, Y, 4.); top = z + h * .92; gx, gy = np.gradient(ni.gaussian_filter(top, .7, mode='nearest'), step); nz = np.dstack([-gy, gx, np.ones_like(z)]); nz /= np.linalg.norm(nz, axis=2, keepdims=True); M = Mesh(); k = np.arange((n + 1) ** 2).reshape(n + 1, n + 1)
    a, b, c_, d = k[1:, :-1].ravel(), k[1:, 1:].ravel(), k[:-1, 1:].ravel(), k[:-1, :-1].ravel(); keep = np.ones(n * n, bool)
    if skip: cx, cy = (X[:-1, :-1] + step / 2) // CHUNK, (-Y[:-1, :-1] + step / 2) // CHUNK; keep = np.array([(int(p), int(q)) not in skip for p, q in zip(cx.ravel(), cy.ravel())])
    if not keep.any(): return None
    a, b, c_, d = a[keep], b[keep], c_[keep], d[keep]; P = np.c_[X.ravel(), Y.ravel(), top.ravel()]; col = np.zeros((len(P), 4)); col[:, :3] = 255; uv = np.c_[(P[:, 0] - X0) / (X1 - X0), (Y1 - P[:, 1]) / (Y1 - Y0)]; M.add(P, nz.reshape(-1, 3), col, uv, idx=np.concatenate([np.c_[a, b, c_], np.c_[a, c_, d]]))
    # skirts along every open edge
    E = np.concatenate([np.c_[a, b], np.c_[b, c_], np.c_[c_, d], np.c_[d, a]]); key = {(int(p), int(q)) for p, q in E}; open_ = [(p, q) for p, q in key if (q, p) not in key]
    for p, q in open_: A, B = P[p], P[q]; e = B - A; nn = np.array([e[1], -e[0], 0]); nn /= np.hypot(*nn[:2]) + 1e-9; dp = max(6., h.ravel()[p] + 5, h.ravel()[q] + 5); M.add([(A[0], A[1], A[2] - dp), (B[0], B[1], B[2] - dp), tuple(B), tuple(A)], (0, 0, 1), (200, 200, 200, 0), [uv[p], uv[q], uv[q], uv[p]])
    if houses:
        for o in c.lB.near(box(x0, y1 - size, x0 + size, y1)):
            if x0 <= o['x'] < x0 + size and y1 - size <= o['y'] < y1 and o['area'] > 14 and o['kind'] != 'canopy': g = float(c.z(o['x'], o['y'])); box_house(M, o, g, g + height(o) + (.5 if o['kind'] in ('flats', 'house') else 0)); landmarks(c, M, o, g)
        from landmarks import STACKS, HEADFRAME
        for x, y, H, r0, r1 in [(x, y, *((100., 4.9, 2.7) if i == 4628440689 else (48., 3.4, 2.2))) for i, x, y, t in c.P[('man_made', 'chimney')]] + [(x, -z, H, a, b) for x, z, H, a, b, _ in STACKS]:
            if x0 <= x < x0 + size and y1 - size <= y < y1:
                g = float(c.z(x, y)); [spin(M, (x, y), [(g + H * k / 9 - (k == 0) * 2, r0 + (r1 - r0) * k / 9), (g + H * (k + 1) / 9, r0 + (r1 - r0) * (k + 1) / 9)], (184, 76, 60) if k % 2 == 0 and k >= (2 if H > 60 else 8) else (228, 224, 218)) for k in range(9)]
        x, y = HEADFRAME[0], -HEADFRAME[1]
        if x0 <= x < x0 + size and y1 - size <= y < y1: g = float(c.z(x, y)); spin(M, (x, y), [(g - 1, 5.), (g + 25, 5.), (g + 25.1, 2.6), (g + 38, 2.2)], (142, 112, 92), 4)
    return M


if __name__ == '__main__':
    t = time.time(); c = City(); F = fields(c); print('fields', round(time.time() - t, 1), 's', flush=True); out = sys.argv[1]
    if 'tex' in sys.argv: texture(c, F[2], sys.argv[2]); print('texture', round(time.time() - t, 1), 's', flush=True)
    near = set(chunks(c)); nv = 0; M = []
    for cx, cy in sorted(near):
        o = (cx * CHUNK, -cy * CHUNK, 0.); m = tile(c, F, o[0], o[1], CHUNK, 25.); s = surf(m, o, mat='far'); nv += len(s['v']); M.append(dict(name=f'f_{cx}_{cy}', surfaces=dict(far=s), pos=V3(cx * CHUNK, 0., cy * CHUNK), shadow=False))
    print('inner tiles', len(M), 'vertices', nv, round(time.time() - t, 1), 's', flush=True); gx0, gy0 = int(X0 // CHUNK), int(-Y1 // CHUNK)
    for cx in range(gx0, int(X1 // CHUNK), OUT):
        for cy in range(gy0, int(-Y0 // CHUNK), OUT):
            sz = min(OUT, int(X1 // CHUNK) - cx, int(-Y0 // CHUNK) - cy)
            if sz < OUT: continue
            o = (cx * CHUNK, -cy * CHUNK, 0.); m = tile(c, F, o[0], o[1], OUT * CHUNK, 50., near, False)
            if m: s = surf(m, o, mat='far'); nv += len(s['v']); M.append(dict(name=f'o_{cx}_{cy}', surfaces=dict(far=s), pos=V3(cx * CHUNK, 0., cy * CHUNK), shadow=False))
    write(dict(name='far', meshes=M), out); print('tiles', len(M), 'vertices', nv, round(time.time() - t, 1), 's')
