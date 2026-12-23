"""Wall and roof materials: seamless 512 px layers in the order of meshkit.MAT. Light ones are tinted by vertex colour."""
import os, sys
from texkit import *
from meshkit import MAT

N = 512; Y, X = np.mgrid[:N, :N].astype(np.float32); U, V = X / N, Y / N
SIZE = {}                                                      # metres covered by one tile
mid = spectral(N, 1.4, 5, 120, 1); big = spectral(N, 2.4, 1, 14, 2); fine = spectral(N, .5, 40, 240, 3); streak = spectral(N, 1.8, 2, 90, 4, ax=2.6); streakh = spectral(N, 1.8, 2, 90, 5, ax=1 / 2.6)
g3 = lambda v: np.repeat(np.asarray(v, np.float32)[..., None], 3, 2)


def bricks(cols, rows, tones, mortar, seed, bond=.5, joint=1.7, vary=.16):
    bw, bh = N / cols, N / rows; row = np.floor(Y / bh); x = X + (row % 2) * bw * bond; u, v = x % bw, Y % bh; e = np.minimum(np.minimum(u, bw - u), np.minimum(v, bh - v)); cid = ((np.floor(x / bw) % cols) + row * cols).astype(int); r = np.random.default_rng(seed); t = r.random(cols * rows); c = np.array([col(k) for k in tones])[r.integers(len(tones), size=cols * rows)] * (1 - vary / 2 + vary * t[:, None]); m = smooth(joint * .45, joint * 1.1, e)
    rgb = c[cid].astype(np.float32) * (.88 + .22 * mid)[..., None]; return lerp(np.broadcast_to(col(mortar), rgb.shape) * (.85 + .3 * fine)[..., None], rgb, m[..., None]), m, cid


def boards(n, vertical=False, gap=1.6, seed=0, tones=('#d8d4cc', '#e6e3dc', '#cfcabf'), knots=True, bevel=5):
    a, b = (X, Y) if vertical else (Y, X); w = N / n; i = np.floor(a / w).astype(int) % n; f = a % w; r = np.random.default_rng(seed); sh = r.random(n)[i] * 997; gr = spectral(N, 1.6, 2, 110, seed + 1, ax=(4.5 if vertical else 1 / 4.5)); gr = ni.map_coordinates(gr, [(Y + (sh if vertical else 0)) % N, (X + (0 if vertical else sh)) % N], order=1, mode='wrap')
    c = np.array([col(t) for t in tones])[r.integers(len(tones), size=n)][i] * (.93 + .14 * r.random(n))[i][..., None]; rgb = c * (.80 + .32 * gr)[..., None]; e = np.minimum(f, w - f); m = smooth(gap * .3, gap, e); h = m * (.6 + .4 * smooth(0, bevel, e)) + gr * .08; return (rgb * lerp(.32, 1, m)[..., None]).astype(np.float32), h, m, gr


def waves(n, vertical=True, p=1.0):
    a = U if vertical else V; return (.5 + .5 * np.cos(a * n * 2 * np.pi)) ** p


def build():
    L = {}
    def put(name, size, rgb, h, rough, strength=1.5, ao=None): SIZE[name] = size; L[name] = layer(rgb, h, rough, ao, strength)
    st = np.random.default_rng(9); d, i = worley(N, 9000, 6); peb = st.random(9000)[i]; spot = np.clip(1 - d[..., 0] / 2.6, 0, 1)
    put('panel', 3.0, g3(.84 + .035 * big + .05 * (mid - .5)) + (spot * (peb - .5) * .24)[..., None], spot * .5 + mid * .3, .92, 1.6)
    put('plaster', 3.0, g3(.88 + .07 * big + .05 * (mid - .5) - .07 * smooth(.72, 1, streak)), mid * .5 + fine * .2, .93, 1.0)
    pk = smooth(.80, .88, spectral(N, 2.0, 2, 60, 12)); put('stucco', 3.0, lerp(g3(.86 + .09 * big - .10 * smooth(.6, 1, streak) + .05 * mid), g3(.60 + .12 * mid) * [1, .95, .88], (pk * .5)[..., None]), mid * .7 + fine * .4 - pk * .5, .94, 1.2)
    rgb, m, _ = bricks(8, 28, ['#8e4a37', '#9a5440', '#7f4133', '#a35f48', '#8a4b3a', '#74402f'], '#8d857a', 20); put('redbrick', 2.08, rgb, m + mid * .25, .9, 3)
    rgb, m, _ = bricks(8, 21, ['#cfcbc1', '#d8d5cc', '#c6c1b6', '#dcd9d1', '#beb9ad'], '#9a958b', 21, vary=.10); put('silicate', 2.08, rgb * (.93 + .1 * big)[..., None], m + mid * .2, .9, 2.6)
    rgb, h, m, gr = boards(11, seed=22); put('plank', 1.6, rgb * (1 - .16 * smooth(.6, .95, spectral(N, 1.9, 2, 80, 23)))[..., None], h, .82, 5)
    n = 8; w = N / n; f = (Y % w) / w; i = np.floor(Y / w).astype(int); r = np.random.default_rng(24); gr = spectral(N, 1.5, 2, 120, 25, ax=1 / 5); gr = ni.map_coordinates(gr, [Y, (X + r.random(n)[i] * 777) % N], order=1, mode='wrap'); rd = np.sqrt(np.clip(1 - ((f - .5) / .5) ** 2, 0, 1)); ck = smooth(.80, .93, spectral(N, 1.7, 2, 90, 26, ax=1 / 7)); c = ramp(gr, (0, '#8e7a5e'), (.5, '#b09a78'), (1, '#cbb794')) * (.35 + .65 * rd ** .7)[..., None] * (1 - .5 * ck)[..., None] * (.9 + .2 * r.random(n))[i][..., None]; put('log', 1.76, c, rd * 1.4 + gr * .06 - ck * .2, .88, 11)
    w = N / 8; f = (Y % w) / w; h = smooth(0, .06, f) * (1 - .55 * f); jo = np.minimum(np.abs((X + (np.floor(Y / w) % 2) * 190) % N - 200), 9) < 1.2; put('siding', 1.6, g3(.90 - .14 * smooth(.90, 1, f) - .22 * (f < .03) + .02 * mid - .2 * jo), h, .55, 8)
    a = (U * 8) % 1; prof = smooth(.08, .20, a) * (1 - smooth(.58, .70, a)); put('corrugated', 1.6, g3(.80 + .14 * prof + .05 * (streak - .5) - .06 * smooth(.75, 1, streak)), prof, .5, 9)
    fr = np.minimum(np.minimum(X, N - X), np.minimum(Y, N - Y)); jn = smooth(1.2, 3.2, fr); put('concrete', 4.0, ramp(spectral(N, 1.7, 1, 220, 30), (0, '#918d85'), (1, '#b7b3aa')) * (lerp(.55, 1, jn) * (1 - .22 * smooth(.66, 1, streak)))[..., None], jn + mid * .3, .9, 2)
    q = N / 2; fr = np.minimum(np.minimum(X % q, q - X % q), np.minimum(Y % q, q - Y % q)); jn = smooth(1.5, 4.5, fr); put('cassette', 2.4, g3(lerp(.42, .92 + .02 * big, jn)), jn, .35, 4)
    q = N / 16; fr = np.minimum(np.minimum(X % q, q - X % q), np.minimum(Y % q, q - Y % q)); jn = smooth(.8, 2.2, fr); t = np.random.default_rng(31).random(256)[(np.floor(X / q) + np.floor(Y / q) * 16).astype(int)]; put('tile', 1.6, g3(lerp(.55, .80 + .16 * t, jn)), jn, lerp(.8, .35, jn), 3)
    dd, i = worley(N, 60, 32); e = dd[..., 1] - dd[..., 0]; jn = smooth(2, 9, e); t = np.random.default_rng(33).random(60)[i]; put('stone', 2.4, lerp(g3(.42 + .1 * mid), ramp(t, (0, '#8b857c'), (1, '#aaa398')) * (.8 + .3 * mid)[..., None], jn[..., None]), jn + mid * .5, .92, 5)
    rgb, m, _ = bricks(4, 8, ['#a9a59c', '#b6b2a9', '#9b968d'], '#7f7a72', 34, joint=3); put('block', 1.6, rgb, m + mid * .5, .95, 3)
    rgb, h, m, gr = boards(11, True, 2.6, 35, ('#8d8375', '#a0958a', '#786e60', '#94866f')); put('boards', 1.6, rgb, h, .93, 5)
    put('metal', 2.0, g3(.90 + .05 * (mid - .5) - .06 * smooth(.8, 1, spectral(N, 2, 2, 60, 36))), mid * .15, .45, .6)
    wv = waves(14); jt = smooth(0, 5, np.minimum(Y % N, N - Y % N)); li = smooth(.62, .9, spectral(N, 1.8, 2, 100, 37)); put('slate', 1.82, ramp(spectral(N, 1.7, 1, 200, 38), (0, '#7e7f7c'), (1, '#a9aaa5')) * (lerp(.72, 1.06, wv) * lerp(.55, 1, jt))[..., None] * lerp(np.ones(3), np.array([.86, .90, .74]), (li * .6)[..., None]), wv, .93, 13)
    wv = waves(6, p=.8); s = (V * 5) % 1; stp = s; put('metaltile', 1.75, g3(.70 + .24 * wv) * (1 - .45 * smooth(.90, 1, s) + .10 * smooth(.6, .9, s))[..., None], wv * .8 + stp * .7, .38, 12)
    a = (U * 4) % 1; rib = np.exp(-((a - .5) / .035) ** 2); jt = smooth(0, 3, np.abs(((V * 1 + np.floor(U * 4) * .5) % 1) - .5) * N); put('seam', 2.4, g3((.86 + .06 * big + .10 * rib) * lerp(.8, 1, jt)), rib, .42, 7)
    jn = smooth(0, 3, np.abs(((U * 3) % 1) - .5) * N / 3); d2, i2 = worley(N, 14000, 40); t = np.random.default_rng(41).random(14000)[i2]; put('bitumen', 3.0, ramp(np.clip(big * .7 + t * .3, 0, 1), (0, '#4a4a49'), (1, '#6d6c69')) * lerp(.6, 1, jn)[..., None] * (1 - .25 * smooth(.6, .85, spectral(N, 2.2, 1, 20, 42)))[..., None], t * .4 + jn, .95, 1.4)
    a = (U * 5) % 1; prof = smooth(.0, .09, np.abs(a - .5) - .34); put('ribbed', 3.0, ramp(big, (0, '#8b8881'), (1, '#b4b0a7')) * (.62 + .38 * (1 - prof) + .10 * prof)[..., None], prof * 1.0, .93, 9)
    rgb, m, _ = bricks(8, 12, ['#8a8a8a', '#a2a2a2', '#777777', '#959595'], '#3c3c3c', 43, joint=2.2, vary=.2); put('shingle', 2.0, rgb, m * (1 - (V * 12) % 1 * .6), .95, 4)
    ru = spectral(N, 1.8, 1, 160, 44); put('rust', 2.0, ramp(ru, (0, '#4e3324'), (.45, '#7a4c30'), (.7, '#8f6a4c'), (1, '#a08a72')), ru * .6, .88, 2)
    dd, i = worley(N, 9000, 45); t = np.random.default_rng(46).random(9000)[i]; sp = np.clip(1 - dd[..., 0] / 3, 0, 1); put('asphalt', 3.0, g3(.92 + .10 * (mid - .5) + sp * (t - .4) * .5), sp * .5 + mid * .4, .9, 1.4)
    dd, i = worley(N, 700, 47); e = dd[..., 1] - dd[..., 0]; r = np.random.default_rng(48); t = r.random(700)[i]; h = np.clip(e / 13, 0, 1) ** .6 * (.4 + .6 * t); c = np.array([col(k) for k in ('#a09890', '#b8aea2', '#8a8178', '#c2b7a8')])[r.integers(4, size=700)][i] * (.72 + .5 * r.random(700))[i][..., None]; put('ballast', 1.2, c * smooth(0, .25, e / 13)[..., None] + g3((1 - smooth(0, .25, e / 13)) * .2), h, .9, 8)
    rgb, h, m, gr = boards(8, True, 1.4, 49, ('#a5825a', '#b89468', '#93714d')); put('wood', 1.2, rgb, h, .75, 3)
    put('glassy', 3.0, g3(.10 + .03 * big) * [.9, 1.0, 1.08], mid * .05, .06, .3); put('plainpaint', 2.0, g3(.96 + .03 * (mid - .5)), mid * .2, .7, .5)
    return [L[k] for k in sorted(MAT, key=MAT.get)]


if __name__ == '__main__':
    out = sys.argv[1]; L = build(); sheet(L, 7, out + '/mat_a.webp', out + '/mat_n.webp'); print(len(L), 'materials'); print('SIZE = {', ', '.join(f'{SIZE[k]}' for k in sorted(MAT, key=MAT.get)), '}')
    Image.open(out + '/mat_a.webp').convert('RGB').resize((1792, 1024)).save(os.environ.get('NK_WORK', '/tmp') + '/tex/prev_mat.jpg', quality=88)
