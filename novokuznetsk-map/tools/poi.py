"""Names on the map: shops and offices from OSM tied to the wall they belong to, addresses, stops."""
import re, collections
from city import *

KINDS = ('shop', 'amenity', 'office', 'leisure', 'tourism', 'craft', 'healthcare')
SKIP = {'parking', 'bench', 'waste_basket', 'waste_disposal', 'recycling', 'shelter', 'parking_entrance', 'vending_machine', 'telephone', 'playground', 'garden', 'pitch', 'fountain', 'toilets', 'atm', 'payment_terminal', 'track', 'park', 'picnic_table', 'drinking_water', 'post_box', 'grave_yard', 'monument', 'artwork', 'viewpoint', 'swimming_pool', 'fitness_station'}
DEF = {'pharmacy': 'Аптека', 'convenience': 'Продукты', 'hairdresser': 'Парикмахерская', 'supermarket': 'Супермаркет', 'cafe': 'Кафе', 'post_office': 'Почта России', 'bank': 'Банк', 'library': 'Библиотека', 'alcohol': 'Напитки', 'butcher': 'Мясо', 'florist': 'Цветы', 'clothes': 'Одежда', 'car_repair': 'Автосервис', 'tyres': 'Шиномонтаж',
       'car_parts': 'Автозапчасти', 'fuel': 'АЗС', 'car_wash': 'Автомойка', 'hardware': 'Хозтовары', 'doityourself': 'Стройматериалы', 'kindergarten': 'Детский сад', 'school': 'Школа', 'clinic': 'Поликлиника', 'dentist': 'Стоматология', 'police': 'Полиция', 'fire_station': 'Пожарная часть', 'bakery': 'Хлеб', 'pet': 'Зоотовары', 'mobile_phone': 'Связь', 'fast_food': 'Закусочная'}
BACK = {'pharmacy': (32, 128, 84), 'supermarket': (196, 40, 36), 'convenience': (34, 116, 70), 'alcohol': (120, 32, 44), 'bank': (30, 96, 74), 'post_office': (28, 72, 142), 'hairdresser': (124, 62, 128), 'florist': (190, 70, 110), 'car_parts': (38, 60, 110), 'fuel': (196, 60, 40), 'cafe': (134, 74, 40), 'clothes': (56, 60, 72), 'bakery': (170, 108, 42)}


def cut(n, lim=42):
    if n.isdigit(): return 'Почта России'
    if len(n) <= lim: return n
    return n[:lim + 1].rsplit(' ', 1)[0].rstrip(' ,-(').replace('Орджоникидзеского', 'Орджоникидзевского')


def label(t):
    for k in KINDS:
        if k in t and t[k] not in SKIP and t[k] not in ('no', 'vacant'):
            n = t.get('name') or t.get('brand') or DEF.get(t[k])
            if n: return cut(re.sub(r'\s+', ' ', n).strip()), t[k]
    return None


def find(c):
    """building id -> [dict(name, kind, edge, t)], plus addresses and stops"""
    by = collections.defaultdict(list)
    for i, (lo, la, t) in c.nodes.items():
        q = label(t) if t else None
        if not q: continue
        x, y = fwd(lo, la); p = Point(x, y)
        if not c.core.contains(p): continue
        near = sorted(c.lB.near(p, 9), key=lambda o: o['poly'].distance(p))
        near = [o for o in near if o['kind'] not in ('house', 'shed', 'garage', 'cottage')] or near
        if not near: continue
        o = near[0]; e = [(LineString([e.a, e.b]).distance(p) + 6 * e.end + 30 * e.party + (3 if e.side == 'yard' and o['kind'] == 'flats' else 0), k) for k, e in enumerate(o['plan'])]; k = min(e)[1]; E = o['plan'][k]; by[o['id']].append(dict(name=q[0], kind=q[1], edge=k, t=float(np.clip((p.x - E.a[0]) * E.dir[0] + (p.y - E.a[1]) * E.dir[1], 0, E.len))))
    for o in c.B:
        q = label(o['tags'])
        if q and o['kind'] not in ('house', 'shed', 'garage', 'cottage', 'church'):
            k = max(range(len(o['plan'])), key=lambda i: o['plan'][i].len * (1 + (o['plan'][i].side != 'yard' if o['kind'] == 'flats' else o['plan'][i].side == 'yard')) * (not o['plan'][i].party)); by[o['id']].insert(0, dict(name=q[0], kind=q[1], edge=k, t=o['plan'][k].len / 2))
    # keep one board per ~14 m of a wall, and one name once per building
    for i, L in by.items():
        out = []
        for p in L:
            if any(q['name'] == p['name'] or (q['edge'] == p['edge'] and abs(q['t'] - p['t']) < 13) for q in out): continue
            p['back'] = BACK.get(p['kind'], [(52, 84, 132), (150, 48, 44), (46, 104, 88), (90, 74, 120), (70, 76, 84)][sum(map(ord, p['name'])) % 5]); out.append(p)
        by[i] = out[:6]
    addr = {}
    for o in c.B:
        st, hn = o['tags'].get('addr:street'), o['tags'].get('addr:housenumber')
        if st and hn and o['kind'] not in ('house', 'shed', 'cottage', 'garage'): addr[o['id']] = f"{short(st)}, {hn}"
    stops = [(i, x, y, t.get('name', 'Остановка'), k) for k, key in (('bus', ('highway', 'bus_stop')), ('tram', ('railway', 'tram_stop'))) for i, x, y, t in c.P.get(key, [])]
    return dict(by), addr, stops


def short(s):
    for a, b in (('улица', 'ул.'), ('проспект', 'пр-т'), ('переулок', 'пер.'), ('проезд', 'пр-д'), ('бульвар', 'б-р'), ('шоссе', 'ш.')):
        if s.startswith(a + ' '): return b + ' ' + s[len(a) + 1:]
        if s.endswith(' ' + a): return b + ' ' + s[:-len(a) - 1]
    return s


if __name__ == '__main__':
    c = City(); by, addr, stops = find(c); pickle.dump((by, addr, stops), open(BUILD + '/poi.pkl', 'wb')); names = {p['name'] for L in by.values() for p in L}
    print('buildings with boards', len(by), 'boards', sum(map(len, by.values())), 'names', len(names), 'addresses', len(addr), len(set(addr.values())), 'stops', len(stops)); print(sorted(names)[:200]); print(sorted({s[3] for s in stops}))
