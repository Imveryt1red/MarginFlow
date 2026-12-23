"""Downloads the open data the map is made from and puts the rasters on the local grid.

    NK_WORK=/work/folder python fetch.py          (needs about 1.5 GB there; what is already downloaded is not fetched again)

OpenStreetMap      roads, footprints, names, rails, water       raw/osm/*.osm -> raw/osm.pkl, raw/district.json
Copernicus DEM     terrain, 30 m                                raw/cop.tif   -> build/dsm10.npy
Meta/WRI canopy    height of the trees, first edition           raw/chm_*.npy -> build/chm2.npy (cleans the terrain)
Meta/WRI canopy    height of the trees, second edition          raw/crown_*.npy -> build/crown2.npy (trees of the map)
ESA WorldCover     forest, fields, built-up land, 10 m          raw/wcov.tif  -> build/wcov10.npy
Sentinel-2         colour of the ground, summer and spring      raw/s2_*.npz
"""
import glob, os, sys, time, urllib.error, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import rasterio
from rasterio.transform import Affine, from_origin
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import Window, from_bounds
from geo import *

AGENT = {'User-Agent': 'city-map-builder/1.0'}
DISTRICT = 2689255                                                         # OSM relation of Ordzhonikidzevsky district
BOX = 87.235, 53.715, 87.465, 53.885                                       # west, south, east, north
CANOPY = 'https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/%s.tif'
STRIPS = dict(a=('121311300', 44018, 54800), b=('121311300', 54800, 65536), c=('121311302', 0, 5312))     # rows of the canopy tiles over the district
CROWNS = 'https://dataforgood-fb-data.s3.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3/chm/%s.tif'
STRIPS2 = dict(a=('1213113002', 11250, 22009), b=('1213113002', 22009, 32768), c=('1213113020', 0, 5312))
COLUMN, WIDTH = 4427, 21438
CANOPY_GRID = Affine(1.1943285669558463, 0, 9710955.40, 0, -1.1943285669558463, 7148407.61)
SCENES = 'S2A_45UWV_20230506_0_L2A', 'S2B_45UWV_20240823_0_L2A'
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MULTIPLEX='YES', VSI_CACHE='TRUE')


def read(url): return urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60).read()


def store(url, path):
    if not os.path.exists(path): b = read(url); open(path, 'wb').write(b); print(os.path.basename(path), len(b) >> 10, 'KB', flush=True)


def tile(b, depth=0):
    """one box of the OSM API; a box with too many nodes is quartered"""
    f = RAW + '/osm/%.5f_%.5f_%.5f_%.5f.osm' % b
    try: store('https://api.openstreetmap.org/api/0.6/map?bbox=%.5f,%.5f,%.5f,%.5f' % b, f)
    except urllib.error.HTTPError as e:
        if e.code != 400 or depth > 3: raise
        x, y = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        for q in ((b[0], b[1], x, y), (x, b[1], b[2], y), (b[0], y, x, b[3]), (x, y, b[2], b[3])): tile(q, depth + 1)


def osm():
    if not os.path.exists(RAW + '/district.json'):
        r = json.loads(read(f'https://nominatim.openstreetmap.org/lookup?osm_ids=R{DISTRICT}&format=json&polygon_geojson=1')); json.dump(r[0]['geojson'], open(RAW + '/district.json', 'w'))
    W, S, E, N = BOX; e = lambda a, b, i: a + (b - a) * i / 4
    with ThreadPoolExecutor(3) as ex: list(ex.map(tile, [(e(W, E, i), e(S, N, j), e(W, E, i + 1), e(S, N, j + 1)) for i in range(4) for j in range(4)]))
    nodes, ways, rels = {}, {}, {}
    for f in sorted(glob.glob(RAW + '/osm/*.osm')):
        for o in ET.parse(f).getroot():
            t = {c.get('k'): c.get('v') for c in o if c.tag == 'tag'}; i = int(o.get('id') or 0)
            if o.tag == 'node': nodes[i] = float(o.get('lon')), float(o.get('lat')), t
            elif o.tag == 'way': ways[i] = [int(c.get('ref')) for c in o if c.tag == 'nd'], t
            elif o.tag == 'relation': rels[i] = [(c.get('type'), int(c.get('ref')), c.get('role')) for c in o if c.tag == 'member'], t
    pickle.dump((nodes, ways, rels), open(RAW + '/osm.pkl', 'wb')); print('osm', len(nodes), 'nodes', len(ways), 'ways', len(rels), 'relations', flush=True)


def canopy(a):
    what, k = a; f = RAW + f'/{what}_{k}.npy'
    if os.path.exists(f): return
    url, strips = (CANOPY, STRIPS) if what == 'chm' else (CROWNS, STRIPS2); name, r0, r1 = strips[k]
    with rasterio.open('/vsicurl/' + url % name) as r: np.save(f, r.read(1, window=Window(COLUMN, r0, WIDTH, r1 - r0)))
    print(what, k, flush=True)


def sentinel(a):
    scene, band = a; f = RAW + f'/s2_{scene[7:]}_{band}.npz'
    if os.path.exists(f): return
    u = json.loads(read(f'https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a/items/{scene}'))['assets'][band]['href']
    with rasterio.open('/vsicurl/' + u) as r:
        w = from_bounds(*transform_bounds('EPSG:4326', r.crs, 87.21, 53.70, 87.49, 53.90), r.transform).round_offsets().round_lengths()
        np.savez(f, a=r.read(1, window=w), t=np.array(r.window_transform(w))[:6], crs=str(r.crs))
    print(scene, band, flush=True)


def warp(src, res, how):
    out = np.zeros((int((Y1 - Y0) / res) + 1, int((X1 - X0) / res) + 1), np.float32); to = dict(dst_transform=from_origin(X0 - res / 2, Y1 + res / 2, res, res), dst_crs=CRS.to_wkt(), resampling=how)
    if isinstance(src, str):
        with rasterio.open(src) as r: reproject(rasterio.band(r, 1), out, **to)
    else: reproject(src, out, src_transform=CANOPY_GRID, src_crs='EPSG:3857', **to)
    return out


if __name__ == '__main__':
    t = time.time()
    for d in ('raw/osm', 'build', 'ref', 'tex'): os.makedirs(f'{WORK}/{d}', exist_ok=True)
    osm()
    store('https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N53_00_E087_00_DEM/Copernicus_DSM_COG_10_N53_00_E087_00_DEM.tif', RAW + '/cop.tif')
    store('https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N51E087_Map.tif', RAW + '/wcov.tif')
    with ProcessPoolExecutor(3) as ex: list(ex.map(canopy, [(w, k) for w in ('chm', 'crown') for k in 'abc'])); list(ex.map(sentinel, [(s, b) for s in SCENES for b in ('red', 'nir', 'green')]))
    np.save(BUILD + '/dsm10.npy', warp(RAW + '/cop.tif', 10, Resampling.cubic))
    np.save(BUILD + '/wcov10.npy', warp(RAW + '/wcov.tif', 10, Resampling.nearest).astype(np.uint8))
    for what in ('chm', 'crown'): a = np.concatenate([np.load(RAW + f'/{what}_{k}.npy') for k in 'abc']).astype(np.float32); a[a > 60] = 0; np.save(BUILD + f'/{what}2.npy', warp(a, RES, Resampling.average).astype(np.float16))
    print('done in', round(time.time() - t), 's')
