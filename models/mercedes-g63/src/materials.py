"""Material palette. Names are stable: the web viewer looks materials up by name."""
import bpy

#            colour (linear)          metal rough  extra
P = {
 'paint':        ((.012, .098, .330), .55, .30, dict(coat=1)),
 'black_gloss':  ((.006, .006, .007), .0, .12, dict(coat=1)),
 'black_satin':  ((.012, .012, .013), .0, .45, {}),
 'plastic':      ((.018, .018, .019), .0, .62, {}),
 'under':        ((.010, .010, .011), .0, .85, {}),
 'rubber':       ((.012, .012, .012), .0, .80, {}),
 'tyre':         ((.016, .016, .017), .0, .82, {}),
 'chrome':       ((.86, .87, .88), 1., .06, {}),
 'alu':          ((.62, .63, .64), 1., .30, {}),
 'steel':        ((.36, .37, .38), 1., .38, {}),
 'rim':          ((.48, .49, .50), 1., .26, dict(coat=.6)),
 'rim_lip':      ((.55, .56, .57), 1., .20, dict(coat=.6)),
 'rim_dark':     ((.035, .036, .038), .7, .35, {}),
 'disc':         ((.42, .42, .43), 1., .34, {}),
 'caliper':      ((.55, .008, .010), .1, .28, dict(coat=.8)),
 'glass':        ((.80, .86, .85), .0, .02, dict(alpha=.14)),
 'glass_tint':   ((.010, .012, .013), .0, .02, dict(alpha=.72)),
 'lens':         ((.95, .97, 1.0), .0, .02, dict(alpha=.13)),
 'lens_red':     ((.42, .004, .006), .0, .10, dict(alpha=.88, coat=1)),
 'lens_amber':   ((.85, .22, .010), .0, .12, dict(alpha=.80)),
 'reflector':    ((.55, .006, .008), .1, .22, dict(coat=1)),
 'led_white':    ((.95, .97, 1.0), .0, .30, dict(emit=((.93, .97, 1.0), 4))),
 'led_red':      ((.90, .02, .02), .0, .30, dict(emit=((1.0, .010, .006), 1.6))),
 'led_amber':    ((.90, .32, .02), .0, .35, {}),
 'lamp_silver':  ((.72, .74, .76), 1., .18, {}),
 'mirror':       ((.90, .92, .93), 1., .02, {}),
 'plate':        ((.012, .012, .013), .0, .40, {}),
 'white':        ((.80, .80, .80), .0, .45, {}),
 'leather':      ((.020, .020, .022), .0, .52, {}),
 'leather2':     ((.215, .078, .032), .0, .50, {}),
 'stitch':       ((.55, .52, .48), .0, .70, {}),
 'carbon':       ((.022, .022, .024), .2, .30, dict(coat=1, tex='carbon')),
 'trim':         ((.60, .60, .61), 1., .28, {}),
 'piano':        ((.005, .005, .006), .0, .08, dict(coat=1)),
 'screen':       ((.004, .004, .005), .0, .10, dict(tex='screen')),
 'dials':        ((.004, .004, .005), .0, .10, dict(tex='dials')),
 'clock':        ((.01, .01, .01), .0, .20, dict(tex='clock')),
 'carpet':       ((.014, .014, .015), .0, .95, {}),
 'headliner':    ((.040, .040, .042), .0, .92, {}),
 'ambient':      ((.30, .45, .95), .0, .40, dict(emit=((.18, .38, 1.0), 2.5))),
}


def make(tex):
    for name, (c, metal, rough, x) in P.items():
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']; I = b.inputs
        I['Base Color'].default_value = (*c, 1); I['Metallic'].default_value = metal; I['Roughness'].default_value = rough
        m.diffuse_color = (*c, 1)
        if 'coat' in x: I['Coat Weight'].default_value = x['coat']; I['Coat Roughness'].default_value = .03
        if 'alpha' in x:
            I['Alpha'].default_value = x['alpha']; m.surface_render_method = 'BLENDED'
        if 'emit' in x: I['Emission Color'].default_value = (*x['emit'][0], 1); I['Emission Strength'].default_value = x['emit'][1]
        if 'tex' in x and tex.get(x['tex']):
            t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(tex[x['tex']])
            if x['tex'] == 'carbon':
                m.node_tree.links.new(t.outputs['Color'], I['Base Color'])
            else:
                m.node_tree.links.new(t.outputs['Color'], I['Emission Color']); I['Emission Strength'].default_value = 1.6
