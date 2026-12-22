"""Two wheel sets: 20-inch ten-spoke (275/50 R20) and 22-inch forged cross-spoke (295/40 R22).

Modelled with the outer face towards +x at the origin, then instanced on the four hubs.
"""
from lib import *
from shapely import affinity as af
from shapely.geometry import box
from shapely.ops import unary_union

R = 396.
TRACK, HUB_Y = 827., (0., 2890.)
q = lambda p: list(p.exterior.coords)[:-1]


def tyre(g, w, rim, tag):
    """Carcass, five-rib tread cut into blocks, raised sidewall lettering."""
    h = w / 2; rb = rim + 13; Rg = R - 9
    prof = [(rim + 1, h - 26), (rim + 5, h - 15), (rb + 4, h - 8), (rb + 18, h - 1), (rb + (Rg - rb) * .45, h + 5), (rb + (Rg - rb) * .72, h + 1), (Rg - 16, h - 9), (Rg - 5, h - 20), (Rg, h - 34)]
    pf = rnd([(a, b, 14) for a, b in prof], False, n=3); full = pf + [(Rg, 0)] + [(a, -b) for a, b in pf[::-1]]
    revolve(full, 'tyre', g, seg=120, angle=50, flip=True)
    for r, d in ((rb + 10, .8), (rb + 14, .8), (rb + (Rg - rb) * .74, 1.0)):                # moulded rings
        b = float(np.interp(r, [p[0] for p in pf], [p[1] for p in pf])); revolve([(r - 1.6, b - .5), (r - .9, b + d), (r + .9, b + d), (r + 1.6, b - .5)], 'tyre', g, seg=120, angle=60, flip=True)
    # tread: u = arc length, v = lateral
    crown = lambda v: R - 26 * (np.abs(v) / h) ** 5.5 - 2.2 * (v / h) ** 2
    S = lambda u, v: np.stack([np.asarray(v, float), crown(v) * np.cos(u / R), crown(v) * np.sin(u / R)], -1)
    N = 72; C = 2 * math.pi * R; p = C / N; gv = [-h * .60, -h * .21, h * .21, h * .60]; gw = 9.
    bev = [(-1.0, 0), (0, 1.0), (.6, 9)]
    for k in range(N):
        u = k * p
        for i, (a, b) in enumerate(zip([-h + 6] + gv, gv + [h - 6])):
            a2, b2 = a + (gw / 2 if i else 0), b - (gw / 2 if i < 4 else 0)
            sl = (10, 16, 0, -16, -10)[i]; cut = 4.2 if i in (0, 4) else 3.0; o = (0, p * .33, p * .5, p * .67, 0)[i]
            if i == 2 and k % 2: continue
            L = p * 2 if i == 2 else p
            blk = [(u + o + cut / 2, a2), (u + o + L - cut / 2, a2), (u + o + L - cut / 2 + sl, b2), (u + o + cut / 2 + sl, b2)]
            panel(blk, S, 'tyre', g, prof=bev, grid=26, step=22, flip=True)
            if i in (0, 4):                                                            # shoulder lug running onto the sidewall
                s = 1 if i == 4 else -1; v0 = b2 if i == 4 else a2; uu = [(u + o + cut / 2 + (sl if i == 4 else 0)), (u + o + L - cut / 2 + (sl if i == 4 else 0))]
                rr = [(crown(v0), abs(v0)), (R - 38, h - 1.5), (R - 58, h + 2.6)]
                V = []
                for t in uu:
                    for r, x in rr: V.append((s * x, r * math.cos(t / R), r * math.sin(t / R)))
                    for r, x in rr: V.append((s * (x - 7), (r - 6) * math.cos(t / R), (r - 6) * math.sin(t / R)))
                F = [(0, 1, 7, 6), (1, 2, 8, 7), (0, 3, 4, 1), (1, 4, 5, 2), (6, 7, 10, 9), (7, 8, 11, 10), (2, 5, 11, 8)]
                add(V, F if s > 0 else [f[::-1] for f in F], 'tyre', g, angle=25)
    # lettering, mapped into polar coordinates on the sidewall
    rm = rb + (Rg - rb) * .40; b = float(np.interp(rm, [p_[0] for p_ in pf], [p_[1] for p_ in pf])) + 0
    def wall(u, v):
        r = rm + np.asarray(v, float); a = math.pi / 2 - np.asarray(u, float) / rm
        return np.stack([np.interp(r, [p_[0] for p_ in pf], [p_[1] for p_ in pf]), r * np.cos(a), r * np.sin(a)], -1)
    for txt, ph, hh in ((tag, 0, 19), ('RADIAL TUBELESS', 2.1, 13), (tag.split(' ')[0] + ' XL', 4.19, 19)):
        emboss(af.translate(text_polys(txt, hh, stretch=1.45), rm * ph, 0), wall, 'tyre', g, h=1.3, r=.3, flip=True, grid=60)


def barrel(g, rim, w, mat, lip=None):
    h = w / 2 - 14
    p = [(rim + 12, h + 1), (rim + 13, h + 4), (rim + 10, h + 8), (rim + 2, h + 8), (rim - 4, h + 3), (rim - 7, h - 8), (rim - 12, h - 26), (rim - 22, -h + 30), (rim - 8, -h + 6), (rim + 10, -h), (rim + 12, -h - 3)]
    revolve(rnd([(a, b, 3) for a, b in p], False, n=3), mat, g, seg=120, angle=40, flip=True)
    if lip: revolve(rnd([(rim + 13.2, h + 3), (rim + 11, h + 9.2, 2), (rim + 3, h + 9.2, 2), (rim + 1, h + 6)], False, n=3), lip, g, seg=120, flip=True)
    return h


def cap(g, x, mat='chrome'):
    revolve([(37, x - 14), (37, x + 1), (35, x + 4), (31, x + 5), (29, x + 3), (.1, x + 3)], 'black_gloss', g, seg=48, flip=True)
    revolve([(37.4, x - 2), (36.6, x + 3.4), (34.6, x + 5), (31.6, x + 5.4)], 'chrome', g, seg=48, flip=True)
    star(28, frame((x + 3, 0, 0), (0, 1, 0), (0, 0, 1)), mat, g, depth=6, ring=.10)


def brakes(g, hub):
    """Cross-drilled disc and six-piston caliper; stays with the hub."""
    holes = [circ(r * math.cos(t), r * math.sin(t), 3.6, 8) for k in range(40) for r, t in [((132, 150, 168, 186)[k % 4], 2 * math.pi * k / 40)]]
    f = lambda d: (lambda u, v: np.stack([np.full_like(np.asarray(u, float), d), np.asarray(u, float), np.asarray(v, float)], -1))
    panel(circ(0, 0, 200, 96), f(hub), 'disc', g, holes=holes + [circ(0, 0, 112, 48)], prof=[(-1, 0), (0, 1), (0, 32)], grid=60, step=14)
    revolve([(112, hub - 2), (108, hub + 6), (100, hub + 34), (88, hub + 38), (30, hub + 38)], 'steel', g, seg=64, flip=True); revolve([(200, hub - 32), (60, hub - 32)], 'disc', g, seg=64, flip=True)
    a0, a1 = math.radians(148), math.radians(212); T = np.linspace(a0, a1, 22); rg = []
    for t in T:
        e = min(1, 4 * min(t - a0, a1 - t) / (a1 - a0) + .55)
        rg.append([(hub + x, r * math.cos(t), r * math.sin(t)) for r, x in rnd([(128 + 10 * (1 - e), -52, 8), (222 * e + 200 * (1 - e), -52, 14), (222 * e + 200 * (1 - e), 28 * e, 16), (134 + 12 * (1 - e), 32 * e, 10)], n=4)])
    loft(rg, 'caliper', g, angle=50)
    m = (a0 + a1) / 2
    def cal(u, v):
        r = 176 + np.asarray(v, float); a = m - np.asarray(u, float) / 176
        return np.stack([np.full_like(r, hub + 30.4), r * np.cos(a), r * np.sin(a)], -1)
    emboss(af.rotate(amg_polys(20), 180), cal, 'white', g, h=1.2, r=.2, flip=True)
    revolve([(96, hub - 36), (96, hub - 90), (30, hub - 120)][::-1], 'under', g, seg=32)


def ten_spoke(g):
    rim, w = 256., 262.; h = barrel(g, rim, w, 'rim')
    X = lambda r: np.interp(r, [0, 60, 100, 160, 220, 262], [h - 30, h - 30, h - 25, h - 14, h - 3, h + 1])
    r_ = np.linspace(0, 262, 200); xs = np.convolve(np.pad(X(r_), 12, 'edge'), np.ones(25) / 25, 'valid'); f = lambda u, v: np.stack([np.interp(np.hypot(u, v), r_, xs), np.asarray(u, float), np.asarray(v, float)], -1)
    ring = Point(0, 0).buffer(261, 64).difference(Point(0, 0).buffer(247, 64)); sp = [ring, Point(0, 0).buffer(82, 48)]
    for k in range(10):
        s = Polygon([(60, -25), (110, -15.5), (190, -13.5), (236, -16), (254, -24), (254, 24), (236, 16), (190, 13.5), (110, 15.5), (60, 25)]); sp.append(af.rotate(s, 36 * k + 18, origin=(0, 0)))
    G = fillet(unary_union(sp), 11); hs = [list(i.coords)[:-1] for i in G.interiors]
    lug = [(56 * math.cos(t), 56 * math.sin(t)) for t in [math.radians(72 * k + 90) for k in range(5)]]
    slots = [q(LineString([(66 * math.cos(t), 66 * math.sin(t)), (74 * math.cos(t), 74 * math.sin(t))]).buffer(3.5)) for t in [math.radians(72 * k + 54) for k in range(5)]]
    panel(q(G), f, 'rim', g, holes=hs + [circ(x, y, 12.5, 24) for x, y in lug] + [circ(0, 0, 36, 40)] + slots, prof=[(-3, 0), (-1.2, .5), (-.3, 1.5), (0, 3), (6, 40), (7, 52)], grid=16, step=9)
    panel(q(G), lambda u, v: f(u, v) - (46, 0, 0), 'rim', g, holes=hs, prof=[(4, 0)], grid=40, step=20, flip=True)
    for x, y in lug: revolve([(12, h - 62), (12, h - 42), (9.5, h - 38), (6, h - 38), (5, h - 44), (0, h - 44)], 'steel', g, o=(0, x, y), seg=6 * 3, flip=True, angle=20)
    cap(g, h - 30); revolve([(80, h - 60), (30, h - 60)], 'under', g, seg=32, flip=True)
    return rim, w, h


def cross_spoke(g):
    rim, w = 281., 278.; h = barrel(g, rim, w, 'rim_dark', lip='rim_lip')
    r_ = np.linspace(0, 290, 220); xs = np.interp(r_, [0, 70, 110, 190, 250, 290], [h - 34, h - 34, h - 27, h - 10, h - 2, h]); xs = np.convolve(np.pad(xs, 12, 'edge'), np.ones(25) / 25, 'valid')
    f = lambda u, v: np.stack([np.interp(np.hypot(u, v), r_, xs), np.asarray(u, float), np.asarray(v, float)], -1)
    ring = Point(0, 0).buffer(286, 64).difference(Point(0, 0).buffer(270, 64)); hub = Point(0, 0).buffer(80, 48); arms = []
    P = lambda r, d: (r * math.cos(math.radians(d)), r * math.sin(math.radians(d)))
    for k in range(7):                                                                 # seven stems, each fork reaches past its neighbour
        c = 90 + k * 360 / 7
        for s in (1, -1):
            arms.append((LineString([P(62, c + s * 2), P(118, c + s * 5), P(200, c + s * 13.5), P(276, c + s * 18.5)]).buffer(9.6, join_style=1)))
    G = fillet(unary_union([ring, hub] + arms), 7); hs = [list(i.coords)[:-1] for i in G.interiors]
    lug = [P(56, 72 * k + 90) for k in range(5)]
    hh = [c for c in hs if Polygon(c).area > 60]
    panel(q(G), f, 'rim_dark', g, holes=hh + [circ(x, y, 12, 24) for x, y in lug] + [circ(0, 0, 36, 40)], prof=[(-3.4, 0), (-1.4, .6), (-.4, 1.8), (0, 3.6), (5, 36), (6, 50)], grid=16, step=8)
    # machined faces on the spokes
    for k in range(7):
        c = 90 + k * 360 / 7
        for s in (1, -1):
            a = LineString([P(128, c + s * 5.9), P(200, c + s * 13.5), P(264, c + s * 17.8)]).buffer(4.6)
            panel(q(a), f, 'rim', g, prof=[(-1.2, -.7), (0, 0), (0, 1)], grid=20, step=10)
    panel(q(G), lambda u, v: f(u, v) - (44, 0, 0), 'rim_dark', g, holes=hh, prof=[(4, 0)], grid=40, step=20, flip=True)
    for x, y in lug: revolve([(12, h - 66), (12, h - 46), (9.5, h - 42), (6, h - 42), (5, h - 48), (0, h - 48)], 'steel', g, o=(0, x, y), seg=18, flip=True, angle=20)
    cap(g, h - 34); revolve([(80, h - 62), (30, h - 62)], 'under', g, seg=32, flip=True)
    return rim, w, h


def build():
    rim, w, h = ten_spoke('wheelA'); tyre('wheelA', w, rim, '275/50 R20 113V')
    rim, w, h = cross_spoke('wheelB'); tyre('wheelB', w, rim, '295/40 R22 112Y')
    brakes('brake', 12.)


def instances(emp):
    """Linked copies on each hub; rotating empties are named spin_*."""
    root = bpy.data.objects['G63']; src = {k: emp[k] for k in ('wheelA', 'wheelB', 'brake')}; col = bpy.context.scene.collection
    kids = {k: [o for o in bpy.data.objects if o.parent == e] for k, e in src.items()}
    for ax, y in zip('FR', HUB_Y):
        for s, k in (('L', 1), ('R', -1)):
            hub = bpy.data.objects.new(f'hub_{ax}{s}', None); hub.location = (k * TRACK * MM, y * MM, R * MM); hub.parent = root; col.objects.link(hub)
            if k < 0: hub.rotation_euler[2] = math.pi
            spin = bpy.data.objects.new(f'spin_{ax}{s}', None); spin.parent = hub; col.objects.link(spin)
            for part, par in (('wheelA', spin), ('wheelB', spin), ('brake', hub)):
                grp = bpy.data.objects.new(f'{part}_{ax}{s}', None); grp.parent = par; col.objects.link(grp)
                # calipers sit behind the axle in front, ahead of it at the rear
                if part == 'brake' and (ax == 'R') == (k > 0): grp.rotation_euler[0] = math.pi
                if part == 'wheelA': grp.hide_render = True
                for o in kids[part]:
                    c = o.copy(); c.parent = grp; c.hide_render = c.hide_viewport = part == 'wheelA'; col.objects.link(c)
    for k, e in src.items():
        for o in kids[k]: bpy.data.objects.remove(o)
        bpy.data.objects.remove(e)
