import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import materials
OUT = os.environ.get('G63_OUT', '/tmp/g63'); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
tex = {}
try:
    import textures; tex = textures.make(OUT)
except ImportError: pass
materials.make(tex)
PIVOT = {'body': (0, 0, 0), 'tailgate': (.616, 3.655, 1.0), 'steering': (.39, 1.09, 1.21)}
for s, k in (('L', 1), ('R', -1)):
    PIVOT[f'door_F{s}'] = (.893 * k, .708, 1.0); PIVOT[f'door_R{s}'] = (.893 * k, 1.738, 1.0)
only = os.environ.get('G63_ONLY', 'exterior,wheels,interior').split(',')
for mod in only:
    try: m = __import__(mod)
    except ModuleNotFoundError as e:
        if e.name != mod: raise
        continue
    t = time.time(); m.build(); print(mod, round(time.time() - t, 1), 's', len(bpy.data.objects), 'parts', flush=True)
    PIVOT.update(getattr(m, 'PIVOT', {}))


def join():
    """One mesh per group and material, parented to an empty at the group's pivot."""
    deps = bpy.context.evaluated_depsgraph_get(); buckets = {}
    for ob in list(bpy.context.scene.collection.objects):
        if ob.type == 'MESH':
            if ob.modifiers:
                me = bpy.data.meshes.new_from_object(ob.evaluated_get(deps)); ob.modifiers.clear(); ob.data = me
            buckets.setdefault((ob['group'], ob.data.materials[0].name), []).append(ob)
    root = bpy.data.objects.new('G63', None); bpy.context.scene.collection.objects.link(root); emp = {}
    for (g, mat), obs in sorted(buckets.items()):
        with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_objects=obs, selected_editable_objects=obs):
            if len(obs) > 1: bpy.ops.object.join()
        ob = obs[0]; ob.name = ob.data.name = f'{g}.{mat}'
        if g not in emp:
            e = bpy.data.objects.new(g, None); e.location = PIVOT.get(g, (0, 0, 0)); e.parent = root; bpy.context.scene.collection.objects.link(e); emp[g] = e
        from mathutils import Matrix
        ob.data.transform(Matrix.Translation([-c for c in emp[g].location])); ob.parent = emp[g]
    return emp


emp = join()
for m in only:
    f = getattr(sys.modules.get(m), 'instances', None)
    if f: f(emp)
bpy.context.view_layer.update()
tris = {}
for ob in bpy.data.objects:
    if ob.type == 'MESH':
        ob.data.calc_loop_triangles(); tris[ob.name] = len(ob.data.loop_triangles)
print('triangles', sum(tris.values()), 'objects', len(tris)); print(sorted(tris.items(), key=lambda k: -k[1])[:14])
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/g63.blend', compress=True)
