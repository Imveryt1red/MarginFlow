"""Renders: python render.py out_dir token[,token...] [width] [samples]

Tokens are applied in order: a name from VIEWS renders that view, `L` adds soft cabin light, `A` / `B` picks the
20" / 22" wheels, `door_FL=-68` turns a pivot (degrees), `paint#8d0d18` recolours a material, `stage#f3b3a6` puts the
car on a flat backdrop of that colour.
"""
import math, os, sys
import bpy
from mathutils import Vector
OUT = os.environ.get('G63_OUT', '/tmp/g63')
VIEWS = {
 'd1': ((2.6, 5.0, 1.75), (.75, 3.4, 1.45), 60), 'd2': ((3.4, 3.4, 1.7), (.8, 3.2, 1.4), 50),
 'c1': ((-2.0, -2.6, .55), (-.75, -.6, .55), 60), 'c2': ((1.6, -1.6, 2.1), (.75, .1, 1.1), 50), 'c3': ((2.3, -.6, 1.5), (.95, .85, 1.25), 60), 'c4': ((2.6, 1.0, .9), (.85, 2.2, .45), 45),  # camera, target, focal length
 'front34': ((-3.3, -4.6, 1.55), (0, .95, .92), 42), 'front34l': ((3.5, -4.3, 1.5), (0, .95, .92), 42), 'rear34': ((3.6, 7.3, 1.7), (0, 2.1, .92), 42), 'side': ((9.5, 1.45, 1.1), (0, 1.45, .95), 50),
 'front': ((0, -8.5, 1.05), (0, 0, .98), 62), 'rear': ((0, 11.6, 1.1), (0, 3, .98), 62), 'top': ((0.01, 1.4, 9), (0, 1.4, 0), 50),
 'lamp': ((1.25, -2.1, 1.12), (.45, -.7, .88), 55), 'grille': ((-.35, -2.6, .98), (0, -.78, .86), 60), 'tail': ((1.35, 5.1, 1.0), (.62, 3.6, .72), 60),
 'wheel': ((2.75, -.5, .62), (.9, 0, .42), 60), 'wheel2': ((2.4, -1.1, .55), (.92, 0, .42), 62), 'cabin': ((0, 1.98, 1.50), (.02, .7, 1.05), 17), 'dash': ((.05, 1.75, 1.45), (.08, .8, 1.10), 22), 'seats': ((.62, .86, 1.60), (-.15, 2.3, .95), 18),
 'rearseat': ((-.35, 1.45, 1.62), (.1, 2.7, .95), 18), 'wheelhouse': ((.39, 1.62, 1.42), (.39, 1.0, 1.18), 26), 'doorL': ((3.6, 1.5, 1.45), (0, 1.55, 1.0), 34), 'card': ((-.5, 1.5, 1.35), (.85, 1.15, 1.0), 20), 'boot': ((1.0, 5.6, 1.6), (0, 2.8, 1.0), 34)}


def setup(w, spp):
    bpy.ops.wm.open_mainfile(filepath=f'{OUT}/g63.blend'); s = bpy.context.scene
    s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = spp; c.use_denoising = True; c.max_bounces = 6; c.transparent_max_bounces = 12; c.use_adaptive_sampling = True
    s.render.resolution_x = w; s.render.resolution_y = int(w * .6); s.render.threads_mode = 'AUTO'; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast' if False else 'None'
    W = bpy.data.worlds.new('w'); s.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.55, .60, .66, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .55
    def area(loc, tgt, sx, sy, e):
        l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy = sx, sy, e; o = bpy.data.objects.new('a', l); o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o)
    area((0, 1.4, 5.2), (0, 1.4, 0), 3.2, 7, 420); area((-6, -2, 3), (0, 1, .8), 1.2, 6, 260); area((6, 1, 2.6), (0, 1.4, .8), 1.0, 7, 260); area((0, -7, 2.8), (0, 0, .8), 5, 1, 160); area((0, 10, 2.8), (0, 3, .8), 5, 1, 160)
    me = bpy.data.meshes.new('floor'); me.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new('floor'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (.16, .165, .17, 1); b['Roughness'].default_value = .45; me.materials.append(m); s.collection.objects.link(bpy.data.objects.new('floor', me))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam; cam.data.clip_start = .02; return s, cam


def pose(name, deg):
    o = bpy.data.objects.get(name)
    if o: o.rotation_euler[2] = math.radians(deg)


if __name__ == '__main__':
    out, views = sys.argv[1], sys.argv[2].split(','); stage = None; w = int(sys.argv[3]) if len(sys.argv) > 3 else 900; spp = int(sys.argv[4]) if len(sys.argv) > 4 else 24
    s, cam = setup(w, spp); os.makedirs(out, exist_ok=True)
    for v in views:
        if v == 'L':                                                                # soft cabin light for inspecting the interior
            for y, z, e in ((1.15, 1.77, 9), (1.95, 1.77, 11), (2.9, 1.77, 9)):
                l = bpy.data.lights.new('c', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy = 1.1, .7, e; o = bpy.data.objects.new('c', l); o.location = (0, y, z); s.collection.objects.link(o)
            continue
        if v in ('A', 'B'):
            for o in bpy.data.objects:
                p = o
                while p and not p.name.startswith('wheel'): p = p.parent
                if p: o.hide_render = p.name[5] != v; o.hide_viewport = False
            continue
        if v.startswith('stage#'):
            stage = v[6:]; bpy.data.objects['floor'].is_shadow_catcher = True; s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'; continue
        if '#' in v:
            k, h = v.split('#'); c = [(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]; bpy.data.materials[k].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*c, 1); continue
        if '=' in v: k, d = v.split('='); pose(k, float(d)); continue
        loc, tgt, f = VIEWS[v]; cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = f
        s.render.filepath = f'{out}/{v}.png'; bpy.ops.render.render(write_still=True)
        if stage:
            from PIL import Image
            im = Image.open(s.render.filepath).convert('RGBA'); bg = Image.new('RGBA', im.size, '#' + stage); bg.alpha_composite(im); bg.convert('RGB').save(f'{out}/{v}.jpg', quality=90); os.remove(s.render.filepath)
