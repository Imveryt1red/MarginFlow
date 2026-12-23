"""Shared geometry helpers: projection, extent, raster grid, OSM access.

Local frame: metres, x = east, y = north, origin at 53.80 N 87.345 E.
Godot frame: X = x, Z = -y, Y = height above BASE_ALT.
"""
import os, json, pickle
import numpy as np, pyproj, shapely
from shapely.geometry import shape, Polygon, LineString, Point, MultiPolygon
from shapely.ops import transform as shp_transform, unary_union, polygonize

WORK = os.environ.get('NK_WORK', '/tmp/nk_work')          # raw downloads and intermediate files
RAW, BUILD = WORK + '/raw', WORK + '/build'

LAT0, LON0 = 53.80, 87.345
CRS = pyproj.CRS.from_proj4(f'+proj=tmerc +lat_0={LAT0} +lon_0={LON0} +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m')
_fwd = pyproj.Transformer.from_crs('EPSG:4326', CRS, always_xy=True).transform
_inv = pyproj.Transformer.from_crs(CRS, 'EPSG:4326', always_xy=True).transform
fwd, inv = _fwd, _inv

BASE_ALT = 190.0        # subtracted from every height so that the river is near Y = 0
CHUNK = 500.0           # chunk edge, metres
X0, X1, Y0, Y1 = -8000.0, 8500.0, -9500.0, 9500.0        # terrain extent
RES = 2.0               # height field resolution
NX, NY = int((X1 - X0) / RES) + 1, int((Y1 - Y0) / RES) + 1


def load_osm():
    return pickle.load(open(RAW + '/osm.pkl', 'rb'))


def district():
    return shp_transform(_fwd, shape(json.load(open(RAW + '/district.json'))))


def grid_xy(res=RES):
    xs = np.arange(X0, X1 + res / 2, res); ys = np.arange(Y1, Y0 - res / 2, -res)
    return xs, ys                                           # row 0 = north


def bilinear(a, x, y, res=RES):
    """sample a north-up raster on the common extent"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    c = np.clip((x - X0) / res, 0, a.shape[1] - 1.001); r = np.clip((Y1 - y) / res, 0, a.shape[0] - 1.001)
    i, j = r.astype(int), c.astype(int); fr, fc = r - i, c - j
    return (a[i, j] * (1 - fr) * (1 - fc) + a[i, j + 1] * (1 - fr) * fc + a[i + 1, j] * fr * (1 - fc) + a[i + 1, j + 1] * fr * fc)
