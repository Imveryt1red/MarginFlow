"""Bake vertex ambient occlusion, render the ground shadow and write the GLB files."""
import os, sys, time
import bpy
import numpy as np
OUT = os.environ.get('G63_OUT', '/tmp/g63')
bpy.ops.wm.open_mainfile(filepath=f'{OUT}/g63.blend'); S = bpy.context.scene
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = int(os.environ.get('G63_AO', '24')); W = S.world or bpy.data.worlds.new('w'); S.world = W; W.light_settings.distance = .55
SEE = {'glass', 'glass_tint', 'lens', 'lens_red', 'lens_amber', 'led_white', 'led_red', 'screen', 'dials', 'clock', 'ambient'}
mesh = [o for o in bpy.data.objects if o.type == 'MESH']; mat = lambda o: o.data.materials[0].name
top = lambda o: o if not o.parent or not o.parent.parent else top(o.parent)


def grp(o):
    p = o
    while p and not (p.name.startswith(('wheel', 'brake')) and p.type == 'EMPTY'): p = p.parent
    return p.name.split('_')[0] if p else 'car'


for o in mesh: o.hide_viewport = False; o.hide_set(False)


def bake(sel, show):
    for o in mesh: o.hide_render = o not in show; o.select_set(False)
    bpy.context.view_layer.update()
    for o in sel:
        a = o.data.color_attributes.new('bake', 'FLOAT_COLOR', 'POINT'); o.data.color_attributes.active_color = a; o.select_set(True)
    bpy.context.view_layer.objects.active = sel[0]; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    for o in sel:
        me = o.data; a = me.color_attributes['bake']; v = np.empty(len(me.vertices) * 4, 'f4'); a.data.foreach_get('color', v); me.color_attributes.remove(a)
        b = me.attributes.new('_ao', 'FLOAT', 'POINT'); b.data.foreach_set('value', np.clip(v[::4], 0, 1))


t = time.time(); G = {o: grp(o) for o in mesh}; solid = lambda o: mat(o) not in SEE
car = [o for o in mesh if G[o] == 'car' and solid(o)]; w22 = [o for o in mesh if G[o] in ('wheelB', 'brake') and solid(o)]
bake(car, car + w22); print('car AO', round(time.time() - t, 1), flush=True)
for k in ('wheelA', 'wheelB', 'brake'):
    first = [o for o in mesh if G[o] == k and solid(o) and o.parent.name.endswith('_FL')]; bake(first, first + ([o for o in mesh if G[o] == 'brake' and o.parent.name.endswith('_FL')] if k != 'brake' else []))
print('wheels AO', round(time.time() - t, 1), flush=True)
bpy.ops.object.select_all(action='DESELECT')

# ground shadow: the car is invisible to the camera, only its occlusion is seen
for o in mesh: o.hide_render = G[o] == 'wheelA' or not solid(o); o.visible_camera = False
me = bpy.data.meshes.new('g'); me.from_pydata([(-4, -3.2, 0), (4, -3.2, 0), (4, 6.2, 0), (-4, 6.2, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new('g', me); S.collection.objects.link(g)
m = bpy.data.materials.new('g'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (.8, .8, .8, 1); b['Roughness'].default_value = 1; b['Specular IOR Level'].default_value = 0; me.materials.append(m)
W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); W.node_tree.nodes['Background'].inputs[1].default_value = 1
c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(c); S.camera = c; c.location = (0, 1.5, 20); c.data.type = 'ORTHO'; c.data.ortho_scale = 9.4
S.render.resolution_x, S.render.resolution_y = 436, 512; S.cycles.samples = 48; S.cycles.use_denoising = True; S.view_settings.view_transform = 'Raw'; S.render.image_settings.file_format = 'OPEN_EXR'; S.render.filepath = f'{OUT}/shadow.exr'; bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(f'{OUT}/shadow.exr'); a = np.array(im.pixels[:]).reshape(512, 436, 4)[::-1, :, 0]; a = np.clip(1 - a / np.percentile(a, 97), 0, 1)
from PIL import Image
ed = np.minimum(np.minimum(np.linspace(0, 1, 436), np.linspace(1, 0, 436))[None] * 9, np.minimum(np.linspace(0, 1, 512), np.linspace(1, 0, 512))[:, None] * 9).clip(0, 1)
al = (a * ed * 255).astype('uint8'); Image.merge('LA', (Image.new('L', (436, 512), 0), Image.fromarray(al))).save(f'{OUT}/shadow.png'); print('shadow', al.max(), round(time.time() - t, 1), flush=True)
bpy.data.objects.remove(g); bpy.data.objects.remove(c)
for o in mesh: o.visible_camera = True; o.hide_render = G[o] == 'wheelA'

kw = dict(export_format='GLB', export_yup=True, export_attributes=True, export_vertex_color='NONE', export_materials='EXPORT', export_cameras=False, export_lights=False, export_animations=False, export_extras=False, export_texcoords=True, export_normals=True)
bpy.ops.export_scene.gltf(filepath=f'{OUT}/viewer-raw.glb', **kw)                                       # both wheel sets
for o in list(bpy.data.objects):
    if o.name.startswith('wheelA'): bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=f'{OUT}/g63-raw.glb', **kw); print('done', round(time.time() - t, 1))
