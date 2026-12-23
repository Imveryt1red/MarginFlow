"""Signal lenses: red, yellow, green discs of diodes, standing and walking figures. 5 cells of 256 px."""
import os, sys
from texkit import *
N = 256; Y, X = np.mgrid[:N, :N].astype(np.float32); u, v = (X + .5) / N - .5, .5 - (Y + .5) / N


def seg(ax, ay, bx, by, w): t = np.clip(((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2 + 1e-9), 0, 1); return np.hypot(u - ax - t * (bx - ax), v - ay - t * (by - ay)) < w


def man(walk):
    global u, v
    u0, v0 = u, v; u, v = u * .80, v * .80
    m = figure(walk); u, v = u0, v0; return m


def figure(walk):
    m = np.hypot(u, v - .29) < .062
    if not walk: L = [((0, .19), (0, -.02), .062), ((-.03, -.02), (-.035, -.33), .036), ((.03, -.02), (.035, -.33), .036), ((-.085, .17), (-.10, -.06), .024), ((.085, .17), (.10, -.06), .024)]
    else: L = [((0, .19), (-.01, -.02), .058), ((-.01, -.02), (.09, -.15), .036), ((.09, -.15), (.07, -.33), .032), ((-.01, -.02), (-.07, -.17), .036), ((-.07, -.17), (-.17, -.31), .032), ((.03, .17), (.13, .04), .024), ((.13, .04), (.20, .06), .022), ((-.03, .17), (-.11, .05), .024), ((-.11, .05), (-.08, -.05), .022)]
    for a, b, w in L: m |= seg(*a, *b, w)
    return m


def build():
    g = 15; a, b = (X * g / N) % 1 - .5, ((Y * g / N) + .5 * (np.floor(X * g / N) % 2)) % 1 - .5; d = smooth(.46, .22, np.hypot(a, b)); disc = np.hypot(u, v) < .47; out = []
    for c, m in (((255, 44, 30), disc), ((255, 176, 24), disc), ((40, 236, 130), disc), ((255, 44, 30), man(False)), ((40, 236, 130), man(True))): k = (d * .75 + .25) * m; out.append(np.dstack([np.array(c, np.float32) * k[..., None], np.full((N, N), 255.)]).astype(np.uint8))
    return np.concatenate(out, 1)


if __name__ == '__main__': im = build(); save(im, sys.argv[1] + '/lens.webp', hq=False); Image.fromarray(im).convert('RGB').save(os.environ['NK_WORK'] + '/tex/prev_lens.png'); print('lens', im.shape)
