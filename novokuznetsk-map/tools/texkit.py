"""Seamless procedural noise and image helpers used by the texture painters."""
import numpy as np
from scipy import ndimage as ni
from scipy.spatial import cKDTree
from PIL import Image


def spectral(n, beta=2.0, lo=1, hi=None, seed=0, ax=1.0):
    """periodic noise with a 1/f^beta spectrum between lo and hi cycles per tile, scaled to 0..1 (robustly)"""
    r = np.random.default_rng(seed); f = np.fft.fft2(r.standard_normal((n, n))); k = np.fft.fftfreq(n) * n; kx, ky = np.meshgrid(k, k); q = np.hypot(kx / ax, ky * ax); q[0, 0] = 1                 # ax > 1 stretches the grain vertically
    a = q ** (-beta / 2) * (q >= lo) * (1 if hi is None else np.exp(-(q / hi) ** 4)); a[0, 0] = 0; h = np.fft.ifft2(f * a).real; l, u = np.percentile(h, [1, 99]); return np.clip((h - l) / (u - l), 0, 1).astype(np.float32)


def worley(n, count, seed=0, k=2, jitter=None):
    """periodic cell noise: distances to the nearest points (pixels) and cell index"""
    r = np.random.default_rng(seed); p = r.random((count, 2)) * n
    q = np.concatenate([p + [i * n, j * n] for i in (-1, 0, 1) for j in (-1, 0, 1)]); m = ((q > -n * .3) & (q < n * 1.3)).all(1); idx = np.tile(np.arange(count), 9)[m]; t = cKDTree(q[m]); y, x = np.mgrid[:n, :n]; d, i = t.query(np.c_[x.ravel(), y.ravel()], k=k, workers=2)
    return d.reshape(n, n, k).astype(np.float32), idx[i[:, 0]].reshape(n, n)


def normal(h, strength):
    """height (any units per pixel) -> tangent space normal, x right, y up"""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * strength; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * strength; l = np.sqrt(dx * dx + dy * dy + 1); return -dx / l, dy / l


def lerp(a, b, t): return a + (b - a) * t
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def col(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def ramp(t, *stops):
    """map 0..1 to colours; stops = (position, '#rrggbb')"""
    xs = [s[0] for s in stops]; cs = np.array([col(s[1]) for s in stops]); return np.stack([np.interp(t, xs, cs[:, i]) for i in range(3)], -1).astype(np.float32)


def layer(rgb, h, rough, ao=None, strength=1.0, a=None):
    """two RGBA images of a layer: albedo + height (or mask), normal xy + roughness + ao"""
    nx, ny = normal(h, strength); ao = np.clip(1 - (ni.gaussian_filter(h, 6, mode='wrap') - h) * strength * .04, .35, 1) if ao is None else ao; A = np.dstack([rgb, h if a is None else a]); N = np.dstack([nx * .5 + .5, ny * .5 + .5, np.broadcast_to(rough, h.shape), np.broadcast_to(ao, h.shape)])
    return (np.clip(A, 0, 1) * 255 + .5).astype(np.uint8), (np.clip(N, 0, 1) * 255 + .5).astype(np.uint8)


IMPORT = """[remap]

importer="{imp}"
type="{typ}"

[deps]

source_file="res://novokuznetsk/textures/{name}"

[params]

compress/mode={mode}
compress/high_quality={hq}
compress/lossy_quality=0.8
compress/hdr_compression=1
{extra}mipmaps/generate=true
mipmaps/limit=-1
"""


def save(im, path, normal=False, grid=None, hq=None, mode=2):
    """webp plus the Godot import settings next to it; grid = (columns, rows) of a texture array"""
    a = np.asarray(im)
    if normal: b = a.copy(); b[..., :2] = np.clip(np.round((a[..., :2].astype(int) - 128) / 3) * 3 + 128, 0, 255); b[..., 2:] = (a[..., 2:] >> 3 << 3) + 3; Image.fromarray(b).save(path, lossless=True, quality=70, method=4, exact=True)
    else: Image.fromarray(a).save(path, quality=88, method=4, exact=True, **(dict(alpha_quality=75) if a.ndim == 3 and a.shape[2] == 4 else {}))
    name = path.split('/')[-1]; hq = normal if hq is None else hq
    if grid: t = IMPORT.format(imp='2d_array_texture', typ='CompressedTexture2DArray', name=name, mode=mode, hq=str(hq).lower(), extra='compress/channel_pack=0\n') + f'slices/horizontal={grid[0]}\nslices/vertical={grid[1]}\n'
    else: t = IMPORT.format(imp='texture', typ='CompressedTexture2D', name=name, mode=mode, hq=str(hq).lower(), extra='compress/normal_map=0\ncompress/channel_pack=0\n') + 'roughness/mode=0\nprocess/fix_alpha_border=true\nprocess/premult_alpha=false\nprocess/normal_map_invert_y=false\nprocess/hdr_as_srgb=false\nprocess/size_limit=0\ndetect_3d/compress_to=0\n'
    open(path + '.import', 'w').write(t)


def sheet(layers, cols, path_a, path_n):
    rows = (len(layers) + cols - 1) // cols; n = layers[0][0].shape[0]
    for k, path in ((0, path_a), (1, path_n)):
        im = np.zeros((rows * n, cols * n, 4), np.uint8); im[..., 3] = 255
        for i, l in enumerate(layers): im[(i // cols) * n:(i // cols + 1) * n, (i % cols) * n:(i % cols + 1) * n] = l[k]
        save(im, path, normal=k == 1, grid=(cols, rows))
