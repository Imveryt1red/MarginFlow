#!/usr/bin/env python3
"""GLB for the web viewer: the model of build.py plus baked ambient occlusion in vertex colours and a ground shadow.
The pictures stay outside the GLB, so that both versions of the model share them.

python web.py OUTDIR/mercedes-w124.blend viewer/w124.glb
"""
import json, struct, sys
import bpy, bmesh
import numpy as np


SOFT = ('leather', 'interior', 'carpet', 'dash', 'headliner', 'piping', 'wood')      # broad cabin surfaces, where sampling noise would show as stains


def smooth(me, c, n=10):
    """Average the baked shade along the mesh edges."""
    e = np.empty(len(me.edges) * 2, 'i'); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
    p = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', p); p = p.reshape(-1, 3)
    w = 1 / np.maximum(np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1), .004)      # near neighbours count more
    W = np.bincount(e.ravel(), np.repeat(w, 2), len(p))
    for _ in range(n):
        s = np.stack([np.bincount(e[:, 0], w * c[e[:, 1], k], len(p)) + np.bincount(e[:, 1], w * c[e[:, 0], k], len(p)) for k in range(4)], 1)
        c = np.where(W[:, None] > 0, .4 * c + .6 * s / np.maximum(W, 1e-9)[:, None], c)
    return c.astype('f')


def strip(path):
    """Take the pictures out of a GLB and keep the texture coordinates."""
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); data = b[28 + n:]
    gone = {i['bufferView'] for i in j.pop('images', [])}; out = b''; new = {}; views = []
    for k, v in enumerate(j['bufferViews']):
        if k in gone: continue
        out += b'\0' * (-len(out) % 4); a = v.get('byteOffset', 0); new[k] = len(views); views.append({**v, 'byteOffset': len(out)}); out += data[a:a + v['byteLength']]
    for a in j['accessors']: a['bufferView'] = new[a['bufferView']]
    for m in j['materials']:
        m.pop('normalTexture', None); m['pbrMetallicRoughness'].pop('baseColorTexture', None)
    for k in ('textures', 'samplers'): j.pop(k, None)
    out += b'\0' * (-len(out) % 4); j['bufferViews'] = views; j['buffers'] = [{'byteLength': len(out)}]; t = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode(); t += b' ' * (-len(t) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(out)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(out), b'BIN\0') + out)


def main(src, dst, samples=48):
    bpy.ops.wm.open_mainfile(filepath=src)
    s = bpy.context.scene
    for o in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA') or o.name == 'floor']:
        bpy.data.objects.remove(o)
    car = [o for o in bpy.data.objects if o.type == 'MESH']
    # one mesh per material and moving node: fewer bakes here, fewer draw calls in the browser
    sets = {}
    for o in car:
        g = o.parent.name if o.parent.name.startswith(('mov_', 'grp_wheel')) else ''
        sets.setdefault((g, o.data.materials[0].name), []).append(o)
    car = []
    for (g, m), L in sets.items():
        for o in bpy.context.selected_objects: o.select_set(False)
        for o in L: o.select_set(True)
        bpy.context.view_layer.objects.active = L[0]
        if len(L) > 1: bpy.ops.object.join()
        L[0].name = f'{g or "body"}_{m}'; car.append(L[0])
    clear = [o for o in car if o.data.materials[0].name.startswith(('glass', 'lens'))]
    # ground sheet that receives the contact shadow
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=84, y_segments=144, size=.5)
    for v in bm.verts: v.co.x *= 4.6; v.co.y *= 7.8
    me = bpy.data.meshes.new('GroundShadow'); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new('shadow'); me.materials.append(m)
    ground = bpy.data.objects.new('GroundShadow', me); s.collection.objects.link(ground)
    bake = [o for o in car if o not in clear] + [ground]
    for o in clear: o.hide_render = True                    # glass casts no occlusion
    for o in bake:
        a = o.data.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT'); o.data.color_attributes.active_color = a
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples
    s.world.light_settings.distance = 1.6
    # trim lies on the panels: bake them without it, or the covered points would bleed dark spots
    trim = [o for o in bake if o.data.materials[0].name in ('chrome', 'seal')]
    for hidden, L in ((trim, [o for o in bake if o not in trim]), ([], trim)):
        for o in trim: o.hide_render = o in hidden
        for o in bake: o.select_set(o in L)
        bpy.context.view_layer.objects.active = L[0]
        bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    for o in bake:                                          # clean up points that lie inside other parts
        c = np.empty(len(o.data.vertices) * 4, 'f'); a = o.data.color_attributes['AO']; a.data.foreach_get('color', c)
        c = np.nan_to_num(c)
        if o.data.materials[0].name in SOFT: c = smooth(o.data, c.reshape(-1, 4)).ravel()
        a.data.foreach_set('color', c)
    for o in clear: o.hide_render = False
    bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_animations=False, export_image_format='AUTO', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
    strip(dst)


if __name__ == '__main__':
    main(*sys.argv[1:3])
