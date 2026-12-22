"""Blender side: materials, object creation, studio, export."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector
from . import meshkit as mk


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
    'bulb': ('#fff6e0', 0, .2, dict(emit=.6)),
    'amber': ('#d9781a', 0, .16, dict(coat=.6, emit=.10)),
    'lens_red': ('#a60d18', 0, .05, dict(alpha=.5)),
    'lens_amber': ('#d9660c', 0, .05, dict(alpha=.42)),
    'optic_red': ('#8a0f18', .5, .3, dict(emit=.05)),
    'optic_brake': ('#d81c1c', .3, .3, dict(emit=.14)),
    'optic_amber': ('#f27a10', .4, .28, dict(emit=.12)),
    'optic_white': ('#e9ebe8', .25, .25, dict(emit=.12)),
    'trim_black': ('#0c0c0e', 0, .2, {}),
    'mirror': ('#c8ccd0', 1, .03, {}),
    'interior': ('#363539', 0, .8, {}),
    'leather': ('#454348', 0, .6, {}),
    'wood': ('#4a2a18', 0, .3, dict(coat=.8)),
    'dial': ('#e6e2d8', 0, .5, {}),
    'plate': ('#26262a', 0, .45, {}),
    'under': ('#0e0e10', 0, .9, {}),
}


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
    bpy.context.view_layer.update()


def export(stem):
    """GLB (+Y up, car facing +Z), FBX and OBJ. Call before studio() so that only the car is written."""
    bpy.ops.export_scene.gltf(filepath=stem + '.glb', export_format='GLB', export_texcoords=False, export_animations=False, export_yup=True)
    bpy.ops.export_scene.fbx(filepath=stem + '.fbx', object_types={'EMPTY', 'MESH'}, mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
    bpy.ops.wm.obj_export(filepath=stem + '.obj', export_uv=False, export_materials=True)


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
