"""Fence panels, 8 layers of 512 px: boards, profiled sheet, pickets, chain-link, railing, concrete slabs, gate, wide planks."""
import os, sys
from texkit import *
N = 512; Y, X = np.mgrid[:N, :N].astype(np.float32); U, V = X / N, 1 - Y / N; mid = spectral(N, 1.4, 5, 120, 1); big = spectral(N, 2.4, 1, 14, 2); g3 = lambda v: np.repeat(np.asarray(v, np.float32)[..., None], 3, 2)
rows = lambda *ys: np.max([np.exp(-((V - y) / w) ** 8) for y, w in ys], 0)


def slats(n, seed, gap, top=.03, tones=('#cfc6b6', '#ddd5c6', '#bdb4a4')):
    r = np.random.default_rng(seed); i = np.floor(U * n).astype(int) % n; f = (U * n) % 1; h = 1 - top * r.random(n)[i]; m = (np.abs(f - .5) < .5 - gap / 2) & (V < h); gr = spectral(N, 1.6, 2, 110, seed + 1, ax=4.); gr = ni.map_coordinates(gr, [(Y + r.random(n)[i] * 500) % N, X], order=1, mode='wrap'); c = np.array([col(t) for t in tones])[r.integers(len(tones), size=n)][i] * (.80 + .3 * gr)[..., None] * (.86 + .22 * r.random(n))[i][..., None]; e = np.minimum(f, 1 - f) - gap / 2; return c * (.65 + .35 * smooth(0, .10, e))[..., None], m.astype(np.float32)


def build():
    L = []; dirt = lambda c: c * (1 - .28 * smooth(.22, 0, V) * (.5 + .5 * mid))[..., None]
    c, m = slats(24, 3, .03); L.append((dirt(c), m)); a = (U * 13) % 1; p = smooth(.08, .2, a) * (1 - smooth(.6, .72, a)); L.append((dirt(g3((.72 + .24 * p) * (.95 + .06 * big))), (V < .985).astype(np.float32)))
    c, m = slats(17, 5, .42, .02); r = rows((.22, .035), (.78, .035)); rail = g3(.62 + .12 * mid) * [1, .95, .88]; L.append((dirt(np.where((m > .5)[..., None], c, rail)), np.maximum(m, r > .5)))
    k = 15; d1, d2 = np.abs(((U * k * 2 + V * k) % 1) - .5), np.abs(((U * k * 2 - V * k) % 1) - .5); w = (np.minimum(d1, d2) < .075); post = (np.abs(U - .5) < .013) | (np.abs(V - .97) < .008); L.append((g3(np.where(post, .52, .66)) * [1, 1, .98], (w | post).astype(np.float32) * (V < .98)))
    bars = np.abs(((U * 20) % 1) - .5) < .10; fr = (np.abs(V - .10) < .018) | (np.abs(V - .92) < .018) | (U < .018) | (U > .982); L.append((g3(.86 + .1 * mid), ((bars & (V > .08) & (V < .97)) | fr).astype(np.float32)))
    q = 6; a, b = (U * q * 1.25) % 1, (V * q) % 1; pyr = np.minimum(np.abs(a - .5) * -2 + 1, np.abs(b - .5) * -2 + 1); lit = np.where(np.abs(a - .5) > np.abs(b - .5), np.where(a < .5, .92, .74), np.where(b > .5, 1.04, .64)); inner = (U > .05) & (U < .95) & (V > .08) & (V < .92); st = spectral(N, 1.8, 2, 90, 9, ax=3); cc = np.where(inner, lit, .86) * (.86 + .16 * mid) * (1 - .30 * smooth(.62, 1, st)); L.append((dirt(g3(cc) * [.98, .97, .93]), np.ones((N, N), np.float32)))
    a = (U * 16) % 1; p = smooth(.1, .3, a) * (1 - smooth(.6, .8, a)); fr = (U < .025) | (U > .975) | (np.abs(U - .5) < .016) | (V > .965) | (V < .03); c = g3(np.where(fr, .60, .74 + .2 * p)); c[(np.abs(U - .535) < .012) & (np.abs(V - .5) < .03)] = .25; L.append((dirt(c), (V > .015).astype(np.float32)))
    n = 8; r = np.random.default_rng(7); i = np.floor(V * n).astype(int) % n; f = (V * n) % 1; gr = spectral(N, 1.6, 2, 110, 8, ax=1 / 4.5); gr = ni.map_coordinates(gr, [Y, (X + r.random(n)[i] * 500) % N], order=1, mode='wrap'); c = np.array([col(t) for t in ('#c9beac', '#d8cfbe', '#b5ab9b')])[r.integers(3, size=n)][i] * (.78 + .3 * gr)[..., None] * (.6 + .4 * smooth(0, .1, np.minimum(f, 1 - f)))[..., None]; post = (U < .035) | (U > .965); c = np.where(post[..., None], g3(.6 + .15 * mid) * [1, .95, .88], c); L.append((dirt(c), (V < .99).astype(np.float32)))
    out = []
    for c, m in L:
        k = m < .5; A = np.dstack([np.clip(c, 0, 1), m])
        if k.any() and not k.all(): A = A[tuple(ni.distance_transform_edt(k, return_distances=False, return_indices=True))]; A[..., 3] = m
        out.append((np.clip(A, 0, 1) * 255 + .5).astype(np.uint8))
    return out


if __name__ == '__main__':
    out = sys.argv[1]; L = build(); im = np.zeros((2 * N, 4 * N, 4), np.uint8)
    for i, a in enumerate(L): im[(i // 4) * N:(i // 4 + 1) * N, (i % 4) * N:(i % 4 + 1) * N] = a
    save(im, out + '/fence.webp', grid=(4, 2), hq=False); bg = Image.new('RGBA', (4 * N, 2 * N), (110, 150, 120, 255)); bg.alpha_composite(Image.fromarray(im)); bg.convert('RGB').resize((1200, 600)).save(os.environ.get('NK_WORK', '/tmp') + '/tex/prev_fence.jpg'); print('fence')
