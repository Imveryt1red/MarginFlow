"""Building table: what every footprint is (type, floors, roof, colours).

Sources, strongest first: OSM tags, hand-checked list below, storeys measured from shadows (data/survey_raw.json), typical
development of each neighbourhood. Everything random is seeded with the OSM id, so a rebuild gives the same city.
"""
import collections, random
from shapely.strtree import STRtree
import footprints
from footprints import obb
from geo import *

# hand-checked against imagery and photographs (key: OSM id)
SPECIAL = {148929667: 'dk'}
OVERRIDE = {                                                 # OSM id: (kind, floors)
    305933596: ('mall', 2), 312561017: ('mall', 2), 130008765: ('mall', 2), 130008766: ('mall', 2), 130004534: ('mall', 2), 101326999: ('mall', 2), 1998399: ('flats', 9),
    132699917: ('mall', 1), 1523754913: ('shop', 2), 96390210: ('public', 2), 318341133: ('public', 2), 318341267: ('public', 3), 149093197: ('public', 3), 543183764: ('industrial', 2),
    149362028: ('school', 3), 149362068: ('mall', 2), 149360014: ('public', 3), 149361994: ('public', 2), 149362007: ('shop', 2), 619066809: ('seminary', 3), 149362078: ('public', 3),
    401914433: ('public', 2), 403007451: ('mall', 1), 148929660: ('mall', 1), 829102557: ('mall', 1), 410195349: ('industrial', 2), 195122891: ('public', 3), 195122926: ('public', 2),
    195122871: ('public', 2), 566871511: ('kinder', 2), 585638387: ('kinder', 2), 195122869: ('kinder', 2), 195122939: ('public', 2), 195122920: ('hospital', 3), 195122885: ('flats', 5),
    179580944: ('dk2', 2), 195122917: ('shop', 2), 179580910: ('public', 2), 206346451: ('flats', 5), 951434655: ('flats', 5), 195122919: ('flats', 5), 437410811: ('flats', 5),
    195122913: ('flats', 5), 179580932: ('flats', 4), 195122914: ('flats', 5), 195122923: ('flats', 5), 195122889: ('flats', 5), 195122883: ('shop', 1), 1265054630: ('mall', 1)}
RIBBED = {951434655, 437410811, 195122913, 195122914, 195122923, 225279167, 195122903, 195122901}      # panel houses with ribbed roof slabs
NB = (87.2810, 53.7743, 87.2996, 53.7900)                    # Novobaidaevsky microdistrict: 9-storey panel slabs
PRIVATE_ROOF = [('slate', .30), ('grey', .13), ('green', .13), ('red', .13), ('blue', .11), ('brown', .20)]


def hsv_class(h, s, v):
    if s > .24 and (h < .055 or h > .93): return 'red'
    if s > .22 and .50 < h < .70: return 'blue'
    if s > .20 and .24 < h < .50: return 'green'
    if s > .18 and .055 <= h < .15: return 'brown'
    return 'slate' if v < .62 else 'grey'


def floors_from_shadow(r):
    if not r or r.get('q', 0) < 38 or not r.get('shadow'): return None
    T = {'W': [(7.5, 1), (11.7, 2), (15.6, 3), (23.5, 5), (99, 9)], 'E': [(4.3, 1), (5.6, 2), (6.7, 3), (14.6, 5), (26, 9)],
         'S': [(5, 1), (8.9, 2), (11.4, 3), (18, 5), (30, 9)]}[r['zone']]
    return next((f for lim, f in T if r['shadow'] < lim), None)


def areas():
    nodes, ways, rels = load_osm(); A = collections.defaultdict(list)
    for i, (nd, t) in ways.items():
        if len(nd) > 3 and nd[0] == nd[-1]:
            k = t.get('landuse') or t.get('leisure') or t.get('amenity') or t.get('power') or t.get('natural')
            if k:
                p = Polygon(np.c_[fwd([nodes[n][0] for n in nd], [nodes[n][1] for n in nd])]).buffer(0)
                if p.area > 1: A[k].append((p, t, i))
    return A


def load(verbose=False):
    B = footprints.load(); S = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/data/survey_raw.json')); A = areas()
    U = {k: unary_union([p for p, t, i in A.get(k, [])]).buffer(3) for k in ('industrial', 'garages', 'allotments', 'kindergarten', 'school', 'hospital', 'substation')}
    for g in U.values(): shapely.prepare(g)
    out = []
    for i, g, t in B:
        r = S.get(str(i))
        if r and r.get('absent') and i not in OVERRIDE: continue
        if r and r.get('absent'): r = None
        L, W, a = obb(g); c = g.centroid; lo, la = inv(c.x, c.y); area = g.area; b = t.get('building'); nb = NB[0] < lo < NB[2] and NB[1] < la < NB[3]
        rng = random.Random(i); inn = lambda k: U[k].contains(c)
        am, sh, name = t.get('amenity'), t.get('shop'), t.get('name', ''); lv = t.get('building:levels'); lv = int(float(lv)) if lv and lv.replace('.', '').isdigit() else None
        fs = floors_from_shadow(r); f = lv or fs; addr = 'addr:housenumber' in t; half = (r or {}).get('half', 1.); roofc = hsv_class(*r['hsv']) if r and 'hsv' in r else None
        nm = name.lower(); kind = None
        if i in SPECIAL: kind = SPECIAL[i]
        elif am == 'place_of_worship' or b in ('church',) or 'храм' in nm or 'церковь' in nm or 'собор' in nm: kind = 'mosque' if 'мечеть' in nm else 'church'
        elif am == 'kindergarten' or b == 'kindergarten' or 'детский сад' in nm or nm.startswith('д/с') or 'ясли' in nm: kind = 'kinder'
        elif am == 'school' or b == 'school' or nm.startswith('школа'): kind = 'school'
        elif am == 'hospital' or b == 'hospital' or 'поликлин' in nm or 'гкб' in nm: kind = 'hospital'
        elif am == 'fuel' or b == 'roof': kind = 'canopy'
        elif b == 'water_tower': kind = 'watertower'
        elif sh in ('mall', 'department_store') or (sh == 'supermarket' and area > 900) or (nb and sh and area > 900): kind = 'mall'
        elif sh or am in ('cafe', 'fast_food', 'marketplace', 'pharmacy', 'bank', 'car_wash', 'bar', 'restaurant') or b == 'retail': kind = 'shop'
        elif am or nm and area > 200 and not addr: kind = 'public'
        elif b in ('garages', 'garage'): kind = 'garage'
        elif inn('garages') : kind = 'garage'
        elif b in ('industrial', 'warehouse') or (inn('industrial') and not (b in ('house', 'residential', 'detached', 'apartments'))): kind = 'industrial' if area > 120 else 'service'
        thick = 2 * area / g.length                                    # mean wing thickness: 9-13 m for apartment slabs of any plan
        big_l = g.length / 2 - thick                                   # unfolded length
        blocky = area / (L * W) > .8 and W > 17.5
        apt = area > 200 and 5.6 < thick < 15.5 and L > 17 and b in ('yes', 'apartments', 'residential', None) and not (blocky and (fs or 1) < 4 and not lv)
        if apt and big_l > 52 and (addr or nb) and thick < 13 and f in (1, 2, None) and not lv and not (kind and am): f = None; kind = None if kind in ('shop', 'mall') and thick > 7.5 else kind
        # apartment blocks keep their type even when a shop on the ground floor is tagged on the building
        if kind in ('shop', 'public', 'mall') and apt and f and f >= 3 and (addr or nb): kind = None
        if kind is None and apt and (addr or b == 'apartments' or (nb and big_l > 40)) and (f is None or f >= 2 or lv or big_l > 52):
            if nb and not lv: f = 9 if (f is None or f >= 3) and (area > 420 or big_l > 40) else f or 5
            kind = 'flats'
        if kind is None and area > 200 and b in ('yes', None, 'service'):
            kind = 'industrial' if not addr and area > 900 else 'public' if (f or 1) >= 2 else ('shop' if addr else 'service')
        if kind is None and area > 200 and b in ('house', 'detached', 'residential'): kind = 'house'
        if kind is None:
            if b in ('house', 'detached', 'residential') or addr: kind = 'house' if area > 24 else 'shed'
            elif area < 42: kind = 'shed'
            else: kind = 'small'                                     # settled below: next to flats it is a substation or kiosk, else a house
        if i in OVERRIDE: kind, f = OVERRIDE[i][0], OVERRIDE[i][1] or f
        out.append(dict(id=i, poly=g, thick=thick, long=big_l, lv=lv, tags=t, kind=kind, floors=f, area=area, L=L, W=W, ang=a, half=half, roofc=roofc, nb=nb, x=c.x, y=c.y, seed=rng.randrange(1 << 30), name=name, zone=(r or {}).get('zone')))
    fl = [o for o in out if o['kind'] == 'flats']; tr = STRtree([o['poly'] for o in fl]); allt = STRtree([o['poly'] for o in out])
    for o in out:
        if o['kind'] == 'small': o['kind'] = 'service' if len(tr.query(o['poly'], predicate='dwithin', distance=45)) >= 2 else ('house' if not U['allotments'].contains(Point(o['x'], o['y'])) and o['area'] > 48 else 'cottage')
        if o['kind'] == 'house' and U['allotments'].contains(Point(o['x'], o['y'])): o['kind'] = 'cottage'
    # houses built to one design have one height: let the copies vote
    for o in fl:
        same = [q for q in fl if abs(q['area'] - o['area']) < .02 * o['area'] and abs(q['L'] - o['L']) < 1.2 and abs(q['W'] - o['W']) < .8 and np.hypot(q['x'] - o['x'], q['y'] - o['y']) < 1500 and not q['lv'] and q['id'] not in OVERRIDE]
        v = [q['floors'] for q in same if q['floors']]
        if o['lv'] or o['id'] in OVERRIDE or len(v) < 3: continue
        o['vote'] = collections.Counter(v).most_common(1)[0][0]
    for o in fl: o['floors'] = o.get('vote') or o['floors']; o['abash'] = 87.3655 < inv(o['x'], o['y'])[0] < 87.3790 and 53.7970 < inv(o['x'], o['y'])[1] < 53.8060
    # storeys that the shadows could not tell: follow the neighbours of similar plan
    known = [o for o in fl if o['floors']]; kt = STRtree([Point(o['x'], o['y']) for o in known])
    for o in fl:
        if o['floors']: continue
        c = collections.Counter()
        for j in kt.query(Point(o['x'], o['y']).buffer(220)):
            q = known[j]; c[q['floors']] += 1 / (1 + abs(q['thick'] - o['thick']) + abs(np.log(q['long'] / o['long'])) * 2)
        o['guess'] = c.most_common(1)[0][0] if c else (2 if o['area'] < 450 and o['L'] < 32 else 5)
        if o['long'] > 60 and o['guess'] < 3: o['guess'] = 5
    for o in fl: o['floors'] = o['floors'] or o['guess']
    for o in out: finish(o)
    if verbose: print(collections.Counter(o['kind'] for o in out)); print(collections.Counter((o['kind'], o['style'], o['floors'], o['roof']) for o in out if o['kind'] == 'flats').most_common(40))
    return out


def pick(rng, table):
    x = rng.random() * sum(w for _, w in table)
    for k, w in table:
        x -= w
        if x <= 0: return k
    return table[-1][0]


def finish(o):
    """floors, structural style, roof type and colours"""
    rng = random.Random(o['seed'] ^ 0x5bd1); k, f, W, L = o['kind'], o['floors'], o['W'], o['L']; o['roof'], o['style'] = 'flat', k; pitched = o['half'] > 1.2; west = o['zone'] == 'W'
    if k == 'flats':
        if o.get('abash') and not o['lv'] and o['id'] not in RIBBED and f > 5: f = o['floors'] = 5
        if o.get('abash') and o['id'] not in RIBBED and (W > 24 or L < 45 or (abs(L - 53) < 2.5 and W > 13)) and f in (3, 4, 5) and W > 12.6:       # 1950s ensembles round the Pushkin street alley
            o['style'], o['roof'] = 'stalin', 'hip'; o['floors'] = min(f, 4) if not o['lv'] else f
        elif o.get('abash') and o['id'] not in RIBBED and f == 5 and abs(L - 72) < 2.5: o['style'], o['roof'] = 'brick5', 'hip'
        elif f >= 9: o['style'] = 'panel9'; o['floors'] = f
        elif f >= 4:
            if W > 14.8 and L < 45 and not west and f <= 5 and pitched: o['style'], o['roof'], o['floors'] = 'stalin', 'hip', 4
            else: o['style'] = 'panel5' if rng.random() < .62 else 'brick5'; o['floors'] = 5 if f in (4, 5) and 'building:levels' not in o['tags'] else f; o['roof'] = 'gable_low' if pitched else 'flat'
        elif f == 3: o['style'], o['roof'] = 'stalin', 'hip'
        else: o['style'], o['roof'] = 'plaster2', 'hip'; o['floors'] = 2
        cols = {'panel9': [('white', 5), ('grey', 3), ('sand', 2), ('blue', 1), ('mint', .6)], 'panel5': [('grey', 5), ('white', 2.4), ('sand', 2)], 'brick5': [('silicate', 6), ('redbrick', 2)],
                'stalin': [('ochre', 4), ('pink', 2), ('cream', 3), ('mint', 1), ('grey', 1)], 'plaster2': [('ochre', 5), ('pink', 3), ('cream', 3), ('green', 1), ('blue', .8), ('white', 1)]}[o['style']]
        o['color'] = pick(rng, cols)
        if o['id'] in RIBBED: o['roof'] = 'ribbed'
        o['roofcol'] = {'plaster2': 'slate', 'stalin': 'slate'}.get(o['style'], 'grey') if o['roof'] != 'flat' else 'bitumen'
        if o['roof'] != 'flat' and o['roofc'] in ('red', 'blue', 'green', 'brown'): o['roofcol'] = o['roofc']
    elif k in ('house', 'cottage'):
        big = o['area'] > 125; o['floors'] = 2 if (f and f >= 2 and big) or (big and rng.random() < .33) else 1
        o['roof'] = pick(rng, [('gable', 6.4), ('hip', 1.8 if o['area'] > 60 else .6), ('mansard', 1.4 if o['area'] > 60 else .4)]) if k == 'house' else pick(rng, [('gable', 5), ('mansard', 2.5), ('shed', 1)])
        o['roofcol'] = o['roofc'] or pick(rng, PRIVATE_ROOF)
        o['style'] = pick(rng, [('log', 2.0), ('plank', 3.4), ('plaster', 1.5), ('siding', 2.6), ('brick', 1.7 if o['area'] > 70 else .7)]) if k == 'house' else pick(rng, [('plank', 4), ('log', 2), ('siding', 1.4), ('plaster', .5)])
        o['color'] = {'log': [('logbrown', 5), ('loggrey', 4), ('logdark', 2)], 'plank': [('green', 3), ('blue', 3), ('brown', 2), ('ochre', 2), ('weathered', 3), ('white', 1)],
                      'plaster': [('white', 4), ('cream', 2), ('grey', 2), ('sand', 2)], 'siding': [('cream', 4), ('white', 2), ('sand', 3), ('mint', 1), ('lightblue', 1), ('brown', 1.4)], 'brick': [('redbrick', 5), ('silicate', 3), ('yellowbrick', 1)]}[o['style']]
        o['color'] = pick(rng, o['color'])
    elif k == 'garage': o['floors'] = 1; o['color'] = pick(rng, [('redbrick', 3), ('silicate', 2), ('concrete', 3), ('rust', 1)]); o['roofcol'] = 'bitumen'
    elif k in ('shed',): o['floors'] = 1; o['roof'] = 'gable' if rng.random() < .55 else 'shed'; o['color'] = pick(rng, [('weathered', 5), ('brown', 2), ('green', 1), ('blue', 1), ('rust', 1)]); o['roofcol'] = o['roofc'] or pick(rng, PRIVATE_ROOF)
    elif k == 'service': o['floors'] = 1 if (f or 1) < 2 else 2; o['color'] = pick(rng, [('silicate', 4), ('redbrick', 3), ('white', 1)]); o['roofcol'] = 'bitumen'
    elif k == 'kinder': o['floors'] = 2; o['color'] = pick(rng, [('white', 3), ('cream', 2), ('silicate', 2)]); o['roofcol'] = 'bitumen'
    elif k == 'school': o['floors'] = 3 if not f or f < 2 or f > 4 else f; o['color'] = pick(rng, [('white', 2), ('silicate', 3), ('cream', 2)]); o['roofcol'] = 'bitumen'; o['roof'] = 'hip' if o['roofc'] == 'red' and W < 26 else 'flat'
    elif k == 'hospital': o['floors'] = min(max(f or 3, 2), 5); o['color'] = pick(rng, [('white', 2), ('silicate', 3), ('cream', 2)]); o['roofcol'] = 'bitumen'
    elif k == 'mall': o['floors'] = 2 if o['area'] > 1500 else 1; o['color'] = pick(rng, [('white', 2), ('grey', 3), ('red', 1), ('blue', 1), ('yellow', 1)]); o['roofcol'] = 'bitumen'
    elif k == 'shop': o['floors'] = min(max(f or 1, 1), 3); o['color'] = pick(rng, [('white', 3), ('silicate', 3), ('cream', 2), ('grey', 2), ('redbrick', 2)]); o['roofcol'] = 'bitumen'; o['roof'] = 'gable_low' if pitched and o['area'] < 700 else 'flat'
    elif k == 'public': o['floors'] = min(max(f or 2, 1), 5); o['color'] = pick(rng, [('silicate', 3), ('white', 2), ('cream', 2), ('ochre', 2), ('redbrick', 1)]); o['roofcol'] = 'bitumen'; o['roof'] = 'hip' if pitched and W < 22 and o['area'] < 1400 else 'flat'
    elif k == 'seminary': o['color'] = 'white'; o['roofcol'] = 'blue'; o['roof'] = 'hip'
    elif k == 'dk2': o['color'] = 'ochre'; o['roofcol'] = 'brown'; o['roof'] = 'hip'
    elif k == 'industrial': o['floors'] = 1 if o['area'] < 500 or (f or 1) < 2 else 2; o['color'] = pick(rng, [('concrete', 4), ('silicate', 2), ('redbrick', 2), ('steelblue', 1), ('steelgrey', 2)]); o['roofcol'] = 'bitumen'; o['roof'] = 'gable_low' if pitched or rng.random() < .3 else 'flat'
    else: o['floors'] = f or 2; o['color'] = 'white'; o['roofcol'] = 'bitumen'
    if o['roof'] in ('hip', 'gable_low') and o['roofcol'] in ('bitumen',): o['roofcol'] = o['roofc'] or 'slate'


if __name__ == '__main__':
    out = load(True); pickle.dump(out, open(BUILD + '/buildings.pkl', 'wb'))
    print(collections.Counter((o['kind'], o['floors']) for o in out if o['kind'] not in ('flats', 'house', 'shed', 'cottage')).most_common(60))
