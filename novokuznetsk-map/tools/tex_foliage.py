"""Foliage atlas 4 x 4 cells of 512 px: leaf clusters, conifer branches, grass tufts, bark. Painted leaf by leaf."""
import os, sys
from PIL import ImageDraw
from texkit import *

C = 512; Q = 2                                                  # painted at twice the size


def leaf(d, x, y, a, l, w, c, kind):
    """one leaf with a lighter half and a midrib"""
    u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); p = np.array([x, y])
    if kind == 'oval': t = np.linspace(0, 1, 7); w_ = np.sin(t * np.pi) ** .8 * w
    elif kind == 'heart': t = np.linspace(0, 1, 7); w_ = np.array([0, .75, 1, .85, .55, .22, 0]) * w
    else: t = np.linspace(0, 1, 7); w_ = np.array([0, .55, .9, .8, .62, .3, 0]) * w
    L = [tuple(p + u * l * a_ + v * b_) for a_, b_ in zip(t, w_)]; R = [tuple(p + u * l * a_ - v * b_) for a_, b_ in zip(t, w_)]; f = lambda k: tuple(int(np.clip(q * k, 0, 255)) for q in c) + (255,)
    d.polygon(L + R[::-1], fill=f(.92)); d.polygon(L + [tuple(p + u * l * a_) for a_ in t[::-1]], fill=f(1.12)); d.line([tuple(p), tuple(p + u * l)], fill=f(.72), width=2)


def cluster(seed, cols, n, l, w, kind, droop=0., twig='#6b5a44'):
    """a round spray of leaves on forked twigs; leaves deeper inside are darker"""
    r = np.random.default_rng(seed); S = C * Q; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); tw = tuple(int(v * 255) for v in col(twig)) + (255,); tips = []
    for k in range(13):
        a = k / 13 * 2 * np.pi + r.uniform(-.2, .2); p = np.array([S / 2, S / 2 * 1.0]); m = r.uniform(.55, .92) * S * .43
        for j in range(5):
            q = p + np.array([np.cos(a), np.sin(a) + droop * .5]) * m / 5; a += r.uniform(-.3, .3); d.line([tuple(p), tuple(q)], fill=tw, width=max(2, 8 - j)); p = q; tips.append((q, a))
            b = a + r.choice((-1, 1)) * r.uniform(.5, 1.0); e = q + np.array([np.cos(b), np.sin(b) + droop * .6]) * m * .28; d.line([tuple(q), tuple(e)], fill=tw, width=3); tips.append((e, b))
    order = [(tips[r.integers(len(tips))], r.random()) for _ in range(n)]
    for i, ((p, a), z) in enumerate(sorted(order, key=lambda t: t[1])):
        c = np.array(col(cols[r.integers(len(cols))])) * 255 * (.50 + .55 * i / n) * r.uniform(.88, 1.12); q = p + r.normal(0, S * .030, 2); b = a + r.normal(0, .8); b = np.arctan2(np.sin(b) + droop, np.cos(b)); s = r.uniform(.75, 1.2); leaf(d, *q, b, l * Q * s, w * Q * s, c, kind)
    return im.resize((C, C), Image.LANCZOS)


def conifer(seed, cols, pine):
    """flat branch with needles, stem along the vertical axis from the bottom"""
    r = np.random.default_rng(seed); S = C * Q; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); segs = []
    def br(p, a, L, dep):
        n = max(3, int(L / (38 if dep == 0 else 26)))
        for i in range(n):
            q = p + np.array([np.cos(a), -np.sin(a)]) * L / n; segs.append((p, q, dep)); f = i / n
            if dep < 2 and i > 0: [br(q, a + s * r.uniform(.65, .95), L * (.46 - .34 * f) * (1. if dep == 0 else .62), dep + 1) for s in (-1, 1)]
            p = q; a += r.uniform(-.05, .05)
    br(np.array([S / 2, S * .985]), np.pi / 2, S * .80, 0)
    for p, q, dep in segs: d.line([tuple(p), tuple(q)], fill=(84, 64, 46, 255), width=[9, 5, 3][dep])
    for k in range(2):
        for p, q, dep in segs:
            v = q - p; a = np.arctan2(v[1], v[0]); m = int(np.hypot(*v) / (5.2 if not pine else 6.5))
            for j in range(m):
                o = p + v * r.random(); s = r.choice((-1, 1)); b = a + s * r.uniform(.5, 1.1); l = (r.uniform(15, 26) if not pine else r.uniform(34, 56)); c = np.array(col(cols[r.integers(len(cols))])) * 255 * (.62 + .45 * k) * r.uniform(.85, 1.15); d.line([tuple(o), (o[0] + np.cos(b) * l, o[1] + np.sin(b) * l)], fill=tuple(int(np.clip(t, 0, 255)) for t in c) + (255,), width=3)
    return im.resize((C, C), Image.LANCZOS)


def tuft(seed, cols, n=260, flowers=()):
    """grass tuft standing on the lower edge"""
    r = np.random.default_rng(seed); S = C * Q; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(n):
        x = S * (.5 + r.normal(0, .15)); h = S * r.uniform(.3, .95) * (1 - abs(x / S - .5) * 1.1); a = (x / S - .5) * 1.6 + r.normal(0, .22); c = np.array(col(cols[r.integers(len(cols))])) * 255 * (.55 + .55 * i / n); w = r.uniform(4, 9); t = np.linspace(0, 1, 6); px, py = x + np.sin(a) * h * t ** 1.4, S - np.cos(a * .8) * h * t; ww = w * (1 - t); f = tuple(int(np.clip(v, 0, 255)) for v in c) + (255,); d.polygon([(u - k, v) for u, v, k in zip(px, py, ww)] + [(u + k, v) for u, v, k in zip(px[::-1], py[::-1], ww[::-1])], fill=f)
        if flowers and r.random() < .12: k = tuple(int(v * 255) for v in col(flowers[r.integers(len(flowers))])) + (255,); d.ellipse([px[-1] - 11, py[-1] - 11, px[-1] + 11, py[-1] + 11], fill=k)
    return im.resize((C, C), Image.LANCZOS)


def bark(seed, kind):
    n = C; v = spectral(n, 1.7, 2, 160, seed, ax=3.2); b = spectral(n, 2.0, 1, 30, seed + 1)
    if kind == 'birch':
        rgb = ramp(b * .6 + v * .4, (0, '#c9c4ba'), (1, '#efece4')); m = smooth(.80, .88, spectral(n, 1.7, 3, 70, seed + 2, ax=1 / 4.0)) + smooth(.90, .95, spectral(n, 2.0, 2, 24, seed + 3)); rgb = lerp(rgb, col('#2f2b27'), np.clip(m, 0, 1)[..., None] * .92)
    elif kind == 'pine': d, i = worley(n, 170, seed + 4); e = smooth(1, 9, d[..., 1] - d[..., 0]); rgb = ramp(v, (0, '#6b4632'), (1, '#b07a52')) * (.45 + .6 * e)[..., None]
    else: g = np.abs(v - .5) * 2; rgb = ramp(g, (0, '#3a332b'), (.4, '#6a6054'), (1, '#8d8375')) * (.85 + .25 * b)[..., None]
    a = np.dstack([np.clip(rgb, 0, 1), np.ones((n, n))]); return Image.fromarray((a * 255).astype(np.uint8), 'RGBA')


def build():
    B = [cluster(1, ['#6f8a3c', '#7d9a45', '#5f7a33', '#88a24e'], 620, 38, 13, 'oval', .55), cluster(2, ['#5a7a34', '#4c6a2c', '#6b8b40', '#7a964c'], 480, 46, 19, 'heart', .25), cluster(3, ['#58752f', '#4a6428', '#688538', '#748f41'], 560, 44, 14, 'lobe', .2), cluster(4, ['#4f6e30', '#5f7f3a', '#456027', '#6f8c45'], 640, 32, 13, 'oval', .1),
         conifer(5, ['#4d6a3a', '#5d7a42', '#3f5a30', '#6c8650'], True), conifer(6, ['#2f4a30', '#3a5638', '#26402a', '#456243'], False), cluster(7, ['#5d7b38', '#4b6a2f', '#6d8b45'], 700, 28, 13, 'heart', 0), cluster(8, ['#8f8a4c', '#7b7f42', '#a39552'], 240, 34, 11, 'oval', .3),
         bark(20, 'birch'), bark(30, 'plain'), bark(40, 'pine'), tuft(9, ['#6f8a3f', '#5d7834', '#86994f', '#a19c62']), tuft(10, ['#66803a', '#7f8f4a', '#9d9a5e', '#b3a76c'], 200, ('#e8e4d4', '#d9c24a', '#b7a6cc')), tuft(11, ['#8d8850', '#a59a62', '#75803f', '#b8ab78'], 170), cluster(12, ['#a8b25c', '#c0b45a', '#8ea04c'], 520, 36, 14, 'oval', .3), bark(50, 'plain')]
    return B


if __name__ == '__main__':
    out = sys.argv[1]; B = build(); im = np.zeros((4 * C, 4 * C, 4), np.uint8)
    for i, b in enumerate(B):
        a = np.asarray(b).copy(); k = a[..., 3] < 8                 # bleed leaf colour into the holes
        if k.any(): idx = ni.distance_transform_edt(k, return_distances=False, return_indices=True); q = a[idx[0], idx[1]]; q[..., 3] = a[..., 3]; a = q
        im[(i // 4) * C:(i // 4 + 1) * C, (i % 4) * C:(i % 4 + 1) * C] = a
    save(im, out + '/foliage.webp', hq=False); bg = Image.new('RGBA', (4 * C, 4 * C), (150, 170, 190, 255)); bg.alpha_composite(Image.fromarray(im)); bg.convert('RGB').resize((1200, 1200)).save(os.environ.get('NK_WORK', '/tmp') + '/tex/prev_foliage.jpg'); print('foliage')
