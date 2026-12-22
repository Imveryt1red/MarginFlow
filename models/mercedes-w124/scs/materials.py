"""Materials of the car for the SCS engine: one palette picture for all plain colours, a few tiled pictures, a lamp mask."""
import os
import numpy as np
from w124.scene import MATS, burr
from w124 import textures

HOME = '/vehicle/truck/mercedes_w124'
CAR, CAB = '/material/environment/vehicle_reflection', '/material/environment/interior_reflection'
N, CELL = 16, 16                                                 # palette: 16 x 16 cells of 16 pixels

# material of the model -> material of the game, outside the car and in the cabin
OUT = {**dict.fromkeys(('cladding', 'hubcap', 'trim_black', 'steel', 'lamp_dome'), 'gloss'), **dict.fromkeys(('chrome', 'badge', 'alloy', 'reflector', 'mirror'), 'chrome'),
       'paint': 'paint', 'glass': 'glass', 'lens': 'lens', 'lens_red': 'lens_red', 'lens_amber': 'lens_amber'}
IN = {**dict.fromkeys(('chrome', 'steel', 'alloy', 'mirror'), 'cab_chrome'), 'dash': 'dash', 'mat': 'dash', 'interior': 'vinyl', 'leather': 'leather', 'piping': 'leather', 'wheel': 'rim', 'carpet': 'carpet', 'wood': 'wood',
      **dict.fromkeys(('figures', 'figures_red', 'needle'), 'lit'), 'print': 'lit2', 'glass': 'cab_glass'}
TINT = {'mat': .62, 'piping': .66}                               # share the picture of another material, darker
LAMP = {'lamp_main_bowl': (0, .30, .30, 0), 'lamp_main_bulb': (0, 1, 1, 0), 'lamp_side_bulb': (0, 0, 0, 1), 'lamp_turn_l_front': (1, 0, 0, 0), 'lamp_turn_r_front': (1, 0, 0, 0), 'lamp_turn_l_rear': (1, 0, 0, 0), 'lamp_turn_r_rear': (1, 0, 0, 0),
        'lamp_tail_in_l': (0, 0, 0, .8), 'lamp_tail_in_r': (0, 0, 0, .8), 'lamp_tail_out': (0, 0, 0, .8), 'lamp_brake': (0, 1, 0, 0), 'lamp_reverse': (0, 0, 1, 0)}          # mask: turn, high beam or brake, low beam or reverse, side
OWN = {'chrome': '#6a6b70', 'badge': '#7c7d82', 'mirror': '#3c3f43', 'reflector': '#8a8b90', 'alloy': '#77787d', 'steel': '#4c4c50', 'lamp_main_bowl': '#77787c', 'lamp_fog_bowl': '#77787c', 'lamp_tell_off': '#17171a'}          # reflecting ones start darker: the surroundings are added on top
SHINE = {'chrome': 1., 'badge': .9, 'mirror': 1., 'reflector': 1., 'alloy': .7, 'steel': .6, 'hubcap': .75, 'cladding': .45, 'trim_black': .6}
TELL = {'high_beam': '#3f74ff', 'battery': '#ff2a18', 'brake_pad': '#ffa21a', 'brake': '#ff2a18', 'coolant': '#ff2a18', 'oil': '#ff2a18', 'bulb': '#ffa21a', 'washer': '#ffa21a', 'abs': '#ffa21a', 'srs': '#ff2a18', 'turn_l': '#22d868', 'turn_r': '#22d868'}

names = [n for n in MATS if '@' not in n and not n.startswith('lamp_tell')] + ['lamp_tell_off'] + ['tell_' + t for t in TELL]
assert len(names) <= N * N
CELLS = {n: (i % N, i // N) for i, n in enumerate(names)}
rgb = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]
lin = lambda h: tuple(round(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4, 4) for v in (c / 255 for c in rgb(h)))


def cell(name, tile=(0, 0)):
    """Texture coordinate (v up) of a palette colour."""
    name = 'lamp_tell_off' if name.startswith('lamp_tell') else name; x, y = CELLS[name]
    return np.array([(x + .5) / N + tile[0], 1 - (y + .5) / N + tile[1]])


MASKS = sorted({v for v in LAMP.values()} | {(0, 0, 0, 0)})
def mask(name, side, rear):
    """Second texture coordinate of a lamp: the cell of its circuits in the tile of its corner of the car."""
    i = MASKS.index(LAMP.get(name, (0, 0, 0, 0))); return np.array([(i % 4 + .5) / 4 + 2 * rear + side, 1 - (i // 4 + .5) / 4])


def spec(diffuse=1., specular=.2, shininess=40., ambient=0., **kw):
    t = lambda v: (float(v),) * 3 if not isinstance(v, tuple) else v
    return {'diffuse': t(diffuse), 'specular': t(specular), 'shininess': float(shininess), 'add_ambient': float(ambient), 'reflection': 0., **kw}


base = lambda n: ('texture_base', f'{HOME}/{n}'); PAL = base('texture/palette')
grain = lambda n, s, sh, k: dict(effect='eut2.dif.spec.tsnmap', attributes=spec(1., s, sh), textures=[base(f'texture/{n}'), ('texture_nmap', f'{HOME}/texture/{k}_n')], tangent=True)
env = lambda v: {'env_factor': (v,) * 3}
GLASS = lambda tint, pic, refl: dict(effect='eut2.glass', attributes={'diffuse': (1.,) * 3, 'specular': (.6,) * 3, 'shininess': 60., 'add_ambient': 0., 'fresnel': (.2, .9), 'tint': tint, 'tint_opacity': 0.}, textures=[base('texture/' + pic), ('texture_reflection', refl)])
TABLE = {
    'paint': dict(effect='eut2.truckpaint.airbrush.altuv', uvs=3, attributes={**{k: v for k, v in spec(1., 1.5, 250.).items() if k != 'reflection'}, **env(.3), 'fresnel': (.2, .9), 'aux[8]': lin('#6b6a72')},
                  textures=[base('texture/white'), ('texture_reflection', CAR), ('texture_paintjob', '/vehicle/truck/upgrade/paintjob/empty')]),
    'gloss': dict(effect='eut2.dif.spec.add.env', attributes=spec(1., .5, 70., **env(.45), fresnel=(.2, .9)), textures=[PAL, ('texture_reflection', CAR)]),
    'chrome': dict(effect='eut2.dif.spec.add.env.nofresnel', attributes=spec(1., .9, 110., **env(.85)), textures=[PAL, ('texture_reflection', CAR)]),
    'matt': dict(effect='eut2.dif.spec', attributes=spec(1., .22, 24.), textures=[PAL]),
    'glass': GLASS((.70, .76, .74), 'glass_out', CAR), 'lens': GLASS((.95, .97, .98), 'glass_out', CAR),
    'lens_red': GLASS((.80, .07, .08), 'glass_out', CAR), 'lens_amber': GLASS((.98, .42, .08), 'glass_out', CAR),
    'lamp': dict(effect='eut2.lamp.add.env', uvs=2, attributes={**{k: v for k, v in spec(1., .7, 90.).items() if k != 'reflection'}, **env(.5), 'fresnel': (.2, .9)}, textures=[PAL, ('texture_mask', f'{HOME}/texture/lamp_mask'), ('texture_reflection', CAR)]),
    'cab_matt': dict(effect='eut2.dif.spec', attributes=spec(1., .18, 28.), textures=[PAL]),
    'cab_chrome': dict(effect='eut2.dif.spec.add.env.nofresnel', attributes=spec(1., .6, 90., **env(.7)), textures=[PAL, ('texture_reflection', CAB)]),
    'dash': grain('dash', .16, 18., 'vinyl'), 'vinyl': grain('vinyl', .14, 16., 'vinyl'), 'leather': grain('leather', .30, 34., 'leather'), 'rim': grain('rim', .30, 36., 'rim'), 'carpet': grain('carpet', .03, 8., 'carpet'),
    'wood': dict(effect='eut2.dif.spec.add.env', attributes=spec(1., .5, 90., **env(.35), fresnel=(.2, .9)), textures=[base('texture/wood'), ('texture_reflection', CAB)]),
    'lit': dict(effect='eut2.dif.lum', attributes=spec(1., .05, 20.), textures=[PAL]), 'tell': dict(effect='eut2.dif.lum', attributes=spec(1., .05, 20., **{'aux[5]': (200., 30.)}), textures=[PAL]),
    'cab_glass': GLASS((.88, .91, .90), 'glass_in', CAB),
    'fakeshadow': dict(effect='eut2.fakeshadow', attributes={'shadow_bias': 0.}, textures=[]),
    'ground': dict(effect='eut2.dif.over', attributes=spec(1., 0., 1.), textures=[base('texture/ui_shadow')]),
}
for _n in ('close', 'far'):                                        # the game draws what the two outer mirrors see into these pictures; -1: as bright as it is
    TABLE['mirror_' + _n] = dict(effect='eut2.dif.lum', attributes=spec(0., 0., 4., **{'aux[5]': (-1., 0.)}), textures=[('texture_base', f'/material/environment/{_n}_mirror_reflection')])
TABLE['lit2'] = TABLE['lit']
TILE = {'lit': (0, 0), 'lit2': (1, 0), 'tell': (3, -3)}           # tile of the picture = colour slot of the dashboard: instruments, symbols, "electrics are on"
PICTURED = {'dash': ('vinyl', 'dash'), 'vinyl': ('vinyl', 'interior'), 'leather': ('leather', 'leather'), 'rim': ('wheel', 'wheel'), 'carpet': ('carpet', 'carpet')}


def pictures(folder):
    """Write all pictures as TGA and their settings."""
    from PIL import Image
    from . import mid
    os.makedirs(folder, exist_ok=True)
    def put(name, a, repeat=True, **kw):
        a = np.asarray(np.clip(np.round(a), 0, 255), 'u1'); Image.fromarray(a, 'RGBA').save(f'{folder}/{name}.tga'); mid.tobj(f'{folder}/{name}', name + '.tga', repeat, **kw)
    flat = lambda c, n=16: np.tile(np.array(c, float), (n, n, 1))
    P = np.zeros((N * CELL, N * CELL, 4))
    for n, (x, y) in CELLS.items():
        if n.startswith('tell_'): c, a = TELL[n[5:]], 1.
        else:
            c, met, rough, _ = MATS.get(n, ('#17171a', 0, .5, {})); c = OWN.get(n, c); a = SHINE.get(n, max(0., 1 - rough) ** 1.3)
            if n in ('figures', 'figures_red', 'needle', 'print'): a = 1.
        P[y * CELL:(y + 1) * CELL, x * CELL:(x + 1) * CELL] = rgb(c) + [255 * a]
    put('palette', P); put('white', flat([255, 255, 255, 255])); put('glass_out', flat([0, 0, 0, 255])); put('glass_in', flat([0, 0, 0, 81]))
    M = np.zeros((64, 64, 4))
    for i, m in enumerate(MASKS): M[i // 4 * 16:i // 4 * 16 + 16, i % 4 * 16:i % 4 * 16 + 16] = np.array(m) * 255
    put('lamp_mask', M)
    got = textures.write(folder + '/tmp')
    img = lambda n: np.asarray(Image.open(got[n]).convert('RGB'), float)
    for g, (k, m) in PICTURED.items():
        a = img(m + '-color'); s = a.mean(-1, keepdims=True); put(g, np.concatenate([a, np.clip(s / s.mean() * 190, 0, 255)], -1))
        n = {'wheel': 'rim'}.get(k, k)
        if not os.path.exists(f'{folder}/{n}_n.tga'): b = img(k + '-normal'); put(n + '_n', np.concatenate([b, 255 + 0 * b[..., :1]], -1), usage='tsnormal')
    w = burr(512)[::-1] * 255; put('wood', np.concatenate([w, 220 + 0 * w[..., :1]], -1))
    for f in os.listdir(folder + '/tmp'): os.remove(f'{folder}/tmp/{f}')
    os.rmdir(folder + '/tmp')
