"""Roads, rails and trams of the district with real widths and surfaces."""
import warnings; warnings.filterwarnings('ignore')
from geo import *

DRIVE = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'service', 'track', 'road',
         'primary_link', 'secondary_link', 'tertiary_link', 'trunk_link'}
RANK = {'primary': 6, 'trunk': 6, 'secondary': 5, 'tertiary': 4, 'unclassified': 3, 'residential': 3, 'living_street': 2, 'service': 1, 'track': 0, 'road': 1}
MAIN = {'primary', 'secondary', 'tertiary', 'trunk'}

# carriageway width in metres for one OSM line, measured on aerial imagery across the street axis
WIDTH_NAME = {
    ('Притомское шоссе', 'primary'): 9.5, ('Притомское шоссе', 'secondary'): 8.8, ('Фесковская улица', 'primary'): 11.5,
    ('Кузнецкое шоссе', None): 14.0, ('Байдаевское шоссе', 'primary'): 13.0, ('Байдаевское шоссе', 'secondary'): 15.5,
    ('Байдаевский мост', None): 8.0, ('Мурманская улица', 'primary'): 11.5, ('Мурманская улица', 'oneway'): 8.8, ('Мурманская улица', 'secondary'): 10.5,
    ('Магнитогорская улица', 'primary'): 13.0, ('Магнитогорская улица', 'oneway'): 9.0, ('Магнитогорская улица', 'tertiary'): 10.0,
    ('Улица Зыряновская', None): 7.8, ('Зыряновская улица', 'oneway'): 9.0, ('Улица Разведчиков', None): 7.0, ('улица Разведчиков', 'secondary'): 9.6,
    ('проспект Шахтёров', 'secondary'): 14.0, ('улица Герцена', None): 9.0, ('Тернопольская улица', None): 7.0, ('Слесарная улица', None): 10.0,
    ('Шахтостроевская улица', None): 7.0, ('Сивашская улица', None): 6.8, ('Автодорожная улица', None): 7.0, ('Херсонская улица', None): 6.5,
    ('Зенковская улица', None): 5.8, ('Скоростная улица', None): 7.2, ('Юбилейная улица', None): 6.2, ('Кольская улица', None): 5.6,
    ('улица Пушкина', 'oneway'): 6.5, ('улица Пушкина', 'tertiary'): 10.5, ('Телецкий переулок', 'oneway'): 9.0, ('Телецкий переулок', 'tertiary'): 8.0,
    ('улица Тузовского', None): 7.2, ('улица Толбухина', None): 7.2, ('Кедровый переулок', None): 8.0, ('Кустарная улица', None): 5.6,
    ('Магнитогорский переулок', None): 9.5, ('улица Рихарда Зорге', None): 14.0, ('Стрелочный тупик', None): 7.0,
}
WIDTH_CLASS = {'primary': 10.0, 'trunk': 11.0, 'secondary': 9.0, 'tertiary': 7.0, 'unclassified': 5.5, 'residential': 5.5, 'living_street': 4.0, 'service': 4.0,
               'track': 3.0, 'road': 4.0, 'primary_link': 6.0, 'secondary_link': 6.0, 'tertiary_link': 5.5, 'trunk_link': 6.0}
WIDTH_ID = {36991148: 6.8, 33510093: 9.0, 159490497: 9.0, 36991119: 9.0}          # carriageways drawn as two lines
# dacha and village lanes tagged "unclassified" that are unpaved single tracks on the imagery
UNPAVED = {'Карьерная улица', 'Набережная улица', 'Гидротехническая улица', 'Озёрная улица', 'Виноградная улица', 'Нагорная улица', 'Букетная улица',
           'Речная улица', 'Болотная улица', 'Ракитная улица', 'улица Ромашка', 'Луговая улица', 'Грушевая улица', 'Клубничная улица', 'Огородная улица',
           'Жасминная улица', 'Подгорная улица', 'Целинная улица', 'Кустовая улица', 'Водная улица'}
SURF = {'asphalt': 'asphalt', 'paved': 'asphalt', 'concrete': 'asphalt', 'concrete:plates': 'asphalt', 'paving_stones': 'asphalt', 'gravel': 'gravel', 'fine_gravel': 'gravel',
        'compacted': 'gravel', 'unpaved': 'gravel', 'dirt': 'dirt', 'ground': 'dirt', 'earth': 'dirt', 'mud': 'dirt', 'sand': 'dirt', 'grass': 'dirt', 'wood': 'asphalt'}


class Way:
    __slots__ = ('id', 'nodes', 'xy', 'tags', 'cls', 'kind', 'width', 'surface', 'bridge', 'tunnel', 'name', 'oneway', 'lanes', 'rank', 'kerb', 'line')

    def __repr__(s): return f'<{s.kind} {s.cls} {s.name} {s.id} w={s.width}>'


def width_of(t, cls, name, oneway, wid):
    if wid in WIDTH_ID: return WIDTH_ID[wid]
    try: return min(max(float(t['width'].split()[0]), 2.0), 20.0)
    except Exception: pass
    for k in ((name, 'oneway') if oneway else None, (name, cls), (name, None)):
        if k and k in WIDTH_NAME: return WIDTH_NAME[k]
    if cls == 'service':
        s = t.get('service')
        return 3.6 if s == 'driveway' else 6.0 if s == 'parking_aisle' else 4.4
    if t.get('lanes', '').isdigit(): return max(int(t['lanes']) * 3.5, WIDTH_CLASS[cls] if not oneway else 3.5)
    if cls == 'unclassified' and name in UNPAVED: return 4.0
    if cls == 'unclassified' and not name: return 6.0
    return WIDTH_CLASS[cls]


# road nodes that lie inside a building on the map but beside it on imagery: OSM node -> x, z of the finished map
MOVED = {4676154704: (-5303.5, 1373.5), 4676154707: (-5446., 1491.), 4676154708: (-5457., 1507.), 13755052009: (-4336., 1850.), 13755052008: (-4336., 1838.), 13755052007: (-4330., 1830.),
         13755052006: (-4289.5, 1829.5), 13755052005: (-4279.5, 1830.5), 13755052004: (-4275.5, 1836.)}


def load(core=None):
    nodes, ways, rels = load_osm()
    apart = []                                       # apartment-sized blocks, used to tell paved yards from village lanes
    for w in ways.values():
        if 'building' in w[1] and len(w[0]) > 4:
            x, y = fwd([nodes[n][0] for n in w[0]], [nodes[n][1] for n in w[0]]); p = Polygon(np.c_[x, y])
            if p.area > 330: apart.append(p.centroid)
    apart = unary_union([p.buffer(75) for p in apart]); shapely.prepare(apart)
    out = []
    for i, (nd, t) in ways.items():
        if len(nd) < 2: continue
        hw, rw = t.get('highway'), t.get('railway')
        if hw in DRIVE: kind = 'road'
        elif hw in ('footway', 'path', 'pedestrian', 'steps', 'cycleway'): kind = 'foot'
        elif rw in ('rail', 'narrow_gauge'): kind = 'rail'
        elif rw == 'tram': kind = 'tram'
        else: continue
        if t.get('area') == 'yes': continue
        x, y = fwd([nodes[n][0] for n in nd], [nodes[n][1] for n in nd]); xy = np.c_[x, y]
        for k, n in enumerate(nd):
            if n in MOVED: xy[k] = MOVED[n][0], -MOVED[n][1]
        keep = np.r_[True, np.hypot(*np.diff(xy, axis=0).T) > 0.05]
        if keep.sum() < 2: continue
        xy = xy[keep]; nd = [n for n, k in zip(nd, keep) if k]
        if core is not None:                           # drop the parts of long lines that run far outside
            k = np.where(shapely.intersects(core, shapely.linestrings(np.stack([xy[:-1], xy[1:]], 1))))[0]
            if not len(k): continue
            xy = xy[k[0]:k[-1] + 2]; nd = nd[k[0]:k[-1] + 2]
        w = Way(); w.id = i; w.nodes = nd; w.xy = xy; w.tags = t; w.line = LineString(w.xy)
        if core is not None and not core.intersects(w.line): continue
        w.kind = kind; w.cls = hw if kind in ('road', 'foot') else rw; w.name = t.get('name'); w.oneway = t.get('oneway') == 'yes' or t.get('junction') == 'roundabout'
        w.bridge = t.get('bridge') not in (None, 'no', 'boardwalk') and not t.get('smoothness') == 'impassable'
        w.tunnel = t.get('tunnel') not in (None, 'no'); w.rank = RANK.get(w.cls, 1)
        if kind == 'road':
            w.width = width_of(t, w.cls, w.name, w.oneway, i)
            near = apart.intersects(w.line)
            s = SURF.get(t.get('surface'))
            if s is None:
                if w.cls == 'track': s = 'dirt'
                elif w.cls in MAIN: s = 'asphalt'
                elif w.cls == 'unclassified': s = 'gravel' if (w.name in UNPAVED or not w.name) else 'asphalt'
                elif w.cls == 'residential': s = 'asphalt' if (near or w.line.length > 330) else 'gravel'
                elif w.cls == 'living_street': s = 'asphalt' if near and t.get('maxspeed') == '20' else 'gravel'
                else: s = 'asphalt' if near else 'gravel'
            w.surface = s
            w.kerb = s == 'asphalt' and (w.cls in ('primary', 'secondary', 'tertiary') or near) and near
        elif kind == 'foot':
            w.width = {'steps': 2.0, 'path': 1.4}.get(w.cls, 2.2); w.kerb = False
            w.surface = SURF.get(t.get('surface')) or ('dirt' if w.cls == 'path' else 'asphalt')
        else: w.width, w.surface, w.kerb = 3.4 if kind == 'rail' else 2.8, 'ballast', False
        n = t.get('lanes', ''); w.lanes = int(n) if n.isdigit() else (max(1, round(w.width / 3.6)) if w.oneway else max(2, int(w.width / 3.5) // 2 * 2) if w.width > 5.4 else 1)
        out.append(w)
    return out


if __name__ == '__main__':
    import collections as C
    core = district().buffer(400); W = load(core); L = C.defaultdict(float)
    for w in W: L[(w.kind, w.cls, w.surface)] += w.line.intersection(core).length / 1000
    for k, v in sorted(L.items()): print(k, round(v, 1), 'km')
    print('bridges', [(w.kind, w.cls, w.name, w.id, round(w.line.length)) for w in W if w.bridge])
