"""Overlay orthographic renders on the reference drawing: python check_blueprint.py blueprint.png out_dir"""
import sys
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image
import render
bp = Image.open(sys.argv[1]).convert('L'); out = sys.argv[2]
s, cam = render.setup(900, 6); cam.data.type = 'ORTHO'
bpy.data.objects['floor'].hide_render = True
for name, box, mm, loc, d in (('side', (0, 0, 1740, 715), 2.806, lambda k: (12, 1.543, .981), (-1, 0, 0)), ('front', (1740, 0, 2529, 715), 2.83, lambda k: (.018, -12, .983), (0, 1, 0))):
    c = bp.crop(box); s.render.resolution_x, s.render.resolution_y = c.size; cam.data.ortho_scale = max(c.size) * mm / 1000
    cam.location = loc(0); cam.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler(); s.render.filepath = f'{out}/bp_{name}.png'; bpy.ops.render.render(write_still=True)
    r = np.asarray(Image.open(s.render.filepath).convert('RGB')).astype(float); k = np.asarray(c).astype(float)[..., None] / 255
    Image.fromarray((r * k + np.array([255, 30, 30]) * (1 - k)).clip(0, 255).astype('uint8')).save(f'{out}/bp_{name}.png')
