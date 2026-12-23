"""Single textures: water waves, fences, foliage atlas, signs. Everything is painted here, nothing is taken from outside."""
import os, sys
from PIL import ImageDraw, ImageFont
from texkit import *


def waves(out):
    n = 512; h = spectral(n, 2.6, 2, 60, 1) * .8 + spectral(n, 1.8, 10, 160, 2, ax=.6) * .25; x, y = normal(ni.gaussian_filter(h, 1, mode='wrap'), 14); a = np.dstack([x * .5 + .5, y * .5 + .5, np.ones_like(x)]); save((a * 255).astype(np.uint8), out + '/waves.webp')


if __name__ == '__main__':
    out = sys.argv[1]; waves(out); print('misc textures')
