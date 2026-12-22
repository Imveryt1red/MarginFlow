#!/usr/bin/env python3
"""Build the W124 model:  python build.py OUTDIR [--light]  ->  .blend .glb .fbx .obj

Geometry groups are computed in parallel processes and cached by source hash (W124_CACHE sets the folder).
"""
import sys, os, time, pickle, hashlib
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
QUALITY = {'full': dict(h=19., ds=13., bevel=3, seg=1.0), 'mid': dict(h=44., ds=26., bevel=1, seg=.5), 'draft': dict(h=30., ds=20., bevel=2, seg=.6), 'light': dict(h=72., ds=95., bevel=1, seg=.34, light=True)}
CACHE = os.environ.get('W124_CACHE', '/tmp/w124-cache')
BODY = ['fender', 'doors', 'side', 'hood_roof', 'lid', 'clad']
COCKPIT = ['dash', 'instruments', 'console', 'controls']
CABIN = ['seats', 'rear', 'doorcards', 'roof']
TASKS = ['body:' + b for b in BODY] + ['side_glass', 'screens', 'cowl_small', 'handles', 'mirrors', 'bumpers', 'grille', 'headlamps', 'badges', 'wheels', 'liners', 'floor'] + COCKPIT + CABIN


def run(task, q):
    mod = {'bumpers': 'front_rear', 'grille': 'front_rear', 'headlamps': 'front_rear', 'badges': 'front_rear', 'wheels': 'wheels', 'liners': 'cabin', 'floor': 'cabin', **dict.fromkeys(COCKPIT, 'dash'), **dict.fromkeys(CABIN, 'upholstery')}.get(task, 'trim')
    dep = ('surface', 'charts', 'meshkit', 'body', mod) + (('signs', 'facework') if mod in ('dash', 'upholstery') else ())
    src = b''.join(open(f'{HERE}/w124/{f}.py', 'rb').read() for f in dep)
    key = hashlib.sha1(src + repr((task, sorted(QUALITY[q].items()))).encode()).hexdigest()[:16]
    fn = f'{CACHE}/{key}.pkl'
    if os.path.exists(fn):
        return pickle.load(open(fn, 'rb'))
    t = time.time()
    from w124 import meshkit as mk, body, trim, front_rear as fr, wheels, cabin, dash, upholstery as up
    mk.Q.update(QUALITY[q]); mk.PARTS.clear()
    if task.startswith('body:'):
        body.build(task[5:])
    else:
        {'side_glass': trim.side_glass, 'screens': lambda: trim.screens(body.outlines()), 'cowl_small': lambda: (trim.cowl(), trim.wiper(), trim.small()), 'handles': trim.handles,
         'mirrors': trim.mirrors, 'bumpers': fr.bumpers, 'grille': fr.grille, 'headlamps': lambda: fr.lamps(body.outlines()), 'badges': lambda: (fr.badges(), fr.boot_details()),
         'wheels': wheels.build, 'liners': lambda: (cabin.liners(), cabin.wells(), cabin.underbody()), 'floor': cabin.floor, 'seats': up.seats, 'rear': up.rear, 'doorcards': up.doors, 'roof': up.roof,
         'dash': dash.dashboard, 'instruments': dash.instruments, 'console': dash.console, 'controls': dash.controls}[task]()
    out = (task, time.time() - t, list(mk.PARTS))
    os.makedirs(CACHE, exist_ok=True)
    tmp = f'{fn}.{os.getpid()}'; pickle.dump(out, open(tmp, 'wb')); os.replace(tmp, fn)
    return out


def collect(q='full', tasks=None, verbose=True):
    parts, bad = [], []
    with ProcessPoolExecutor(4, mp_context=mp.get_context('spawn')) as ex:
        futs = {t: ex.submit(run, t, q) for t in (tasks or TASKS)}
        for t, f in futs.items():
            try:
                _, dt, P = f.result(); parts += P
                if verbose: print(f'  {t:16s} {dt:5.1f}s {len(P):4d} parts {sum(len(x["F"]) for x in P):7d} faces')
            except Exception as e:
                bad.append(t); print('FAILED', t, repr(e), str(getattr(e, '__cause__', ''))[-500:])
    if bad:
        raise SystemExit(f'build stopped, failed groups: {bad}')
    return parts


def main(argv):
    out = os.path.abspath(next((a for a in argv if not a.startswith('-')), 'out'))
    light = '--light' in argv
    name = 'mercedes-w124' + ('-light' if light else '')
    P = collect('light' if light else 'full')
    import bpy
    from w124 import scene, textures, meshkit as mk
    mk.PARTS[:] = P
    os.makedirs(out, exist_ok=True)
    scene.PICTURES.update(textures.write(out + ('/light' if light else ''), light))
    scene.reset()
    objs = scene.realize()
    scene.hierarchy(objs)
    scene.export(f'{out}/{name}')
    scene.studio()
    scene.camera((3.9, -5.3, 1.55), (0, -.15, .6), 55)
    bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{name}.blend', compress=True)
    for e in ('blend', 'glb', 'fbx', 'obj'):
        print(f'  {name}.{e}  {os.path.getsize(f"{out}/{name}.{e}") / 1e6:.1f} MB')


if __name__ == '__main__':
    main(sys.argv[1:])
