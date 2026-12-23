"""Ground surfaces: 12 seamless layers, 1024 px each (asphalt, gravel, soil, grass, ballast, paving...)."""
import os, sys
from PIL import ImageDraw
from texkit import *

N = 1024


def strokes(n, count, seed, length, width, cols, bg, wrap=True, spread=3.14, ang=0., blur=0):
    """thousands of small strokes (grass blades, needles, litter) wrapped round the edges; returns rgb and a height map"""
    r = np.random.default_rng(seed); im = Image.fromarray((np.broadcast_to(bg, (n, n, 3)) * 255).astype(np.uint8)); hm = Image.new('L', (n, n), 0); d, dh = ImageDraw.Draw(im), ImageDraw.Draw(hm); c = np.array([col(x) for x in cols])
    for i in range(count):
        x, y = r.random(2) * n; a = ang + (r.random() - .5) * 2 * spread; l = length * (.5 + r.random()); w = max(1, int(round(width * (.6 + .8 * r.random())))); k = c[r.integers(len(c))] * (.72 + .5 * r.random() * (.4 + .6 * i / count)); f = tuple(int(v) for v in np.clip(k, 0, 1) * 255); b = (r.random() - .5) * .9
        p = [(x, y), (x + np.cos(a) * l * .5, y + np.sin(a) * l * .5), (x + np.cos(a + b) * l, y + np.sin(a + b) * l)]
        for ox in ((0, n, -n) if min(q[0] for q in p) < 0 or max(q[0] for q in p) >= n else (0,)):
            for oy in ((0, n, -n) if min(q[1] for q in p) < 0 or max(q[1] for q in p) >= n else (0,)): q = [(u + ox, v + oy) for u, v in p]; d.line(q, fill=f, width=w); dh.line(q, fill=int(60 + 195 * i / count), width=w)
    return np.asarray(im, np.float32) / 255, np.asarray(hm, np.float32) / 255


def cracks(n, seed, cells=26):
    d, _ = worley(n, cells, seed); wx = (spectral(n, 2.2, 2, 60, seed + 1) - .5) * 70; wy = (spectral(n, 2.2, 2, 60, seed + 2) - .5) * 70; y, x = np.mgrid[:n, :n]; e = d[..., 1] - d[..., 0]; e = ni.map_coordinates(e, [y + wy, x + wx], order=1, mode='wrap'); return 1 - smooth(.6, 3.2, e)


def stones(n, count, seed, tones, base, sharp=1.6):
    d, i = worley(n, count, seed); e = d[..., 1] - d[..., 0]; r = np.random.default_rng(seed + 5); g = (n * n / count) ** .5; h = np.clip(e / (g * .55), 0, 1) ** (1 / sharp); top = r.random(count)[i]; h = h * (.45 + .55 * top); c = np.array([col(t) for t in tones])[r.integers(len(tones), size=count)] * (.75 + .5 * r.random((count, 1))); rgb = c[i].astype(np.float32); m = smooth(.02, .22, e / g)[..., None]
    return lerp(np.broadcast_to(col(base), rgb.shape), rgb, m) * (.8 + .3 * spectral(n, 1.2, 8, None, seed + 9)[..., None]), h


def make():
    L = []; n = N; big = spectral(n, 2.4, 1, 24, 11); fine = spectral(n, .3, 60, 420, 12); mid = spectral(n, 1.4, 6, 160, 13)
    # 0 asphalt of the main streets, 1 old patched asphalt with cracks
    d, i = worley(n, 26000, 14); r = np.random.default_rng(15); st = r.random(26000)[i]; g = np.clip(1 - d[..., 0] / 3.4, 0, 1); base = .175 + .035 * big + .05 * (mid - .5); rgb = base[..., None] * np.array([1, 1.0, 1.03]) + (g * (st - .35) * .30)[..., None] * np.array([1, .98, .95]); L.append(layer(rgb, g * .5 + mid * .5, .86 + .08 * mid, strength=1.5))
    c = np.maximum(cracks(n, 20, 14), cracks(n, 40, 46) * smooth(.52, .72, spectral(n, 2.4, 1, 6, 21))); patch = smooth(.60, .62, spectral(n, 3, 1, 5, 22)); base = lerp(.285, .245, patch) + .05 * (big - .5) + .06 * (mid - .5); rgb = base[..., None] * np.array([1.02, 1.0, .97]) + (g * (st - .4) * .30)[..., None]; rgb = lerp(rgb, np.array([.07, .068, .065]), (c * .7)[..., None]); L.append(layer(rgb, g * .4 + mid * .6 - c * 2.0, .9, strength=1.5))
    # 2 gravel road, 3 earth road
    s, h = stones(n, 5200, 30, ['#8d867b', '#a39a8c', '#7b746a', '#b0a797', '#6f6a63'], '#6e6252'); m = smooth(.35, .7, spectral(n, 2.2, 1, 16, 31)); dust = ramp(mid, (0, '#77684f'), (1, '#a19077')); L.append(layer(lerp(s, dust, (m * .75)[..., None]), h * (1 - .7 * m) + mid * .15, .95, strength=5))
    s, h = stones(n, 1500, 33, ['#7d7058', '#94866c', '#6b604d'], '#5d5038'); w = smooth(.55, .85, spectral(n, 1.6, 4, 60, 34)); dirt = ramp(spectral(n, 1.7, 2, 200, 35), (0, '#4c3f2d'), (.5, '#69583f'), (1, '#8a7657')); L.append(layer(lerp(dirt, s, (w * .6)[..., None]), mid * .8 + h * w * .6, .96, strength=4))
    # 4 lawn, 5 forest floor
    bg = ramp(mid, (0, '#2d3a18'), (1, '#4c5427')); rgb, h = strokes(n, 42000, 40, 26, 2, ['#5e7a30', '#6d8a37', '#7d9444', '#4d6a28', '#8c9a50', '#a39f5e', '#587531'], bg); t = spectral(n, 2.4, 1, 10, 41)[..., None]; L.append(layer(rgb * lerp(np.array([.86, .92, .8]), np.array([1.12, 1.05, 1.0]), t), h, .93, strength=2.6))
    bg = ramp(mid, (0, '#30271a'), (1, '#54462f')); rgb, h = strokes(n, 15000, 44, 20, 5, ['#6b5636', '#7d6540', '#59482e', '#8f7a4f', '#4d4028', '#5f6a33', '#74803d'], bg); L.append(layer(rgb, h, .95, strength=3))
    # 6 dug soil, 7 railway ballast
    s, h = stones(n, 2600, 46, ['#4a3b29', '#58472f', '#3d3123', '#665338'], '#33281b', 1.2); L.append(layer(s, h * .8 + mid * .4, .97, strength=5)); s, h = stones(n, 1500, 48, ['#857d74', '#9a9187', '#6f675f', '#a59b8d', '#7a6a5c'], '#3b342d', 2.2); L.append(layer(s, h, .9, strength=9))
    # 8 concrete, 9 paving blocks 20 x 10 cm, 10 sand, 11 pavement asphalt
    v = spectral(n, 1.8, 1, 300, 50); c = cracks(n, 51, 5); rgb = ramp(v, (0, '#8e8b84'), (1, '#b9b6ad')); L.append(layer(lerp(rgb, col('#5a5751'), (c * .7)[..., None]), v * .6 - c, .88, strength=1.6))
    y, x = np.mgrid[:n, :n]; bw, bh = n / 10, n / 20; row = (y // bh).astype(int); u = (x + (row % 2) * bw / 2) % bw; w_ = y % bh; e = np.minimum(np.minimum(u, bw - u), np.minimum(w_, bh - w_)); cid = (((x + (row % 2) * bw / 2) // bw).astype(int) % 10) + row * 10; t = np.random.default_rng(52).random(400)[cid]; m = smooth(1.2, 4.5, e); rgb = ramp(t, (0, '#8f7468'), (.45, '#9d8577'), (.5, '#948f88'), (1, '#aaa59c')) * (.85 + .25 * mid)[..., None]; L.append(layer(lerp(np.broadcast_to(col('#4d4840'), rgb.shape), rgb, m[..., None]), m, .87, strength=3))
    rgb = ramp(spectral(n, 1.2, 2, None, 54), (0, '#a58d62'), (1, '#cfb888')); L.append(layer(rgb, mid, .97, strength=2)); base = .36 + .06 * (big - .5) + .05 * (mid - .5); c = cracks(n, 56, 9); rgb = base[..., None] * np.array([1.0, .99, .97]) + (g * (st - .4) * .2)[..., None]; L.append(layer(lerp(rgb, np.array([.13, .125, .12]), (c * .7)[..., None]), g * .3 + mid * .5 - c * 1.6, .9, strength=1.4))
    return L


if __name__ == '__main__':
    out = sys.argv[1]; L = make(); sheet(L, 4, out + '/ground_a.webp', out + '/ground_n.webp'); im = Image.open(out + '/ground_a.webp').convert('RGB'); im.resize((1600, 1200)).save(os.environ.get('NK_WORK', '/tmp') + '/tex/prev_ground.jpg', quality=88); print('ground layers', len(L))
