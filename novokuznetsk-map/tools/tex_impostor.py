"""Packs the rendered tree views into textures/impostor.webp"""
import os, sys
from texkit import *
w = os.environ['NK_WORK'] + '/imp'; im = np.zeros((2048, 2048, 4), np.uint8)
for i in range(14):
    a = np.asarray(Image.open(f'{w}/imp_{i}.png').convert('RGBA').resize((512, 512), Image.LANCZOS)).copy(); k = a[..., 3] < 30; q = a[tuple(ni.distance_transform_edt(k, return_distances=False, return_indices=True))]; q[..., 3] = np.clip(a[..., 3].astype(int) * 1.25, 0, 255); im[(i // 4) * 512:(i // 4 + 1) * 512, (i % 4) * 512:(i % 4 + 1) * 512] = q
save(im, sys.argv[1] + '/impostor.webp', hq=False)
