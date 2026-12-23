extends SceneTree
# Screenshots for checking: godot --path . --script tools/godot/shot.gd -- <chunks dir> <out prefix> "<cx,cy;cx,cy>" "<x,y,z,tx,ty,tz>|..." [night]
var cams := []
var cam: Camera3D
var k := 0
var wait := 0
var prefix := ""

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	prefix = a[1]
	var root3 := Node3D.new()
	root.add_child(root3)
	var night := a.size() > 4 and a[4] == "night"
	for c in a[2].split(";", false):
		var q := c.split(",")
		var path := "%s/c_%s_%s.scn" % [a[0], q[0], q[1]]
		var s: PackedScene = load(path)
		if s == null: printerr("no ", path); continue
		var n: Node3D = s.instantiate()
		n.position = Vector3(int(q[0]) * 500, 0, int(q[1]) * 500)
		root3.add_child(n)
		dress(n)
	for c in a[3].split("|"):
		var v := Array(c.split(",")).map(func(x): return float(x))
		cams.append(v)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-38, 150, 0)
	sun.light_energy = 0.03 if night else 1.35
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 320
	root3.add_child(sun)
	var we := WorldEnvironment.new()
	var e := Environment.new()
	var sky := Sky.new()
	var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.30, 0.47, 0.74)
	sm.sky_horizon_color = Color(0.72, 0.79, 0.86)
	sm.ground_bottom_color = Color(0.28, 0.27, 0.24)
	sm.ground_horizon_color = Color(0.70, 0.74, 0.76)
	sm.energy_multiplier = 0.03 if night else 1.0
	sky.sky_material = sm
	e.background_mode = Environment.BG_SKY
	e.sky = sky
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_color = Color(0.86, 0.85, 0.82)
	e.ambient_light_sky_contribution = 0.35
	e.ambient_light_energy = 0.05 if night else 0.62
	e.tonemap_mode = Environment.TONE_MAPPER_ACES
	e.tonemap_exposure = 0.95
	e.fog_enabled = true
	e.fog_density = 0.00018
	e.fog_light_color = Color(0.02, 0.025, 0.04) if night else Color(0.74, 0.80, 0.86)
	e.fog_sky_affect = 0.0
	we.environment = e
	root3.add_child(we)
	cam = Camera3D.new()
	cam.fov = 62
	cam.far = 6000
	cam.near = 0.1
	root3.add_child(cam)
	cam.make_current()
	if night:
		for m in ["city", "sign"]:
			var mm: ShaderMaterial = load("res://novokuznetsk/materials/%s.tres" % m)
			mm.set_shader_parameter("night", 1.0)
	place()

func dress(n: Node) -> void:
	for m in n.get_children():
		if m is MeshInstance3D:
			for i in m.mesh.get_surface_count(): m.mesh.surface_set_material(i, load("res://novokuznetsk/materials/%s.tres" % m.mesh.surface_get_name(i)))
		elif m is MultiMeshInstance3D:
			var q: ArrayMesh = load("res://novokuznetsk/models/" + m.get_meta("model"))
			for i in q.get_surface_count(): q.surface_set_material(i, load("res://novokuznetsk/materials/%s.tres" % q.surface_get_name(i)))
			m.multimesh.mesh = q

func place() -> void:
	var v = cams[k]
	cam.look_at_from_position(Vector3(v[0], v[1], v[2]), Vector3(v[3], v[4], v[5]), Vector3.UP if abs(v[1] - v[4]) < 0.98 * Vector3(v[0] - v[3], v[1] - v[4], v[2] - v[5]).length() else Vector3.FORWARD)
	wait = 0

func _process(_d: float) -> bool:
	wait += 1
	if wait < 4: return false
	var im := root.get_texture().get_image()
	im.save_jpg("%s%d.jpg" % [prefix, k], 0.9)
	k += 1
	if k >= cams.size(): return true
	place()
	return false
