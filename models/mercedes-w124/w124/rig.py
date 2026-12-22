"""What a game moves and lights: pivots, dial calibration, lamps and lamp positions. Writes w124-rig.json next to the model.

A node called mov_* turns its parts about its own local X axis; the angle is zero in the finished file. Positive angles are
clockwise for the driver on dials, knobs, the key and the steering wheel, "pressed" on pedals and keys, "forward" on the lever.
"""
import json
import numpy as np
import bpy
from mathutils import Matrix, Vector
from . import meshkit as mk, dash
from .facework import Face, unit

A = -dash.WHEEL_AX
_wheel = Face(dash.WHEEL_C, (0, 0, 1) - dash.WHEEL_AX[2] * dash.WHEEL_AX, (0, -1., 0))
_lock, _light = Face((1730, 196, 765), (0, 0, 1)).at(-6, 0), Face((1732, 600, 750), (0, 0, 1)).at(-18, 11, 6)
_gate = dash.TUNNEL.at(26, 2070 - 1992 + 58, -190)
_haz = dash.STACK.at(-4, -40.3, 2.5)

# node: pivot plane, axis (n = away from the viewer, r = to his right, u = up, b = towards him; - reverses), parts, parent
NODES = {
    'SteeringWheel': (_wheel, 'n', ('Steering', 'Airbag', 'StarRecess'), None),
    'IgnitionKey': (_lock, 'n', ('IgnitionLock', 'IgnitionSlot', 'IgnitionKey'), None),
    'LightKnob': (_light, 'n', ('LightKnob_', 'LightKnobGrip', 'LightKnobPointer', '=LightKnob'), None),
    'ComboLever': (_wheel.at(-40, -29, -93), 'n', (), None),
    'ComboLeverBeam': (_wheel.at(-40, -29, -93), '-u', ('ComboLever', 'LeverSigns'), 'ComboLever'),
    'Hazard': (_haz, '-r', ('SwitchHazard', 'HazardSign'), None),
    'Selector': (_gate, 'r', (), None),
    'SelectorSide': (_gate, 'b', ('SelectorLever', 'SelectorKnob', 'SelectorBoot'), 'Selector'),
    **{'Pedal' + nm: (Face((1480, y, z + 190), (0, 0, 1)), 'r', (f'Pedal{nm}', f'PedalRibs{nm}', f'PedalArm{nm}'), None) for nm, y, z in (('Brake', 335, 415), ('Accelerator', 225, 385))},
    **{'Needle' + nm: (dash.CLUSTER.at(dash.cu(g[0][0]), dash.cv(g[0][1])), 'n', (f'=Needle{nm}', f'=NeedleHub{nm}'), None) for nm, g in dash.GAUGES.items()},
}
ROUND = ('SteeringWheel', 'IgnitionKey', 'LightKnob')              # turned parts: undo the stretch to the size of the drawing

# lamp: materials (by prefix), colour, strength of the light it gives off
LAMPS = {
    'main': (('lamp_main',), '#fff1d8', 9), 'fog': (('lamp_fog',), '#fff1d8', 7), 'side': (('lamp_side',), '#ffe2ad', 6),
    'turn_l': (('lamp_turn_l',), '#ff7a08', 5), 'turn_r': (('lamp_turn_r',), '#ff7a08', 5),
    'tail': (('lamp_tail',), '#ff2a1c', 1.6), 'fog_rear': (('lamp_tail_in_l',), '#ff2a1c', 5), 'brake': (('lamp_brake',), '#ff2a1c', 6), 'reverse': (('lamp_reverse',), '#fff4e2', 5),
    'cluster': (('figures', 'figures_red', 'needle'), '', 1.1), 'switches': (('print',), '#ffe9c4', .8), 'radio': (('lamp_radio_lcd',), '#c9d63a', 1.), 'radio_led': (('lamp_radio_led',), '#ff3a26', 1.2),
    'dome': (('lamp_dome',), '#ffe9c4', 5), 'hazard': (('lamp_hazard',), '#ff2a1c', 1.2),
    'tell_turn_l': (('lamp_tell_turn_l',), '#2ce070', 1.8), 'tell_turn_r': (('lamp_tell_turn_r',), '#2ce070', 1.8), 'tell_high_beam': (('lamp_tell_high_beam',), '#3f74ff', 1.8),
    **{'tell_' + n: (('lamp_tell_' + n,), c, 1.5) for n, c in (('battery', '#ff3a26'), ('brake_pad', '#ffb02a'), ('brake', '#ff3a26'), ('coolant', '#ffb02a'), ('oil', '#ffb02a'), ('bulb', '#ff3a26'), ('washer', '#ffb02a'), ('abs', '#ffb02a'), ('srs', '#ff3a26'))},
}
# where to put light sources: part whose front (+) or back (-) end carries the lamp
SPOTS = {f'light_{n}{s}': (f'{p}_{s}', e) for s in 'LR' for n, p, e in (('Head', 'HeadlampBowlMain', -1), ('Fog', 'HeadlampBowlInner', -1), ('TurnFront', 'IndicatorBase', -1), ('TurnRear', 'TailOptic5Amber', 1), ('Tail', 'TailOptic2Inner', 1), ('Brake', 'TailOptic2Brake', 1), ('Reverse', 'TailOptic5White', 1))}


def place(p):
    """Design millimetres -> Blender metres."""
    mid = (mk.XV[1] + mk.XV[2]) / 2; w = mk.warp(np.atleast_2d(p))[0]
    return np.array([w[1], w[0] - mid, w[2]]) / 1000


def frame(f, axis):
    o = place(f.o); r, u = (unit(place(f.o + 10 * e) - o) for e in (f.ex, f.ey)); u = unit(u - (u @ r) * r); b = np.cross(r, u)
    x = {'n': -b, 'b': b, 'r': r, 'u': u}[axis[-1]] * (-1 if axis[0] == '-' else 1)
    y = u if axis[-1] != 'u' else r
    z = np.cross(x, y); return Matrix(np.c_[np.r_[np.c_[x, y, z], [[0, 0, 0]]], [*o, 1]].tolist())


def owner(name):
    return next((n for n, (_, _, L, _) in NODES.items() if any(name == q[1:] if q[0] == '=' else name.startswith(q) for q in L)), None)


def nodes(objs, parent):
    """Hang the moving parts on empties. parent = the empty of the cabin."""
    link = parent.users_collection[0].objects.link; E = {}
    for n, (f, axis, _, up) in NODES.items():
        e = E[n] = bpy.data.objects.new('mov_' + n, None); e.empty_display_size = .03; e.empty_display_type = 'ARROWS'; link(e)
        M = frame(f, axis); e.parent = E[up] if up else parent; e.matrix_local = (frame(*NODES[up][:2]).inverted() @ M) if up else M
    for o in objs:
        n = owner(o.name)
        if not n: continue
        M = frame(*NODES[n][:2]); c = M.translation
        me = o.data; q = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', q); q = q.reshape(-1, 3) - np.array(c)
        if n in ROUND: q *= np.array([1 / mk.KY, .01 / np.linalg.norm(place(NODES[n][0].o + [10, 0, 0]) - place(NODES[n][0].o)), 1 / mk.KZ])
        me.vertices.foreach_set('co', q.astype('f').ravel()); me.update()
        o.parent = E[n]; o.matrix_local = M.to_3x3().inverted().to_4x4()
    return E


def spots(objs, parent):
    out = {}
    for n, (p, e) in SPOTS.items():
        o = bpy.data.objects.get(p)
        if o is None: continue
        q = np.array([v.co[:] for v in o.data.vertices]); i = q[:, 1] * e > (q[:, 1] * e).max() - .02 if 'Turn' not in n else slice(None); c = (q[i].min(0) + q[i].max(0)) / 2
        c[1] = q[:, 1].max() if e > 0 else q[:, 1].min(); s = bpy.data.objects.new(n, None); s.empty_display_size = .05; s.location = c; s.parent = parent; parent.users_collection[0].objects.link(s); out[n] = s
    return out


def table():
    """Numbers for the game: every angle in degrees about local X, relative to the finished file."""
    from .scene import GRAIN
    gauge = {}
    for n, g in dash.GAUGES.items():
        v, a = zip(*g[6]); rest = np.interp(g[5], v, a); gauge[n] = dict(node='mov_Needle' + n, points=[[float(x), round(float(rest - y), 2)] for x, y in zip(v, a)])
    units = dict(Speed='km/h', Rev='rpm', Fuel='share of the tank', Coolant='degrees C', Oil='bar', Economy='0 = strong inlet vacuum, 1 = full load', Hour='hours 0-12', Minute='minutes')
    for n in gauge: gauge[n]['unit'] = units[n]
    slot = {'P': (26, 58), 'R': (18.5, 33), 'N': (18.5, 17), 'D': (24, 0), '3': (24, -20), '2': (31.5, -50)}; L = 190.
    sel = {k: [round(float(np.degrees(np.arctan2(58 - v, L))), 2), round(float(np.degrees(np.arctan2(26 - u, L))), 2)] for k, (u, v) in slot.items()}
    lamps = {}
    for n, (mats, col, k) in LAMPS.items():
        lamps[n] = dict(materials=sorted(m.name for m in bpy.data.materials if (m.name in mats if n.startswith('tell') else m.name.startswith(mats))), color=[round(c, 4) for c in lin(col)] if col else None, strength=k)
    return dict(
        model='Mercedes-Benz W124', about='Every mov_* node turns about its own local X axis. Angles are degrees from the pose in the file. A lamp without a colour glows in the colour of its material.',
        gauges=gauge,
        controls=dict(
            IgnitionKey=dict(node='mov_IgnitionKey', positions={'0': 0, '1': 35, '2': 70, 'start': 105}),
            LightKnob=dict(node='mov_LightKnob', positions={'off': 0, 'side': 32, 'low': 66}, pull=.007),
            ComboLever=dict(node='mov_ComboLever', positions={'left': -7, 'off': 0, 'right': 7}), HighBeam=dict(node='mov_ComboLeverBeam', positions={'off': 0, 'on': 6}),
            Hazard=dict(node='mov_Hazard', positions={'off': 0, 'on': 5}), Selector=dict(node='mov_Selector', side='mov_SelectorSide', positions=sel),
            SteeringWheel=dict(node='mov_SteeringWheel', lock=540), Brake=dict(node='mov_PedalBrake', pressed=9), Accelerator=dict(node='mov_PedalAccelerator', pressed=11)),
        wheels=dict(nodes=['grp_wheel_FL', 'grp_wheel_FR', 'grp_wheel_RL', 'grp_wheel_RR'], radius=.317),
        lamps=lamps, lights=list(SPOTS),
        textures={'wood': dict(color='w124-wood.jpg'), **{m: dict(normal=f'w124-{k}-normal.jpg', strength=s, **(dict(color=f'w124-{m}-color.jpg') if own else {})) for m, (k, s, own) in GRAIN.items()}},
        engine=dict(idle=690, redline=6200, limit=6400, torque=[[600, 190], [2000, 265], [3750, 310], [5500, 281], [6400, 215]], start=dict(clip='engine_start', rpm=[[0, 0], [.08, 210], [.72, 230], [.92, 700], [1.15, 1050], [1.4, 1380], [1.7, 1250], [2.1, 1170], [2.6, 1050], [3.1, 940], [3.6, 860], [4.2, 760]]), stop=dict(clip='engine_stop', rpm=[[0, 700], [.15, 640], [.4, 360], [.62, 130], [.78, 0]]),
                    loops=[dict(clip='engine_idle', rpm=687, load=0), dict(clip='engine_mid', rpm=1620, load=0), dict(clip='engine_mid_load', rpm=1704, load=1), dict(clip='engine_high', rpm=4197, load=0), dict(clip='engine_high_load', rpm=4138, load=1)]),
        indicator=dict(period=.68, on=.36))


def lin(h): return [(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))]
def save(path): json.dump(table(), open(path, 'w'), indent=1, ensure_ascii=False)
