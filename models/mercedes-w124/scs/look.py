"""Preview of the mod from its exported text files, put together at the locators as the game does it. Faces show from the front only.

python -m scs.look ROOT OUT.png outside|inside|KEY=VALUE ...   (values are animation positions 0-1, e.g. speed=.5 left_window=1)
"""
import os, re, struct, sys
import numpy as np

num = lambda s: np.frombuffer(bytes.fromhex(''.join(re.findall(r'&([0-9a-f]{8})', s))), '>f4').astype(float)
B = np.array([[1., 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]])        # game axes -> Blender


def blocks(t, name):
    """Top-level blocks `name { ... }` of a file."""
    return [m.group(1) for m in re.finditer(r'^' + name + r' \{\n(.*?)^\}', t, re.S | re.M)]


def pim(path):
    t = open(path).read(); mats = [re.search(r'Alias: "(.*?)"', b).group(1) for b in blocks(t, 'Material')]; P = []
    for b in blocks(t, 'Piece'):
        S = {re.search(r'Tag: "(.*?)"', s).group(1): num(s) for s in re.findall(r'    Stream \{\n(.*?)\n    \}', b, re.S)}; tri = re.search(r'    Triangles \{\n(.*?)\n    \}', b, re.S).group(1)
        T = np.array([[int(x) for x in re.search(r'\((.*?)\)', l).group(1).split()] for l in tri.split('\n')]); w = dict(_POSITION=3, _NORMAL=3, _TANGENT=4, _RGBA=4)
        P.append(dict(mat=mats[int(re.search(r'Material: (\d+)', b).group(1))], T=T[:, ::-1], **{k: v.reshape(-1, w.get(k, 2)) for k, v in S.items()}))
    L = {}
    for i, b in enumerate(blocks(t, 'Locator')):
        q = num(re.search(r'Rotation: (.*)', b).group(1)); w, x, y, z = q; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        L[re.search(r'Name: "(.*?)"', b).group(1)] = np.r_[np.c_[R, num(re.search(r'Position: (.*)', b).group(1))], [[0, 0, 0, 1]]]
    parts = {re.search(r'Name: "(.*?)"', b).group(1): [int(x) for x in re.search(r'Pieces: ?(.*)', b).group(1).split()] for b in blocks(t, 'Part')}
    skin = None
    if blocks(t, 'Skin'):
        names = re.findall(r'\( "(.*?)" \)', blocks(t, 'Bones')[0]); skin = [np.zeros(len(p['_POSITION']), int) for p in P]
        for b, c in re.findall(r'Weights: 1\s+(\d+)\s+&3f800000\s+Clones: \d+\s+(.*?)\n', blocks(t, 'Skin')[0]):
            c = np.array(c.split(), int).reshape(-1, 2)
            for i, j in c: skin[i][j] = int(b)
        skin = (names, skin)
    return P, L, parts, skin


def pit(path):
    out = {}
    for b in re.findall(r'^    Material \{\n(.*?)^    \}', open(path).read(), re.S | re.M):
        out[re.search(r'Alias: "(.*?)"', b).group(1)] = dict(effect=re.search(r'Effect: "(.*?)"', b).group(1), attr={k: num(v) for k, v in re.findall(r'Tag: "([^"\[]*(?:aux\[\d\])?)"\n\s+Value: \( (&.*?) \)', b)}, tex=dict(re.findall(r'Tag: "texture\[\d\]:(.*?)"\n\s+Value: "(.*?)"', b)))
    return out


def pis(path): return {n: (p, num(m).reshape(4, 4).T) for n, p, m in re.findall(r'\( Name:\s+"(.*?)"\s+Parent: "(.*?)"\s+Matrix: \((.*?)\)', open(path).read(), re.S)}
def pia(path): return {re.search(r'Name: "(.*?)"', b).group(1): num(b[b.index('_MATRIX'):]).reshape(-1, 4, 4).transpose(0, 2, 1) for b in blocks(open(path).read(), 'BoneChannel')}


def posed(stem, play):
    """Skin matrices of a skeleton with animations at given places: play = [(file, 0-1)]."""
    S = pis(stem + '.pis'); local = {n: (np.linalg.inv(S[p][1]) if p else np.eye(4)) @ M for n, (p, M) in S.items()}
    for f, t in play:
        for b, K in pia(f).items(): x = t * (len(K) - 1); i = min(int(x), len(K) - 2); local[b] = K[i] * (1 - x + i) + K[i + 1] * (x - i)
    W = {}
    for n, (p, _) in S.items(): W[n] = (W[p] if p else np.eye(4)) @ local[n]
    return {n: W[n] @ np.linalg.inv(S[n][1]) for n in S}


class Stage:
    def __init__(s, root, lights=0., electrics=1., paint=None, lamps=(), dial=(1., 1., 1.)):
        import bpy
        s.root, s.mats, s.lights, s.electrics, s.paint, s.lamps, s.dial = root, {}, lights, electrics, paint, lamps, dial; bpy.ops.wm.read_factory_settings(use_empty=True)

    def material(s, name, d):
        import bpy
        if name in s.mats: return s.mats[name]
        m = s.mats[name] = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; n, l = t.nodes, t.links; n.clear(); e, a = d['effect'], d['attr']; new = n.new
        out, geo, mix, hole = new('ShaderNodeOutputMaterial'), new('ShaderNodeNewGeometry'), new('ShaderNodeMixShader'), new('ShaderNodeBsdfTransparent'); l.new(geo.outputs['Backfacing'], mix.inputs[0]); l.new(hole.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], out.inputs[0])
        im = new('ShaderNodeTexImage'); im.image = bpy.data.images.load(s.root + d['tex']['texture_base'] + '.tga', check_existing=True); im.image.alpha_mode = 'CHANNEL_PACKED'; uv = new('ShaderNodeUVMap'); uv.uv_map = '_UV0'; l.new(uv.outputs[0], im.inputs[0])
        vc = new('ShaderNodeVertexColor'); vc.layer_name = 'C'; mul = new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1; l.new(im.outputs[0], mul.inputs[6]); l.new(vc.outputs[0], mul.inputs[7])
        if 'glass' in e:
            g, tr, k = new('ShaderNodeBsdfGlossy'), new('ShaderNodeBsdfTransparent'), new('ShaderNodeMixShader'); f = new('ShaderNodeFresnel'); f.inputs[0].default_value = 1.4; g.inputs['Roughness'].default_value = .02; tr.inputs[0].default_value = (*a['tint'], 1); l.new(f.outputs[0], k.inputs[0]); l.new(tr.outputs[0], k.inputs[1]); l.new(g.outputs[0], k.inputs[2]); l.new(k.outputs[0], mix.inputs[1]); return m
        b = new('ShaderNodeBsdfPrincipled'); l.new(mul.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .55; l.new(b.outputs[0], mix.inputs[1])
        if 'nofresnel' in e: b.inputs['Metallic'].default_value = .9; b.inputs['Roughness'].default_value = .12; mul.inputs[7].default_value = (1.6, 1.6, 1.6, 1)
        elif 'env' in e: b.inputs['Roughness'].default_value = .3
        if 'truckpaint' in e: b.inputs['Base Color'].default_value = (*(s.paint or a['aux[8]']), 1); [l.remove(k) for k in list(b.inputs['Base Color'].links)]; b.inputs['Metallic'].default_value = .4; b.inputs['Roughness'].default_value = .3; b.inputs['Coat Weight'].default_value = 1
        if 'texture_nmap' in d['tex']:
            q = new('ShaderNodeTexImage'); q.image = bpy.data.images.load(s.root + d['tex']['texture_nmap'] + '.tga', check_existing=True); q.image.colorspace_settings.name = 'Non-Color'; nm = new('ShaderNodeNormalMap'); nm.uv_map = '_UV0'; l.new(uv.outputs[0], q.inputs[0]); l.new(q.outputs[0], nm.inputs['Color']); l.new(nm.outputs[0], b.inputs['Normal'])
        if '.lum' in e:                                          # colour slot by the tile of the picture
            sep = new('ShaderNodeSeparateXYZ'); l.new(uv.outputs[0], sep.inputs[0]); c = new('ShaderNodeMath'); c.operation = 'GREATER_THAN'; c.inputs[1].default_value = 2.; l.new(sep.outputs[0], c.inputs[0]); r = new('ShaderNodeMapRange'); r.inputs[3].default_value = s.lights; r.inputs[4].default_value = s.electrics * 2.5; l.new(c.outputs[0], r.inputs[0]); l.new(r.outputs[0], b.inputs['Emission Strength'])
            q = new('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = 'MULTIPLY'; q.inputs[7].default_value = (*s.dial, 1); off = new('ShaderNodeMath'); off.operation = 'SUBTRACT'; off.inputs[0].default_value = 1.; l.new(c.outputs[0], off.inputs[1]); l.new(off.outputs[0], q.inputs[0]); l.new(im.outputs[0], q.inputs[6]); l.new(q.outputs[2], b.inputs['Emission Color'])
        if 'lamp' in e and s.lamps:
            q = new('ShaderNodeTexImage'); q.image = bpy.data.images.load(s.root + d['tex']['texture_mask'] + '.tga', check_existing=True); q.image.alpha_mode = 'CHANNEL_PACKED'; q.image.colorspace_settings.name = 'Non-Color'; u = new('ShaderNodeUVMap'); u.uv_map = '_UV1'; l.new(u.outputs[0], q.inputs[0]); sp = new('ShaderNodeSeparateColor'); l.new(q.outputs[0], sp.inputs[0]); x = new('ShaderNodeSeparateXYZ'); l.new(u.outputs[0], x.inputs[0]); tot = None
            for ch, tile, power in s.lamps:
                fl = new('ShaderNodeMath'); fl.operation = 'COMPARE'; fl.inputs[1].default_value = tile + .5; fl.inputs[2].default_value = .5; l.new(x.outputs[0], fl.inputs[0]); w = new('ShaderNodeMath'); w.operation = 'MULTIPLY_ADD'; l.new(fl.outputs[0], w.inputs[0]); k = new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = power; l.new(q.outputs[1] if ch == 'a' else sp.outputs['rgb'.index(ch)], k.inputs[0]); l.new(k.outputs[0], w.inputs[1]); w.inputs[2].default_value = 0
                if tot is not None: l.new(tot, w.inputs[2])
                tot = w.outputs[0]
            l.new(im.outputs[0], b.inputs['Emission Color']); l.new(tot, b.inputs['Emission Strength'])
        return m

    def put(s, stem, M=np.eye(4), part=None, play=None):
        import bpy
        P, L, parts, skin = pim(s.root + stem + '.pim'); D = pit(s.root + stem + '.pit'); pose = posed(s.root + stem, play or []) if skin else None
        for i, p in enumerate(P):
            if D[p['mat']]['effect'] == 'eut2.fakeshadow': continue                                                # drawn by the game itself
            if part and not any(i in parts[q] for q in ((part,) if isinstance(part, str) else part)): continue
            V, N = p['_POSITION'], p['_NORMAL']
            if skin:
                W = np.array([pose[n] for n in skin[0]])[skin[1][i]]; V = np.einsum('nij,nj->ni', W[:, :3, :3], V) + W[:, :3, 3]; N = np.einsum('nij,nj->ni', W[:, :3, :3], N)
            A = B @ M; V, N = V @ A[:3, :3].T + A[:3, 3], N @ A[:3, :3].T; me = bpy.data.meshes.new(stem); me.from_pydata(V.tolist(), [], p['T'].tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.normals_split_custom_set_from_vertices(N.tolist())
            vi = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', vi)
            for k in p:
                if k.startswith('_UV'): u = me.uv_layers.new(name=k); u.data.foreach_set('uv', ((p[k] * [1, -1] + [0, 1])[vi]).astype('f').ravel())
            c = me.color_attributes.new('C', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', p['_RGBA'].astype('f').ravel()); me.materials.append(s.material(p['mat'], D[p['mat']])); o = bpy.data.objects.new(stem, me); bpy.context.scene.collection.objects.link(o)
        return L

    def shoot(s, path, eye, to, fov, size=(1280, 720), samples=32, sun=3., sky=.7, exposure=0.):
        import bpy
        from mathutils import Vector
        sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; bg = next(x for x in n if x.type == 'BACKGROUND'); tc, gr, cr = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeValToRGB'); l.new(tc.outputs['Generated'], gr.inputs[0]); mp = n.new('ShaderNodeMapRange'); mp.inputs[1].default_value = -1; l.new(gr.outputs[2], mp.inputs[0]); l.new(mp.outputs[0], cr.inputs[0])
        e = cr.color_ramp.elements; e[0].color = (.10, .10, .09, 1); e[0].position = .48; e[1].color = (.55, .68, .9, 1); e[1].position = .56; x = e.new(.505); x.color = (.8, .84, .9, 1); l.new(cr.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = sky
        if sun: L = bpy.data.lights.new('sun', 'SUN'); L.energy = sun; L.angle = .02; o = bpy.data.objects.new('sun', L); o.rotation_euler = (.75, .25, -.9); sc.collection.objects.link(o)
        c = bpy.data.cameras.new('c'); c.angle = np.radians(fov); c.clip_start = .03; o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); e, t = (Vector((B[:3, :3] @ np.asarray(q, float)).tolist()) for q in (eye, to)); o.location = e; o.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o
        sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 24; sc.cycles.max_bounces = 5; sc.render.resolution_x, sc.render.resolution_y = size; sc.view_settings.exposure = exposure; sc.render.filepath = path; bpy.ops.render.render(write_still=True)


def car(st, home='/vehicle/truck/mercedes_w124', inside=False, wheel=0., **val):
    """Assemble the car like the game: outside view or driver's view. val: animation name -> place."""
    C = st.put(home + '/chassis') if not inside else pim(st.root + home + '/chassis.pim')[1]
    K = pim(st.root + home + '/cabin.pim')[1]; eye = K['interior'].copy()
    if not inside:
        K = st.put(home + '/cabin', C['cabin']); st.put(home + '/mirror/outside', K['mirror'])
        for n, L in C.items():
            if n.startswith('wheel_'):
                for m in ('tyre', 'disc', 'none'): st.put(f'{home}/wheel/{m}', L, part='left' if n[8] in '02' else 'right')
        st.put(home + '/windows', play=[(f'{st.root}{home}/{n}_window.pia', val.get(n + '_window', 0)) for n in ('left', 'right')]); st.put(home + '/wiper', play=[(f'{st.root}{home}/wiper.pia', val.get('wiper', 0))])
        J = st.put(home + '/interior/outside', K['ext_interior']); st.put(home + '/steering/outside', K['ext_interior'] @ J['steering_w'] @ turn_y(wheel))
    else:
        J = st.put(home + '/interior/interior', eye, part=('default', 'p_mirrors')); play = {'speed': 0, 'rpm': 0, 'fuel': .7, 'coolant': 0, 'oil': 0, 'economy': 1, 'hour': .42, 'minute': .15, 'lever_turn': .5, 'selector': .5, 'switch_l': .5, 'switch_r': .5, 'wheel_tilt': .5, 'wheel_reach': .33}
        for f in sorted(os.listdir(f'{st.root}{home}/interior')):
            if f.endswith('.pia'): play.setdefault(f[:-4], 0)
        play.update({k: v for k, v in val.items() if k in play}); files = [(f'{st.root}{home}/interior/{k}.pia', v) for k, v in play.items()]; st.put(home + '/interior/anim', eye, play=files); st.put(home + '/front', eye @ J['hood'])
        st.put(home + '/steering/steering', eye @ J['steering_w'] @ turn_y(wheel))
    return eye[:3, 3], C, K


def turn_y(a): c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1.]])       # how the game turns the steering wheel


VIEWS = {'outside': ((-3.4, 1.5, -4.6), (0, .62, -.15), 42), 'rear': ((3.3, 1.7, 5.0), (0, .62, .2), 42), 'side': ((-7.5, 1.1, 0), (0, .68, .1), 40), 'driver': (None, (.05, -.17, -1), 82), 'left': (None, (-1, -.18, -.55), 80), 'right': (None, (1, -.12, -.45), 85), 'back': (None, (.5, -.12, 1), 90), 'dash': ((0, -.02, -.16), (0, -.2, -.55), 60),
         'pillar': (None, (-.48, 0, -1), 24), 'sill': (None, (-1, -.5, -.3), 24), 'corner': (None, (.02, -.13, -1), 24)}


def main(argv):
    from .defs import DIALS
    root, out, view = argv[:3]; val = {k: float(v) for k, v in (a.split('=') for a in argv[3:] if '=' in a)}; e, t, fov = VIEWS[view]; inside = view in ('driver', 'left', 'right', 'back', 'dash', 'pillar', 'sill', 'corner'); night = val.pop('night', 0)
    lamps = [(ch, tile, val.get(k, 0) * 6) for k, ch, tiles in (('low', 'b', (0, 1)), ('high', 'g', (0, 1)), ('side', 'a', (0, 1, 2, 3)), ('brake', 'g', (2, 3)), ('reverse', 'b', (2, 3)), ('left', 'r', (0, 2)), ('right', 'r', (1, 3))) for tile in tiles]
    st = Stage(root, lights=val.pop('lights', 0), electrics=val.pop('electrics', 1), lamps=lamps, dial=DIALS[int(val.pop('dial', 0))][2]); eye, *_ = car(st, inside=inside, **val); W = int(val.get('width', 1280))
    if inside: e = eye + (e or (0, 0, 0)); t = e + np.array(t)
    st.shoot(out, e, t, fov, (W, W * 9 // 16), 24, 0 if night else 3., .02 if night else .7, 1.2 if inside and not night else 0)


if __name__ == '__main__': main(sys.argv[1:])
