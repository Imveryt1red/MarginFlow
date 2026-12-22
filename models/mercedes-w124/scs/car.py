"""The car cut up the way the engine wants it: chassis, cabin, wheels, wiper, windows, interior with its skeleton and animations."""
import os, sys
import numpy as np
from . import mid, soup
from .materials import HOME, OUT, IN, TINT, LAMP, TABLE, TILE, PICTURED, cell, mask
from .mid import Mesh
from .soup import unit

EYE = np.array([-.37, 1.165, .185])                              # the driver's eye: origin of the interior
MIRROR = ('MirrorShell', 'MirrorGlass', 'MirrorFoot')            # the outer mirrors are a part of their own: they must not see themselves
WHEEL_R, WHEEL_W = .312, .195
HIDE = .030                                                      # a dark warning lamp waits this far behind the panel
I4 = np.eye(4)


# ------------------------------------------------------------------------------------------------ small tools
def pose(o, x, y, z): return np.r_[np.c_[np.c_[x, y, z], o], [[0, 0, 0, 1]]]
def shift(v): M = np.eye(4); M[:3, 3] = v; return M
def turn(axis, deg, o=(0, 0, 0)):
    """Rotation about a unit axis through o, right-handed."""
    a = np.radians(deg); k = unit(np.asarray(axis, float)); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); R = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(o, float) - R @ np.asarray(o, float); return M


def quat(M):
    """w x y z of a rotation matrix."""
    R = np.asarray(M, float)[:3, :3]; K = np.array([[R[0, 0] - R[1, 1] - R[2, 2], 0, 0, 0], [R[0, 1] + R[1, 0], R[1, 1] - R[0, 0] - R[2, 2], 0, 0], [R[0, 2] + R[2, 0], R[1, 2] + R[2, 1], R[2, 2] - R[0, 0] - R[1, 1], 0],
                                                      [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1], R[0, 0] + R[1, 1] + R[2, 2]]]) / 3
    q = np.linalg.eigh(K)[1][:, -1][[3, 0, 1, 2]]; return q * (1 if q[0] >= 0 else -1)


def box_uv(P, N, k):
    a = np.abs(N).argmax(1); return np.where((a == 0)[:, None], P[:, [2, 1]], np.where((a == 1)[:, None], P[:, [0, 2]], P[:, [0, 1]])) * k + .5


# ------------------------------------------------------------------------------------------------ parts -> draw calls
def dress(p, table, default, bone=None, part='default', shade=True, M=None, mat=None, flip=False):
    """One part as a Mesh in its game material."""
    P, N, T, m = p['P'], p['N'], p['T'], p['mat']; g = mat or ('lamp' if m in LAMP or m.startswith('lamp_fog') else table.get(m, default)); d = TABLE[g]; n = len(P)
    if M is not None: P, N = P @ M[:3, :3].T + M[:3, 3], unit(N @ np.linalg.inv(M[:3, :3]))
    if flip: N, T = -N, T[:, ::-1]
    if g.startswith('mirror_'):                                    # the picture is that of a mirror 0.2 x 0.4 m; slot 15 = always white
        o = (P.min(0) + P.max(0)) / 2; k = unit(N.mean(0)); r = unit(np.cross([0, 1., 0], k)); uv = np.c_[(P - o) @ r / .2, (P - o) @ np.cross(r, k) / .4] + [2.5, -2.5]
    elif g in PICTURED or g == 'wood':
        uv = p['UV'] if m != 'mat' and m != 'piping' or p['uv'] else box_uv(P, N, 8.)
    elif g == 'paint': uv = np.full((n, 2), .5)
    elif 'glass' in g or g.startswith('lens'): uv = box_uv(P, N, 1.)
    else: uv = np.tile(cell(m, TILE.get(g, (0, 0))), (n, 1))
    UV = [uv]
    if g == 'paint': q = box_uv(P, N, .25); UV += [q, q]
    if g == 'lamp': UV.append(np.tile(mask(m, int(p['name'].endswith('_R')), int(p['name'].startswith('Tail'))), (n, 1)))
    c = .32 + .68 * p['AO'] ** .85 if shade and g not in ('paint', 'lit', 'lit2', 'tell') and not g.startswith('mirror_') and 'glass' not in g and not g.startswith('lens') else np.ones(n)
    C = np.c_[np.repeat((c * TINT.get(m, 1.))[:, None], 3, 1), np.ones(n)]
    return Mesh({'lit2': 'lit'}.get(g, g), P, N, T, UV, C, None, None if bone is None else np.full(n, bone, float), part)


def join(L):
    """Merge meshes of one material and part, weld their vertices."""
    S = {}
    for m in L: S.setdefault((m.part, m.mat), []).append(m)
    out = []
    for (part, mat), Q in S.items():
        k = np.r_[0, np.cumsum([len(q.P) for q in Q])]; cat = lambda f: np.concatenate([f(q) for q in Q]); P, N, T = cat(lambda q: q.P), cat(lambda q: q.N), np.concatenate([q.T + o for q, o in zip(Q, k)])
        UV = [cat(lambda q: q.UV[i]) for i in range(TABLE[mat].get('uvs', 1))]; C = cat(lambda q: q.C); B = cat(lambda q: q.B) if Q[0].B is not None else None
        i, inv = soup.weld((P, 6), (N, 3), (np.concatenate(UV, 1), 5), (C[:, :1], 2), *([(B[:, None], 0)] if B is not None else [])); T = inv[T]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        n = np.linalg.norm(np.cross(P[i][T[:, 1]] - P[i][T[:, 0]], P[i][T[:, 2]] - P[i][T[:, 0]]), axis=1); T = T[n > 1e-11]; u, r = np.unique(T, return_inverse=True); i = i[u]; T = r.reshape(-1, 3)
        P, N, UV = P[i], N[i], [u[i] for u in UV]
        out.append(Mesh(mat, P, N, T, UV, C[i], soup.tangents(P, N, UV[0], T) if TABLE[mat].get('tangent') else None, None if B is None else B[i], part))
    return out


SHADOW = (2.5, 5.7)                                               # width and length of the soft shadow on the road


class Car:
    def __init__(s, out):
        import build
        ext, cab = [t for t in build.TASKS if t not in build.COCKPIT + build.CABIN], build.COCKPIT + build.CABIN
        s.out = out + HOME; s.parts, s.frames, s.lights, s.rig = soup.load([('mid', ext), ('full', cab)], 'car'); s.far = [p for p in soup.load([('light', cab + ['headlamps'])], 'far')[0] if p['group'] == 'interior']
        s.by = {}; [s.by.setdefault(p['name'], p) for p in s.parts]; s.log = {}

    def write(s, name, meshes, locators=(), **kw):
        s.log[name] = mid.model(f'{s.out}/{name}', join(meshes), TABLE, locators, **kw)

    def pick(s, *groups, no=(), only=None): return [p for p in s.parts if p['group'] in groups and not p['name'].startswith(tuple(no) or ('\0',)) and (only is None or p['name'].startswith(tuple(only)))]

    # -------------------------------------------------------------------------------------------- outside
    def cabin(s):
        L = [dress(p, OUT, 'matt') for p in s.pick('body', 'door', 'hood', 'boot', 'lamps', 'glass', no=('Wiper', 'GlassFront') + MIRROR) + s.pick('under', only=('Liner',)) + [s.rim(n, out=True) for n in ('Windscreen', 'RearWindow')]]
        s.write('cabin', L, s.lamps() + [('interior', None, EYE, (1, 0, 0, 0)), ('ext_interior', None, (0, 0, 0), (1, 0, 0, 0)), ('hood', None, (0, 0, 0), (1, 0, 0, 0)), ('mirror', None, (0, 0, 0), (1, 0, 0, 0)), ('steering_w', None, s.wheel_pose()[:3, 3], quat(s.wheel_pose())), ('cam_cabin2', None, (0, 1.25, .35), (1, 0, 0, 0))])
        s.write('mirror/outside', [dress(p, OUT, 'matt') for p in s.pick('door', only=MIRROR)], [(n, None, *s.mirror_camera(sd)) for n, sd in (('cam_d', 'L'), ('cam_p', 'R'))])
        sq = lambda x0, x1, z0, z1, y: [(x, y, z) for x in (x0, x1) for z in (z0, z1)]
        P = np.array(sq(-.74, .74, -.92, 1.98, .80) + sq(-.60, .60, -.20, 1.20, 1.40), float); s.hull('cabin', P)

    def mirror_camera(s, side):
        """Middle of a mirror glass and the way its picture is taken, along -z: back, a little outwards and down, so that the flank of the car takes the inner edge."""
        P = s.by['MirrorGlass_' + side]['P']; z = -unit(np.array([.15 * (-1 if side == 'L' else 1), -.035, 1.])); x = unit(np.cross((0, 1, 0), z)); return (P.min(0) + P.max(0)) / 2, quat(pose((0, 0, 0), x, np.cross(z, x), z))

    def hull(s, name, P, boxes=()):
        from scipy.spatial import ConvexHull
        h = ConvexHull(P); T = np.array([t if np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]) @ e[:3] > 0 else t[::-1] for t, e in zip(h.simplices, h.equations)]); mid.collision(f'{s.out}/{name}', boxes, [(P, T)])

    def lamps(s):
        F, R = (1, 0, 0, 0), (0, 0, 1, 0); l = lambda n: s.lights[n]; out = []
        for i, sd in enumerate('LR'):
            c = 'lr'[i]; front = lambda q: q * [1, 1, 1] + [0, 0, -.075]
            out += [(f'lh_{c}', 'flare.vehicle.headl', front(s.by[f'HeadlampBulbMain_{sd}']['P'].mean(0)), F), (f'hb_{c}', 'flare.vehicle.high_beam', front(s.by[f'HeadlampBulbMain_{sd}']['P'].mean(0) + [0, .02, 0]), F), (f'pk_{c}', 'flare.vehicle.parkl', front(s.by[f'SideLampBulb_{sd}']['P'].mean(0)), F),
                    (f'bf_{c}', f'flare.vehicle.{c}blinkerl', l('TurnFront' + sd) + [0, 0, -.03], F), (f'br_{c}', f'flare.vehicle.{c}blinkerl', l('TurnRear' + sd) + [0, 0, .03], R), (f'tl_{c}', 'flare.vehicle.rearl', l('Tail' + sd) + [0, 0, .03], R),
                    (f'sl_{c}', 'flare.vehicle.brakel', l('Brake' + sd) + [0, 0, .035], R), (f'rv_{c}', 'flare.vehicle.reversel', l('Reverse' + sd) + [0, 0, .03], R)]
        return out

    def chassis(s):
        L = [dress(p, OUT, 'matt') for p in s.pick('under', no=('Liner',))]; c = {k: s.by[f'Tyre_{k}']['P'] for k in ('FL', 'FR', 'RL', 'RR')}; c = {k: (q.min(0) + q.max(0)) / 2 for k, q in c.items()}; s.hubs = c; I = (1, 0, 0, 0); B = (0, 0, 1, 0)
        pf, pr, ex = s.by['PlateFront']['P'], s.by['PlateRear']['P'], s.by['TailPipe']['P']; at = lambda q, z: (0, (q[:, 1].min() + q[:, 1].max()) / 2, z)
        loc = [('cabin', None, (0, 0, 0), I)] + [(n, None, c[k], I) for n, k in (('wheel_f_0_0', 'FL'), ('wheel_f_1_0', 'FR'), ('wheel_r_0_0', 'RL'), ('wheel_r_1_0', 'RR'))]
        loc += [('lpf', 'license.plate', at(pf, pf[:, 2].min() - .006), I), ('lpr', 'license.plate_rear', at(pr, pr[:, 2].max() + .006), B), ('hook_t_0', None, (0, .42, 2.35), I), ('exhaust_l', None, (ex[:, 0].mean(), ex[:, 1].mean(), ex[:, 2].max()), B),
                ('shadow_x_ori', None, (0, .6, 0), (0, 0, .7071, .7071)), ('shadow_x_crn', None, (-SHADOW[0] / 2, -.4, -SHADOW[1] / 2), I)] + [(f'wp_{i}', 'wheel.particles', (c[k][0], .1, c[k][2] + .22), B) for i, k in enumerate(('RL', 'RR'))]
        x, z = SHADOW[0] / 2 + .002, SHADOW[1] / 2 + .002; y = .14; L.append(Mesh('fakeshadow', np.array([[-x, y, -z], [x, y, -z], [-x, y, z], [x, y, z]]), np.tile([0, -1., 0], (4, 1)), np.array([[0, 1, 2], [1, 3, 2]]), [np.array([[0, 1], [1, 1], [0, 0], [1, 0.]])]))      # below it the ground gets the soft shadow
        s.write('chassis', L, loc); mid.collision(f'{s.out}/chassis', [((0, .50, .16), (1.70, .52, 4.66))])

    def wheels(s):
        c = s.hubs
        def model(name, names, bb):
            L = []
            for k, part in (('FL', 'left'), ('FR', 'right')):
                for p in s.pick('wheel_' + k): hit = p['name'].startswith('Tyre'); L += [dress(p, OUT, 'matt', part=part, M=shift(-c[k]))] if hit == (names == 'tyre') else []
            s.write(name, L, [('bb', None, (WHEEL_W / 2, 0, WHEEL_R), (1, 0, 0, 0), 'left')] if bb else (), parts=['left', 'right'], variants={'left': ['left'], 'right': ['right']})
        model('wheel/tyre', 'tyre', True); model('wheel/disc', 'disc', False)
        e = 5e-4; dot = lambda part: Mesh('matt', np.array([[0, 0, 0], [0, e, 0], [0, 0, e]]), np.tile([1., 0, 0], (3, 1)), np.array([[0, 1, 2]]), [np.tile(cell('black'), (3, 1))], part=part)
        mid.model(f'{s.out}/wheel/none', [dot('left'), dot('right')], TABLE, parts=['left', 'right'], variants={'left': ['left'], 'right': ['right']})       # hubs and nuts are part of the wheel cover

    def far_interior(s):
        T = {'glass': 'glass'}; W = s.wheel_pose(); seat = [p for p in s.far if p['node'] != 'SteeringWheel']
        s.write('interior/outside', [dress(p, T, 'matt', mat='matt') for p in seat], [('steering_w', None, W[:3, 3], quat(W))])
        s.write('steering/outside', [dress(p, T, 'matt', mat='matt', M=np.linalg.inv(W)) for p in s.far if p['node'] == 'SteeringWheel'])

    def wheel_pose(s):
        """Steering wheel the way the games want it, lying flat: x to the driver's right, y along the column towards the driver (the game turns it about this one), z to the foot of the rim."""
        M = s.frames['SteeringWheel']; y = -M[:3, 0]; z = -M[:3, 1]; return pose(M[:3, 3], np.cross(y, z), y, z)

    def windows(s):
        """Front side windows on the outside; the panes run down on the circle of their own curvature."""
        s.pane = {}
        for sd in 'LR':
            q = s.by['GlassFront_' + sd]['P']; A = np.c_[2 * q[:, :2], np.ones(len(q))]; c = np.linalg.lstsq(A, (q[:, :2] ** 2).sum(1), rcond=None)[0][:2]; h = np.ptp(q[:, 1]) * .97; r = np.hypot(*(q[:, :2] - c).T).mean(); a = np.degrees(h / r)
            s.pane[sd] = lambda k, c=c, g=a * (1 if q[:, 0].mean() < c[0] else -1): turn((0, 0, 1), g * k, (*c, 0))
            assert (s.pane[sd](1.)[:3, :3] @ q.mean(0) + s.pane[sd](1.)[:3, 3])[1] < q.mean(0)[1] - .3
        B = {'root': ('', I4), 'win_l': ('root', I4), 'win_r': ('root', I4)}
        s.write('windows', [dress(s.by['GlassFront_' + sd], OUT, 'glass', bone=i) for i, sd in ((1, 'L'), (2, 'R'))], bones=list(B)); mid.skeleton(f'{s.out}/windows', B)
        for sd, n in (('L', 'left'), ('R', 'right')): mid.animation(f'{s.out}/{n}_window', 'windows', B, {'win_' + sd.lower(): [s.pane[sd](k) for k in np.linspace(0, 1, 9)]})

    def wiper_path(s, n=17):
        """Poses of hub and arm over one stroke and back. The blade stays on the curved screen; the arm reaches further in the corners."""
        hub = s.by['WiperCoverTop']['P'].mean(0); r = s.by['WiperRubber']['P']; a, b = r[r[:, 0].argmax()], r[r[:, 0].argmin()]
        n0 = unit(np.array([0, .84, -.54])); up = unit(np.array([0, 1., 0]) - n0 * n0[1]); side = np.cross(up, n0); foot = lambda P: P - np.multiply.outer((P - hub) @ n0, n0); q = (foot((a + b) / 2) - hub); rest = np.arctan2(q @ up, q @ side); rest = rest if rest > 0 else rest + 2 * np.pi
        on = s.sheet('Windscreen'); s.screen_error = s.sheet_error
        def frame(P, Q, m): x = unit(Q - P); z = unit(m - (m @ x) * x); return pose((P + Q) / 2, x, np.cross(z, x), z)
        ha, hb = on(a), on(b); lift = np.array([(a - ha[0]) @ ha[1], (b - hb[0]) @ hb[1]]); F0 = frame(a, b, ha[1] + hb[1]); poses, hubs, far = [], [], np.pi - rest - .06
        for t in np.linspace(rest, far, n):
            w = t - rest; e = .038 * np.sin(2 * (t - np.pi / 2)) ** 2; T = turn(n0, np.degrees(w), hub); d = np.cos(t) * side + np.sin(t) * up; p, q = (T[:3, :3] @ x + T[:3, 3] + d * e for x in (a, b)); hp, hq = on(p), on(q); hubs.append(T)
            poses.append(frame(hp[0] + hp[1] * lift[0], hq[0] + hq[1] * lift[1], hp[1] + hq[1]) @ np.linalg.inv(F0))
        k = .5 - .5 * np.cos(np.linspace(0, np.pi, n)); idx = np.interp(k, np.linspace(0, 1, n), np.arange(n))                      # ease in and out
        mix = lambda L: [L[int(i)] if i == int(i) else L[int(i)] * (1 - i % 1) + L[int(i) + 1] * (i % 1) for i in idx]; tidy = lambda M: pose(M[:3, 3], *(lambda x, y: (x, y, np.cross(x, y)))(unit(M[:3, 0]), unit(M[:3, 1] - unit(M[:3, 0]) * (M[:3, 1] @ unit(M[:3, 0])))))
        go = lambda L: (lambda Q: Q + Q[-2::-1])([tidy(m) for m in mix(L)]); s.wipe = go(hubs), go(poses); s.hub = hub; s.sweep = np.degrees(far - rest)
        return s.wipe

    def wiper(s):
        H, A = s.wiper_path(); is_hub = lambda n: n.startswith(('WiperCover', 'WiperHub')); C = shift(s.hub); s.tip = s.by['WiperRubber']['P']; B = {'root': ('', I4), 'wiper_hub': ('root', C), 'wiper_arm': ('root', C)}
        s.write('wiper', [dress(p, OUT, 'matt', bone=1 if is_hub(p['name']) else 2) for p in s.pick('body', only=('Wiper',))], bones=list(B)); mid.skeleton(f'{s.out}/wiper', B)
        mid.animation(f'{s.out}/wiper', 'wiper', B, {'wiper_hub': [h @ C for h in H], 'wiper_arm': [a @ C for a in A]}, 2.)

    # -------------------------------------------------------------------------------------------- inside
    def seen(s):
        """Outer parts that show from the driver's seat: by sight lines from a few places of the head."""
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        L = [p for p in s.parts if p['mat'] not in ('glass', 'lens', 'lens_red', 'lens_amber') and not p['group'].startswith('wheel')]; k = np.r_[0, np.cumsum([len(p['P']) for p in L])]; V = np.concatenate([p['P'] for p in L]); T = np.concatenate([p['T'] + o for p, o in zip(L, k)])
        bvh = BVHTree.FromPolygons([tuple(v) for v in V.tolist()], [tuple(t) for t in T.tolist()], all_triangles=True); owner = np.repeat(np.arange(len(L)), [len(p['T']) for p in L]); got = set()
        eyes = [EYE + d for d in ([0, 0, 0], [-.12, .03, -.1], [.14, .05, -.12], [0, .08, .02], [.05, -.06, -.18], [.3, .02, -.05], [.1, .03, .08])]
        k = np.arange(60000) + .5; z, a = 1 - k / 30000, k * np.pi * (3 - 5 ** .5); D = np.c_[np.sqrt(1 - z * z) * np.cos(a), z, np.sqrt(1 - z * z) * np.sin(a)]; q = V[T]; fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); back = set()
        for e in eyes:
            o = Vector(e)
            for v in D.tolist():
                h = bvh.ray_cast(o, Vector(v))[2]
                if h is None: continue
                p = L[owner[h]]
                if p['group'] == 'interior' or p['name'].startswith('Wiper'): continue
                if fn[h] @ v < 0: got.add(p['name'])
                else: back.add(h)                                  # sheet metal seen from behind: the game would show nothing here
        got |= {p['name'] for p in L if p['name'].startswith(('HoodStar', 'WasherJet', 'Cowl', 'DividerTrim', 'DripMoulding', 'MirrorShell'))}          # small things that slip between the sight lines
        s.backs = {}; first = np.r_[0, np.cumsum([len(p['T']) for p in L])]
        for h in back: s.backs.setdefault(owner[h], set()).add(int(h - first[owner[h]]))
        out = []
        for i, H in s.backs.items():                               # the hit triangles and two rings around them, turned to the inside
            p = L[i]; on = np.zeros(len(p['P']), bool); hit = np.zeros(len(p['T']), bool); hit[list(H)] = True; same = soup.weld((p['P'], 5))[1]; node = np.zeros(same.max() + 1, bool)
            for _ in range(2): node[same[p['T'][hit]].ravel()] = True; hit |= node[same[p['T']]].any(1)
            if 'Seal' in p['name']: hit[:] = True                  # a thin strip: patches of it would show
            out.append({**p, 'T': p['T'][hit], 'mat': p['mat'] if 'Seal' in p['name'] else 'plastic', 'uv': False})
        s.backing = out
        return got

    def interior(s):
        E = shift(-EYE); W = s.wheel_pose(); vis = s.seen(); show = [p for p in s.parts if p['name'] in vis and p['group'] not in ('interior', 'glass')]
        moving = lambda p: p['node'] is not None or p['name'] in ('ParkBrakeRelease', 'WindowSwitchFrontL', 'WindowSwitchFrontR') or p['name'].startswith(('PedalParkBrake', 'PedalRibsParkBrake'))
        still = [p for p in s.pick('interior') if not moving(p)]
        L = [dress(p, IN, 'cab_matt', M=E) for p in still] + [dress(p, {**OUT, 'glass': 'cab_glass'}, 'matt', M=E) for p in show if p['mat'] != 'paint' and not p['name'].startswith('MirrorGlass')]
        L += [dress(p, IN, 'cab_matt', M=E, flip=p['mat'] == 'glass') for p in s.pick('glass', no=('GlassFront',))]
        L += [dress(p, {}, 'cab_matt', M=E, flip=True) for p in s.backing] + [dress(s.rim(n), {}, 'cab_matt', M=E) for n in ('Windscreen', 'RearWindow')]; s.panes = s.glass_panes(); s.pane_masks(); at = lambda v: np.asarray(v) - EYE
        glass = [(s.by['MirrorGlass_' + sd], n) for sd, n in (('L', 'close'), ('R', 'far'))]; parts = ['default', 'a_mirrors', 'p_mirrors']      # live picture, and a plain shiny one for when mirrors are switched off
        for p, n in glass: L += [dress(p, {}, 'matt', M=E, mat='mirror_' + n, part='a_mirrors'), dress(p, IN, 'matt', M=E, part='p_mirrors')]
        s.write('interior/interior', L, [(f'{n}_mirror', None, at((p['P'].min(0) + p['P'].max(0)) / 2), (1, 0, 0, 0), 'a_mirrors') for p, n in glass] + [('hood', None, at((0, 0, 0)), (1, 0, 0, 0)), ('steering_w', None, at(W[:3, 3]), quat(W))] + [(n, None, at(M[:3, 3]), quat(M)) for n, (M, *_) in s.panes.items()], parts=parts, variants={'default': parts, 'live': parts[:2]})
        mid.collision(f'{s.out}/interior/interior', [(at((0, .93, -.68)), (1.45, .16, .38))], parts=parts)
        s.write('front', [dress(p, OUT, 'matt') for p in show if p['mat'] == 'paint']); s.skeleton(E, W)
        s.write('steering/steering', [dress(p, IN, 'cab_matt', M=np.linalg.inv(W)) for p in s.pick('interior') if p['node'] == 'SteeringWheel'])
        s.visible = sorted(vis)

    def sheet(s, name):
        """A curved pane as a height over its mean plane, going on smoothly past the edge: function point(s) -> point(s) on it, outward normal(s)."""
        p = s.by[name]; g = p['P']; o = g.mean(0); n = unit(np.linalg.svd(g - o, full_matrices=False)[2][2]); n = n * np.sign(n @ (o - [0, 1., .4])); u = unit(np.cross([0, 1., 0], n)); v = np.cross(n, u)
        base = lambda P: (lambda a, b: np.stack([1 + 0 * a, a, b, a * a, a * b, b * b, a ** 4, a * a * b], -1))((P - o) @ u, (P - o) @ v); fit = np.linalg.lstsq(base(g), (g - o) @ n, rcond=None)[0]; s.sheet_error = np.abs(base(g) @ fit - (g - o) @ n).max()
        f = lambda P: P + np.multiply.outer(base(P) @ fit - (P - o) @ n, n); h = 1e-3
        def on(P): q = f(P); return q, unit(np.cross(f(P + h * u) - q, f(P + h * v) - q))
        return on

    def rim(s, name, a=-.006, b=.05, out=False):
        """Black band round a bonded window, facing the cabin: closes the joint between glass and pillar. out: the same from the outside."""
        g = s.by[name]; i, inv = soup.weld((g['P'], 4)); P, T = g['P'][i], inv[g['T']]; on = s.sheet(name); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); u, c = np.unique(np.sort(e, 1), axis=0, return_counts=True); E = u[c == 1]; used = np.unique(E); E = np.searchsorted(used, E); P = P[used]; N = on(P)[1]
        d = unit(np.cross(P[E[:, 1]] - P[E[:, 0]], N[E].sum(1))); d = d * np.sign(((P[E].mean(1) - g['P'].mean(0)) * d).sum(1))[:, None]; D = np.zeros_like(P); [np.add.at(D, E[:, j], d) for j in (0, 1)]; D = unit(D); w = .012 if out else .004; o = len(P); F = []
        (A, NA), (B, NB) = on(P + D * a), on(P + D * b); V, N = np.concatenate([A - NA * w, B - NB * w]), np.concatenate([NA, NB]) * (1 if out else -1)
        for x, y in E:
            for f in ([x, y, y + o], [x, y + o, x + o]): n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); F.append(f if n @ N[x] > 0 else f[::-1])
        return dict(name='Band', group='interior', mat='rubber', node=None, P=V, N=N, UV=np.zeros((2 * o, 2)), T=np.array(F), uv=False, AO=np.ones(2 * o))

    def glass_panes(s):
        """Flat stand-ins for the raindrops: frame with y out of the car, width along x, height along z; then size and the pane's own surface."""
        out = {}
        for n, name in (('front_glass', 'Windscreen'), ('close_glass', 'GlassFront_L'), ('far_glass', 'GlassFront_R'), ('close_glass1', 'GlassRear_L'), ('far_glass1', 'GlassRear_R'), ('rear_glass', 'RearWindow')):
            p = s.by[name]; q = p['P']; m = p['N'][p['N'] @ unit(p['N'].mean(0)) > .6].mean(0); c = q.mean(0); m = unit(np.linalg.svd(q - c, full_matrices=False)[2][2]); m = m * np.sign(m @ (c - [0, 1., .4])); up = unit(np.array([0, 1., 0]) - m * m[1]); x = np.cross(m, -up); L = (q - c) @ np.c_[x, m, -up]
            lo, hi = L.min(0), L.max(0); o = c + np.c_[x, m, -up] @ np.array([(lo[0] + hi[0]) / 2, 0, (lo[2] + hi[2]) / 2]); out[n] = (pose(o, x, m, -up), float(hi[0] - lo[0]), float(hi[2] - lo[2]), name, float(np.ptp(L[:, 1])))
        return out

    def pane_masks(s):
        """Outline of the windows that open, for the raindrops: white glass on black, the picture as wide and as high as the pane."""
        from PIL import Image, ImageDraw
        os.makedirs(s.out + '/texture', exist_ok=True)
        for n in ('close_glass', 'far_glass'):
            M, w, h, name, _ = s.panes[n]; g = s.by[name]; q = ((g['P'] - M[:3, 3]) @ M[:3, :3])[:, [0, 2]] / (w, h) + .5; im = Image.new('L', (512, 512)); d = ImageDraw.Draw(im)
            for t in g['T']: d.polygon([tuple(v) for v in (q[t] * 512).tolist()], fill=255)
            Image.merge('RGBA', [im.resize((128, 128), Image.BOX)] * 3 + [Image.new('L', (128, 128), 255)]).save(f'{s.out}/texture/{n}_mask.tga'); mid.tobj(f'{s.out}/texture/{n}_mask', n + '_mask.tga', False, mips=False)

    def skeleton(s, E, W):
        """Animated half of the cabin: needles, key, knobs, levers, warning lamps, front windows, wiper."""
        F = s.frames; X = np.array([1., 0, 0]); c = s.rig['controls']; B, K, L = {'root': ('', I4)}, {}, []; rot = lambda n, a: F[n] @ turn(X, a)
        # bone: rest pose, parent, parts of the model by node; one name of the rig stays one bone, the lever becomes a chain so that its jobs do not mix
        def bone(name, M, up='root'): B[name] = (up, E @ M); return list(B).index(name)
        def skin(name, parts, **kw): L.extend(dress(p, IN, 'cab_matt', bone=list(B).index(name), M=E, **kw) for p in parts)
        node = lambda *n: [p for p in s.pick('interior') if p['node'] in n]; named = lambda *n: [p for p in s.pick('interior') if p['name'] in n]
        def anim(name, keys, time=1.): mid.animation(f'{s.out}/interior/{name}', 'anim', B, {b: [E @ m for m in q] for b, q in keys.items()}, time); K[name] = keys
        bone('steering_w', W)
        for n in ('Speed', 'Rev', 'Fuel', 'Coolant', 'Oil', 'Economy', 'Hour', 'Minute'): bone('n_' + n.lower(), F['Needle' + n]); skin('n_' + n.lower(), node('Needle' + n))
        s.dials = {}
        def gauge(g, name, lo, hi, n, f=lambda v: v):
            pts = np.array(s.rig['gauges'][g]['points']); v = np.linspace(lo, hi, n); a = np.interp([f(x) for x in v], pts[:, 0], pts[:, 1]); s.dials[name] = (g, lo, hi, n, a); anim(name, {'n_' + g.lower(): [rot('Needle' + g, x) for x in a]})
        gauge('Speed', 'speed', 0, 240, 25); gauge('Rev', 'rpm', 0, 7000, 29); gauge('Fuel', 'fuel', 0, 1, 11); gauge('Coolant', 'coolant', 40, 120, 9); gauge('Oil', 'oil', 0, 3, 9); gauge('Economy', 'economy', 0, 1, 7)
        for g, name, per in (('Hour', 'hour', 24), ('Minute', 'minute', 60)):          # turns right round, so the angles must not wrap
            pts = np.array(s.rig['gauges'][g]['points']); r = (pts[1, 1] - pts[0, 1]) / pts[1, 0]; n = 49 if per == 24 else 25; v = np.linspace(0, per, n); a = pts[0, 1] + r * v; s.dials[name] = (g, 0, per, n, a); anim(name, {'n_' + g.lower(): [rot('Needle' + g, x) for x in a]})
        bone('key', F['IgnitionKey']); skin('key', node('IgnitionKey')); anim('key', {'key': [rot('IgnitionKey', a) for a in np.interp(np.linspace(0, 1, 13), [0, 1 / 3, 2 / 3, 1], [0, 70, 70, 105])]})          # off, on, running, starter
        bone('light_knob', F['LightKnob']); skin('light_knob', node('LightKnob')); anim('light_knob', {'light_knob': [rot('LightKnob', a) for a in np.interp(np.linspace(0, 1, 7), [0, .5, 1], [0, 32, 66])]})
        # combination lever: indicators, high beam, flasher, wiper ring, one below the other
        lv, bm = F['ComboLever'], F['ComboLeverBeam']; q = np.concatenate([p['P'] for p in named('ComboLever')]); ax = unit(q[q[:, 0].argmin()] - q[q[:, 0].argmax()]); tip = pose(q[q[:, 0].argmin()], ax, *(lambda y: (y, np.cross(ax, y)))(unit(np.cross([0, 1., 0], ax))))
        bone('lever', lv); bone('lever_beam', bm, 'lever'); bone('lever_flash', bm, 'lever_beam'); bone('lever_wiper', tip, 'lever_flash'); skin('lever_wiper', node('ComboLeverBeam'))
        anim('lever_turn', {'lever': [lv @ turn(X, a) for a in (-7, 0, 7)]}); anim('lever_beam', {'lever_beam': [bm @ turn(X, a) for a in (0, 6)]}); anim('lever_flash', {'lever_flash': [bm @ turn(X, a) for a in (0, -5)]}); anim('lever_wiper', {'lever_wiper': [tip @ turn(X, a) for a in (0, 16, 32, 48)]})
        bone('hazard', F['Hazard']); skin('hazard', node('Hazard')); anim('hazard', {'hazard': [rot('Hazard', a) for a in (0, 5)]})
        # selector: gate positions as pairs of angles
        S0, S1 = F['Selector'], F['SelectorSide']; rel = np.linalg.inv(S0) @ S1; P = c['Selector']['positions']; at = lambda a: S0 @ turn(X, a[0]) @ rel @ turn(X, a[1]); bone('selector', S1); skin('selector', node('SelectorSide'))
        way = [P['R'], P['R'], P['N'], P['N'], (P['D'][0], P['N'][1]), P['D'], P['D']]; anim('selector', {'selector': [at(a) for a in (P['R'], np.mean([P['R'], P['N']], 0), P['N'], np.mean([P['N'], P['D']], 0), P['D'])]})
        # parking brake: the pedal goes down when it is set, the release handle comes out when it is let go
        pull = shift((0, 0, .022)); fl = named('PedalParkBrake'); pc = np.concatenate([p['P'] for p in fl]).mean(0); push = turn((1, 0, 0), -9, pc + [0, .19, -.09]); bone('park_pedal', shift(pc)); skin('park_pedal', [p for p in s.pick('interior') if p['name'] in ('PedalParkBrake', 'PedalRibsParkBrake')])
        rc = named('ParkBrakeRelease')[0]['P'].mean(0); bone('park_release', shift(rc)); skin('park_release', named('ParkBrakeRelease'))
        anim('parking', {'park_pedal': [shift(pc), push @ shift(pc)], 'park_release': [pull @ shift(rc), shift(rc)]})
        for sd in 'LR':
            q = named('WindowSwitchFront' + sd)[0]['P']; o = (q.min(0) + q.max(0)) / 2; b = 'switch_' + sd.lower(); bone(b, shift(o)); skin(b, named('WindowSwitchFront' + sd)); anim(b, {b: [shift(o) @ turn(X, a) for a in (-7, 0, 7)]})
            g, w = s.by['GlassFront_' + sd], 'win_' + sd.lower(); bone(w, I4); skin(w, [g], flip=True); anim('window_' + sd.lower(), {w: [s.pane[sd](k) for k in np.linspace(0, 1, 9)]})
        # warning lamps: a glowing copy of the lamp waits behind the panel and comes to the front
        out = -F['NeedleSpeed'][:3, 0]
        for p in s.pick('interior'):
            t = p['mat'].removeprefix('lamp_tell_')
            if t == p['mat']: continue
            o = p['P'].mean(0); b = 't_' + t; bone(b, shift(o)); front = {**p, 'mat': 'tell_' + t}; face = p['N'][p['T'][:, 0]] @ out > .9; front['T'] = p['T'][face]
            L.append(dress(front, IN, 'tell', mat='tell', bone=list(B).index(b), M=E, shade=False)); anim(b, {b: [shift(o - out * HIDE), shift(o + out * .00012)]})
        H, A = s.wipe; C = shift(s.hub); mark = shift(s.hub); bone('wiper_hub', C); bone('wiper_arm', C); L += [dress(p, OUT, 'matt', bone=list(B).index('wiper_hub' if p['name'].startswith(('WiperCover', 'WiperHub')) else 'wiper_arm'), M=E) for p in s.pick('body', only=('Wiper',))]
        r = s.by['WiperRubber']['P']; m = r.mean(0); bone('wiper_blade', shift(m), 'wiper_arm'); s.blade = float(np.ptp(r[:, 0])); anim('wiper', {'wiper_hub': [h @ C for h in H], 'wiper_arm': [a @ C for a in A]}, 2.)
        side, back = W[:3, 0], W[:3, 1]; anim('wheel_tilt', {'steering_w': [turn(side, a, W[:3, 3] - back * .35) @ W for a in (2.5, 0, -2.5)]}); anim('wheel_reach', {'steering_w': [shift(back * d) @ W for d in (-.02, .01, .04)]})
        s.bones, s.keys = B, K; mid.skeleton(f'{s.out}/interior/anim', B); s.write('interior/anim', L, bones=list(B), variants={'default': ['default'], 'live': ['default']})

    # -------------------------------------------------------------------------------------------- the rest
    def ground(s):
        """Soft shadow under the car: a plane for the dealer's hall, and the picture that the game lays on the road."""
        from PIL import Image, ImageDraw
        from scipy.ndimage import gaussian_filter
        (w, l), n = SHADOW, 128; im = Image.new('L', (n, 2 * n)); q = np.concatenate([p['P'] for p in s.pick('body', 'under')])[:, [0, 2]]; from scipy.spatial import ConvexHull; h = q[ConvexHull(q).vertices] * .95
        ImageDraw.Draw(im).polygon([((x / w + .5) * n, (z / l + .5) * 2 * n) for x, z in h], fill=235); a = gaussian_filter(np.asarray(im, float), (7, 7)); a[[0, -1]] = 0; a[:, [0, -1]] = 0
        os.makedirs(s.out + '/texture', exist_ok=True); Image.fromarray(np.dstack([np.zeros(a.shape + (3,)), a]).astype('u1'), 'RGBA').save(s.out + '/texture/ui_shadow.tga'); mid.tobj(s.out + '/texture/ui_shadow', 'ui_shadow.tga', False)
        P = np.array([[x, .004, z] for z in (-l / 2, l / 2) for x in (-w / 2, w / 2)]); uv = np.array([[0, 1], [1, 1], [0, 0], [1, 0.]]); mid.model(s.out + '/ui_shadow', [Mesh('ground', P, np.tile([0, 1., 0], (4, 1)), np.array([[0, 2, 1], [1, 2, 3]]), [uv])], TABLE)

    def build(s):
        s.cabin(); s.chassis(); s.wheels(); s.windows(); s.wiper(); s.far_interior(); s.interior(); s.ground(); return s
