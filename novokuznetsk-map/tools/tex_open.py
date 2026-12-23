"""Windows, doors, balcony fronts, shop fronts, gates: 64 layers of 512 px in the order of meshkit.OPEN.

A layer covers one facade cell of 3.2 x 2.8 m. Image A: colour + mask (what replaces the wall). Image B: normal, roughness, night light.
"""
import os, sys
from PIL import ImageDraw
from texkit import *
from meshkit import OPEN

R = 1024; CW, CH = 3.2, 2.8; yy, xx = np.mgrid[:R, :R].astype(np.float32); XM, YM = (xx + .5) / R * CW, (1 - (yy + .5) / R) * CH
n1 = spectral(R, 1.6, 3, 200, 1); n2 = spectral(R, 2.2, 1, 20, 2); st = spectral(R, 1.8, 3, 120, 3, ax=5.0)
C_ = lambda h: col(h) if isinstance(h, str) else np.asarray(h, np.float32)


class Cell:
    def __init__(s, seed=0): s.c = np.zeros((R, R, 3), np.float32); s.a = np.zeros((R, R), np.float32); s.h = np.zeros((R, R), np.float32); s.r = np.full((R, R), .6, np.float32); s.e = np.zeros((R, R), np.float32); s.rng = np.random.default_rng(seed)

    def box(s, x0, y0, x1, y1): return np.s_[int(round((1 - y1 / CH) * R)):int(round((1 - y0 / CH) * R)), int(round(x0 / CW * R)):int(round(x1 / CW * R))]

    def rect(s, x0, y0, x1, y1, c, h=None, r=None, e=0., a=1., tex=0.):
        b = s.box(x0, y0, x1, y1); c = C_(c); v = np.broadcast_to(c, s.c[b].shape) if c.ndim == 1 else c[b]; v = v * (1 + tex * (n1[b] - .5) * 2)[..., None]; s.c[b] = lerp(s.c[b], v, a) if a < 1 else v; s.a[b] = np.maximum(s.a[b], a)
        if h is not None: s.h[b] = h
        if r is not None: s.r[b] = r
        if a >= .99: s.e[b] = e

    def mask(s, m, c, h=None, r=None, e=None, a=1.):
        """soft mask instead of a rectangle"""
        m = m * a; s.c = lerp(s.c, np.broadcast_to(C_(c), s.c.shape), m[..., None]); s.a = np.maximum(s.a, m)
        for k, v in (('h', h), ('r', r), ('e', e)):
            if v is not None: setattr(s, k, lerp(getattr(s, k), v, m))

    def glass(s, x0, y0, x1, y1, room='tulle', h=-9., seed=None):
        """a pane with something behind it"""
        b = s.box(x0, y0, x1, y1); X, Y = XM[b], YM[b]; u, v = (X - x0) / (x1 - x0), (Y - y0) / (y1 - y0); g = s.rng; sky = .16 + .20 * v ** 1.6 + .05 * (n2[b] - .5); c = np.stack([sky * .82, sky * .95, sky * 1.12], -1); e = np.full(u.shape, .55, np.float32); ph = g.random() * 6
        fold = .5 + .5 * np.sin(X * 62 + ph + 2.2 * np.sin(X * 11 + ph))
        if room in ('tulle', 'drapes'): t = (.50 + .24 * fold)[..., None] * np.array([1, .99, .95]); c = lerp(c, t, .78); e = .72 + .2 * fold
        if room == 'drapes':
            k = C_(['#8d7565', '#8f876a', '#77828c', '#8c655c', '#a8987f'][g.integers(5)]); w = .26 + .1 * g.random(); m = np.maximum(smooth(w + .02, w - .02, u), smooth(1 - w - .02, 1 - w + .02, u)); c = lerp(c, (k * 1.05)[None, None] * (.55 + .5 * fold)[..., None], m[..., None]); e = lerp(e, .28, m)
        if room == 'blinds': q = (Y * 26) % 1; c = lerp(c, np.array([.72, .71, .66]) * (.62 + .36 * smooth(.1, .5, q))[..., None], .88); e = .45 + .3 * smooth(.1, .5, q)
        if room == 'vert': q = (X * 11) % 1; c = lerp(c, np.array([.74, .73, .69]) * (.60 + .38 * smooth(.05, .5, q))[..., None], .9); e = .5 + .3 * q
        if room == 'dark': e = np.full(u.shape, .8, np.float32)
        if room == 'shop': c = lerp(c, np.array([.34, .32, .28]) * (.7 + .6 * n1[b])[..., None], .45 * smooth(.9, .3, v)[..., None]); e = np.full(u.shape, 1., np.float32) * (.6 + .4 * n2[b])
        s.c[b] = c * (.94 + .1 * smooth(.5, .1, np.abs(u - .3 - .35 * v)))[..., None]; s.a[b] = 1; s.h[b] = h; s.r[b] = .07 if room != 'tulle' else .10; s.e[b] = e

    def frame(s, x0, y0, x1, y1, w, c, h=-3., r=.42, tex=.03):
        for q in ((x0, y0, x1, y0 + w), (x0, y1 - w, x1, y1), (x0, y0, x0 + w, y1), (x1 - w, y0, x1, y1)): s.rect(*q, c, h, r, tex=tex)

    def sash(s, x0, y0, x1, y1, parts, c='#f2f2ee', w=.065, room='tulle', transom=0, fw=.045, tex=.03):
        """window block: parts = relative widths of the leaves; transom = height of an upper row"""
        s.glass(x0, y0, x1, y1, room); s.frame(x0, y0, x1, y1, w, c, tex=tex); t = np.cumsum([0] + list(parts)) / sum(parts) * (x1 - x0) + x0
        for a in t[1:-1]: s.rect(a - fw, y0, a + fw, y1, c, -3., .42, tex=tex)
        if transom: s.rect(x0, y1 - transom - fw / 2, x1, y1 - transom + fw / 2, c, -3., .42, tex=tex)

    def reveal(s, x0, y0, x1, y1, d=.05, sill='#b9bcbc'):
        """recess shadow, tin sill and rain streaks under it"""
        X, Y = XM, YM; m = smooth(.0, .3, np.minimum(X - x0 + .05, x1 + .05 - X)) * smooth(-1.0, 0, (Y - y0) / 1.0) * (Y < y0 - .05); s.mask(m * smooth(.35, .9, st) * .30, '#55514a')
        s.rect(x0 - d, y0 - d, x1 + d, y1 + d, '#8d8b86', -1., .85, tex=.05); s.rect(x0 - d, y1, x1 + d, y1 + d, '#5d5b57', -4., .9); s.rect(x0 - d, y0, x0, y1 + d * .4, '#75736e', -4, .9)
        if sill: s.rect(x0 - .07, y0 - .075, x1 + .07, y0 - .01, sill, 6., .4); s.rect(x0 - .07, y0 - .11, x1 + .07, y0 - .075, '#4a4844', 0., .9, a=.75)

    def poly(s, pts, c, h=None, r=None, e=None, a=1., blur=0):
        im = Image.new('L', (R, R), 0); ImageDraw.Draw(im).polygon([(x / CW * R, (1 - y / CH) * R) for x, y in pts], fill=255); m = np.asarray(im, np.float32) / 255; s.mask(ni.gaussian_filter(m, blur) if blur else m, c, h, r, e, a)

    def done(s):
        f = lambda q: q.reshape(R // 2, 2, R // 2, 2, *q.shape[2:]).mean((1, 3)); nx, ny = normal(ni.gaussian_filter(s.h, .8), .55); A = np.maximum(s.a, 1e-4); c = f(s.c * A[..., None]) / f(A)[..., None]; edge = f(s.a)
        # spread colour under the transparent part so that mip levels do not darken the rims
        k = edge < .02; idx = ni.distance_transform_edt(k, return_distances=False, return_indices=True); c = c[idx[0], idx[1]]
        q = lambda v: (np.clip(v, 0, 1) * 255 + .5).astype(np.uint8); return q(np.dstack([c, edge])), q(np.dstack([f(nx) * .5 + .5, f(ny) * .5 + .5, f(s.r), f(s.e)]))


W_, O_, B_ = '#f0f0ec', '#d9d6cc', '#6b4a32'                       # new plastic, old painted wood, brown


def window(s, x0, y0, x1, y1, parts, c=W_, room='tulle', tr=0, rev=True, w=.065, tex=.03): (s.reveal(x0, y0, x1, y1) if rev else None); s.sash(x0, y0, x1, y1, parts, c, w, room, tr, tex=tex)


def carved(s, c1, c2, tone, room='tulle', kind=0):
    """window of a village house with carved boards (nalichniki)"""
    x0, x1, y0, y1 = 1.05, 2.15, .82, 2.02; s.rect(x0 - .17, y0 - .10, x1 + .17, y1 + .13, c1, 5, .7, tex=.08); s.rect(x0 - .23, y0 - .20, x1 + .23, y0 - .08, c1, 9, .7, tex=.08); cx = (x0 + x1) / 2
    top = [(x0 - .27, y1 + .13), (x1 + .27, y1 + .13), (x1 + .27, y1 + .21), (cx + .28, y1 + .27), (cx, y1 + (.50 if kind != 2 else .34)), (cx - .28, y1 + .27), (x0 - .27, y1 + .21)]; s.poly(top, c1, 9, .7)
    if kind != 2: s.poly([(cx - .2, y1 + .23), (cx + .2, y1 + .23), (cx, y1 + .40)], c2, 11, .7)
    for i in range(9): u = x0 - .12 + i * (x1 - x0 + .24) / 8; d = np.hypot(XM - u, YM - (y0 - .22)); s.mask(smooth(.062, .05, d), c1, 7, .7); s.mask(smooth(.028, .02, d), c2, 8, .7)
    for u in (x0 - .10, x1 + .10):
        for v in np.arange(y0 + .1, y1, .2): m = smooth(.052, .042, np.abs(XM - u) * 1.1 + np.abs(YM - v) * .75); s.mask(m, c2, 8, .7)
    if kind == 1:                                              # shutters thrown open
        for a, b in ((x0 - .72, x0 - .19), (x1 + .19, x1 + .72)): s.rect(a, y0 - .02, b, y1 + .02, c1, 6, .7, tex=.08); [s.rect(a + .07, v0, b - .07, v1, c2, 3, .7, tex=.08) for v0, v1 in ((y0 + .08, y0 + .52), (y0 + .62, y1 - .06))]
    s.sash(x0, y0, x1, y1, [1, 1], tone, .06, room, .36, fw=.035)


def ribs(s, x0, y0, x1, y1, c, p=.10, amp=6): b = s.box(x0, y0, x1, y1); a = (XM[b] / p) % 1; k = smooth(.1, .3, a) * (1 - smooth(.6, .8, a)); s.rect(x0, y0, x1, y1, c, 0, .5, tex=.03); s.c[b] *= (.80 + .24 * k)[..., None]; s.h[b] = k * amp


def loggia(s, kind):
    """front of one balcony storey: slab edge, parapet and what stands on it"""
    s.rect(0, 0, 3.2, 2.8, '#2a2a2b', -14, .9, .10); s.rect(0, 0, 3.2, .16, '#a9a69e', 6, .9, tex=.12); s.rect(0, 2.72, 3.2, 2.8, '#8f8c85', 6, .9, tex=.1)
    if kind == 0: ribs(s, .04, .16, 3.16, 1.12, '#eceae4', .2, 2); s.sash(.04, 1.12, 3.16, 2.70, [1, 1, 1, 1], W_, .06, 'dark'); s.c[s.box(.1, 1.2, 1.5, 2.6)] *= 1.12
    if kind == 1: s.rect(.04, .16, 3.16, 1.10, '#5f8479', 2, .8, tex=.14); [s.rect(x - .02, .16, x + .02, 1.10, '#48685f', 5, .8) for x in (.8, 1.6, 2.4)]; s.sash(.04, 1.10, 3.16, 2.70, [1, 1, 1, 1, 1], O_, .05, 'dark', .42, .03, tex=.12)
    if kind == 2:                                              # open: back wall with door and window in the shade, metal railing
        s.rect(0, .16, 3.2, 2.72, '#6f6c67', -14, .9, tex=.08); s.sash(.75, .22, 1.45, 2.25, [1], O_, .07, 'tulle', 0, tex=.1); s.sash(1.45, .98, 2.55, 2.25, [1, 1], O_, .06, 'tulle', 0, tex=.1); s.c[s.box(0, 2.2, 3.2, 2.72)] *= .62; s.c[s.box(0, 1.7, 3.2, 2.2)] *= .82
        s.rect(0, 1.10, 3.2, 1.16, '#58605f', 5, .5); s.rect(0, .24, 3.2, .28, '#58605f', 5, .5); [s.rect(x, .28, x + .022, 1.10, '#58605f', 4, .5) for x in np.arange(.05, 3.2, .115)]; s.rect(.3, 1.9, 2.9, 1.915, '#c9c9c4', -2, .6)
    if kind == 3: ribs(s, .04, .16, 3.16, 1.12, '#6a4334', .12, 5); s.sash(.04, 1.12, 3.16, 2.70, [1, 1, 1], W_, .06, 'dark')
    if kind == 4: s.rect(.0, .16, 3.2, 1.14, '#b7b3a8', 3, .9, tex=.16); s.rect(0, 1.14, 3.2, 1.19, '#8f8c84', 6, .8); s.sash(.04, 1.19, 3.16, 2.70, [1, 1.4, 1.4, 1], W_, .06, 'dark'); s.mask((XM < 1.05) * (YM > 1.27) * (YM < 2.62) * (XM > .13) * .8, '#a8a69c', None, .5)
    if kind == 5: s.rect(0, .16, 3.2, 2.72, '#77746e', -14, .9, tex=.08); s.sash(.75, .22, 1.45, 2.25, [1], W_, .07, 'tulle'); s.sash(1.45, .98, 2.55, 2.25, [1, 1], W_, .06, 'drapes'); s.c[s.box(0, 2.2, 3.2, 2.72)] *= .6; s.c[s.box(0, 1.7, 3.2, 2.2)] *= .8; s.rect(.0, .16, 3.2, 1.10, '#c3bfb5', 4, .9, tex=.14); s.rect(0, 1.10, 3.2, 1.16, '#6d6b66', 6, .8)


def build():
    L = [None] * 64
    def put(name, i, f):
        s = Cell(OPEN[name][0] * 10 + i); f(s); L[OPEN[name][0] + i] = s.done()
    L[0] = Cell().done(); W = window
    put('win', 0, lambda s: W(s, .58, .80, 2.62, 2.25, [1, 1.1, 1], W_, 'tulle')); put('win', 1, lambda s: W(s, .85, .80, 2.35, 2.25, [1, 1], W_, 'drapes')); put('win', 2, lambda s: W(s, .80, .80, 2.40, 2.25, [1, 1.7], O_, 'tulle', .40, tex=.16))
    put('win', 3, lambda s: W(s, .85, .80, 2.35, 2.25, [1, 1.3], W_, 'dark')); put('win', 4, lambda s: W(s, .58, .80, 2.62, 2.25, [1, 1.6, 1], '#8a6a4c', 'drapes', tex=.14)); put('win', 5, lambda s: W(s, .85, .80, 2.35, 2.25, [1, 1], W_, 'vert')); put('win', 6, lambda s: W(s, .58, .80, 2.62, 2.25, [1, 1.1, 1], B_, 'tulle'))
    def balc(s, c, room, tex=.03): s.sash(.72, .06, 1.46, 2.25, [1], c, .08, room, tex=tex); s.rect(.80, .12, 1.38, .82, c, -2, .5, tex=tex); s.sash(1.46, .85, 2.62, 2.25, [1, 1], c, .065, room, tex=tex); s.rect(1.46, .79, 2.68, .85, '#b9bcbc', 5, .4)
    put('balc', 0, lambda s: balc(s, W_, 'tulle')); put('balc', 1, lambda s: balc(s, O_, 'drapes', .14)); put('balc', 2, lambda s: balc(s, W_, 'dark')); put('balc', 3, lambda s: balc(s, '#8a6a4c', 'tulle', .12))
    put('stair', 0, lambda s: W(s, 1.0, .75, 2.2, 2.05, [1, 1], O_, 'dark', .4, tex=.14))
    def blocks(s): s.rect(1.05, .1, 2.15, 2.7, '#7e8f92', -3, .25, .6, tex=.2); [s.rect(1.05, v - .012, 2.15, v + .012, '#c9c6bd', 1, .8) for v in np.arange(.1, 2.75, .2)]; [s.rect(u - .012, .1, u + .012, 2.7, '#c9c6bd', 1, .8) for u in np.arange(1.05, 2.2, .183)]
    put('stair', 1, blocks); put('vent', 0, lambda s: (s.rect(1.25, .9, 1.95, 1.75, '#4b4844', -8, .9, tex=.1), [s.rect(1.25, v, 1.95, v + .05, '#77736c', -2, .7) for v in np.arange(.98, 1.7, .16)])); put('vent', 1, lambda s: (s.reveal(1.0, .6, 2.2, 1.9, sill=None), s.sash(1.0, .6, 2.2, 1.9, [1, 1], O_, .08, 'dark', tex=.2)))
    for i in range(6): put('loggia', i, lambda s, i=i: loggia(s, i))
    def door(s, c, c2): s.rect(.0, .0, 3.2, .0001, c); s.rect(.95, 0, 2.25, 2.28, '#5b5852', -5, .8, tex=.1); s.rect(1.0, 0, 2.2, 2.2, c, -2, .5, tex=.06); s.rect(1.08, .1, 2.12, 2.1, c2, 0, .5, tex=.05); s.rect(1.62, 1.35, 2.02, 1.9, '#20262b', -3, .1, .9); s.rect(1.14, .95, 1.19, 1.25, '#c7c7c3', 9, .3); s.rect(.66, 1.25, .82, 1.55, '#3c4043', 6, .4); s.rect(2.42, 1.15, 2.98, 1.85, '#e8e6df', 3, .7, tex=.04); [s.rect(2.47 + .26 * (k % 2), 1.2 + .2 * (k // 2), 2.69 + .26 * (k % 2), 1.36 + .2 * (k // 2), ['#c9c0a4', '#b8c4cc', '#d3b9b0', '#c3ccb4', '#d9d3be', '#b4b9c6'][k], 4, .8, tex=.3) for k in range(6)]; s.rect(1.45, 2.38, 1.75, 2.5, '#e9e4d2', 8, .4, 1.)
    put('door', 0, lambda s: door(s, '#51382b', '#5e4131')); put('door', 1, lambda s: door(s, '#4b5458', '#58636a'))
    def shop(s, c, room, posters): s.rect(.0, .0, 3.2, .35, '#6d6a64', 2, .8, tex=.12); s.sash(.06, .35, 3.14, 2.62, [1, 1], c, .07, room, .5 if posters else 0); [s.rect(x, .5, x + .62, 1.35, k, -6, .5, .7, a=.95, tex=.18) for x, k in (((.25, '#c4452f'), (.98, '#d8b03a'), (1.85, '#3f7f53'), (2.4, '#d9d4c4')) if posters else ())]
    put('shop', 0, lambda s: shop(s, W_, 'shop', False)); put('shop', 1, lambda s: shop(s, W_, 'shop', True)); put('shop', 2, lambda s: shop(s, '#454a4e', 'shop', False)); put('shop', 3, lambda s: shop(s, '#6b4a32', 'blinds', False))
    put('shopdoor', 0, lambda s: (s.rect(0, 0, 3.2, .06, '#6d6a64', 1, .8), s.sash(.06, .06, 3.14, 2.62, [1, 1.05, 1.05, 1], W_, .07, 'shop', .45), s.rect(1.42, .95, 1.47, 1.5, '#9a9c9c', 9, .3), s.rect(1.73, .95, 1.78, 1.5, '#9a9c9c', 9, .3)))
    put('school', 0, lambda s: W(s, .35, .78, 2.85, 2.42, [1, 1, 1], W_, 'dark', .5)); put('school', 1, lambda s: W(s, .35, .78, 2.85, 2.42, [1, 1, 1], W_, 'blinds', .5)); put('school', 2, lambda s: W(s, .35, .78, 2.85, 2.42, [1, 1.4, 1], O_, 'tulle', .55, tex=.12))
    def ind(s, k): s.rect(.12, .7, 3.08, 2.5, '#5d5a55', -2, .8); g = s.rng; [(s.glass(.16 + i * .49, .74 + j * .435, .16 + i * .49 + .45, .74 + j * .435 + .395, 'dark'), s.rect(.16 + i * .49, .74 + j * .435, .16 + i * .49 + .45, .74 + j * .435 + .395, ['#8f9a94', '#6d7a78', '#39403f', '#a9a592'][g.integers(4)], None, .5, .3, a=.55 if g.random() < k else .25)) for i in range(6) for j in range(4)]
    put('ind', 0, lambda s: ind(s, .4)); put('ind', 1, lambda s: ind(s, .8))
    put('carved', 0, lambda s: carved(s, '#4f7fae', '#f0f0ea', '#f0efe8')); put('carved', 1, lambda s: carved(s, '#5b8a5c', '#efeee6', '#f0efe8', 'drapes', 1)); put('carved', 2, lambda s: carved(s, '#f0eee6', '#5f8fb4', '#f0efe8', 'tulle', 0)); put('carved', 3, lambda s: carved(s, '#7a5334', '#d9c39a', '#e9e5da', 'drapes', 2))
    def house(s, x0, x1, parts, c, tr, room): s.rect(x0 - .11, .74, x1 + .11, 2.21, tr, 5, .6, tex=.04); s.sash(x0, .85, x1, 2.10, parts, c, .065, room); s.rect(x0 - .13, .70, x1 + .13, .78, '#c9cbca', 8, .4)
    put('house', 0, lambda s: house(s, .9, 2.3, [1, 1], W_, '#efeee8', 'tulle')); put('house', 1, lambda s: house(s, .7, 2.5, [1, 1.2, 1], W_, '#6b4a32', 'drapes')); put('house', 2, lambda s: house(s, .95, 2.25, [1, 1.4], B_, '#d9d3c4', 'tulle'))
    def hdoor(s, c, c2): s.rect(1.05, 0, 2.15, 2.2, '#e4e0d6', 5, .7, tex=.06); s.rect(1.15, 0, 2.05, 2.1, c, 0, .55, tex=.08); [s.rect(1.25, a, 1.95, b, c2, -3, .55, tex=.08) for a, b in ((.15, .85), (1.0, 1.95))]; s.rect(1.2, .9, 1.26, 1.12, '#c7c7c3', 8, .3); s.rect(1.0, -.0, 2.2, .06, '#8d8a83', 9, .9)
    put('housedoor', 0, lambda s: hdoor(s, '#6a4a33', '#5b3f2b')); put('housedoor', 1, lambda s: hdoor(s, '#4d5a55', '#56655f'))
    def gate(s, c, k):
        s.rect(.2, 0, 3.0, 2.45, '#4a4845', -3, .8, tex=.1); s.rect(.27, .02, 2.93, 2.38, c, 2, .55, tex=.10); s.rect(1.585, .02, 1.615, 2.38, '#2f2e2c', -4, .8)
        for a, b in ((.27, 1.585), (1.615, 2.93)): s.frame(a, .02, b, 2.38, .07, C_(c) * .88, 7, .5, .08); s.rect(a, 1.16, b, 1.24, C_(c) * .88, 7, .5, tex=.08)
        s.rect(.62, .12, 1.32, 1.95, C_(c) * 1.05, 4, .5, tex=.1) if k else None; s.rect(1.66, 1.0, 1.74, 1.18, '#8c8b88', 9, .4); m = smooth(.62, .86, spectral(R, 1.9, 2, 90, 60 + k, ax=2)) * smooth(1.1, 0, YM) + .5 * smooth(.8, .92, st); b = s.box(.27, .02, 2.93, 2.38); s.c[b] = lerp(s.c[b], np.broadcast_to(col('#7a4c30'), s.c[b].shape), (np.clip(m[b], 0, 1) * .8)[..., None])
    put('gate', 0, lambda s: gate(s, '#5f7f6c', 0)); put('gate', 1, lambda s: gate(s, '#7c8387', 1)); put('gate', 2, lambda s: gate(s, '#7d4a38', 0))
    put('attic', 0, lambda s: (s.rect(1.05, .9, 2.15, 2.1, '#efeee6', 5, .7, tex=.05), s.sash(1.13, .98, 2.07, 2.02, [1, 1], W_, .05, 'dark', .0)))
    def arch(s, c, room):
        x0, x1, y0, y1 = 1.0, 2.2, .72, 1.95; rr = (x1 - x0) / 2; d = np.hypot(XM - 1.6, YM - y1); s.mask(((YM >= y1) & (d < rr + .16)).astype(np.float32), c, 6, .85); s.rect(x0 - .16, y0 - .05, x1 + .16, y1, c, 6, .85, tex=.04); s.rect(1.5, y1 + rr - .02, 1.7, y1 + rr + .24, c, 11, .85); g = Cell(77); g.glass(x0, y0, x1, y1 + rr, room); m = (((YM >= y1) & (d < rr)) | ((YM < y1) & (XM > x0) & (XM < x1) & (YM > y0))).astype(np.float32); s.mask(m, g.c, -8, .08, g.e)
        ed = np.where(YM >= y1, rr - d, np.minimum(XM - x0, x1 - XM)); s.mask(m * smooth(.07, .06, ed), W_, -3, .5); s.mask(m * ((np.abs(XM - 1.6) < .035) | (np.abs(YM - y1) < .03) | (YM < y0 + .06)), W_, -3, .5); s.rect(x0 - .2, y0 - .12, x1 + .2, y0 - .03, c, 9, .8)
    put('arch', 0, lambda s: arch(s, '#efe9da', 'tulle')); put('arch', 1, lambda s: arch(s, '#efe9da', 'dark'))
    def warm(s, room, c, tr, tex): s.rect(.80, .62, 2.40, 2.42, '#f0ebdd', 5, .85, tex=.04); s.rect(.70, 2.42, 2.50, 2.52, '#f0ebdd', 10, .85); s.rect(.72, .54, 2.48, .64, '#e2dccd', 9, .85); s.sash(.93, .74, 2.27, 2.30, [1, 1.2] if tr else [1, 1], c, .065, room, tr, tex=tex)
    put('warm', 0, lambda s: warm(s, 'tulle', W_, 0, .03)); put('warm', 1, lambda s: warm(s, 'drapes', O_, .42, .14))
    put('glass', 0, lambda s: s.sash(0, 0, 3.2, 2.8, [1, 1], '#5a6166', .03, 'dark', 1.4, .025))
    put('balcopen', 0, lambda s: (s.rect(0, 0, 3.2, 2.8, '#c9c6bd', 0, .85, tex=.14), [s.rect(x - .02, 0, x + .02, 2.8, '#9b988f', 4, .8) for x in (.8, 1.6, 2.4)])); put('balcopen', 1, lambda s: ribs(s, 0, 0, 3.2, 2.8, '#ebe9e3', .16, 5)); put('balcopen', 2, lambda s: s.rect(0, 0, 3.2, 2.8, '#a9b8a9', 0, .8, tex=.18))
    def rnd(s): d = np.hypot(XM - 1.6, YM - 1.4); s.mask(smooth(.86, .85, d), '#efe9da', 6, .85); g = Cell(78); g.glass(.8, .6, 2.4, 2.2, 'dark'); m = smooth(.70, .69, d); s.mask(m, g.c, -8, .08, g.e); s.mask(m * ((np.abs(XM - 1.6) < .035) | (np.abs(YM - 1.4) < .035)), W_, -3, .5)
    put('round', 0, rnd)
    def sleeper(s):
        for k in range(4): y = (k + .5) * .7; s.rect(.10, y - .15, 3.10, y + .15, '#6e6459' if k % 2 else '#7d746a', 6, .9, tex=.30); [s.rect(x - .11, y - .13, x + .11, y + .13, '#5a4436', 10, .7, tex=.2) for x in (.655, 2.545)]
        s.a *= .96
    put('sleeper', 0, sleeper); put('awning', 0, lambda s: [s.rect(x, 0, x + .4, 2.8, c, 0, .8, tex=.05) for x, c in zip(np.arange(0, 3.2, .4), ['#b23a30', '#ece8de'] * 4)])
    def wide(s, c): ribs(s, .15, 0, 3.05, 2.55, c, .16, 6); s.frame(.10, 0, 3.10, 2.62, .08, '#53534f', 6, .6); s.rect(1.58, 0, 1.62, 2.55, '#2f2e2c', -4, .8); s.rect(.7, .05, 1.35, 1.9, C_(c) * .93, 4, .5, tex=.06)
    put('gatewide', 0, lambda s: wide(s, '#6f7f86')); put('gatewide', 1, lambda s: wide(s, '#7d5a48'))
    put('board', 0, lambda s: (s.rect(0, 0, 3.2, 2.8, '#f0eee6', 0, .5, .8), s.frame(0, 0, 3.2, 2.8, .1, '#8b8e8f', 5, .4))); put('board', 1, lambda s: (s.rect(0, 0, 3.2, 2.8, '#ffffff', 0, .45, .9)))
    put('balcdoor', 0, lambda s: s.sash(1.2, .06, 2.0, 2.25, [1], W_, .08, 'tulle')); put('hatch', 0, lambda s: (s.rect(1.0, .6, 2.2, 2.2, '#8b8e8c', 6, .5, tex=.1), s.frame(1.0, .6, 2.2, 2.2, .08, '#6a6d6b', 9, .5)))
    return [l if l is not None else Cell().done() for l in L]


if __name__ == '__main__':
    out = sys.argv[1]; L = build(); sheet(L, 8, out + '/open_a.webp', out + '/open_n.webp'); a = Image.open(out + '/open_a.webp'); bg = Image.new('RGBA', a.size, (196, 190, 178, 255)); bg.alpha_composite(a); bg.convert('RGB').resize((1900, 1900)).save(os.environ.get('NK_WORK', '/tmp') + '/tex/prev_open.jpg', quality=88); print('openings', len(L))
