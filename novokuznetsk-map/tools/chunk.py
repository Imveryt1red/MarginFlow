"""Builds the pack of one map chunk (500 x 500 m) from all generators."""
import sys, time, traceback
from roads import *
import houses, props, collide, landmarks


def tangents(A):
    """tangent along the U axis of the metric texture coordinates, orthogonal to the normal"""
    P, i = A['p'], A['i']; n = A['n']
    if A.get('v') is not None and np.any(A['v']):
        a, b, c = P[i[:, 0]], P[i[:, 1]], P[i[:, 2]]; q = A['v']; u1, u2 = q[i[:, 1]] - q[i[:, 0]], q[i[:, 2]] - q[i[:, 0]]; det = u1[:, 0] * u2[:, 1] - u2[:, 0] * u1[:, 1]; t = ((b - a) * u2[:, 1:2] - (c - a) * u1[:, 1:2]) * np.sign(det)[:, None]; T = np.zeros_like(P)
        for k in range(3): np.add.at(T, i[:, k], t)
    else: T = np.tile([1., 0, 0], (len(P), 1))
    T -= n * (T * n).sum(1, keepdims=True); l = np.linalg.norm(T, axis=1); bad = l < 1e-6; alt = np.cross(n, np.where(np.abs(n[:, 2:3]) > .9, [[0, 1., 0]], [[0, 0, 1.]])); T = np.where(bad[:, None], alt, T); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; return T


def surf(mesh, origin, mat=None, uv=True):
    """Mesh -> packed surface"""
    A = mesh.arrays()
    if A is None or not len(A['i']): return None
    A = weld(A); p = godot(A['p'] - np.asarray(origin, float)); T = godot(tangents(A)); n = A['n'] / (np.linalg.norm(A['n'], axis=1, keepdims=True) + 1e-12)
    d = dict(v=f32(p, 1 / 1024), n=f32(godot(n)), t=f32(np.c_[T, np.ones(len(T))]).ravel(), i=np.ascontiguousarray(A['i'][:, [0, 2, 1]].astype(np.int32)).ravel(), c=np.ascontiguousarray(np.clip(np.round(A['c']), 0, 255).astype(np.uint8)).ravel())
    if uv and np.any(A['u']): d['u'] = f32(A['u'], 1 / 1024 if mat not in ('sign', 'far') else None)
    if uv and np.any(A['v']): d['w'] = f32(A['v'], 1 / 256)
    if np.any(A['k']): d['k'] = ident(A['k'])
    if mat: d['m'] = mat
    return d


def prepare(c):
    """names, addresses, stops and fences for the builders"""
    by, addr, c.stops = pickle.load(open(BUILD + '/poi.pkl', 'rb')); c.uv = pickle.load(open(BUILD + '/signs.pkl', 'rb')); c.yards = pickle.load(open(BUILD + '/yards.pkl', 'rb')); c.addr = addr; F = c.yards[0]; c.yards = (F, c.yards[1])
    for o in c.B:
        if o['id'] in by:
            o['pois'] = []
            for p in by[o['id']]:
                uv = c.uv.get(('n', p['name']))
                if uv: o['pois'].append(dict(p, uv=uv[:4], aspect=uv[4], glow=130))
    return c


def fence_walls(f, z):
    """joins the 3 m panels of a straight fence into long collision walls"""
    out = []; i = 0
    while i < len(f):
        j = i
        while j + 1 < len(f) and j - i < 9 and np.hypot(*(f[j + 1, :2] - f[j, 2:4])) < .02 and abs(cross2(f[j + 1, 2:4] - f[j + 1, :2], f[i, 2:4] - f[i, :2])) < .05 and abs(z[j + 1, 5] + z[i, 2] - z[i, 5] - z[j, 5]) < .25: j += 1
        out.append((*f[i, :2], *f[j, 2:4], min(z[i, 2], z[j, 5]) - .3, max(z[i, 2], z[j, 5]) + z[i, 6])); i = j + 1
    return out


def blocks(hit, s, top):
    """solid body of a building; a building with an archway stays open below"""
    P = Polygon(s.ring)
    if s.parts is not None:
        for g, zt in s.parts: hit.block(g, s.lo - .5, zt)
        return
    if not s.gates: hit.block(P, s.lo - .5, top); return
    lo, zt = min(g[1] for g in s.gates), max(g[2] for g in s.gates); q = P.buffer(0).difference(unary_union([g[0] for g in s.gates]))
    for p in getattr(q, 'geoms', [q]):
        if p.area > .3: hit.block(p, s.lo - .5, zt)
    hit.block(P, zt, top)


def build(c, cx, cy):
    r = triangulate(c, cx, cy); tin = Tin(r); o = (cx * CHUNK, -cy * CHUNK, 0.); hit = collide.Solids(); b = r['b']; B = b.bounds; sg = Mesh(); houses.SIGN[0] = sg
    G = ground(c, r, tin); solid = Mesh(); rails(c, r, tin, solid); bridges(c, r, solid, hit)
    for q in c.lB.near(b):
        if not (B[0] <= q['x'] < B[2] and B[1] <= q['y'] < B[3]): continue
        if q['kind'] in ('house', 'cottage'):
            p = Point(q['x'], q['y']); w = min((w for w in c.lW.near(p, 70) if w.kind == 'road'), key=lambda w: w.line.distance(p), default=None)
            if w is not None: k = w.line.interpolate(w.line.project(p)); v = np.array([k.x - p.x, k.y - p.y]); q['road'] = v / (np.hypot(*v) + 1e-9)
        if q['kind'] == 'church' and q['id'] not in houses.LAND: continue
        hit.tag = f"{q['kind']} {q['id']}"; k0 = len(solid.p); s = houses.build(c, q, solid)
        if q['id'] in c.addr and ('a', c.addr[q['id']]) in c.uv and q['kind'] not in ('industrial', 'church'): houses.address(s, c.uv[('a', c.addr[q['id']])])
        if not s.hollow and len(solid.p) > k0: top = s.top if s.top is not None else max(float(p[:, 2].max()) for p in solid.p[k0:]); blocks(hit, s, top)
        hit.tag += ' porch'
        for p, d, w, dp, z0, z1 in s.steps:                                # steps that reach into a lane stay visible but do not stop a car
            if not any(k.kind == 'road' and k.line.distance(Point(p)) < k.width / 2 + dp * .35 for k in c.lW.near(Point(p), 6)): hit.box(p, d, w, dp, z0, z1)
    hit.tag = 'landmark'; landmarks.extras(c, b, solid, hit); P = props.build(c, r, tin, solid); hit.posts += P.posts; hit.tag = 'box'
    for x, y, z, a, w, d, h in P.boxes: hit.box((x, y), (np.cos(a), np.sin(a)), w, d, z - .2, z + h)
    hit.tag = 'yard shed'
    for poly, top in P.walls: hit.block(poly, top - 3.2, top)
    if len(P.fpan): L = fence_walls(P.fpan, P.fz); hit.walls += L; hit.tags += ['fence'] * len(L)
    c.last = (hit, P)                                          # for the checks
    M = []
    def put(name, far=0., shadow=True, **S):
        q = {k: v for k, v in ((k, surf(m, o, uv=k not in ('ground', 'mark', 'water', 'wire'), mat=k)) for k, m in S.items()) if v}
        if q: v = np.concatenate([np.asarray(k['v']).reshape(-1, 3) for k in q.values()]); M.append(dict(name=name, surfaces=q, far=far and far + float(np.linalg.norm(v.max(0) - v.min(0))) / 2, shadow=shadow))      # the distance is measured to the middle of the mesh
    put('ground', shadow=False, ground=G, mark=markings(c, r, tin), water=water(c, r)); [put(f'city{k}', city=m) for k, m in solid.quarters(r['b'].bounds).items()]; for_sign = Mesh(); for_sign.join(sg); for_sign.join(P.sign); put('signs', float(props.FAR['signs']), False, sign=for_sign); [put(f'fences{k}', float(props.FAR['fence']), fence=m) for k, m in P.fence.quarters(r['b'].bounds).items()]; put('wires', float(props.FAR['wires']), False, wire=P.wire); put('lines', float(props.FAR['lines']), False, wire=P.wire2)
    meta = dict(col=collide.pack(o, G, hit), lamps=f32(godot(np.array([q[:3] for q in P.lights], float).reshape(-1, 3) - np.asarray(o)))) if True else {}
    return dict(name=f'c_{cx}_{cy}', meshes=M, multi=props.multis(P, o), meta=meta)


def write(p, d):
    os.makedirs(d, exist_ok=True); open(f"{d}/{p['name']}.pack", 'wb').write(enc(p))


if __name__ == '__main__':
    c = prepare(City())
    for a in sys.argv[2:]:
        t = time.time(); cx, cy = map(int, a.split(','))
        try: p = build(c, cx, cy); write(p, sys.argv[1]); print(a, {k + '/' + m['name']: len(v['v']) for m in p['meshes'] for k, v in m['surfaces'].items()}, 'inst', sum(m['count'] for m in p['multi']), round(time.time() - t, 1), 's', flush=True)
        except Exception: print(a, 'FAILED'); traceback.print_exc()
