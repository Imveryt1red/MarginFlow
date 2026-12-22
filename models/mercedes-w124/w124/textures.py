"""Tileable cabin textures drawn from noise: colour and normal maps (OpenGL convention, green up) for a square of a given size."""
import hashlib, os
import numpy as np
from scipy.spatial import cKDTree

SIZE = {'vinyl': (1024, 110.), 'leather': (1024, 120.), 'wheel': (1024, 100.), 'plastic': (512, 40.), 'carpet': (512, 90.), 'fabric': (512, 60.)}     # pixels, millimetres
INK = {'dash': ('vinyl', '#2b2b31'), 'interior': ('vinyl', '#828187'), 'leather': ('leather', '#918f95'), 'wheel': ('wheel', '#2a2a2f'), 'carpet': ('carpet', '#6b686e')}
lin2 = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.


def noise(n, f, seed, spread=.45, stretch=1.):
    """Periodic noise around f waves per tile."""
    r = np.random.default_rng(seed); q = np.fft.fftfreq(n) * n
    k = np.hypot(q[None] * stretch, q[:, None]); a = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * np.exp(-((k - f) / (f * spread)) ** 2)).real
    return a / a.std()


def cells(n, count, seed, warp=0., aspect=1.):
    """Distance to the nearest cell border (0 in the grooves) and a random value per cell, on a torus."""
    r = np.random.default_rng(seed); m = int(np.sqrt(count)); g = (np.stack(np.meshgrid(np.arange(m), np.arange(m)), -1).reshape(-1, 2) + r.uniform(.08, .92, (m * m, 2))) / m
    y, x = np.mgrid[0:n, 0:n] / n
    if warp: x, y = x + warp * noise(n, m * .4, seed + 1) / m, y + warp * noise(n, m * .4, seed + 2) / m
    p = np.stack([x, y], -1).reshape(-1, 2) % 1.
    d, i = cKDTree(g, boxsize=1.).query(np.clip(p, 0, 1 - 1e-9), k=2, workers=-1)
    return ((d[:, 1] - d[:, 0]) * m).reshape(n, n), r.uniform(size=m * m)[i[:, 0]].reshape(n, n)


sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def relief(kind):
    """Height in mm and shade (1 = the plain colour)."""
    n, mm = SIZE[kind]
    if kind == 'vinyl':                                          # pebbled grain of the padded dashboard
        a, c = cells(n, (mm / 1.9) ** 2, 1, .13); b, _ = cells(n, (mm / .8) ** 2, 7, .12)
        top = sm(a, .0, .62); h = .19 * top * (.72 + .56 * c) + .03 * sm(b, 0, .5) * top + .02 * noise(n, 5, 3)
        return h, .72 + .25 * sm(a, 0, .34) + .06 * (c - .5) + .02 * noise(n, 180, 9)
    if kind == 'leather':                                        # finer grain with creases
        a, c = cells(n, (mm / 1.35) ** 2, 21, .15); w = np.abs(noise(n, 9, 22) + .5 * noise(n, 22, 23)); crease = np.exp(-(w / .07) ** 2) * sm(noise(n, 4, 24), .1, 1.2)
        top = sm(a, 0, .55); h = .10 * top * (.7 + .6 * c) - .10 * crease + .012 * noise(n, 160, 25)
        return h, .85 + .13 * sm(a, 0, .3) - .12 * crease + .035 * (c - .5) + .018 * noise(n, 6, 26)
    if kind == 'wheel':                                          # steering wheel hide: u along the rim, v round it, seam in the middle
        a, c = cells(n, (mm / 1.15) ** 2, 31, .15); top = sm(a, 0, .5); y, x = np.mgrid[0:n, 0:n] / n
        t = (y - .5) * 91.; groove = np.exp(-(t / .55) ** 2); lip = np.exp(-((np.abs(t) - 1.9) / 1.3) ** 2)
        h = .075 * top * (.7 + .6 * c) * (1 - .8 * np.exp(-(t / 2.6) ** 2)) + .008 * noise(n, 170, 33) - .55 * groove + .22 * lip
        s = .80 + .19 * top + .05 * (c - .5) - .45 * groove
        k = 20; u = (x * k) % 1.; thread = np.zeros((n, n)); q = np.zeros((n, n))                          # cross stitches every 5 mm, slanted
        for e in (-1, 0, 1):
            d = np.hypot((u - .5 - e - .10 * t) * mm / k, 0 * t) * np.cos(np.arctan(.5)); m = np.clip(1 - (d / .52) ** 2, 0, 1) * (np.abs(t) < 3.1); q = np.maximum(q, m); thread = np.maximum(thread, (m > .02) * 1.)
        hole = np.exp(-(((u - .5 - .31) % 1. - .0) * 0 + ((np.abs(t) - 3.3) / .5) ** 2)) * np.maximum(np.exp(-(((u - .5 - .33 * np.sign(t) + .5) % 1. - .5) * mm / k / .5) ** 2), 0)
        h = np.where(thread > 0, .30 + .42 * np.sqrt(q) + .03 * np.sin((u * 5 + t * 1.6) * 2 * np.pi), h - .3 * hole)
        return h, np.where(thread > 0, 2.7 * (.55 + .45 * np.sqrt(q)) * (.92 + .08 * np.sin((u * 5 + t * 1.6) * 2 * np.pi)), s - .4 * hole)
    if kind == 'plastic':                                        # spark-eroded moulding
        h = .012 * noise(n, 62, 41, .5) + .010 * noise(n, 110, 42, .5); return h, 1 + 0 * h
    if kind == 'carpet':                                         # velour pile
        a = noise(n, 58, 51, .5, 1.5); b = noise(n, 24, 52, .6); h = .30 * a + .22 * b; return h, np.clip(.80 + .17 * a + .10 * b, .35, 1.3)
    if kind == 'fabric':
        y, x = np.mgrid[0:n, 0:n] / n; k = 48; h = .05 * np.sin(2 * np.pi * k * x) * np.sin(2 * np.pi * k * y) + .025 * noise(n, 70, 61); return h, 1 + 0 * h


def normal(h, px):
    """Slopes of a height field in mm with px millimetres per pixel; row 0 lies at v = 0."""
    d = lambda ax: (np.roll(h, -1, ax) - np.roll(h, 1, ax)) / (2 * px)
    v = np.stack([-d(1), -d(0), np.ones_like(h)], -1); return v / np.linalg.norm(v, axis=-1, keepdims=True) * .5 + .5


def write(folder, half=False):
    """JPEG files w124-<material>-color.jpg and w124-<kind>-normal.jpg; half = half the pixels, for the light version."""
    from PIL import Image, ImageFile
    ImageFile.MAXBLOCK = 1 << 23                                 # the encoder wants one buffer for the whole noisy picture
    os.makedirs(folder, exist_ok=True)
    key = hashlib.sha1(open(__file__, 'rb').read()).hexdigest()[:12]; store = os.path.join(os.environ.get('W124_CACHE', '/tmp/w124-cache'), f'tex-{key}.npz')
    if os.path.exists(store): R = np.load(store)
    else:
        R = {}
        for k in SIZE: R[k + '_h'], R[k + '_s'] = (a.astype('f4') for a in relief(k))
        os.makedirs(os.path.dirname(store), exist_ok=True); np.savez(store, **R)
    out = {}
    def put(name, a):
        im = Image.fromarray((np.clip(a, 0, 1)[::-1] * 255 + .5).astype('u1'))
        if half: im = im.resize((im.width // 2, im.height // 2), Image.BOX)
        out[name] = f'{folder}/w124-{name}.jpg'; im.save(out[name], quality=90, subsampling=0, optimize=True)
    for k, (n, mm) in SIZE.items(): put(k + '-normal', normal(R[k + '_h'].astype(float), mm / n))
    for m, (k, c) in INK.items(): put(m + '-color', R[k + '_s'][..., None] * lin2(c))
    return out
