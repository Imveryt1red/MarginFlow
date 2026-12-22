"""Build the mod for Euro Truck Simulator 2 and American Truck Simulator.

python -m scs.pack TOOLS OUT [--run WRAPPER] [--keep-pictures]

TOOLS: unpacked "Conversion Tools" of SCS Software (modding.scssoft.com, not part of this project). OUT: new folder; the .scs files appear in it: one for each game, a small addition for the Road Trip mode of the American one,
and for each game a tiny one that gives the engines the game's own voices instead of ours.
--run: program that starts Windows programs (wine), not needed on Windows. --keep-pictures: do not render the workshop pictures again.
"""
import argparse, os, re, shutil, subprocess, sys, zipfile

VERSION, HOME = '1.1', 'vehicle/truck/mercedes_w124'
TEXT = """Mercedes-Benz W124 (1989-1993), легковой автомобиль для игрока.

Двигатели 230 E, 300 E, 320 E и 500 E, автоматы 722.3 и 722.5, 12 заводских красок и свой цвет.
Работают: приборы, контрольные лампы, ключ, рычаг поворотников, селектор, стеклоподъёмники, дворник, свет, поворотники, стоп-сигналы и задний ход.

Подсветка приборов на выбор: жёлто-оранжевая, жёлтая или белая. Продаётся в мастерской как салон.
Свой звук двигателей: запуск, холостой ход, разгон, сброс газа, остановка. Отдельные голоса у четвёрки, шестёрок и V8.

Модель построена с нуля по чертежу."""
TRIP = """Добавка к моду Mercedes-Benz W124 для режима Road Trip (нужно дополнение Road Trip: Ford).

Машина появляется у автодилера и подходит для легковых заказов. Основной мод тоже должен быть включён."""
STOCK = """Запасной звук для мода Mercedes-Benz W124: двигатели говорят голосами из самой игры.

Нужен, только если со своим звуком мода двигатель молчит. Ставьте выше основного мода."""


def stand_ins(base):
    """The game's own pictures that our materials name: the converter wants to see them. They do not go into the mod."""
    from PIL import Image
    def put(p, text, c):
        os.makedirs(os.path.dirname(f'{base}/{p}'), exist_ok=True); Image.new('RGBA', (16, 16), c).save(f'{os.path.dirname(f"{base}/{p}")}/stand_in.tga'); open(f'{base}/{p}.tobj', 'w', newline='\n').write(text)
    flat = 'map\t2d\tstand_in.tga\naddr\trepeat\trepeat\n'; cube = 'map cube\n' + '\tstand_in.tga\n' * 6 + '\naddr\n' + '\tclamp_to_edge\n' * 3 + '\nnomips\n'
    put('vehicle/truck/upgrade/paintjob/empty', flat, (0, 0, 0, 0))
    for n in ('close_mirror_reflection', 'far_mirror_reflection'): put('material/environment/' + n, flat, (128, 128, 128, 255))
    for n in ('vehicle_reflection', 'interior_reflection'): put('material/environment/' + n, cube, (128, 128, 128, 255))


def convert(tools, work, run):
    """Run the converter over work/tool/base; returns the folder with the game files."""
    tool = work + '/tool'
    if not os.path.exists(tool + '/bin'): shutil.copytree(tools + '/bin', tool + '/bin')
    if not os.path.exists(tool + '/base/effect'): shutil.copytree(tools + '/base/effect', tool + '/base/effect')
    shutil.rmtree(tool + '/rsrc', ignore_errors=True); d = tool + '/bin/win_x64/tools'; log = d + '/mass_convert.log'
    if os.path.exists(log): os.remove(log)
    r = subprocess.run([*([run] if run else []), 'resconvert.exe' if run else d + '/resconvert.exe', '-update', '-root', 'base'], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    t = open(log, errors='replace').read(); bad = [l for l in t.split('\n') if 'ERROR' in l]; warn = {re.sub(r'^.*?WARNING \*\*\* : ', '', l) for l in t.split('\n') if 'WARNING' in l}
    print('converter:', len(bad), 'errors,', len(warn), 'kinds of warnings'); print('\n'.join([*bad, *sorted(warn)]))
    if bad or r.returncode: raise SystemExit('conversion failed')
    return tool + '/rsrc/base/@cache'


def shoot(base, shots, names=('car', 'leather', 'leather_y', 'leather_w', 'lamp', 'tyre', 'disc', 'wheel_st', 'mirror', 'mod'), many=3):
    """Render the pictures, a few at a time, each in a program of its own (Blender changes the search path, so no worker pool)."""
    todo, busy = list(names), []
    while todo or busy:
        while todo and len(busy) < many: n = todo.pop(0); busy.append((n, subprocess.Popen([sys.executable, '-W', 'ignore', '-m', 'scs.icons', base, shots, n], stdout=subprocess.DEVNULL)))
        n, q = busy.pop(0)
        if q.wait() or not os.path.exists(f'{shots}/{n}.png'): raise SystemExit(f'no picture of {n}')


def main():
    p = argparse.ArgumentParser(); p.add_argument('tools'); p.add_argument('out'); p.add_argument('--run'); p.add_argument('--keep-pictures', action='store_true'); a = p.parse_args(); tools, out = os.path.abspath(a.tools), os.path.abspath(a.out)
    from . import car, defs, icons, materials
    work = out + '/work'; base = work + '/tool/base'; shots = work + '/pictures'; os.makedirs(shots, exist_ok=True); shutil.rmtree(f'{base}/{HOME}', ignore_errors=True)
    c = car.Car(base).build(); materials.pictures(c.out + '/texture'); print('\n'.join(f'{k:20s} {v["triangles"]:7d} triangles, {v["materials"]} materials' for k, v in c.log.items()))
    if not a.keep_pictures: shoot(base, shots)
    voice = f'{work}/sound'; from . import sound; sound.banks(voice)
    icons.drawn(shots); icons.finish(shots, base); icons.plate(base); stand_ins(base); cache = convert(tools, work, a.run)
    for game, name, label, text in (('ets2', 'mercedes_w124_ets2', 'Mercedes-Benz W124', TEXT), ('ats', 'mercedes_w124_ats', 'Mercedes-Benz W124', TEXT), ('road_trip', 'mercedes_w124_ats_road_trip', 'Mercedes-Benz W124 - Road Trip', TRIP), ('ets2_stock', 'mercedes_w124_ets2_game_sound', 'Mercedes-Benz W124 - game sound', STOCK), ('ats_stock', 'mercedes_w124_ats_game_sound', 'Mercedes-Benz W124 - game sound', STOCK)):
        mod = f'{work}/{game}'; shutil.rmtree(mod, ignore_errors=True); os.makedirs(mod)
        for d, _, F in os.walk(cache):
            for f in F if game in ('ets2', 'ats') else ():
                r = os.path.relpath(os.path.join(d, f), cache).replace(os.sep, '/')
                if r.startswith((HOME + '/', 'automat/', 'material/ui/')) and not (game == 'ets2' and 'brand_logo' in r) and 'stand_in' not in r: os.makedirs(os.path.dirname(f'{mod}/{r}'), exist_ok=True); shutil.copy(f'{cache}/{r}', f'{mod}/{r}')
        if game in ('ets2', 'ats'): shutil.copytree(voice, mod + '/sound/truck')
        if 'stock' in game: defs.stock(mod, game[:4].strip('_'))
        else: defs.write(c, mod, game)
        shutil.copy(base + '/mod_icon.jpg', mod); open(mod + '/mod_description.txt', 'w', encoding='utf-8', newline='\n').write(text)
        open(mod + '/manifest.sii', 'w', encoding='utf-8', newline='\n').write('SiiNunit\n{\n' + str(defs.Unit('mod_package', '.w124_package', package_version=VERSION, display_name=label, author='W124', category=['truck'], icon='mod_icon.jpg', description_file='mod_description.txt', compatible_versions=['1.62.*'])) + '}\n')
        name = f'{out}/{name}.scs'
        with zipfile.ZipFile(name, 'w', zipfile.ZIP_DEFLATED) as z:
            for d, _, F in sorted(os.walk(mod)):
                for f in sorted(F): q = os.path.join(d, f); z.write(q, os.path.relpath(q, mod).replace(os.sep, '/'), zipfile.ZIP_STORED if '/sound/' in q.replace(os.sep, '/') else None)          # the game reads sounds straight from the file
        print(name, os.path.getsize(name) >> 10, 'KB')


if __name__ == '__main__': main()
