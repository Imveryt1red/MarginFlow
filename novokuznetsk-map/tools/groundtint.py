"""Real ground colours at 10 m from Sentinel-2 (summer 2024, spring 2023): how green, how bare, how bright; conifers from the leafless scene."""
from scipy import ndimage as ni
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from geo import *


def main():
    H, W = int((Y1 - Y0) / 10) + 1, int((X1 - X0) / 10) + 1; dst = from_origin(X0 - 5, Y1 + 5, 10, 10); B = {}
    for tag, d in (('sum', '20240823'), ('spr', '20230506')):
        for b in ('red', 'nir', 'green'):
            f = np.load(RAW + f'/s2_WV_{d}_0_L2A_{b}.npz', allow_pickle=True); a = f['a'].astype(np.float32); import affine; t = f['t']; t = affine.Affine(*np.asarray(t, float).ravel()[:6]); o = np.zeros((H, W), np.float32)
            reproject(a, o, src_transform=t, src_crs=str(f['crs']), dst_transform=dst, dst_crs=CRS.to_wkt(), resampling=Resampling.bilinear); B[tag + b] = o
    nd = lambda t: (B[t + 'nir'] - B[t + 'red']) / np.maximum(B[t + 'nir'] + B[t + 'red'], 1)
    s, p = nd('sum'), nd('spr'); chm = np.load(BUILD + '/crown2.npy').astype(np.float32); c10 = ni.uniform_filter(chm, 5)[::5, ::5][:H, :W]; tall = ni.uniform_filter((chm > 4).astype(np.float32), 5)[::5, ::5][:H, :W]
    print('ndvi summer', np.percentile(s, [2, 25, 50, 75, 98]).round(2), 'spring', np.percentile(p, [2, 25, 50, 75, 98]).round(2), 'red', np.percentile(B['sumred'], [2, 50, 98]), 'green', np.percentile(B['sumgreen'], [2, 50, 98]))
    con = np.clip((p - .42) / .2, 0, 1) * (tall > .3); bare = np.clip((.52 - s) / .32, 0, 1)
    np.savez_compressed(BUILD + '/tint.npz', ndvi=s.astype(np.float16), spring=p.astype(np.float16), bare=bare.astype(np.float16), forest=tall.astype(np.float16), conifer=con.astype(np.float16), red=(B['sumred']).astype(np.float32), green=(B['sumgreen']).astype(np.float32), nir=B['sumnir'].astype(np.float32), canopy=c10.astype(np.float16))
    from PIL import Image
    im = np.stack([bare, tall, con], -1); Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(WORK + '/ref/tint.png')


if __name__ == '__main__': main()
