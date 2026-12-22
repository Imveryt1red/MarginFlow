"""Writers for the text formats that SCS Conversion Tools turn into game files: model (pim), looks and variants (pit),
collision (pic), skeleton (pis), animation (pia), texture settings (tobj). Coordinates: x right, y up, z back, metres.

Triangles come in counter-clockwise as seen from outside; the files want them the other way round.
"""
import os, struct
import numpy as np

hexf = lambda a: np.char.add('&', np.char.mod('%08x', np.ascontiguousarray(a, '>f4').view('>u4').astype('u4')))
fl = lambda *a: '  '.join('&' + struct.pack('>f', float(x) + 0.).hex() for x in a)
SOURCE = 'Mercedes-Benz W124 builder'


def rows(a, pad='            '):
    h = hexf(np.asarray(a, 'f4') + 0.); return '\n'.join(f'{pad}{i:<6d}( {"  ".join(r)} )' for i, r in enumerate(h))


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'w', newline='\n').write(text)


def header(kind, version, name): return f'Header {{\n    FormatVersion: {version}\n    Source: "{SOURCE}"\n    Type: "{kind}"\n    Name: "{name}"\n}}\n'


class Mesh:
    """One draw call: P, N (n x 3), T (triangles), optional UV (list of n x 2), C (n x 4), TAN (n x 4), B (bone per vertex)."""
    def __init__(s, mat, P, N, T, UV, C=None, TAN=None, B=None, part='default'):
        s.mat, s.P, s.N, s.T, s.UV, s.TAN, s.B, s.part = mat, P, N, T, UV, TAN, B, part; s.C = np.ones((len(P), 4)) if C is None else C


def split(m, limit=65000):
    """Cut a mesh with too many vertices for 16-bit indices."""
    if len(m.P) <= limit: return [m]
    out, i = [], 0
    while i < len(m.T):
        lo, hi = 1, len(m.T) - i
        while lo < hi:
            k = (lo + hi + 1) // 2
            if len(np.unique(m.T[i:i + k])) <= limit: lo = k
            else: hi = k - 1
        u, inv = np.unique(m.T[i:i + lo], return_inverse=True); g = lambda a: None if a is None else a[u]
        out.append(Mesh(m.mat, m.P[u], m.N[u], inv.reshape(-1, 3), [x[u] for x in m.UV], m.C[u], g(m.TAN), g(m.B), m.part)); i += lo
    return out


def model(path, meshes, mats, locators=(), bones=None, parts=None, variants=None):
    """Write path.pim and path.pit. mats: name -> material dict of materials.py; locators: (name, hookup, position, quaternion wxyz[, part])."""
    name = os.path.basename(path); M = [p for m in meshes if len(m.T) for p in split(m)]
    order = list(dict.fromkeys(m.mat for m in M)); parts = parts or ['default']; loc = [tuple(l) + ('default',) * (5 - len(l)) for l in locators]
    M.sort(key=lambda m: (parts.index(m.part), order.index(m.mat)))
    o = [header('Model', 5, name), 'Global {\n' + ''.join(f'    {k}: {v}\n' for k, v in (
        ('VertexCount', sum(len(m.P) for m in M)), ('TriangleCount', sum(len(m.T) for m in M)), ('MaterialCount', len(order)), ('PieceCount', len(M)), ('PartCount', len(parts)),
        ('BoneCount', len(bones) if bones else 0), ('LocatorCount', len(loc)), ('Skeleton', f'"{name}.pis"'))) + '}\n']
    o += [f'Material {{\n    Alias: "{m}"\n    Effect: "{mats[m]["effect"]}"\n}}\n' for m in order]
    for i, m in enumerate(M):
        S = [('FLOAT3', '_POSITION', m.P, None), ('FLOAT3', '_NORMAL', m.N, None)]
        if m.TAN is not None: S.append(('FLOAT4', '_TANGENT', m.TAN, None))
        n = mats[m.mat].get('uvs', 1)
        S += [('FLOAT2', f'_UV{k}', uv * [1, -1] + [0, 1], a) for (k, uv), a in zip(enumerate(m.UV), [('_TEXCOORD0',), ('_TEXCOORD1',), ('_TEXCOORD2',)])][:max(n, 1)]
        S.append(('FLOAT4', '_RGBA', m.C, None))
        o.append(f'Piece {{\n    Index: {i}\n    Material: {order.index(m.mat)}\n    VertexCount: {len(m.P)}\n    TriangleCount: {len(m.T)}\n    StreamCount: {len(S)}\n')
        for f, t, a, al in S:
            o.append(f'    Stream {{\n        Format: {f}\n        Tag: "{t}"\n' + (f'        AliasCount: {len(al)}\n        Aliases: {" ".join(chr(34) + x + chr(34) for x in al)}\n' if al else '') + rows(a, '        ') + '\n    }\n')
        o.append('    Triangles {\n' + '\n'.join(f'        {j:<6d}( {a:<5d} {b:<5d} {c:<5d} )' for j, (a, b, c) in enumerate(m.T[:, ::-1].tolist())) + '\n    }\n}\n')
    for p in parts:
        pi, li = [i for i, m in enumerate(M) if m.part == p], [i for i, l in enumerate(loc) if l[4] == p]
        o.append(f'Part {{\n    Name: "{p}"\n    PieceCount: {len(pi)}\n    LocatorCount: {len(li)}\n    Pieces: {" ".join(map(str, pi))}\n    Locators: {" ".join(map(str, li))}\n}}\n')
    for i, (n, h, p, q, _) in enumerate(loc):
        o.append(f'Locator {{\n    Name: "{n}"\n' + (f'    Hookup: "{h}"\n' if h else '') + f'    Index: {i}\n    Position: ( {fl(*p)} )\n    Rotation: ( {fl(*q)} )\n    Scale: ( {fl(1, 1, 1)} )\n}}\n')
    if bones:
        o.append('Bones {\n' + '\n'.join(f'    {i:<5d}( "{b}" )' for i, b in enumerate(bones)) + '\n}\n'); L = []; clones = 0
        for i, m in enumerate(M):
            u, inv = np.unique(np.round(np.c_[m.P, m.B], 6), axis=0, return_inverse=True); inv = inv.ravel(); idx = np.argsort(inv, kind='stable'); cut = np.r_[0, np.cumsum(np.bincount(inv))]
            for k in range(len(u)):
                v = idx[cut[k]:cut[k + 1]]; clones += len(v)
                L.append(f'        {len(L):<6d}( ( {fl(*m.P[v[0]])} )\n                 Weights: 1     {int(m.B[v[0]])}  {fl(1)}\n                 Clones: {len(v)}   ' + '   '.join(f'{i} {int(j)}' for j in v) + '\n              )')
        o.append(f'Skin {{\n    StreamCount: 1\n    SkinStream {{\n        Format: FLOAT3\n        Tag: "_POSITION"\n        ItemCount: {len(L)}\n        TotalWeightCount: {len(L)}\n        TotalCloneCount: {clones}\n' + '\n'.join(L) + '\n    }\n}\n')
    put(path + '.pim', ''.join(o)); trait(path, order, mats, parts, variants or {'default': parts})
    return dict(vertices=sum(len(m.P) for m in M), triangles=sum(len(m.T) for m in M), pieces=len(M), materials=len(order))


def trait(path, order, mats, parts, variants):
    o = [header('Trait', 1, os.path.basename(path)), f'Global {{\n    LookCount: 1\n    VariantCount: {len(variants)}\n    PartCount: {len(parts)}\n    MaterialCount: {len(order)}\n}}\n', 'Look {\n    Name: "default"\n']
    for n in order:
        m = mats[n]; A, T = m['attributes'], m['textures']
        o.append(f'    Material {{\n        Alias: "{n}"\n        Effect: "{m["effect"]}"\n        Flags: 0\n        AttributeCount: {len(A)}\n        TextureCount: {len(T)}\n')
        for k, v in A.items():
            v = v if isinstance(v, (tuple, list)) else (v,); f = 'INT' if isinstance(v[0], int) else 'FLOAT' + ('' if len(v) == 1 else str(len(v)))
            o.append(f'        Attribute {{\n            Format: {f}\n            Tag: "{k}"\n            Value: ( {" ".join(map(str, v)) if f == "INT" else fl(*v)} )\n        }}\n')
        for i, (k, v) in enumerate(T): o.append(f'        Texture {{\n            Tag: "texture[{i}]:{k}"\n            Value: "{v}"\n        }}\n')
        o.append('    }\n')
    o.append('}\n')
    for v, on in variants.items():
        o.append(f'Variant {{\n    Name: "{v}"\n' + ''.join(f'    Part {{\n        Name: "{p}"\n        AttributeCount: 1\n        Attribute {{\n            Format: INT\n            Tag: "visible"\n            Value: ( {int(p in on)} )\n        }}\n    }}\n' for p in parts) + '}\n')
    put(path + '.pit', ''.join(o))


def collision(path, boxes=(), hulls=(), parts=('default',)):
    """boxes: (centre, size); hulls: (points, triangles), closed and convex, at most 64 points. parts: those of the model; the first one holds everything."""
    n = len(boxes) + len(hulls)
    o = [header('Collision', 2, os.path.basename(path)), 'Global {\n' + ''.join(f'    {k}: {v}\n' for k, v in (('VertexCount', sum(len(h[0]) for h in hulls)), ('TriangleCount', sum(len(h[1]) for h in hulls)), ('MaterialCount', int(bool(hulls))),
                                                                                                                 ('PieceCount', len(hulls)), ('PartCount', len(parts)), ('LocatorCount', n))) + '}\n']
    if hulls: o.append('Material {\n    Alias: "convex"\n    Effect: "dry.void"\n}\n')
    for i, (P, T) in enumerate(hulls):
        assert len(P) <= 64
        o.append(f'Piece {{\n    Index: {i}\n    Material: 0\n    VertexCount: {len(P)}\n    TriangleCount: {len(T)}\n    StreamCount: 1\n    Stream {{\n        Format: FLOAT3\n        Tag: "_POSITION"\n{rows(P, "        ")}\n    }}\n    Triangles {{\n'
                 + '\n'.join(f'        {j:<6d}( {a:<5d} {b:<5d} {c:<5d} )' for j, (a, b, c) in enumerate(np.asarray(T)[:, ::-1].tolist())) + '\n    }\n}\n')
    for i, p in enumerate(parts): k = n if i == 0 else 0; o.append(f'Part {{\n    Name: "{p}"\n    PieceCount: 0\n    LocatorCount: {k}\n    Pieces: \n    Locators: {" ".join(map(str, range(k)))}\n}}\n')
    loc = lambda i, name, p, extra: f'Locator {{\n    Name: "{name}"\n    Index: {i}\n    Position: ( {fl(*p)} )\n    Rotation: ( {fl(1, 0, 0, 0)} )\n    Alias: ""\n    Weight: {fl(1)}\n{extra}}}\n'
    for i, (c, s) in enumerate(boxes): o.append(loc(i, f'box_{i}', c, f'    Type: "Box"\n    Parameters: ( {fl(*s, 0)} )\n'))
    for i, _ in enumerate(hulls): o.append(loc(i + len(boxes), f'hull_{i}', (0, 0, 0), f'    Type: "Convex"\n    ConvexPiece: {i}\n'))
    put(path + '.pic', ''.join(o))


mat16 = lambda M: '\n                      '.join(fl(*r) for r in np.asarray(M, float).T)


def skeleton(path, bones):
    """bones: name -> (parent or '', 4 x 4 rest pose in model space)."""
    o = [header('Skeleton', 1, os.path.basename(path)), f'Global {{\n    BoneCount: {len(bones)}\n}}\n', 'Bones {\n']
    for i, (n, (p, M)) in enumerate(bones.items()): o.append(f'    {i:<5d} ( Name:  "{n}"\n            Parent: "{p}"\n            Matrix: ( {mat16(M)} )\n       )\n')
    put(path + '.pis', ''.join(o) + '}\n')


def animation(path, skel, bones, keys, time=1.):
    """keys: bone -> list of 4 x 4 poses in model space, evenly spread over the time. Only the named bones get a channel."""
    n = max(len(k) for k in keys.values())
    o = [header('Animation', 3, os.path.basename(path)), f'Global {{\n    Skeleton: "{skel}.pis"\n    TotalTime: {fl(time)}\n    BoneChannelCount: {len(keys)}\n    CustomChannelCount: 0\n}}\n']
    for b, K in keys.items():
        par = bones[b][0]; inv = np.linalg.inv(bones[par][1]) if par else np.eye(4); step = time / max(len(K) - 1, 1)
        t = '\n'.join(f'            {i:<5d}( {fl(step)} )' for i in range(len(K))); m = '\n'.join(f'            {i:<5d}( {mat16(inv @ k)} )' for i, k in enumerate(K))
        o.append(f'BoneChannel {{\n    Name: "{b}"\n    StreamCount: 2\n    KeyframeCount: {len(K)}\n    Stream {{\n        Format: FLOAT\n        Tag: "_TIME"\n{t}\n    }}\n    Stream {{\n        Format: FLOAT4x4\n        Tag: "_MATRIX"\n{m}\n    }}\n}}\n')
    put(path + '.pia', ''.join(o))


def tobj(path, picture, repeat=True, usage='', linear=False, mips=True):
    a = 'repeat' if repeat else 'clamp_to_edge'
    put(path + '.tobj', f'map\t2d\t{picture}\naddr\t{a}\t{a}\n' + (f'color_space\tlinear\n' if linear else '') + (f'usage\t{usage}\n' if usage else '') + ('' if mips else 'nomips\n'))
