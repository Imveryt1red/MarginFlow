"""Read the finished model files of the game (.pmg version 21, .pmd) and compare them with the models we wrote.

python -m scs.binary TEXT_FOLDER GAME_FOLDER       both: the folder that holds "vehicle"
"""
import glob, os, re, struct, sys
import numpy as np
from . import look

ALPHA = '\0' + '0123456789abcdefghijklmnopqrstuvwxyz_'


def token(v):
    """Names are packed into 8 bytes, base 38."""
    s = ''
    while v: v, k = divmod(v, 38); s += ALPHA[k]
    return s


def pmg(path):
    b = open(path, 'rb').read(); ver, sig = b[0], b[1:4]; assert (ver, sig) == (21, b'gmP'), (path, ver, sig); I = lambda o, n=1: struct.unpack_from(f'<{n}i', b, o); F = lambda o, n: np.frombuffer(b, '<f4', n, o)
    pieces, parts, bones, _, locs = I(4, 5); box = F(48, 6); skel, part, loc, piece = I(72, 4); strings = I(88)[0]; out = dict(box=(box[:3], box[3:]), parts=[], locators=[], pieces=[])
    for i in range(parts): o = part + 24 * i; n, = struct.unpack_from('<Q', b, o); out['parts'].append((token(n), *I(o + 8, 4)))
    for i in range(locs):
        o = loc + 44 * i; n, = struct.unpack_from('<Q', b, o); h = I(o + 40)[0]; out['locators'].append((token(n), F(o + 8, 3), F(o + 24, 4), b[strings + h:b.index(b'\0', strings + h)].decode() if h >= 0 else None))
    for i in range(pieces):
        o = piece + 100 * i; edges, verts, _, width, mat = I(o, 5); stride, P, N, U, C = I(o + 60, 5); ind = I(o + 96)[0]
        at = lambda off, n: np.ndarray((verts, n), '<f4', b, off, (stride, 4))
        out['pieces'].append(dict(P=at(P, 3), N=at(N, 3), uv=at(U, 2 * width), T=np.frombuffer(b, '<u2', edges, ind).reshape(-1, 3), mat=mat))
    return out


def main(text, game):
    bad = 0; n = [0, 0, 0]
    for f in sorted(glob.glob(text + '/vehicle/**/*.pim', recursive=True)):
        r = os.path.relpath(f, text)[:-4]; ours = open(f).read(); g = pmg(f'{game}/{r}.pmg'); want = [dict(P=p['_POSITION'], T=p['T']) for p in look.pim(f)[0]]; say = []
        if len(want) != len(g['pieces']): say.append(f'{len(want)} pieces became {len(g["pieces"])}')
        for i, (a, q) in enumerate(zip(want, g['pieces'])):
            tri = lambda P, T: (lambda c: c[np.lexsort(np.round(c, 4).T)])(P[T].mean(1)); n[0] += 1; n[1] += len(q['T']); n[2] += len(q['P'])
            if not all(np.isfinite(q[k]).all() for k in ('P', 'N', 'uv')): say.append(f'piece {i}: broken numbers')
            if q['T'].max() >= len(q['P']): say.append(f'piece {i}: index out of range')
            if len(a['T']) != len(q['T']): say.append(f'piece {i}: {len(a["T"])} triangles became {len(q["T"])}'); continue
            d = max(np.abs(a['P'].min(0) - q['P'].min(0)).max(), np.abs(a['P'].max(0) - q['P'].max(0)).max(), np.abs(np.sort(tri(a['P'], a['T']), 0) - np.sort(tri(q['P'], q['T']), 0)).max())
            if d > 2e-4: say.append(f'piece {i}: off by {d:.5f} m')
            e = q['P'][q['T']]; face = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]); s = (face * q['N'][q['T']].sum(1)).sum(1); size = np.linalg.norm(face, axis=1); q['out'] = float((size * (s < 0)).sum() / size.sum())
        names = re.findall(r'Part \{\s+Name: "(.*?)"', ours); L = re.findall(r'Locator \{\s+Name: "(.*?)"', ours)
        if names != [p[0] for p in g['parts']]: say.append(f'parts {names} became {g["parts"]}')
        if sorted(L) != sorted(l[0] for l in g['locators']): say.append(f'locators {L} became {[l[0] for l in g["locators"]]}')
        flip = np.mean([q['out'] for q in g['pieces'] if 'out' in q] or [0]); print(f'{r.split("w124/")[-1]:20s} {len(g["pieces"]):3d} pieces, {len(g["locators"]):2d} locators, clockwise {flip:.0%}  ' + ('; '.join(say) or 'same')); bad += len(say)
    print(dict(zip(('pieces', 'triangles', 'vertices'), n)), 'differences:', bad); return bad


if __name__ == '__main__': sys.exit(bool(main(*(a.rstrip('/') for a in sys.argv[1:3]))))
