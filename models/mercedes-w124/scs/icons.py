"""Small pictures for the workshop screens, the brand plate and the mod manager, all drawn from the mod's own files."""
import os
import numpy as np
from . import mid
from .defs import PAINTS

W, H = 256, 128


def views(root, out, only=None):
    """Render the pictures that show a part of the car."""
    from . import look
    home = '/vehicle/truck/mercedes_w124'; I = np.eye(4); jobs = {
        'car': (lambda s: look.car(s), (-4.3, 1.25, -5.4), (-.25, .62, .05), 37), 'interior': (lambda s: look.car(s, inside=True, speed=.33, rpm=.35, coolant=.5, oil=.66, economy=.2), None, None, 74),
        'lamp': (lambda s: look.car(s), (-1.5, .95, -3.6), (-.62, .60, -2.05), 26), 'tyre': (lambda s: s.put(home + '/wheel/tyre', part='left'), (-1.1, .25, -.75), (0, 0, 0), 52), 'disc': (lambda s: s.put(home + '/wheel/disc', part='left'), (-1.1, .12, -.35), (0, 0, 0), 42),
        'wheel_st': (lambda s: s.put(home + '/steering/steering'), (-.12, .08, .85), (0, 0, 0), 54), 'mod': (lambda s: look.car(s), (-3.5, 1.15, -4.7), (0, .62, -.1), 34)}
    for n in only or jobs:
        put, e, t, fov = jobs[n]; st = look.Stage(root, lights=.4); got = put(st); size = (552, 324) if n == 'mod' else (2 * W, 2 * H)
        if e is None: e = got[0] + [.12, .02, .12]; t = e + [.12, -.30, -1]
        st.shoot(f'{out}/{n}.png', e, t, fov, size, 48, 3., .7, 1.2 if n == 'interior' else .35)


def drawn(out):
    """Engine, gearbox and paint samples as plain drawings."""
    from PIL import Image, ImageDraw
    k = 4; new = lambda: Image.new('RGBA', (W * k, H * k), (52, 56, 60, 255)); L = (226, 228, 230, 255); done = {}
    im = new(); d = ImageDraw.Draw(im)
    for i in range(6): x = (44 + i * 30) * k; d.rounded_rectangle((x, 26 * k, x + 18 * k, 52 * k), 3 * k, fill=L); d.line((x + 9 * k, 52 * k, x + 9 * k, 84 * k), fill=L, width=5 * k); d.ellipse((x + 1 * k, 80 * k, x + 17 * k, 96 * k), outline=L, width=4 * k)
    d.rectangle((36 * k, 100 * k, 220 * k, 106 * k), fill=L); done['engine'] = im
    im = new(); d = ImageDraw.Draw(im); d.line((128 * k, 18 * k, 128 * k, 110 * k), fill=L, width=5 * k)
    for i in range(6): y = (20 + i * 17) * k; d.ellipse((128 * k - 6 * k, y - 6 * k, 128 * k + 6 * k, y + 6 * k), fill=(200, 60, 50, 255) if i == 3 else L)
    done['gearbox'] = im
    for f, _, h, metal in PAINTS + [('own', '', None, .5)]:
        c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) if h else np.stack(np.broadcast_arrays(*(127 + 105 * np.cos(np.linspace(0, 6.28, W * k) - p) for p in (0, 2.1, 4.2))), -1)
        y, x = np.mgrid[0:H * k, 0:W * k] / k; shine = np.exp(-((y - 40 - 8 * np.sin(x / 80)) / 14) ** 2)[..., None]; a = np.broadcast_to(c, (H * k, W * k, 3)) * (.75 + .45 * np.exp(-((y - 64) / 60) ** 2))[..., None]; a = a + (255 - a) * shine * (.35 + .2 * metal)
        done['paint_' + f] = Image.fromarray(np.dstack([np.clip(a, 0, 255), np.full(a.shape[:2], 255)]).astype('u1'), 'RGBA')
    for n, im in done.items(): im.resize((W, H), Image.LANCZOS).save(f'{out}/{n}.png')


def finish(src, base):
    """Pictures -> /material/ui/accessory/w124 as TGA with their settings."""
    from PIL import Image
    d = base + '/material/ui/accessory/w124'; os.makedirs(d, exist_ok=True)
    for f in sorted(os.listdir(src)):
        n = f[:-4]
        if n == 'mod': Image.open(f'{src}/{f}').convert('RGB').resize((276, 162), Image.LANCZOS).save(base + '/mod_icon.jpg', quality=92); continue
        Image.open(f'{src}/{f}').convert('RGBA').resize((W, H), Image.LANCZOS).save(f'{d}/{n}.tga'); mid.tobj(f'{d}/{n}', n + '.tga', False, mips=False); open(f'{d}/{n}.mat', 'w', newline='\n').write(f'material : "ui"\n{{\n\ttexture : "{n}.tobj"\n\ttexture_name : "texture"\n}}\n')


def plate(base):
    """Name plate of the brand page; the European game brings its own."""
    from PIL import Image, ImageDraw, ImageFont
    d = base + '/material/ui/brand_logo'; os.makedirs(d, exist_ok=True); im = Image.new('RGBA', (512, 256), (0, 0, 0, 0)); ImageDraw.Draw(im).text((256, 128), 'W124', font=ImageFont.load_default(170), fill=(235, 236, 238, 255), anchor='mm')
    im.resize((128, 64), Image.LANCZOS).save(d + '/mercedes.tga'); mid.tobj(d + '/mercedes', 'mercedes.tga', False, mips=False); open(d + '/mercedes.mat', 'w', newline='\n').write('material : "ui"\n{\n\ttexture : "mercedes.tobj"\n\ttexture_name : "texture"\n}\n')


if __name__ == '__main__':
    import sys
    views(sys.argv[1], sys.argv[2], sys.argv[3:])
