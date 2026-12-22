"""The parts of the model as plain arrays in the axes of the game, with shading by enclosed corners baked into the vertices."""
import hashlib, os, pickle
import numpy as np

AXES = np.array([[-1., 0, 0], [0, 0, 1], [0, 1, 0]])               # Blender (left, back, up) -> game (right, up, back)
AXES4 = np.eye(4); AXES4[:3, :3] = AXES
unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def weld(*cols):
    """Unique rows of the joined columns: first index of each and the inverse."""
    q = np.ascontiguousarray(np.concatenate([np.round(c, d).astype('f4') + 0. for c, d in cols], 1)); v = q.view(np.dtype((np.void, q.dtype.itemsize * q.shape[1]))).ravel()
    _, i, inv = np.unique(v, return_index=True, return_inverse=True); return i, inv.ravel()


def tangents(P, N, UV, T):
    """Tangent along +u and the sign of the bitangent, as normal maps want them."""
    a, b, c = (P[T[:, i]] for i in range(3)); p, q = b - a, c - a; u, v = UV[T[:, 1]] - UV[T[:, 0]], UV[T[:, 2]] - UV[T[:, 0]]
    d = u[:, 0] * v[:, 1] - v[:, 0] * u[:, 1]; k = np.where(np.abs(d) < 1e-14, 0, 1 / np.where(np.abs(d) < 1e-14, 1, d))[:, None]
    t, s = (p * v[:, 1:] - q * u[:, 1:]) * k, (q * u[:, :1] - p * v[:, :1]) * k; X, Y = np.zeros_like(P), np.zeros_like(P); w = np.abs(d)[:, None]
    for i in range(3): np.add.at(X, T[:, i], t * w); np.add.at(Y, T[:, i], s * w)
    X = X - N * (X * N).sum(1, keepdims=True); L = np.linalg.norm(X, axis=1); alt = np.cross(N, [0, 1., 0]); alt[np.linalg.norm(alt, axis=1) < .1] = [1., 0, 0]
    X = unit(np.where(L[:, None] > 1e-9, X, alt)); return np.c_[X, np.where((np.cross(N, X) * Y).sum(1) < 0, -1., 1.)]


def load(tasks, name, clear=('glass', 'lens', 'lens_red', 'lens_amber'), reach=.5, samples=40):
    """tasks: list of (quality, tasks of build.py). Returns parts (dicts) and the frames of the moving nodes."""
    import build
    here = build.HERE; src = b''.join(open(os.path.join(r, f), 'rb').read() for r, _, F in sorted(os.walk(here + '/w124')) for f in sorted(F) if f.endswith('.py')) + open(here + '/build.py', 'rb').read() + open(__file__, 'rb').read()
    fn = f'{build.CACHE}/soup-{name}-{hashlib.sha1(src + repr((tasks, reach, samples)).encode()).hexdigest()[:14]}.pkl'
    if os.path.exists(fn): return pickle.load(open(fn, 'rb'))
    parts = [p for q, t in tasks for p in build.collect(q, t, verbose=False)]
    import bpy
    from w124 import scene, rig, textures, meshkit as mk
    mk.PARTS[:] = parts; scene.PICTURES.update(textures.write(build.CACHE + '/tex')); scene.reset(); objs = scene.realize(quads=False); scene.hierarchy(objs)
    out = []
    for o, p in zip(objs, parts):
        me = o.data; me.calc_loop_triangles(); n = len(me.loops)
        vi = np.empty(n, 'i'); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co); no = np.empty(n * 3, 'f'); me.corner_normals.foreach_get('vector', no)
        T = np.empty(len(me.loop_triangles) * 3, 'i'); me.loop_triangles.foreach_get('loops', T); M = np.array(o.matrix_world); R = AXES @ M[:3, :3]
        P = co.reshape(-1, 3).astype(float)[vi] @ R.T + AXES @ M[:3, 3]; N = unit(no.reshape(-1, 3) @ np.linalg.inv(R)); uv = np.zeros((n, 2))
        if me.uv_layers: a = np.empty(n * 2, 'f'); me.uv_layers[0].data.foreach_get('uv', a); uv = a.reshape(-1, 2).astype(float)
        i, inv = weld((P, 6), (N, 3), (uv, 5)); T = inv[T.reshape(-1, 3)]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        out.append(dict(name=p['name'], group=p['group'], mat=p['mat'], node=o.parent.name[4:] if o.parent.name.startswith('mov_') else None, P=P[i], N=N[i], UV=uv[i], T=T, uv=bool(me.uv_layers)))
    frames = {o.name[4:]: AXES4 @ np.array(o.matrix_world) for o in bpy.data.objects if o.name.startswith('mov_')}; frames = {k: np.r_[np.c_[unit(M[:3, :3].T).T, M[:3, 3]], [[0, 0, 0, 1]]] for k, M in frames.items()}
    lights = {o.name[6:]: AXES @ np.array(o.matrix_world)[:3, 3] for o in bpy.data.objects if o.name.startswith('light_')}; control = rig.table()
    shade(out, clear, reach, samples)
    res = out, frames, lights, dict(controls=control['controls'], gauges=control['gauges'], engine=control['engine'])
    pickle.dump(res, open(fn + '.tmp', 'wb')); os.replace(fn + '.tmp', fn); return res


def shade(parts, clear, reach, samples):
    """Ambient occlusion per vertex, all opaque parts as one mesh."""
    import bpy
    L = [p for p in parts if p['mat'] not in clear]
    for p in parts: p['AO'] = np.ones(len(p['P']))
    k = np.r_[0, np.cumsum([len(p['P']) for p in L])]; P = np.concatenate([p['P'] for p in L]); N = np.concatenate([p['N'] for p in L]); T = np.concatenate([p['T'] + o for p, o in zip(L, k)])
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    me = bpy.data.meshes.new('all'); me.from_pydata((P @ AXES).tolist(), [], T.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool)); me.normals_split_custom_set_from_vertices((N @ AXES).tolist())
    o = bpy.data.objects.new('all', me); s.collection.objects.link(o); a = me.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a
    s.world = bpy.data.worlds.new('w'); s.world.light_settings.distance = reach; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples
    me.materials.append(bpy.data.materials.new('m')); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    c = np.empty(len(P) * 4, 'f'); me.color_attributes['AO'].data.foreach_get('color', c); c = np.nan_to_num(c.reshape(-1, 4)[:, 0]); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    i, inv = weld((P, 5), (N, 1)); w = np.bincount(inv, minlength=len(i)); same = lambda x: (np.bincount(inv, x, len(i)) / w)[inv]     # the same corner of neighbouring charts
    d = np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1); h = 1 / np.maximum(d, .004); W = np.bincount(e.ravel(), np.repeat(h, 2), len(P))
    for _ in range(4):                                           # take the sampling noise out
        c = same(c); q = np.bincount(e[:, 0], h * c[e[:, 1]], len(P)) + np.bincount(e[:, 1], h * c[e[:, 0]], len(P)); c = np.where(W > 0, .5 * c + .5 * q / np.maximum(W, 1e-9), c)
    for p, a, b in zip(L, k, k[1:]): p['AO'] = np.clip(c[a:b], 0, 1)
