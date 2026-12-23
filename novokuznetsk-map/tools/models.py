"""Own models that are instanced over the map: trees, lamps, poles, road signs, stops, benches, playgrounds, parked cars."""
import os, random, sys, pickle
from meshkit import *

GREY, STEEL, WHITE, BLACK, CONC, WOOD, GREEN, BLUE = (150, 153, 155), (120, 126, 128), (236, 235, 230), (40, 42, 44), (212, 208, 200), (196, 180, 160), (74, 120, 92), (66, 104, 156)
MET, PAINT, CON, BOARD, PLK, COR, GLASS = (MAT[k] for k in ('metal', 'plainpaint', 'concrete', 'boards', 'wood', 'corrugated', 'glassy'))
CELL = dict(birch=0, poplar=1, maple=2, apple=3, pine=4, spruce=5, shrub=6, dry=7, bark_birch=8, bark=9, bark_pine=10, tuft=11, flower=12, straw=13, young=14)


def cell(k, u, v, m=.012):
    """atlas coordinates: u to the right, v up inside the cell"""
    i = CELL[k]; u, v = np.asarray(u, float), np.asarray(v, float); return np.stack([(i % 4 + m + u * (1 - 2 * m)) / 4, (i // 4 + 1 - m - v * (1 - 2 * m)) / 4], -1)


def trunk(M, pts, r, k, sides=6, a0=0., a1=.3):
    P = np.asarray(pts, float); n = len(P); r = np.broadcast_to(np.asarray(r, float), n); T = np.gradient(P, axis=0) if n > 2 else np.repeat((P[1] - P[0])[None], 2, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); A = np.cross(T, [0.31, .95, .02]); A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(T, A)
    for i in range(n - 1):
        for j in range(sides):
            a, b = j / sides * 2 * np.pi, (j + 1) / sides * 2 * np.pi; N = lambda q, t: A[q] * np.cos(t) + B[q] * np.sin(t); Q = [P[i] + N(i, a) * r[i], P[i] + N(i, b) * r[i], P[i + 1] + N(i + 1, b) * r[i + 1], P[i + 1] + N(i + 1, a) * r[i + 1]]; nn = np.array([N(i, a), N(i, b), N(i + 1, b), N(i + 1, a)])
            f = np.cross(Q[1] - Q[0], Q[3] - Q[0]) @ (nn[0] + nn[1]) > 0; s = lambda q: 20 + 235 * (a0 + (a1 - a0) * q / (n - 1)) * .5; col = np.array([[215, 215, 215, s(i)], [215, 215, 215, s(i)], [215, 215, 215, s(i + 1)], [215, 215, 215, s(i + 1)]]); uv = cell(k, [j / sides, (j + 1) / sides, (j + 1) / sides, j / sides], [i % 2, i % 2, 1 - i % 2, 1 - i % 2])
            o = [0, 1, 2, 3] if f else [1, 0, 3, 2]; M.add(np.array(Q)[o], nn[o], col[o], uv[o])


def card(M, c, u, v, k, n, col, sway, base=False):
    """leaf card; u, v half vectors; with base=True c is the middle of the lower edge and v the full height"""
    Q = [c - u - v, c + u - v, c + u + v, c - u + v] if not base else [c - u, c + u, c + u + v, c - u + v]; M.add(Q, n, (*[int(255 * t) for t in np.broadcast_to(col, 3)], sway), cell(k, [0, 1, 1, 0], [0, 0, 1, 1]))


def broadleaf(seed, H, leaf, bark, prof, cards, size, r0, lean=.03, forks=6, first=.25, droop=0.):
    """prof: [(height fraction, crown radius)]"""
    r = np.random.default_rng(seed); M = Mesh(); hs, rs = np.array(prof).T; hs = hs * H; t = np.linspace(0, .93, 6); P = np.c_[np.cumsum(r.normal(0, lean, 6)) * H * .12, np.cumsum(r.normal(0, lean, 6)) * H * .12, t * H]; P[0, :2] = 0; trunk(M, P, r0 * (1 - t * .86), bark, 6); ax = lambda z: np.array([np.interp(z, P[:, 2], P[:, 0]), np.interp(z, P[:, 2], P[:, 1])]); cen = np.r_[ax(H * .6), (hs[0] + hs[-1]) / 2]
    for i in range(forks):
        z = H * (first + (.72 - first) * i / forks); a = i * 2.4 + r.uniform(-.3, .3); zt = min(z + H * r.uniform(.12, .22), H * .95); R = np.interp(zt, hs, rs) * .72; b = np.r_[ax(z), z]; e = np.r_[ax(zt) + R * np.array([np.cos(a), np.sin(a)]), zt]; trunk(M, [b, (b + e) / 2 + [0, 0, H * .015], e], [r0 * .42 * (1 - z / H), r0 * .28 * (1 - z / H), .02], bark, 4, .2, .7)
    for i in range(cards):
        z = r.choice(hs) if False else hs[0] + (hs[-1] - hs[0]) * r.beta(1.25, 1.15); R = np.interp(z, hs, rs); a = r.uniform(0, 2 * np.pi); q = r.uniform(.35, 1.) ** .6; p = np.r_[ax(z) + R * q * np.array([np.cos(a), np.sin(a)]) * .86, z]; o = p - cen; o[2] *= .8; o /= np.linalg.norm(o) + 1e-6; f = o + r.normal(0, .55, 3); f /= np.linalg.norm(f); up = np.array([0, 0, 1.]); u = np.cross(up, f); u /= np.linalg.norm(u) + 1e-6; v = np.cross(f, u); b = r.uniform(-.5, .5) if droop else r.uniform(0, 6.28); u, v = u * np.cos(b) + v * np.sin(b), v * np.cos(b) - u * np.sin(b); s = size * r.uniform(.8, 1.25) / 2
        nn = o * .8 + up * .45; nn /= np.linalg.norm(nn); shade = (.60 + .40 * q) * (.80 + .22 * (z - hs[0]) / (hs[-1] - hs[0])) * r.uniform(.92, 1.06); card(M, p, u * s, v * s, leaf, nn, min(shade, 1), 90 + 165 * q * .6)
    return M


def conif(seed, H, leaf, bark, base, R, tiers, per, r0, tilt, top=.98, wide=.55, pine=False):
    r = np.random.default_rng(seed); M = Mesh(); t = np.linspace(0, 1, 6); P = np.c_[np.zeros((6, 2)), t * H]; trunk(M, P, r0 * (1 - t * .93), bark, 6)
    for i in range(tiers):
        f = i / (tiers - 1); z = H * (base + (top - base) * f); L = R * ((1 - f) ** .85 * .94 + .06) if not pine else R * np.sin(np.pi * (.18 + .80 * f)) ** .7; n = max(3, int(round(per * (1 - f * .55))))
        for j in range(n):
            a = j / n * 2 * np.pi + i * 1.3 + r.uniform(-.2, .2); l = L * r.uniform(.85, 1.12); el = tilt + (.75 * f if not pine else .35 * f) + r.uniform(-.1, .1); d = np.array([np.cos(a) * np.cos(el), np.sin(a) * np.cos(el), np.sin(el)]); u = np.array([-np.sin(a), np.cos(a), 0]); nn = np.cross(d, u); nn = nn if nn[2] > 0 else -nn; nn = nn * .7 + np.array([np.cos(a), np.sin(a), .5]) * .6; nn /= np.linalg.norm(nn); s = .72 + .28 * f + r.uniform(-.06, .06)
            roll = r.uniform(-.35, .35); u = u * np.cos(roll) + np.array([0, 0, 1.]) * np.sin(roll); card(M, np.array([0, 0, z]) + d * .02, u * l * wide, d * l, leaf, nn, min(s, 1), 60 + 150 * f, True)
            if not pine and j % 2 == i % 2: card(M, np.array([0, 0, z]) + d * .02, (u * .35 + np.array([0, 0, 1.]) * .9) * l * .34, d * l * .9, leaf, nn, min(s * .9, 1), 60 + 150 * f, True)
    if pine is False: card(M, np.array([0, 0, H * .93]), np.array([.35, 0, 0]), np.array([0, 0, H * .09]), leaf, np.array([.6, 0, .8]), .95, 220, True); card(M, np.array([0, 0, H * .93]), np.array([0, .35, 0]), np.array([0, 0, H * .09]), leaf, np.array([0, .6, .8]), .95, 220, True)
    return M


def shrub(seed, H, leaf, R, n):
    r = np.random.default_rng(seed); M = Mesh()
    for i in range(n):
        a = r.uniform(0, 6.28); q = r.uniform(0, 1) ** .5; z = H * r.uniform(.28, .82) * (1 - .3 * q); p = np.array([np.cos(a) * R * q, np.sin(a) * R * q, z]); o = np.array([np.cos(a) * q, np.sin(a) * q, .7]); o /= np.linalg.norm(o); b = r.uniform(0, 6.28); f = o + r.normal(0, .5, 3); f /= np.linalg.norm(f); u = np.cross([0, 0, 1.], f); u /= np.linalg.norm(u) + 1e-6; v = np.cross(f, u); u, v = u * np.cos(b) + v * np.sin(b), v * np.cos(b) - u * np.sin(b); s = H * r.uniform(.28, .42); card(M, p, u * s, v * s, leaf, o, r.uniform(.7, 1.0) * (.75 + .3 * z / H), 90)
    return M


def trees():
    T = {}
    T['birch'] = (broadleaf(1, 14, 'birch', 'bark_birch', [(.24, .9), (.38, 2.2), (.58, 2.6), (.8, 1.8), (1.0, .4)], 120, 2.3, .17, .035, 7, .28, .4), 14, 2.6); T['poplar'] = (broadleaf(2, 18, 'poplar', 'bark', [(.2, 1.4), (.36, 3.1), (.6, 3.5), (.84, 2.5), (1.0, .7)], 150, 3.0, .30, .02, 8, .2), 18, 3.5)
    T['maple'] = (broadleaf(3, 9, 'maple', 'bark', [(.22, 1.9), (.4, 3.5), (.62, 3.7), (.84, 2.5), (1.0, .8)], 110, 2.6, .19, .06, 7, .16), 9, 3.7); T['apple'] = (broadleaf(4, 4.6, 'apple', 'bark', [(.28, 1.2), (.5, 2.1), (.74, 1.9), (1.0, .7)], 60, 1.7, .11, .07, 5, .2), 4.6, 2.1)
    T['pine'] = (conif(5, 17, 'pine', 'bark_pine', .42, 3.3, 11, 7, .20, .12, .97, .52, True), 17, 3.3); T['spruce'] = (conif(6, 15, 'spruce', 'bark', .06, 3.1, 21, 8, .17, -.34, .95, .60), 15, 3.1); T['shrub'] = (shrub(7, 2.4, 'shrub', 1.2, 22), 2.4, 1.5)
    return T


SPECIES = ['birch', 'poplar', 'maple', 'apple', 'pine', 'spruce', 'shrub']


# ------------------------------------------------------------------ street furniture; local axes: +y looks at the road, x along it
def pole(M, h, r0, r1, col, mat=MET, sides=7, x=0, y=0, z=0): M.tube([(x, y, z - .4), (x, y, z + h)], [r0, r1], col, sides, mat)


def lamp():
    M = Mesh(); pole(M, 8.6, .115, .075, CONC, CON); M.tube([(0, 0, 8.2), (0, .5, 8.75), (0, 1.9, 9.0)], [.04, .036, .034], GREY, 5, MET); M.box((0, 2.15), (0, 1), .68, .24, 8.95, 9.05, GREY, PAINT); M.quad((-.10, 2.45, 8.945), (.10, 2.45, 8.945), (.10, 1.85, 8.945), (-.10, 1.85, 8.945), (255, 236, 200), mat=PAINT, fl=1); return M


def woodpole():
    """concrete-footed timber pole of the private streets with a small lamp and cross-arm"""
    M = Mesh(); M.box((.16, 0), (1, 0), .16, .16, -.4, 1.6, CONC, CON); pole(M, 8.8, .13, .10, WOOD, BOARD); M.box((0, 0), (1, 0), 1.3, .09, 8.2, 8.3, WOOD, BOARD)
    for x in (-.55, -.2, .2, .55): M.tube([(x, 0, 8.3), (x, 0, 8.42)], .035, WHITE, 5, PAINT)
    M.tube([(0, .1, 7.5), (0, .9, 7.8)], .025, GREY, 4, MET); M.box((0, 1.05), (0, 1), .4, .17, 7.75, 7.83, GREY, PAINT); M.quad((-.07, 1.22, 7.745), (.07, 1.22, 7.745), (.07, .88, 7.745), (-.07, .88, 7.745), (255, 236, 200), mat=PAINT, fl=1); return M


def trampole():
    M = Mesh(); pole(M, 8.2, .12, .085, (108, 122, 116), PAINT); M.tube([(0, 0, 6.3), (0, 3.6, 6.3)], .035, STEEL, 5, MET); M.tube([(0, 0, 7.6), (0, 3.3, 6.35)], .012, STEEL, 3, MET); return M


def tower():
    """110 kV lattice tower: concrete feet and a lattice drawn with the wire shader, colour alpha = radius in millimetres"""
    F, M = Mesh(), Mesh(); w = lambda z: 2.6 * (1 - z / 27.) ** 1.15 + .42; lev = [0, 4.5, 8.5, 12, 15, 17.6, 20, 22.4, 24.8, 27]; C = lambda z, i: np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]][i % 4] + [0.]) * w(z) * [1, 1, 0] + [0, 0, z]; bar = lambda a, b, r, c=STEEL, n=3: M.tube([a, b], r, (*c, r * 1000), n)
    for a, b in zip(lev[:-1], lev[1:]):
        for i in range(4): bar(C(a, i), C(b, i), .07); bar(C(a, i), C(b, i + 1), .04); bar(C(a, i + 1), C(b, i), .04); bar(C(b, i), C(b, i + 1), .04)
    for z, l in ((17.6, 3.6), (20.6, 4.6), (23.8, 3.4)):
        for s in (-1, 1): bar((0, 0, z + 1.2), (s * l, 0, z), .05); bar((s * .4, .4, z), (s * l, 0, z), .05); bar((s * .4, -.4, z), (s * l, 0, z), .05); bar((s * l, 0, z), (s * l, 0, z - 1.3), .07, (110, 84, 66), 5)
    for i in range(4): p = C(0, i); F.box(p, (1, 0), .7, .7, -1.2, .35, CONC, CON)
    return F, M


def shelter(col):
    M = Mesh(); W, D, H = 4.6, 1.7, 2.45; y0 = -D / 2
    for x in (-W / 2, 0, W / 2): M.box((x, y0), (1, 0), .07, .07, -.3, H, col, PAINT, faces='fblr')
    for x in (-W / 2, W / 2): M.box((x, D / 2 - .1), (1, 0), .07, .07, -.3, H, col, PAINT, faces='fblr'); M.box((x, -.1), (0, 1), D - .3, .03, .15, 1.9, (214, 218, 216), COR)
    M.box((0, y0), (1, 0), W, .03, .15, 1.0, col, COR); M.box((0, y0), (1, 0), W, .03, 1.0, 2.1, (214, 218, 216), COR); M.box((0, .1), (1, 0), W + .5, D + .6, H, H + .14, col, PAINT, faces='fblrtu')
    for i in range(3): M.box((0, y0 + .22 + .14 * i), (1, 0), W * .8, .11, .43, .47, WOOD, PLK)
    for x in (-1.5, 0, 1.5): M.box((x, y0 + .36), (0, 1), .38, .05, -.1, .43, STEEL, MET)
    return M


def bench():
    M = Mesh()
    for y, z in ((-.18, .44), (-.05, .44), (.08, .44)): M.box((0, y), (1, 0), 1.7, .11, z, z + .04, (188, 150, 112), PLK)
    for z in (.62, .78): M.box((0, -.27), (1, 0), 1.7, .04, z, z + .11, (188, 150, 112), PLK)
    for x in (-.7, .7): M.box((x, -.08), (0, 1), .42, .06, -.1, .44, BLACK, MET); M.box((x, -.29), (1, 0), .06, .05, .3, .9, BLACK, MET)
    M.tube([(1.15, -.1, -.05), (1.15, -.1, .62)], [.15, .19], (96, 122, 108), 8, PAINT); return M


def dump():
    """waste containers on a slab behind a sheet-metal screen"""
    M = Mesh(); M.box((0, 0), (1, 0), 5.6, 2.2, -.3, .1, CONC, CON)
    for a, b in (((-2.8, -1.1), (2.8, -1.1)), ((2.8, -1.1), (2.8, 1.0)), ((-2.8, 1.0), (-2.8, -1.1))): M.wall(a, b, .1, 1.65, (118, 142, 128), mat=COR); M.wall(b, a, .1, 1.65, (118, 142, 128), mat=COR)
    for i, x in enumerate((-1.8, -.4, 1.0)): c = [(74, 116, 84), (70, 100, 140), (74, 116, 84)][i]; M.box((x, -.15), (1, 0), 1.15, .95, .2, 1.15, c, PAINT, faces='fblr'); M.box((x, -.15), (1, 0), 1.22, 1.02, 1.12, 1.2, (60, 74, 66), PAINT, faces='fblrt')
    return M


def playground():
    M = Mesh(); R, Y, B, G = (196, 58, 50), (232, 186, 60), (62, 108, 170), (72, 140, 88)
    for x in (-5.6, -2.8):                                                 # swing
        for s in (-1, 1): M.tube([(x, 3 + s * .75, -.2), (x, 3, 2.2)], .045, B, 5, PAINT)
    M.tube([(-5.6, 3, 2.2), (-2.8, 3, 2.2)], .045, B, 5, PAINT)
    for x in (-4.8, -3.6): [M.tube([(x + d, 3, 2.2), (x + d, 3, .5)], .012, STEEL, 3, MET) for d in (-.2, .2)]; M.box((x, 3), (1, 0), .48, .2, .46, .5, R, PLK)
    M.box((2.4, 2.4), (1, 0), 1.2, 1.2, 1.35, 1.42, WOOD, PLK, faces='fblrtu')                    # slide with a tower
    for x in (1.85, 2.95):
        for y in (1.85, 2.95): M.tube([(x, y, -.2), (x, y, 2.9)], .05, Y, 5, PAINT)
    for s in (-1, 1): M.quad((2.4 - .75 * 1, 2.4 + s * .8, 2.55), (2.4 + .75, 2.4 + s * .8, 2.55), (2.4 + .75, 2.4, 3.3), (2.4 - .75, 2.4, 3.3), R, mat=COR) if s < 0 else M.quad((2.4 + .75, 2.4 + .8, 2.55), (2.4 - .75, 2.4 + .8, 2.55), (2.4 - .75, 2.4, 3.3), (2.4 + .75, 2.4, 3.3), R, mat=COR)
    for s in (-1, 1): M.tube([(3.0, 2.4 + s * .28, 1.6), (5.4, 2.4 + s * .28, .35)], .03, B, 4, PAINT)
    M.quad((3.0, 2.12, 1.42), (5.4, 2.12, .2), (5.4, 2.68, .2), (3.0, 2.68, 1.42), (206, 210, 210), mat=MET); M.quad((3.0, 2.68, 1.40), (5.4, 2.68, .18), (5.4, 2.12, .18), (3.0, 2.12, 1.40), (150, 152, 152), mat=MET)
    for z in (.3, .65, 1.0): M.tube([(1.75, 2.1, z), (1.75, 2.7, z)], .025, STEEL, 4, MET)
    for a, b in (((-1.3, -3.6), (1.3, -3.6)), ((1.3, -3.6), (1.3, -1.0)), ((1.3, -1.0), (-1.3, -1.0)), ((-1.3, -1.0), (-1.3, -3.6))): a, b = np.array(a), np.array(b); m = (a + b) / 2; M.box(m, (b - a) / np.hypot(*(b - a)), 2.7, .16, -.1, .32, G, PLK)
    M.quad((-1.25, -3.5, .18), (1.25, -3.5, .18), (1.25, -1.1, .18), (-1.25, -1.1, .18), (214, 190, 140), mat=PAINT)
    M.tube([(-4.4, -2.4, -.2), (-4.4, -2.4, .9)], .06, R, 6, PAINT); a = np.linspace(0, 2 * np.pi, 9); M.tube([(-4.4 + 1.0 * np.cos(t), -2.4 + 1.0 * np.sin(t), .42) for t in a], .06, Y, 5, PAINT)      # merry-go-round
    for t in a[:4]: M.tube([(-4.4 + np.cos(t), -2.4 + np.sin(t), .42), (-4.4 - np.cos(t), -2.4 - np.sin(t), .42)], .03, B, 4, PAINT)
    for x in (3.6, 4.6, 5.6): M.tube([(x, -3, -.2), (x, -3, 2.0)], .045, G, 5, PAINT); M.tube([(x, -1.8, -.2), (x, -1.8, 2.0)], .045, G, 5, PAINT); M.tube([(x, -3, 2.0), (x, -1.8, 2.0)], .035, Y, 5, PAINT)
    M.tube([(3.6, -3, 2.0), (5.6, -3, 2.0)], .035, Y, 5, PAINT); M.tube([(3.6, -1.8, 2.0), (5.6, -1.8, 2.0)], .035, Y, 5, PAINT); return M


def greenhouse():
    M = Mesh(); a = np.linspace(0, np.pi, 8); R, L = 1.5, 3.0
    for t0, t1 in zip(a[:-1], a[1:]): p = lambda t, y: (R * np.cos(t), y, .1 + 1.9 * np.sin(t) ** .8); M.quad(p(t0, L), p(t0, -L), p(t1, -L), p(t1, L), (206, 222, 226), mat=PAINT) if False else M.quad(p(t0, -L), p(t0, L), p(t1, L), p(t1, -L), (206, 222, 226), mat=MET)
    for s in (-1, 1):
        q = [(R * np.cos(t) * -s, s * L, .1 + 1.9 * np.sin(t) ** .8) for t in a]; M.add(q, (0, s, 0), (198, 214, 218), None, [(k[0], k[2]) for k in q], (MET, 0, 0, 0), [[0, i, i + 1] for i in range(1, 7)])
    return M


def bed(kind):
    """vegetable patch 6 x 5 m, five ridges: potatoes, greens, raised beds in wooden frames; the skirt hides bumps of the lawn"""
    M, F = Mesh(), Mesh(); r = np.random.default_rng(40 + kind); so, lo = [((104, 80, 60), (120, 97, 74)), ((92, 72, 56), (112, 92, 72)), ((78, 62, 50), (128, 112, 88))][kind]; ST = MAT['stucco']
    M.box((0, 0), (1, 0), 6.2, 5.2, -.4, .03, lo, ST, faces='fblrt')
    for i in range(5):
        x = (i - 2) * 1.2
        if kind < 2:
            B, T = [[(x - a, -b, z), (x + a, -b, z), (x + a, b, z), (x - a, b, z)] for a, b, z in ((.48, 2.45, .02), (.28, 2.25, .17))]; M.quad(*T, so, mat=ST)
            for k in range(4): M.quad(B[k], B[(k + 1) % 4], T[(k + 1) % 4], T[k], so, mat=ST)
        else: M.box((x, 0), (1, 0), .95, 4.8, -.3, .25, (150, 122, 92), BOARD, faces='fblr'); M.quad((x - .47, -2.4, .21), (x + .47, -2.4, .21), (x + .47, 2.4, .21), (x - .47, 2.4, .21), so, mat=ST)
        n, w, h, c = [(7, .44, .50, 'shrub'), (5, .50, .26, 'tuft'), (6, .40, .34, ('tuft', 'shrub', 'flower')[i % 3])][kind]
        for y in np.linspace(-2.1, 2.1, n):
            if r.random() < .10: continue
            a = r.uniform(0, np.pi) if kind != 1 else np.pi / 2; k = r.uniform(.8, 1.15); q = np.array([x + r.uniform(-.06, .06), y + r.uniform(-.1, .1), .12 if kind < 2 else .19])
            for t in (a, a + np.pi / 2): card(F, q, np.array([np.cos(t), np.sin(t), 0]) * w * k * (1 if t == a or kind != 1 else .55), np.array([0, 0, h * k]), c, np.array([0, 0, 1.]), r.uniform(.78, 1.), 40, base=True)
    return M, F


def sign(uv, kind, h=2.45, size=.7, second=None, square=True):
    """round pole with a plate; the plate looks along -y, towards the driver who moves along +y"""
    M, S = Mesh(), Mesh(); pole(M, h + size * (.9 if second is None else 1.9), .03, .03, GREY, MET, 5)
    for i, k in enumerate([kind] + ([second] if second else [])):
        u0, v0, u1, v1, _ = uv[('s', k)]; z = h + i * size * 1.03; s = size / 2; S.add([(-s, -.045, z), (s, -.045, z), (s, -.045, z + size), (-s, -.045, z + size)], (0, -1, 0), (255, 255, 255, 60), [[u0, v1], [u1, v1], [u1, v0], [u0, v0]]); S.add([(s, -.04, z), (-s, -.04, z), (-s, -.04, z + size), (s, -.04, z + size)], (0, 1, 0), (120, 122, 124, 0), [[u1, v1], [u0, v1], [u0, v0], [u1, v0]])
    return M, S


# parked cars, side view (y forward, z up): outline of the body from the front bumper over the bonnet to the back, cabin (rear foot, rear top, front top, front foot),
# belt line, roof, half widths of body, belt and roof, wheels (front, rear, radius), side windows in shares of the cabin
CARS = dict(sedan=dict(top=[(2.06, .44), (2.10, .68), (2.00, .81), (1.00, .95), (-1.40, .98), (-2.02, .96), (-2.11, .84), (-2.10, .44)], cab=(-1.62, -1.08, .20, 1.02), belt=.965, roof=1.43, w=(.84, .775, .61), wheel=(1.28, -1.24, .30), win=((.13, .25), (.28, .54), (.57, .84))),
            wagon=dict(top=[(2.00, .44), (2.04, .70), (1.94, .84), (.98, .97), (-1.90, 1.0), (-2.02, .98), (-2.06, .86), (-2.05, .44)], cab=(-2.00, -1.78, .26, 1.02), belt=.985, roof=1.52, w=(.85, .785, .64), wheel=(1.26, -1.26, .30), win=((.06, .30), (.33, .59), (.62, .86))),
            suv=dict(top=[(2.12, .56), (2.17, .88), (2.07, 1.03), (1.16, 1.13), (-2.02, 1.15), (-2.16, 1.13), (-2.21, 1.00), (-2.20, .56)], cab=(-2.13, -1.96, .36, 1.12), belt=1.135, roof=1.74, w=(.91, .845, .71), wheel=(1.34, -1.32, .36), win=((.05, .29), (.32, .60), (.63, .87))),
            van=dict(top=[(2.62, .50), (2.68, .84), (2.58, 1.02), (2.02, 1.20), (-2.60, 1.22), (-2.68, 1.18), (-2.70, 1.04), (-2.70, .50)], cab=(-2.68, -2.64, 1.42, 2.06), belt=1.205, roof=2.20, w=(.98, .955, .86), wheel=(1.62, -1.55, .34), win=((.755, .915),)))


def car(kind, col):
    """parked car, own simple shapes: a side with wheel arches, a skin across it, a painted cabin with the glass set into it; front along +x"""
    import mapbox_earcut as earcut
    k = CARS[kind]; M = Mesh(); (w, wb, wt), (f, r, R), (y0, y1, y2, y3), zb, zt = k['w'], k['wheel'], k['cab'], k['belt'], k['roof']; dark, chrome, glass = (44, 46, 48), (190, 192, 194), (120, 130, 136); low = k['top'][0][1] - .16; arc = lambda c: [(c - (R + .055) * np.cos(t), R - .02 + (R + .055) * np.sin(t)) for t in np.linspace(0, np.pi, 7)]
    P = np.array([(k['top'][-1][0] + .08, low)] + arc(r) + arc(f) + [(k['top'][0][0] - .08, low)] + k['top']); n = len(P); T = earcut.triangulate_float64(P, np.array([n], np.uint32)).reshape(-1, 3); w_ = lambda p: w - .05 * (p[1] < low + .05) - .09 * (abs(p[0]) > abs(k['top'][0][0]) - .02)     # narrower at the bumpers and the sills
    for s in (-1, 1):
        Q = np.array([(s * w_(p), *p) for p in P]); a, b, c = Q[T[:, 0]], Q[T[:, 1]], Q[T[:, 2]]; t = T.copy(); q = np.cross(b - a, c - a)[:, 0] * s < 0; t[q] = t[q][:, ::-1]; M.add(Q, (s, 0, 0), col, None, P, (PAINT, 0, 0, 0), t)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]; d = b - a; nn = np.array([0, d[1], -d[0]]); nn = nn / (np.linalg.norm(nn) + 1e-9); u, v = w_(a), w_(b); M.add([(-u, *a), (u, *a), (v, *b), (-v, *b)], nn, dark if i < 16 else col, None, [(-u, 0), (u, 0), (v, 1), (-v, 1)], (PAINT, 0, 0, 0), None if np.cross([2 * w, 0, 0], [0, *d]) @ nn > 0 else [[0, 2, 1], [0, 3, 2]])
    F, B = [(wb, y3, zb), (-wb, y3, zb), (-wt, y2, zt), (wt, y2, zt)], [(-wb, y0, zb), (wb, y0, zb), (wt, y1, zt), (-wt, y1, zt)]; M.quad(*F, col, mat=PAINT); M.quad(*B, col, mat=PAINT); M.quad((-wt, y1, zt), (wt, y1, zt), (wt, y2, zt), (-wt, y2, zt), col, mat=PAINT)
    def pane(q, u0, u1, v0, v1, o):
        a, b, c, d = map(np.array, q); p = lambda u, v: (a + (b - a) * u) * (1 - v) + (d + (c - d) * u) * v + o; M.quad(p(u0, v0), p(u1, v0), p(u1, v1), p(u0, v1), glass, mat=GLASS)
    flat = lambda s, y, h, z0, z1, c, o=.006: M.quad(*[(s * (w + o), y + e * s * h / 2, z) for e, z in ((-1, z0), (1, z0), (1, z1), (-1, z1))], c, mat=PAINT)
    pane(F, .05, .95, .08, .92, (0, .006, .006)); pane(B, .08, .92, .14 if kind != 'van' else .30, .88, (0, -.006, .006))
    for s in (-1, 1):
        q = [(s * wb, y0, zb), (s * wb, y3, zb), (s * wt, y2, zt), (s * wt, y1, zt)]; q = q if s > 0 else [q[1], q[0], q[3], q[2]]; M.quad(*q, col, mat=PAINT)
        for u0, u1 in k['win']: pane(q, *((u0, u1) if s > 0 else (1 - u1, 1 - u0)), .08, .90, (s * .008, 0, 0))
        doors = [y3 - .12, (y2 + y1) / 2 - .02, y1 + .10] if kind != 'van' else [y3 - .10, y2 - .55, -.25]                          # door gaps, handles, moulding, mirror
        for y in doors: flat(s, y, .016, low + .10, zb - .02, dark)
        for y in doors[1:]: flat(s, y + .17, .16, zb - .16, zb - .125, dark, .012)
        flat(s, (f + r) / 2, f - r - 2 * R - .2, low + .22, low + .27, dark, .010); M.box((s * (w + .08), y3 - .22), (1, 0), .17, .08, zb, zb + .13, dark, PAINT, faces='fblrt')
        e = k['top'][1][0]; z = k['top'][1][1]; g = k['top'][-2][0]; h = k['top'][-2][1]
        M.box((s * (w - .29), e - .03), (1, 0), .30, .08, z - .13, z + .02, (250, 248, 236), PAINT, faces='fblrt', fl=0); M.box((s * (w - .115), e - .05), (1, 0), .07, .08, z - .13, z + .02, (232, 140, 40), PAINT, faces='fblrt'); M.box((s * (w - .19), g + .03), (1, 0), .22, .08, h - .24, h - .03, (184, 26, 24), PAINT, faces='fblrt')
        for y in (f, r): M.tube([(s * (w - .20), y, R), (s * (w + .004), y, R)], R, (46, 46, 48), 12, PAINT, True); M.tube([(s * (w + .002), y, R), (s * (w + .010), y, R)], R * .62, (170, 172, 174), 10, MET, True)
    M.box((0, e), (1, 0), 2 * w - .92, .03, z - .12, z, dark, PAINT, faces='fbt')
    for y, s in ((k['top'][0][0] + .05, 1), (k['top'][-1][0] - .05, -1)): M.box((0, y), (1, 0), 2 * w - .10, .13, low + .06, low + .25, (78, 80, 82) if sum(col) > 420 or kind == 'van' else dark, PAINT); M.box((0, y + s * .07), (1, 0), .52, .01, low + .09, low + .20, WHITE, PAINT, faces='fb')
    X = Mesh(); X.join(M, np.array([[0, 1., 0], [-1., 0, 0], [0, 0, 1.]])); return X


def demo_car(col=(168, 44, 38)):
    """boxy saloon for the demo; front along +y, origin on the ground between the axles. Returns body and wheel"""
    import mapbox_earcut as earcut
    M = Mesh(); w, dark, chrome, glass = .80, (44, 46, 48), (196, 198, 200), (120, 130, 136); arc = lambda c, r=.355: [(c - r * np.cos(t), .30 + r * np.sin(t)) for t in np.linspace(.0, np.pi, 11)]
    top = [(2.03, .44), (2.05, .70), (1.98, .80), (.86, .94), (-1.28, .97), (-1.97, .94), (-2.06, .84), (-2.05, .44)]; low = [(-1.96, .26)] + arc(-1.20) + arc(1.24) + [(1.94, .26)]; P = np.array(low + top); n = len(P); T = earcut.triangulate_float64(P, np.array([n], np.uint32)).reshape(-1, 3)
    for s in (-1, 1):
        Q = np.c_[np.full(n, s * w), P]; a, b, c = Q[T[:, 0]], Q[T[:, 1]], Q[T[:, 2]]; f = np.cross(b - a, c - a)[:, 0] * s < 0; t = T.copy(); t[f] = t[f][:, ::-1]; M.add(Q, (s, 0, 0), col, None, P, (PAINT, 0, 0, 0), t)
    for i in range(n):                                                     # skin across the car
        a, b = P[i], P[(i + 1) % n]; wheel = 0 < i < 12 or 11 < i < 23; c = dark if wheel or b[1] < .28 and a[1] < .28 else col; d = b - a; nn = np.array([0, d[1], -d[0]]); nn = nn / (np.linalg.norm(nn) + 1e-9); M.add([(-w, *a), (w, *a), (w, *b), (-w, *b)], nn, c, None, [(-w, 0), (w, 0), (w, 1), (-w, 1)], (PAINT, 0, 0, 0), None if np.cross([2 * w, 0, 0], [0, *d]) @ nn > 0 else [[0, 2, 1], [0, 3, 2]])
    y0, y1, y2, y3, zb, zt, wb, wt = -1.42, -1.02, .12, .84, .955, 1.42, .745, .60       # cabin
    R = [(y3, zb, wb), (y2, zt, wt), (y1, zt, wt), (y0, zb, wb)]
    M.quad((wb, y3, zb), (-wb, y3, zb), (-wt, y2, zt), (wt, y2, zt), col, mat=PAINT); M.quad((-wb, y0, zb), (wb, y0, zb), (wt, y1, zt), (-wt, y1, zt), col, mat=PAINT); M.quad((-wt, y1, zt), (wt, y1, zt), (wt, y2, zt), (-wt, y2, zt), col, mat=PAINT)
    for s in (-1, 1): q = [(s * wb, y0, zb), (s * wb, y3, zb), (s * wt, y2, zt), (s * wt, y1, zt)]; M.quad(*(q if s > 0 else [q[1], q[0], q[3], q[2]]), col, mat=PAINT)
    L = lambda a, b, t: tuple(np.array(a) + (np.array(b) - np.array(a)) * t)
    def pane(a, b, c, d, u0, u1, v0, v1, o):                               # glass set into a cabin face
        p = lambda u, v: np.array(L(L(a, b, u), L(d, c, u), v)) + np.array(o); M.quad(p(u0, v0), p(u1, v0), p(u1, v1), p(u0, v1), glass, mat=GLASS)
    pane((wb, y3, zb), (-wb, y3, zb), (-wt, y2, zt), (wt, y2, zt), .05, .95, .10, .92, (0, .006, .006)); pane((-wb, y0, zb), (wb, y0, zb), (wt, y1, zt), (-wt, y1, zt), .07, .93, .12, .90, (0, -.006, .006))
    for s in (-1, 1):
        q = [(s * wb, y0, zb), (s * wb, y3, zb), (s * wt, y2, zt), (s * wt, y1, zt)]
        for u0, u1 in ((.10, .24), (.27, .55), (.58, .86)): pane(*(q if s > 0 else [q[1], q[0], q[3], q[2]]), *((u0, u1) if s > 0 else (1 - u1, 1 - u0)), .10, .90, (s * .008, 0, 0))
        for y in (.72, -.32, -1.02): M.box((s * (w + .002), y), (0, 1), .012, .006, .36, .93, dark, PAINT, faces='fblr')
        for y in (-.18, -.92): M.box((s * (w + .012), y), (0, 1), .15, .03, .80, .83, chrome, PAINT)
        M.box((s * (w + .10), .62), (1, 0), .18, .07, .95, 1.07, dark, PAINT); M.box((s * (w + .006), 0), (0, 1), 1.55, .02, .50, .55, dark, PAINT)
        M.tube([(s * .56, 1.99, .65), (s * .56, 2.065, .65)], .095, (250, 248, 236), 14, PAINT, True, fl=1); M.box((s * .74, 2.02), (1, 0), .10, .07, .58, .70, (232, 140, 40), PAINT); M.box((s * .62, -2.055), (1, 0), .30, .03, .62, .80, (190, 26, 24), PAINT)
    M.box((0, 2.045), (1, 0), .86, .03, .56, .74, dark, PAINT); [M.box((0, 2.06), (1, 0), .84, .02, z, z + .012, chrome, PAINT) for z in (.60, .64, .68)]
    for y, s in ((2.09, 1), (-2.10, -1)): M.box((0, y), (1, 0), 1.66, .10, .38, .50, (92, 94, 96), PAINT); M.box((0, y + s * .055), (1, 0), .52, .01, .39, .50, WHITE, PAINT)
    M.box((-.5, -1.95), (0, 1), .3, .06, .24, .29, chrome, MET); W = Mesh(); W.tube([(-.095, 0, 0), (.095, 0, 0)], .305, (46, 46, 48), 22, PAINT, True); W.tube([(.095, 0, 0), (-.095, 0, 0)], .305, (46, 46, 48), 22, PAINT, True)
    for s in (-1, 1):
        W.tube([(s * .090, 0, 0), (s * .099, 0, 0)], .20, (186, 188, 190), 18, MET, True)
        for i in range(6): t = i / 6 * 2 * np.pi; c = np.array([0, np.cos(t), np.sin(t)]) * .13; W.tube([c + [s * .095, 0, 0], c + [s * .102, 0, 0]], .03, dark, 6, PAINT, True)
    return M, W


def barrier():
    """half-barrier of a level crossing, raised"""
    M = Mesh(); M.box((0, 0), (1, 0), .35, .35, -.2, 1.05, (226, 226, 222), PAINT); d = np.array([.10, 0, 1.]) / 1.005
    for i in range(9): M.tube([np.array([0, .2, .95]) + d * i * .5, np.array([0, .2, .95]) + d * (i + 1) * .5], .045, (204, 40, 36) if i % 2 else WHITE, 6, PAINT)
    return M


def furniture(uv):
    F = {}
    def put(k, *ms): F[k] = dict(zip(('city', 'sign'), ms))
    put('lamp', lamp()); put('woodpole', woodpole()); put('trampole', trampole()); F['tower'] = dict(zip(('city', 'wire'), tower())); put('shelter_a', shelter(BLUE)); put('shelter_b', shelter(GREEN)); put('bench', bench()); put('dump', dump()); put('playground', playground()); put('greenhouse', greenhouse()); put('barrier', barrier())
    for k in ('main', 'yield', 'stop', 'cross_r', 'children', 'rail', 'lim20', 'lim40', 'lim60', 'nostop', 'noentry', 'parking', 'oneway', 'bus', 'tram', 'andreas'): put('sign_' + k, *sign(uv, k))
    put('light_pole', light_pole())
    put('stop_a', *sign(uv, 'plate_А', 2.3, .55)); put('stop_t', *sign(uv, 'plate_Т', 2.3, .55))
    for i in range(3): F[f'bed{i}'] = dict(zip(('city', 'leaf'), bed(i)))
    for i, (k, c) in enumerate([('sedan', (206, 208, 206)), ('sedan', (58, 62, 70)), ('wagon', (150, 40, 40)), ('wagon', (120, 134, 146)), ('suv', (236, 236, 232)), ('suv', (40, 48, 60)), ('van', (232, 232, 228)), ('sedan', (84, 106, 92))]): put(f'car{i}', car(k, c))
    return F


def visor(M, x, y, z, r, col, L=.16):
    """half tube over a lens"""
    a = np.linspace(-.25, np.pi + .25, 9); P = [np.array([x + r * np.cos(t), y, z + r * np.sin(t)]) for t in a]
    for p, q in zip(P[:-1], P[1:]): p2, q2 = p + [0, L, 0], q + [0, L, 0]; M.quad(p, p2, q2, q, col, mat=PAINT); M.quad(q, q2, p2, p, col, mat=PAINT)


def light_head(n):
    """signal head; the lenses look along +y, towards the driver. Lens surfaces: red, yellow, green"""
    M = Mesh(); H, W = (.34 * n, .32); M.box((0, -.09), (1, 0), W, .16, 0, H, (34, 36, 38), PAINT, faces='fblrtu'); M.box((0, .0), (1, 0), W + .10, .015, -.05, H + .05, (28, 30, 31), PAINT, faces='fblrtu') if n == 3 else None; S = []
    for i in range(n):
        z = H - .34 * (i + .5); visor(M, 0, .012, z, .128, (30, 32, 33)); q = Mesh(); k = {3: [0, 1, 2], 2: [3, 4]}[n][i]; r = .115; a = np.linspace(0, 2 * np.pi, 21)[:-1]; P = np.c_[r * np.cos(a), np.full(20, .012), z + r * np.sin(a)]; uv = np.c_[(k + .5 - np.cos(a) * .47) / 5, .5 - np.sin(a) * .47]; q.add(P, (0, 1, 0), (255, 255, 255, 0), uv, idx=[[0, i + 1, i] for i in range(1, 19)]); S.append(q)
    M.tube([(0, -.17, H * .25), (0, -.30, H * .25)], .02, GREY, 5, MET); M.tube([(0, -.17, H * .75), (0, -.30, H * .75)], .02, GREY, 5, MET)
    return M, S


def light_pole():
    M = Mesh(); pole(M, 4.0, .075, .06, (150, 154, 156), MET, 9); M.box((0, 0), (1, 0), .34, .34, -.3, .08, CONC, CON); M.box((0, -.14), (1, 0), .3, .16, .75, 1.25, (170, 174, 172), PAINT, faces='fblrtu'); return M


def impostor():
    """two crossed unit cards; COLOR.r says which side of the tree they show"""
    M = Mesh()
    for k, (x, y) in enumerate(((1, 0), (0, 1))): M.add([(-.5 * x, -.5 * y, 0), (.5 * x, .5 * y, 0), (.5 * x, .5 * y, 1), (-.5 * x, -.5 * y, 1)], (0, 0, 1), (255 * k, 0, 0, 0), [[0, 1], [1, 1], [1, 0], [0, 0]])
    return M


if __name__ == '__main__':
    from chunk import surf
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); uv = pickle.load(open(os.environ['NK_WORK'] + '/build/signs.pkl', 'rb')); T = trees(); stat = {}
    for k, (m, h, r) in T.items(): s = surf(m, (0, 0, 0)); s['m'] = 'leaf'; open(f'{out}/{k}.pack', 'wb').write(enc(dict(name=k, surfaces=dict(leaf=s), height=float(h), radius=float(r)))); stat[k] = m.m
    for k, d in furniture(uv).items(): open(f'{out}/{k}.pack', 'wb').write(enc(dict(name=k, surfaces={a: dict(surf(m, (0, 0, 0), uv=a != 'wire'), **({'m': a} if a in ('leaf', 'wire') else {})) for a, m in d.items() if m.m}))); stat[k] = sum(m.m for m in d.values())
    if len(sys.argv) > 2:
        os.makedirs(sys.argv[2], exist_ok=True)
        for nm, m in zip(('car_body', 'car_wheel'), demo_car()): open(f'{sys.argv[2]}/{nm}.pack', 'wb').write(enc(dict(name=nm, surfaces=dict(city=surf(m, (0, 0, 0))))))
    for n, nm in ((3, 'light_car'), (2, 'light_ped')): M, L = light_head(n); d = {f'lens{i}': surf(q, (0, 0, 0), mat='lens') for i, q in enumerate(L)}; open(f'{out}/{nm}_lens.pack', 'wb').write(enc(dict(name=nm + '_lens', surfaces=d))); open(f'{out}/{nm}.pack', 'wb').write(enc(dict(name=nm, surfaces=dict(city=surf(M, (0, 0, 0))))))
    open(f'{out}/impostor.pack', 'wb').write(enc(dict(name='impostor', surfaces=dict(impostor=surf(impostor(), (0, 0, 0)))))); print(stat)
