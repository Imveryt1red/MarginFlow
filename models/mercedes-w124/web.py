#!/usr/bin/env python3
"""GLB for the web viewer: the model of build.py plus baked ambient occlusion in vertex colours and a ground shadow.

python web.py OUTDIR/mercedes-w124.blend viewer/w124.glb
"""
import sys
import bpy, bmesh
import numpy as np


def main(src, dst, samples=48):
    bpy.ops.wm.open_mainfile(filepath=src)
    s = bpy.context.scene
    for o in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA') or o.name == 'floor']:
        bpy.data.objects.remove(o)
    car = [o for o in bpy.data.objects if o.type == 'MESH']
    # one mesh per material (and per wheel): fewer bakes here, fewer draw calls in the browser
    sets = {}
    for o in car:
        g = o.parent.name if 'wheel' in o.parent.name else ''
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
        c = np.nan_to_num(c); a.data.foreach_set('color', c)
    for o in clear: o.hide_render = False
    bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_texcoords=False, export_animations=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)


if __name__ == '__main__':
    main(*sys.argv[1:3])
