"""Blender side: materials, object creation, studio, export."""
import os, tempfile
import bpy, bmesh, math
import numpy as np
from mathutils import Vector
from . import meshkit as mk, textures


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c) + (1,)


# colour, metallic, roughness, extra. Colours follow the palette row of the drawing.
MATS = {
    'paint': ('#6b6a72', .55, .34, dict(coat=1.0)),
    'cladding': ('#36353a', .1, .46, dict(coat=.2)),
    'rubber': ('#141416', 0, .62, {}),
    'seal': ('#0b0b0c', 0, .55, {}),
    'plastic': ('#1d1d20', 0, .5, {}),
    'black': ('#050506', 0, .85, {}),
    'chrome': ('#dcdde1', 1, .1, {}),
    'badge': ('#e9eaee', .85, .24, {}),
    'alloy': ('#b9bac0', .9, .3, {}),
    'steel': ('#77777c', .9, .42, {}),
    'hubcap': ('#a9aab0', .75, .32, dict(coat=.5)),
    'tyre': ('#131314', 0, .82, {}),
    'glass': ('#20262a', 0, .03, dict(alpha=.42)),
    'lens': ('#f2f5f7', 0, .04, dict(alpha=.15)),
    'reflector': ('#e8e9ec', 1, .12, {}),
    'lens_red': ('#a60d18', 0, .05, dict(alpha=.5)),
    'lens_amber': ('#d9660c', 0, .05, dict(alpha=.42)),
    'trim_black': ('#0c0c0e', 0, .2, {}),
    'mirror': ('#c8ccd0', 1, .03, {}),
    'interior': ('#77767b', 0, .75, {}),
    'leather': ('#85848a', 0, .5, {}),
    'piping': ('#5a595e', 0, .5, {}),
    'belt': ('#1a1a1d', 0, .7, {}),
    'carpet': ('#5a585d', 0, .95, {}),
    'dash': ('#232328', 0, .62, {}),
    'cluster': ('#2c2c33', 0, .6, {}),
    'dial_face': ('#0c0c10', 0, .7, {}),
    'switch': ('#151518', 0, .38, {}),
    'key': ('#2a2a30', 0, .42, {}),
    'hub': ('#7a7d85', 0, .5, {}),
    'print': ('#f1f1ec', 0, .6, {}),
    'tint_red': ('#dd2a1d', 0, .4, {}),
    'tint_amber': ('#f2a21a', 0, .4, {}),
    'tint_green': ('#27c469', 0, .4, {}),
    'tint_blue': ('#2f5fe0', 0, .4, {}),
    'figures': ('#f1f1ec', 0, .6, {}),                        # instruments: these three light up together
    'figures_red': ('#d8322a', 0, .5, {}),
    'needle': ('#f6cf1c', 0, .5, {}),
    'lamp_main_bowl': ('#e8e9ec', 1, .12, {}),                # lamps: each circuit has its own material, dark until it is lit
    'lamp_main_bulb': ('#fff6e0', 0, .2, dict(emit=.3)),
    'lamp_fog_bowl': ('#e8e9ec', 1, .12, {}),
    'lamp_fog_bulb': ('#fff6e0', 0, .2, dict(emit=.3)),
    'lamp_side_bulb': ('#fff6e0', 0, .2, dict(emit=.3)),
    'lamp_turn_@_front': ('#d9781a', 0, .16, dict(coat=.6, emit=.10)),
    'lamp_turn_@_rear': ('#f27a10', .4, .28, dict(emit=.12)),
    'lamp_tail_in_@': ('#8a0f18', .5, .3, dict(emit=.05)),
    'lamp_tail_out': ('#8a0f18', .5, .3, dict(emit=.05)),
    'lamp_brake': ('#d81c1c', .3, .3, dict(emit=.14)),
    'lamp_reverse': ('#e9ebe8', .25, .25, dict(emit=.12)),
    'lamp_dome': ('#e9ebe8', .05, .3, {}),
    'lamp_hazard': ('#d3170f', 0, .22, dict(coat=.5)),
    'lamp_radio_lcd': ('#3c4016', 0, .3, {}),
    'lamp_radio_led': ('#4a1210', 0, .4, {}),
    **{'lamp_tell_' + n: (c, 0, .32, {}) for n, c in (('turn_l', '#0f3a20'), ('turn_r', '#0f3a20'), ('high_beam', '#141b38'), ('battery', '#380f0c'), ('brake_pad', '#36260c'), ('brake', '#380f0c'),
                                                      ('coolant', '#36260c'), ('oil', '#36260c'), ('bulb', '#380f0c'), ('washer', '#36260c'), ('abs', '#36260c'), ('srs', '#380f0c'))},
    'reflex': ('#8a0f18', .5, .3, {}),
    'buckle': ('#d3170f', 0, .22, dict(coat=.5)),
    'wood': ('#6e3a1a', 0, .22, dict(coat=.6)),
    'headliner': ('#e6e2d8', 0, .85, {}),
    'wheel': ('#222226', 0, .46, {}),
    'mat': ('#1b1b1e', 0, .85, {}),
    'plate': ('#26262a', 0, .45, {}),
    'under': ('#0e0e10', 0, .9, {}),
}
MATS |= {k.replace('@', s): v for k, v in list(MATS.items()) if '@' in k for s in 'lr'}
# material: relief, its strength, own colour picture
GRAIN = {'dash': ('vinyl', 1., True), 'interior': ('vinyl', .9, True), 'leather': ('leather', .9, True), 'piping': ('leather', .8, False), 'wheel': ('wheel', 1., True), 'carpet': ('carpet', 1., True), 'mat': ('vinyl', .8, False),
         'plastic': ('plastic', .8, False), 'switch': ('plastic', .5, False), 'key': ('plastic', .5, False), 'cluster': ('plastic', .9, False), 'dial_face': ('plastic', .5, False), 'headliner': ('fabric', .8, False)}
PICTURES = {}                                                 # name -> file, filled by build.py


def burr(n=640, seed=4):
    """Burr walnut as an RGB array that tiles: warped noise with eyes and fine figure."""
    r = np.random.default_rng(seed)
    def noise(f, rough=1.):                              # periodic noise band around frequency f
        k = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n))
        a = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * np.exp(-((k - f) / (f * .55 * rough)) ** 2)).real
        return a / a.std()
    y, x = np.mgrid[0:n, 0:n].astype(float)
    dx, dy = 26 * noise(4) + 9 * noise(11), 26 * noise(4) + 9 * noise(11)
    warp = lambda a: a[(y + dy).astype(int) % n, (x + dx).astype(int) % n]
    big, mid, fine = warp(noise(3)), warp(noise(12)), warp(noise(46))
    lines = np.sin(5.5 * warp(noise(5)) + 1.2 * mid)                     # contour figure
    v = .47 + .13 * big + .10 * mid + .055 * fine + .09 * lines
    eyes = np.clip(warp(noise(17)) - 1.75, 0, 1) * (warp(noise(4)) > .2)
    v = np.clip(v - .55 * eyes, 0, 1)
    ramp = np.array([[0, 30, 14, 7], [.25, 56, 27, 13], [.45, 94, 47, 21], [.62, 124, 67, 30], [.8, 148, 87, 42], [1, 170, 110, 60]])
    return np.stack([np.interp(v, ramp[:, 0], ramp[:, i]) for i in (1, 2, 3)], -1) / 255


def wood_texture(tree, bsdf, folder=None):
    img = bpy.data.images.get('w124-wood.jpg')
    if img is None:
        a = burr(); n = len(a)
        img = bpy.data.images.new('w124-wood.jpg', n, n)
        img.pixels.foreach_set(np.concatenate([a, np.ones((n, n, 1))], -1).astype('f').ravel())
        img.filepath_raw = os.path.join(folder or tempfile.gettempdir(), 'w124-wood.jpg'); img.file_format = 'JPEG'; img.save(); img.pack()
    t = tree.nodes.new('ShaderNodeTexImage'); t.image = img
    tree.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])


def grain(tree, bsdf, name):
    kind, k, own = GRAIN[name]
    def image(n, data):
        img = bpy.data.images.get(f'w124-{n}.jpg')
        if img is None:
            img = bpy.data.images.load(PICTURES[n]); img.pack()
            if data: img.colorspace_settings.name = 'Non-Color'
        t = tree.nodes.new('ShaderNodeTexImage'); t.image = img; return t.outputs['Color']
    if own: tree.links.new(image(name + '-color', False), bsdf.inputs['Base Color'])
    m = tree.nodes.new('ShaderNodeNormalMap'); m.inputs['Strength'].default_value = k; m.uv_map = 'UVMap'
    tree.links.new(image(kind + '-normal', True), m.inputs['Color']); tree.links.new(m.outputs['Normal'], bsdf.inputs['Normal'])


def rim_uv(me, turns=12):
    """Steering wheel rim: u along the rim, v round it, 0.5 on the inner side where the seam runs."""
    uv = me.uv_layers.new(name='UVMap'); q = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', q); q = q.reshape(-1, 3).astype(float)
    c = q.mean(0); ax = np.linalg.svd(q - c, full_matrices=False)[2]; p = (q - c) @ ax.T; R = np.hypot(p[:, 0], p[:, 1]); a = np.arctan2(p[:, 1], p[:, 0]) / (2 * np.pi)
    b = np.arctan2(p[:, 2], R - R.mean()) / (2 * np.pi)                   # 0 on the outside, +-0.5 inside
    for f in me.polygons:
        L = list(f.loop_indices); v = [me.loops[i].vertex_index for i in L]; u, w = a[v], b[v] % 1.
        u = u - np.round(u - u[0]); w = w - np.round(w - w[0])
        for i, x, y in zip(L, u, w): uv.data[i].uv = (x * turns, y)


def wood_uv(me, k=2.6):
    """Box projection, 1 / k metres per tile."""
    uv = me.uv_layers.new(name='UVMap')
    n = len(me.loops); vi = np.empty(n, 'i'); me.loops.foreach_get('vertex_index', vi)
    co = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[vi]
    ax = np.concatenate([[int(np.argmax(np.abs(p.normal)))] * p.loop_total for p in me.polygons]); ax = np.where(ax == 1, 2, ax)
    q = np.where((ax == 0)[:, None], co[:, [1, 2]], co[:, [0, 1]] - co[:, [2, 2]] * [0, 1])
    uv.data.foreach_set('uv', (q * k).astype('f').ravel())


def material(name):
    m = bpy.data.materials.get(name)
    if m: return m
    col, met, rough, ex = MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = lin(col)
    b.inputs['Metallic'].default_value = met
    b.inputs['Roughness'].default_value = rough
    if 'coat' in ex:
        b.inputs['Coat Weight'].default_value = ex['coat']
        b.inputs['Coat Roughness'].default_value = .04
    if 'emit' in ex:
        b.inputs['Emission Color'].default_value = lin(col)
        b.inputs['Emission Strength'].default_value = ex['emit']
    if 'alpha' in ex:
        b.inputs['Alpha'].default_value = ex['alpha']
        m.surface_render_method = 'BLENDED'
    if name == 'wood': wood_texture(m.node_tree, b)
    if name in GRAIN and PICTURES: grain(m.node_tree, b, name)
    m.diffuse_color = lin(col)
    return m


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'; s.unit_settings.length_unit = 'MILLIMETERS'


def realize(quads=True):
    """Turn collected parts into objects. Blender axes: +X = car's left, -Y = front, +Z up, metres."""
    mid = (mk.XV[1] + mk.XV[2]) / 2
    cols = {}
    objs = []
    for p in mk.PARTS:
        g = p['group']
        if g not in cols:
            cols[g] = bpy.data.collections.new(g); bpy.context.scene.collection.children.link(cols[g])
        V = np.c_[p['V'][:, 1], p['V'][:, 0] - mid, p['V'][:, 2]] / 1000
        me = bpy.data.meshes.new(p['name'])
        F = [tuple(int(i) for i in f[::-1]) for f in p['F']]
        me.from_pydata(V.tolist(), [], F)
        N = p['N']
        bm = bmesh.new(); bm.from_mesh(me)
        if N is not None:
            nl = bm.verts.layers.float_vector.new('n')
            bm.verts.ensure_lookup_table()
            for v, n in zip(bm.verts, N): v[nl] = (n[1], n[0], n[2])
        bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
        if quads:
            tris = [f for f in bm.faces if len(f.verts) == 3]
            bmesh.ops.join_triangles(bm, faces=tris, angle_face_threshold=.25, angle_shape_threshold=.7)
        if N is None:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces) if p.get('recalc') else None
            nn = None
        else:
            nn = [tuple(v[nl]) for v in bm.verts]
            bm.verts.layers.float_vector.remove(nl)
        bm.to_mesh(me); bm.free()
        for poly in me.polygons: poly.use_smooth = True
        if nn is not None:
            me.normals_split_custom_set_from_vertices(nn)
        elif p['smooth'] is not None:
            me.set_sharp_from_angle(angle=math.radians(p['smooth']))
        me.materials.append(material(p['mat']))
        if p['mat'] == 'wood': wood_uv(me)
        elif p['mat'] == 'wheel': rim_uv(me)
        elif p['mat'] in GRAIN and PICTURES: wood_uv(me, 1000 / textures.SIZE[GRAIN[p['mat']][0]][1])
        o = bpy.data.objects.new(p['name'], me)
        cols[g].objects.link(o); objs.append(o)
        if 'origin' in p:
            c = Vector((p['origin'][1] / 1000, (p['origin'][0] - mid) / 1000, p['origin'][2] / 1000))
            for v in me.vertices: v.co -= c
            o.location = c
    return objs


def hierarchy(objs):
    """Parent the parts to one empty per group. The wheel empties sit on the hubs, so a wheel turns about its axle (local X)."""
    link = bpy.context.scene.collection.objects.link
    root = bpy.data.objects.new('Mercedes_W124', None); root.empty_display_size = .3; link(root)
    empties = {}
    for o in objs:
        g = o.users_collection[0].name
        if g not in empties:
            e = empties[g] = bpy.data.objects.new('grp_' + g, None)
            e.empty_display_size = .1; e.parent = root
            if g.startswith('wheel'): e.location = o.location
            bpy.data.collections[g].objects.link(e)
        o.parent = empties[g]
        if g.startswith('wheel'): o.location = (0, 0, 0)
    from . import rig
    rig.nodes(objs, empties['interior']); rig.spots(objs, empties['lamps'])
    bpy.context.view_layer.update()


def export(stem):
    """GLB (+Y up, car facing +Z), FBX and OBJ. Call before studio() so that only the car is written."""
    from . import rig
    img = bpy.data.images.get('w124-wood.jpg')
    if img:                                              # the pictures lie next to the files that refer to them
        img.filepath_raw = os.path.join(os.path.dirname(stem), img.name); img.save()
    rig.save(os.path.join(os.path.dirname(stem), 'w124-rig.json'))
    bpy.ops.export_scene.gltf(filepath=stem + '.glb', export_format='GLB', export_animations=False, export_yup=True)
    bpy.ops.export_scene.fbx(filepath=stem + '.fbx', object_types={'EMPTY', 'MESH'}, mesh_smooth_type='FACE', path_mode='COPY', embed_textures=True, add_leaf_bones=False, bake_anim=False)
    bpy.ops.wm.obj_export(filepath=stem + '.obj', export_materials=True, path_mode='STRIP')


def studio(res=(1280, 720), samples=48, floor=True, world=.55):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples
    s.cycles.use_denoising = True; s.cycles.max_bounces = 7; s.cycles.transparent_max_bounces = 12
    s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .03
    s.render.resolution_x, s.render.resolution_y = res
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (.32, .34, .38, 1); bg.inputs[1].default_value = world

    def area(loc, rot, size, e, col=(1, 1, 1)):
        l = bpy.data.lights.new('softbox', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = e; l.color = col
        o = bpy.data.objects.new('softbox', l); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
        s.collection.objects.link(o)
    area((0, 0, 4.2), (0, 0, 0), (2.2, 6.5), 260)
    area((5.2, -1, 2.0), (0, 75, 0), (2.0, 7), 230, (1, .97, .93))
    area((-5.2, 0, 2.2), (0, -72, 0), (1.4, 7), 150, (.9, .95, 1))
    area((0, -7, 2.4), (72, 0, 0), (5, 1.4), 170)
    area((0, 7, 2.6), (-70, 0, 0), (5, 1.4), 170)
    if floor:
        me = bpy.data.meshes.new('floor'); k = 40
        me.from_pydata([(-k, -k, 0), (k, -k, 0), (k, k, 0), (-k, k, 0)], [], [(0, 1, 2, 3)])
        m = bpy.data.materials.new('floor'); m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (.035, .036, .04, 1); b.inputs['Roughness'].default_value = .38
        me.materials.append(m)
        s.collection.objects.link(bpy.data.objects.new('floor', me))


def camera(eye, target, lens=50., ortho=None):
    s = bpy.context.scene
    c = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', c); s.collection.objects.link(o)
    o.location = eye
    o.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    c.lens = lens; c.clip_end = 200; c.clip_start = .01
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    s.camera = o


def shoot(path, eye, target, lens=50., ortho=None, res=None):
    camera(eye, target, lens, ortho)
    s = bpy.context.scene
    if res: s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
