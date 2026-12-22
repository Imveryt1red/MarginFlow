"""Definitions of the car for Euro Truck Simulator 2 and American Truck Simulator (written for 1.62)."""
import os
import numpy as np
from .materials import HOME, rgb

DEF, ID = '/def/vehicle/truck/mercedes.w124', 'mercedes.w124'
S, X = '/sound/truck/default/', HOME + '/interior/'


class Unit:
    """One unit of a definition file. Attributes keep their order; a list becomes an array."""
    def __init__(s, cls, name, /, **kw): s.cls, s.name, s.a = cls, name, kw

    def __str__(s):
        def val(v):
            if isinstance(v, bool): return str(v).lower()
            if isinstance(v, (tuple, np.ndarray)): return '(' + ', '.join(val(float(x)) for x in v) + ')'
            if isinstance(v, float): t = f'{v:.6f}'.rstrip('0'); return t + '0' if t.endswith('.') else t
            if isinstance(v, Token): return str(v)
            return f'"{v}"' if isinstance(v, str) else str(v)
        out = []
        for k, v in s.a.items():
            if v is None: continue
            out += [f'\t{k}[]: {val(x)}' for x in v] if isinstance(v, list) else [f'\t{k}: {val(v)}']
        return f'{s.cls} : {s.name}\n{{\n' + '\n'.join(out) + '\n}\n'


class Token(str): pass


T = Token
lin = lambda h: tuple(np.where((c := np.array(rgb(h)) / 255) <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))              # the game wants light, not screen values
PAINTS = [                                                       # name, colour, depth of the metal effect
    ('perlgrau', 'Pearl Grey Metallic 122', '#6b6a72', .5), ('arktik', 'Arctic White 147', '#e9e8e0', 0), ('schwarz', 'Black 040', '#0b0b0c', 0), ('brillant', 'Brilliant Silver Metallic 744', '#a9aeb2', .8),
    ('rauch', 'Smoke Silver Metallic 702', '#8d8674', .7), ('nautik', 'Nautical Blue Metallic 929', '#1d2f4c', .6), ('almandin', 'Almandine Red Metallic 512', '#4f1b1e', .6), ('signal', 'Signal Red 568', '#8f0f12', 0),
    ('malachit', 'Malachite Green Metallic 249', '#1f3b34', .6), ('bornit', 'Bornite Metallic 481', '#4d4250', .7), ('taiga', 'Light Ivory 623 (Taxi)', '#ddd0ab', 0), ('dunkelbl', 'Dark Blue 904', '#131b33', 0)]
ENGINES = [                                                      # file, name, plate, volume l, Nm, curve, max rpm, price
    ('m102_230', '2.3 R4 M102', '230 E', 2.298, 198, [(700, .55), (1500, .82), (2500, .95), (3500, 1.), (4500, .96), (5100, .918), (5800, .78)], 6000, 4200, 97, 5100),
    ('m103_300', '3.0 R6 M103', '300 E', 2.962, 255, [(700, .55), (1500, .80), (2500, .91), (3500, .97), (4400, 1.), (5000, .955), (5700, .867), (6100, .74)], 6200, 6800, 132, 5700),
    ('m104_320', '3.2 R6 24V M104', '320 E', 3.199, 310, [(600, .613), (2000, .855), (3000, .955), (3750, 1.), (4800, .955), (5500, .907), (6400, .694)], 6500, 8900, 162, 5500),
    ('m119_500', '5.0 V8 32V M119', '500 E', 4.973, 480, [(650, .60), (1500, .82), (2500, .93), (3900, 1.), (4800, .94), (5700, .837), (6200, .70)], 6300, 15400, 240, 5700)]


VOICED, VOICE = {'m102_230': 'r4', 'm103_300': 'r6', 'm104_320': 'r6', 'm119_500': 'v8'}, ('engine', 'exhaust', 'start_bad')          # which of our own sound banks (sound.py) an engine speaks with; the events in it
def voice_ref(engine, event): return f'{DEF}/engine/{VOICED[engine]}_{event}.soundref'


DIALS = [                                                        # file, name, colour behind the dials, colour behind the symbols, price
    ('leather', 'Leather, burr walnut - amber dial lights', (1., .56, .22), (1., .66, .34), 3200), ('leather_y', 'Leather, burr walnut - yellow dial lights', (1., .74, .05), (1., .76, .10), 3350),
    ('leather_w', 'Leather, burr walnut - white dial lights', (.93, .97, 1.), (.93, .97, 1.), 3350)]


def interior(car, g, file, name, dials, signs, price):
    a = lambda n: f'{X}{n}.pma'; pane = lambda n: f'.w124.pane.{n}'
    sounds = [('blinker_off', 'stick_lights'), ('blinker_on', 'stick_lights'), ('noise', 'noise')] + [(n, n) for n in ('stick_hazard_warning', 'stick_high_beam', 'stick_light_horn', 'stick_lights', 'stick_wipers', 'window_click', 'window_move', 'wipers_down', 'wipers_up')] + [('stick_blinker', 'stick_high_beam'), ('stick_park_brake', 'stick_hazard_warning'), ('stick_park_brake_off', 'stick_hazard_warning')]
    dial = {'speedometer_anim': 'speed', 'tachometer_anim': 'rpm', 'fuel_anim': 'fuel', 'water_temp_anim': 'coolant', 'oil_pressure_anim': 'oil', 'consumption_anim': 'economy', 'clock_small_anim': 'hour', 'clock_big_anim': 'minute'}
    rng = {k: (float(car.dials[v][1]), float(car.dials[v][2])) for k, v in dial.items()}; rng['consumption_anim'] = (0., 30.)              # the ECONOMY needle: from coasting to full throttle
    lamp = dict(button_high_beam_lights='high_beam', button_battery_warning='battery', button_parking_brake='brake', button_water_temp='coolant', indicator_low_oil_pressure='oil', indicator_warning='bulb', indicator_stop='brake_pad', indicator_generic='abs', button_left_blinker='turn_l', button_right_blinker='turn_r')
    u = Unit('accessory_interior_data', f'{file}.{ID}.interior', name=name, price=price, unlock=0, icon='w124/' + file, part_type=T('factory'), model=X + 'interior.pmd', collision=X + 'interior.pmc', animated_model=X + 'anim.pmd', active_mirrors_part=T('a_mirrors'), passive_mirrors_part=T('p_mirrors'),
             look=T('default'), variant=T('default'), ext_model=X + 'outside.pmd', ext_look=T('default'), ext_variant=T('default'), defaults=[f'{DEF}/accessory/steering_w/standard.sii', f'{DEF}/accessory/hood/standard.sii'],
             wheel_updown_anim=a('wheel_tilt'), wheel_updown_anim_default=.5, wheel_frontback_anim=a('wheel_reach'), wheel_frontback_anim_default=.33, engine_start_anim=a('key'), auto_transmission_stick_anim=a('selector'), parking_stick_anim=a('parking'),
             lights_anim=a('light_knob'), blinker_anim=a('lever_turn'), blinker_delay=.36, high_beam_anim=a('lever_beam'), light_horn_stick_anim=a('lever_flash'), wiper_stick_anim=a('lever_wiper'), flasher_4way_anim=a('hazard'),
             wiper_anim=a('wiper'), wiper_duration_and_delay=[(1.7, 3.5), (1.7, 0.), (1.1, 0.)], left_window_anim=a('window_l'), right_window_anim=a('window_r'), left_window_stick_anim=a('switch_l'), right_window_stick_anim=a('switch_r'))
    for k, v in dial.items(): u.a[k] = a(v); u.a[k + '_min'], u.a[k + '_max'] = rng[k]
    for k, v in lamp.items(): u.a[k] = a('t_' + v)
    u.a.update(gps_path='/ui/gps.sii', backlight_with_lights=True, dashboard_color=[dials, signs],                     # bulbs behind the dials
               seat_left_limit=-.08, seat_right_limit=.1, seat_up_limit=.07, seat_down_limit=-.1, seat_front_limit=-.12, seat_back_limit=.12, reflection_offset=(.37, .5, -.4), seat_type=T('standard'),
               sounds=[f'{n}|{S}interior_{f}.soundref' for n, f in sounds],
               effect_equalizer_cabin_inside=T('.w124.eq.inside'), effect_equalizer_cabin_outside=T('.w124.eq.outside'), effect_reverb_window_closed=T('.w124.reverb.closed'), effect_reverb_window_opened=T('.w124.reverb.opened'), effect_multiband_eq_cabin_nodes=T('.w124.band.nodes'), effect_multiband_eq_cabin_inside=T('.w124.band.inside'), effect_multiband_eq_cabin_outside=T('.w124.band.outside'),
               effect_add_window_eq_closed=T('.w124.win.closed'), effect_add_window_eq_opened=T('.w124.win.opened'), effect_add_window_multiband_eq_nodes=T('.w124.winband.nodes'), effect_add_window_multiband_eq_closed=T('.w124.winband.closed'), effect_add_window_multiband_eq_opened=T('.w124.winband.opened'), speed_limiter_value=190, glass_panes=[T(pane(n)) for n in car.panes])
    units = [u]
    for n, (_, w, h, _, _) in car.panes.items():
        extra = dict(wipers=[T('.w124.pane.wiper')]) if n == 'front_glass' else dict(openable_window_bone=T('win_l' if n == 'close_glass' else 'win_r'), mask_texture=f'{HOME}/texture/{n}_mask.tobj') if n in ('close_glass', 'far_glass') else {}
        units.append(Unit('glass_pane_data', pane(n), locator=T(n), size=(w, h), **extra))
    eq = lambda n, l, m, h: Unit('sound_three_eq_data', '.w124.' + n, low_gain=l, mid_gain=m, high_gain=h, low_crossover=900., high_crossover=5000., crossover_slope=1)
    nodes = lambda n: Unit('sound_multiband_eq_node_data', f'.w124.{n}.nodes', node_a=7, node_b=9, node_c=9, node_d=9, node_e=8)                          # low shelf, three bells, high shelf
    band = lambda n, *gain: Unit('sound_multiband_eq_param_data', '.w124.' + n, **{f'{k}_{a}': v for k, f, g in zip('abcde', (90., 320., 1100., 2600., 5200.), gain) for a, v in (('frequency', f), ('quality', .7), ('gain', g))})
    rv = lambda n, decay, hf, wet: Unit('sound_reverb_data', '.w124.reverb.' + n, decay_time=decay, early_delay=1., late_delay=2., hf_reference=hf, hf_decay_ratio=40., diffusion=60., density=50., low_shelf_frequency=350., low_shelf_gain=-4., high_cut=hf, early_late_mix=20., wet_level=wet, dry_level=0.)
    return units + [Unit('wiper_data', '.w124.pane.wiper', center_bone=T('wiper_blade'), length=car.blade), eq('eq.inside', -1., -4., -9.), eq('eq.outside', 0., 0., 0.), eq('win.closed', -50., -50., -50.), eq('win.opened', 0., 0., 0.), nodes('band'), band('band.inside', -2., 0., -4., 0., -9.), band('band.outside', *[0.] * 5), nodes('winband'), band('winband.closed', -6., -9., -12., -14., -18.), band('winband.opened', *[0.] * 5), rv('closed', 140., 400., -9.), rv('opened', 130., 5000., -80.)]


def headlights(car):
    """Two H4 lamps: low beam with the kink to the right, long high beam."""
    L = car.by['HeadlampBulbMain_L']['P'].mean(0); a = dict(reflectors_offset=(0., float(L[1]), float(L[2]) - .06), reflectors_distance=float(-2 * L[0]), left_rot=(0.,) * 3, right_rot=(0.,) * 3)
    low, high = np.array([1., .86, .58]), np.array([1., .89, .62])
    for n, c, power, reach in (('low', low, 5.2, 75.), ('hi', high, 11., 170.), ('front', low, 11., 170.), ('roof', high, 11., 200.), ('front_roof', high, 11., 200.)):
        b = n + '_beam_'; a.update({b + 'left_rot': (-3.2, 3.5, 0.), b + 'right_rot': (-2.6, -2., 1.5), b + 'color': c * power, b + 'color_specular': c * power / 2, b + 'color_ambient': c * 5e-4, b + 'bias': 0., b + 'range': reach, b + 'angle': 65., b + 'aspect': 2.,
                                    b + 'refracted_color_fraction': .008, b + 'refracted_offset_yz': (0., -.1), b + 'refracted_pitch': -26., b + 'refracted_bias': 0., b + 'refracted_range': 5., b + 'refracted_angle': 145., b + 'refracted_aspect': 4.})
    for n, m in (('low', 'norm'), ('hi', 'high'), ('roof', 'roof'), ('front', 'front'), ('front_roof', 'roofront')): a[n + '_beam_mask'] = f'/material/custom/trucklight_mask_{m}.tobj'; a[n + '_beam_refracted_mask'] = '/material/custom/trucklight_mask_refracted.tobj'
    return [Unit('accessory_head_lights_data', f'std.{ID}.head_light', name='H4', price=300, unlock=0, icon='w124/lamp', part_type=T('factory'), **a, no_parking_light=True)]


def lamps():
    amber = (32., 8.2, .03); w = lambda r, g, b, a: dict(channel_r_wire=T(r), channel_g_wire=T(g), channel_b_wire=T(b), channel_a_wire=T(a)); n = ['.w124.lamp.' + k for k in ('fl', 'fr', 'rl', 'rr', 'mid')]
    top = Unit('vehicle_lamp_setup', '.lamp_setup', color_front_positional=(6., 4.6, 2.8), color_rear_positional=(4., .1, .004), color_side_positional=(4., .7, .004), color_low_beam=(25., 18.5, 10.5), color_high_beam=(62., 52., 24.), color_front_turn_signal=amber, color_rear_turn_signal=amber,
               color_brake=(35., .35, .025), color_reverse=(11., 10., 8.), color_daytime_running=(6., 4.6, 2.8), **{f'wire_composites[{i}]': T(k) for i, k in enumerate(n)})
    return [top] + [Unit('vehicle_lamp_wire_composite', k, **a) for k, a in zip(n, (w('front_left_turn_signal', 'high_beam', 'low_beam', 'front_positional'), w('front_right_turn_signal', 'high_beam', 'low_beam', 'front_positional'), w('rear_left_turn_signal', 'brake', 'reverse', 'rear_positional'),
                                                                                    w('rear_right_turn_signal', 'brake', 'reverse', 'rear_positional'), w('front_right_turn_signal', 'front_left_turn_signal', 'daytime_running', 'side_positional')))]


def cameras():
    rng = np.random.default_rng(124); k = np.arange(24) / 24 * 2 * np.pi; wave = lambda f, p: sum(np.sin(k * f * j + p * j) / j for j in (1, 2, 3)); shake = np.c_[wave(1, .4) * .4, wave(2, 1.1) * .9, wave(1, 2.) * .4] * np.exp(-np.arange(24) / 11)[:, None]; shake[-1] = 0
    c = lambda n: f'camera.{n}.w124'; vr = dict(near_plane=.1, far_plane=1600., mouse_sensitivity=.3); units = []
    side = [(0, 55, False, 75, -50, 0, 50, (0, 0, 0), (0, 0, 0)), (55, 115, False, 75, -50, 50, 115, (0, 0, 0), (-.28, 0, -.20)), (115, 200, False, (75, 70), (-50, -45), 115, 175, (-.28, 0, -.20), (-.30, 0, -.12)), (0, -190, False, 75, -50, 0, -170, (0, 0, 0), (.26, 0, -.12))]
    ends = lambda v: v if isinstance(v, tuple) else (v, v)        # neighbouring ranges must meet
    for o in ('', '.oculus'):
        names = [f'_nameless.w124.view{i}{o}' for i in range(len(side))]; a = dict(mouse_right_limit=-190, mouse_left_limit=200, mouse_up_limit=75, mouse_down_limit=-50, camera_fov=65, **vr, head_offset=(0., -.02, .10) if o else (0., 0., 0.), mouse_up_down_default=-7)
        if not o: a.update(speed_fov_change_factor=1.3, shake_anim_step=.016, shake_anim_scale_min=.0008, shake_anim_scale_max=.009, shake_anim=[tuple(v) for v in shake])
        units.append(Unit('vehicle_interior_camera', c('interior') + o, **a, azimuth_overrides=[T(n) for n in names]))
        for n, (s, e, out, up, dn, l0, l1, h0, h1) in zip(names, side):
            f = lambda v: tuple(float(x) for x in v); units.append(Unit('camera_azimuth_range', n, start_azimuth=s, end_azimuth=e, outside=out, start_up_limit=ends(up)[0], end_up_limit=ends(up)[1], start_down_limit=ends(dn)[0], end_down_limit=ends(dn)[1], start_up_down_default=0, end_up_down_default=0, start_left_right_default=l0, end_left_right_default=l1, start_head_offset_offset=f(h0), end_head_offset_offset=f(h1)))
    units += [Unit('vehicle_behind_rotation_camera', c('behind'), distance_interval=(3.8, 9.), distance_trailer_max_offset=8., distance_default=5.8, distance_trailer_default=13., distance_change_speed=1., distance_laziness_speed=3., azimuth_laziness_speed=3.5, speed_fov_change_factor=1.4, elevation_interval=(0., 50.),
                   elevation_default=10., elevation_trailer_default=14., height_limit=12., pivot_offset=(0., .9, 0.), dynamic_offset_max=1.8, dynamic_offset_speed_interval=(30., 90.), dynamic_offset_laziness_speed=.7, validation=True, validation_radius=.3, validation_speed_positive=.3, validation_speed_negative=.9, mouse_sensitivity=.12, camera_fov=60),
              Unit('vehicle_bumper_camera', c('bumper'), camera_offset=(0., .75, -2.45), camera_fov=65), Unit('vehicle_bumper_camera', c('wheel'), camera_offset=(-1.35, .55, -.55), camera_fov=65), Unit('vehicle_cabin_camera', c('cabin'), camera_fov=60),
              Unit('vehicle_interior_camera', c('window'), head_offset=(-.72, .10, .05), mouse_right_limit=-30., mouse_left_limit=210., mouse_up_limit=90., mouse_down_limit=-100., mouse_left_right_default=180, mouse_up_down_default=-16, mouse_sensitivity=.16, relative_headtracking_azimuth=True, camera_fov=70),
              Unit('vehicle_top_camera', c('top'), minimum_height=5., maximum_height=30., speed=2., offset_forward=0., offset_backward=0., camera_height_factor=1.3, use_adaptive_camera_height=False, near_plane=3, far_plane=100, validation=True, validation_speed_positive=.3, validation_speed_negative=.9, camera_fov=57)]
    return units


WHEELS = [('f_tire', 'accessory_wheel_data', 'ftire'), ('f_disc', 'accessory_rim_data', 'fdisc'), ('f_hub', 'accessory_rim_data', 'fhub'), ('f_nuts', 'accessory_rim_data', 'fnuts'), ('r_tire', 'accessory_wheel_data', 'rtire'), ('r_disc', 'accessory_rim_data', 'rdisc'), ('r_hub', 'accessory_rim_data', 'rhub'), ('r_nuts', 'accessory_rim_data', 'rnuts')]


def offer(name, engine, gearbox, paint):
    """A complete car for the dealer or the truck browser."""
    A = [('data', 'vehicle_accessory', 'data.sii')] + [(k, 'vehicle_accessory', f'{k}/{f}.sii') for k, f in (('chassis', 'sedan'), ('cabin', 'sedan'), ('interior', 'leather'), ('engine', engine), ('transmission', gearbox), ('head_light', 'standard'))]
    P = f'.w124.{name}.'; col = lin(next(p[2] for p in PAINTS if p[0] == paint)); units = [Unit('vehicle_accessory', P + k, data_path=f'{DEF}/{f}') for k, _, f in A]
    units += [Unit('vehicle_wheel_accessory', P + k.replace('_', ''), offset=0, paint_color=(1., 1., 1.), data_path=f'/def/vehicle/{k}/w124.sii') for k, *_ in WHEELS]
    units.append(Unit('vehicle_paint_job_accessory', P + 'paint', mask_r_color=(1., 0., 0.), mask_g_color=(0., 1., 0.), mask_b_color=(0., 0., 1.), base_color=col, flake_color=tuple(np.array(col) * .6), flip_color=tuple(np.array(col) * .6), data_path=f'{DEF}/paint_job/{paint}.sii'))
    units += [Unit('vehicle_addon_accessory', P + k, slot_name=0, slot_hookup=0, data_path=f'{DEF}/accessory/{k}/standard.sii') for k in ('steering_w', 'hood', 'mirror')]
    return [Unit('vehicle', f'.w124.{name}', accessories=[T(u.name) for u in units])] + units


def write(car, root, game):
    """All definition files of one game below root. car: the built Car (sizes of the windows, ranges of the dials).

    game: ets2, ats, or road_trip: the same car for the car mode of the American game, an addition to the ats files."""
    trip = game == 'road_trip'; game = 'ats' if trip else game
    F = {}; common = lambda name, price, icon, **kw: dict(name=name, price=price, unlock=0, icon='w124/' + icon, part_type=T('factory'), **kw); cam = {k + '_camera': T(f'camera.{k}.w124') for k in ('behind', 'interior')}
    fall = dict(chassis='sedan', cabin='sedan', engine='m104_320', transmission='a4', interior='leather', **{k: 'w124' for k, *_ in WHEELS}, paint_job='perlgrau', head_light='standard')
    F[DEF + '/data.sii'] = [Unit('accessory_truck_data', f'vehicle.{ID}', info=['Mercedes-Benz', 'W124', 'E-Class saloon, 1989-1993', 'Mercedes'][:3 if trip else 4], tags=['sedan'] if game == 'ats' else None, **cam, interior_camera_oculus=T('camera.interior.w124.oculus'), **{k + '_camera': T(f'camera.{k}.w124') for k in ('bumper', 'window', 'cabin', 'wheel', 'top')},
                                 tv_camera=T('camera.tv.basic'), wander_camera=T('camera.wander'), debug_camera=T('camera.debug'), fallback=[f'{k}|{v}.sii' for k, v in fall.items()] + ['accessory|steering_w/standard.sii', 'accessory|hood/standard.sii', 'accessory|mirror/standard.sii'], require=[T('steering_w'), T('hood'), T('mirror')])]
    F[DEF + '/chassis/sedan.sii'] = [Unit('accessory_chassis_data', f'sedan.{ID}.chassis', **common('Saloon, rear-wheel drive', 9000, 'car'), info=['Saloon 4x2', '70 l'], model=HOME + '/chassis.pmd', collision=HOME + '/chassis.pmc', variant=T('default'), look=T('default'), ui_shadow=HOME + '/ui_shadow.pmd', extended_shadow_texture=HOME + '/texture/ui_shadow.tobj', extended_shadow_intensity=1., extended_shadow_fadeout_start=10., extended_shadow_fadeout_length=0.,
                                          tank_size=70, air_tank_pressure=0., nominal_voltage=12., residual_travel=[.10, .11], powered_axle=[False, True], disc_brake=[True, True], suspension_class=T('standard'), axle_suspension_type=[T('macpherson'), T('wishbone')], brake_rotor_diameter=[.294, .278], air_resistance=.30, kerb_weight=[770., 720.],
                                          suspension_damping_factor=[.7, .6], max_steering_angle=42, sway_bar_stiffness=.35, cog_height=.54, lamp_setup=DEF + '/lamp_setup.sii', defaults=[DEF + '/cabin/sedan.sii'], sounds=['noise_suspension|/sound/truck/car/noise_suspension_car.soundref'] if game == 'ats' else None)]
    F[DEF + '/cabin/sedan.sii'] = [Unit('accessory_cabin_data', f'sedan.{ID}.cabin', **common('Saloon', 6000, 'car'), model=HOME + '/cabin.pmd', collision=HOME + '/cabin.pmc', variant=T('default'), look=T('default'), suspension=False, wiper_model=HOME + '/wiper.pmd', wiper_anim=HOME + '/wiper.pma', windows_model=HOME + '/windows.pmd',
                                        left_window_anim=HOME + '/left_window.pma', right_window_anim=HOME + '/right_window.pma', defaults=[f'{DEF}/{f}.sii' for f in ('chassis/sedan', 'interior/leather', 'head_light/standard', 'paint_job/perlgrau', 'accessory/hood/standard', 'accessory/mirror/standard')],
                                        sounds=[f'horn|{DEF}/cabin/horn.soundref', f'aero_noise|{S}noise_aero.soundref', f'rain_noise|{S}noise_rain.soundref'])]
    for f, name, plate, vol, nm, curve, limit, price, kw, at in ENGINES:
        F[f'{DEF}/engine/{f}.sii'] = [Unit('accessory_engine_data', f'{f}.{ID}.engine', **common(f'{plate} ({name})', price, 'engine'), info=[f'{round(kw * 1.35962)} @@hp@@ ({kw}@@kw@@)', f'{nm} @@nm@@', f'{at} @@rpm@@'], type=T('petrol'), torque=float(nm), volume=vol, torque_curve=[(0., 0.)] + curve + [(limit + 300., 0.)],
                                           rpm_idle=float(690 if f != 'm119_500' else 650), rpm_limit=float(limit), rpm_limit_neutral=float(limit - 200), rpm_range_low_gear=(1100., 2900.), rpm_range_high_gear=(1400., 3200.), rpm_range_power=(2600., curve[-2][0] * 1.), rpm_range_engine_brake=(2500., limit - 500.), engine_brake=0., adblue_consumption=0., flywheel_inertia=.35, cold_start_rpm=1050.,
                                           engine_aspiration=T('natural'), sound_location_engine=T('front'), sound_location_exhaust=T('rear'), sounds=[f'{e}|{voice_ref(f, e)}' for e in VOICE])]
    for v in dict.fromkeys(VOICED.values()):
        for e in VOICE: F[f'{DEF}/engine/{v}_{e}.soundref'] = f'source="/sound/truck/w124_{v}.bank#engine/{e}"\n'
    F[DEF + '/cabin/horn.soundref'] = {'ets2': 'source="/sound/truck/horn/horn_mercedes_actros2014.bank#horn/horn_mercedes_actros2014"\n', 'ats': None}[game]
    for f, name, price, final, gears in (('a4', '4-speed automatic 722.3', 1900, 3.07, (3.87, 2.25, 1.44, 1.)), ('a5', '5-speed automatic 722.5', 2700, 3.27, (3.87, 2.25, 1.44, 1., .75)), ('a4_short', '4-speed automatic, short final drive (towing)', 2300, 4.86, (3.87, 2.25, 1.44, 1.))):
        F[f'{DEF}/transmission/{f}.sii'] = [Unit('accessory_transmission_data', f'{f}.{ID}.transmission', **common(name, price, 'gearbox'), stall_torque_ratio=2., torque_converter_lock_gear=4, differential_ratio=final, torque_converter_crawl=True, transmission_class=T('standard'), **{'ratios_reverse[0]': -5.59}, **{f'ratios_forward[{i}]': r for i, r in enumerate(gears)}, shift_time=.4)]
    F.update({f'{DEF}/interior/{d[0]}.sii': interior(car, game, *d) for d in DIALS}); F[DEF + '/head_light/standard.sii'] = headlights(car); F[DEF + '/lamp_setup.sii'] = lamps()
    for f, name, h, metal in PAINTS:
        c = np.array(lin(h)); F[f'{DEF}/paint_job/{f}.sii'] = [Unit('accessory_paint_job_data', f'{f}.{ID}.paint_job', name=name, price=900 if metal else 600, unlock=0, icon=f'w124/paint_{f}', part_type=T('factory'), base_color=tuple(c), flake_clearcoat_rolloff=5., flake_color=tuple(c * metal * .8 + .02 * (metal > 0)), flake_density=.6, flake_shininess=30., flake_uvscale=256.,
                                                                    flip_color=tuple(c * .6), flip_strength=.6 if metal else .05, flipflake=True, alternate_flipflake_uvset=True, stock=True, suitable_for=[f'sedan.{ID}.cabin'])]
    F[DEF + '/paint_job/own.sii'] = [Unit('accessory_paint_job_data', f'own.{ID}.paint_job', name='Own colour', price=1500, unlock=0, icon='w124/paint_own', part_type=T('factory'), base_color=lin('#355f8a'), base_color_locked=False, flip_color=lin('#1c3550'), flip_color_locked=False, flake_color=lin('#355f8a'), flake_color_locked=False, flip_strength=.5, flake_clearcoat_rolloff=5., flake_density=.6,
                                        flake_shininess=30., flake_uvscale=256., flipflake=True, alternate_flipflake_uvset=True, stock=True, suitable_for=[f'sedan.{ID}.cabin'])]
    F[DEF + '/accessory/steering_w/standard.sii'] = [Unit('accessory_addon_data', f'std.{ID}.steering_w', **common('Airbag steering wheel, leather', 420, 'wheel_st'), exterior_model=HOME + '/steering/outside.pmd', interior_model=HOME + '/steering/steering.pmd', look=T('default'), variant=T('default'), electric_type=T('vehicle_interior'))]
    F[DEF + '/accessory/hood/standard.sii'] = [Unit('accessory_addon_data', f'std.{ID}.hood', **common('Bonnet and wings (view from the seat)', 100, 'car'), interior_model=HOME + '/front.pmd', look=T('default'), variant=T('default'))]
    F[DEF + '/accessory/mirror/standard.sii'] = [Unit('accessory_addon_data', f'std.{ID}.mirror', **common('Outer mirrors', 280, 'mirror'), exterior_model=HOME + '/mirror/outside.pmd', look=T('default'), variant=T('default'), hide_in=T('0x7E00'))]       # not to be seen by the mirrors themselves
    tyre = dict(roll_resistance=8.5, wet_grip=1., noise_volume=70.)
    for d, cls, u in WHEELS:
        part = 'tyre' if 'tire' in d else 'disc' if 'disc' in d else 'none'; F[f'/def/vehicle/{d}/w124.sii'] = [Unit(cls, f'w124.{u}', **common({'tyre': '195/65 R15', 'disc': 'Steel wheel with cover', 'none': 'W124'}[part], {'tyre': 95, 'disc': 120, 'none': 1}[part], {'tyre': 'tyre', 'disc': 'disc', 'none': 'disc'}[part]), model=f'{HOME}/wheel/{part}.pmd', look=T('default'), **(tyre if part == 'tyre' else {}), suitable_for=[f'*.{ID}.chassis'])]
    for i, (e, t, p) in enumerate((('m102_230', 'a4', 'arktik'), ('m103_300', 'a4', 'perlgrau'), ('m104_320', 'a5', 'nautik'), ('m119_500', 'a4', 'schwarz'))): F[f'/def/vehicle/truck_dealer/mercedes/w124_{i}.sii'] = offer(f'deal{i}', e, t, p)
    F['/def/vehicle/truck_desktop/mercedes_w124.sii'] = offer('desk', 'm104_320', 'a4', 'perlgrau'); F['/def/camera/camera_storage.w124.sii'] = cameras()
    miss = {'ets2': ('speed_fov_change_factor', 'speed_limiter_value', 'seat_type', 'alternate_flipflake_uvset'), 'ats': ('active_mirrors_part', 'passive_mirrors_part')}[game]          # not in use in that game's own files
    for u in [u for L in F.values() if isinstance(L, list) for u in L]:
        for k in miss: u.a.pop(k, None)
        if game == 'ats' and u.cls == 'accessory_interior_data': u.a['variant'] = T('live')                                                                      # there the mirrors are always live
    if game == 'ats':
        F.pop(DEF + '/cabin/horn.soundref'); F[DEF + '/cabin/sedan.sii'][0].a['sounds'][0] = 'horn|/sound/truck/horn/horn_01.soundref'
        for k in ('f', 'r'): F[f'/def/vehicle/{k}_tire/w124.sii'][0].a['sounds'] = ['asphalt|/sound/car/tires/asphalt_suv_1.soundref', 'gravel|/sound/car/tires/gravel_suv_1.soundref']
    new = lambda s: s
    if trip:                                                     # a car of its own: other folder, other names; pictures, models and cameras come from the ats files
        F.pop('/def/camera/camera_storage.w124.sii'); F[DEF + '/cabin/horn.soundref'] = 'source="/sound/car/victoria06_horn.bank#horn/victoria06_horn"\n'; F[DEF + '/cabin/sedan.sii'][0].a['sounds'][0] = f'horn|{DEF}/cabin/horn.soundref'
        F['/def/vehicle/truck_dealer/ford/mercedes_w124.sii'] = offer('ford', 'm104_320', 'a5', 'nautik')                                                       # the one dealer that surely exists there
        swap = (('/def/vehicle/truck', '/def/vehicle/car'), (ID, ID + '_car'), ('_tire/w124.', '_tire/w124_car.'), ('_disc/w124.', '_disc/w124_car.'), ('_hub/w124.', '_hub/w124_car.'), ('_nuts/w124.', '_nuts/w124_car.'), (' w124.', ' w124_car.'), ('|w124.sii', '|w124_car.sii'))
        def new(s):
            for a, b in swap: s = s.replace(a, b)
            return s
    for path, u in F.items():
        path = root + new(path); os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'w', encoding='utf-8', newline='\n').write(new(u if isinstance(u, str) else 'SiiNunit\n{\n' + '\n'.join(map(str, u)) + '}\n'))
    return F


def stock(root, game):
    """The addition that lets the engines speak with banks of the game itself (they need nothing but the game; the car of Road Trip takes one of its cars')."""
    for home, bank in {'ets2': [(DEF, '/sound/truck/scania_eu6_410.bank')], 'ats': [(DEF, '/sound/truck/peterbilt_579.bank'), (f'/def/vehicle/car/{ID}_car', '/sound/car/victoria06.bank')]}[game]:
        os.makedirs(f'{root}{home}/engine')
        for v in dict.fromkeys(VOICED.values()):
            for e in VOICE:
                with open(f'{root}{home}/engine/{v}_{e}.soundref', 'w', newline='\n') as f: f.write(f'source="{bank}#engine/{e}"\n')
