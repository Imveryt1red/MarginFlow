extends SceneTree
# Contact sheet of models: godot --path . --script tools/godot/gallery.gd -- <out.jpg> <x,y,z,tx,ty,tz> [a.res,b.res]
var n := 0
func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	var r := Node3D.new()
	root.add_child(r)
	var x := 0.0
	var names := Array(DirAccess.get_files_at("res://novokuznetsk/models")).filter(func(f): return f.ends_with(".res"))
	names.sort()
	if a.size() > 2: names = Array(a[2].split(","))
	for f in names:
		var m: ArrayMesh = load("res://novokuznetsk/models/" + f)
		var mi := MeshInstance3D.new()
		mi.mesh = m
		for i in m.get_surface_count(): m.surface_set_material(i, load("res://novokuznetsk/materials/%s.tres" % m.surface_get_name(i)))
		var b := m.get_aabb()
		x += maxf(b.size.x * 0.5, 0.6)
		mi.position = Vector3(x, 0, 0)
		mi.rotation.y = 0.5
		x += maxf(b.size.x * 0.5, 0.6) + 0.8
		r.add_child(mi)
	print("row length ", x)
	var g := MeshInstance3D.new()
	g.mesh = PlaneMesh.new()
	g.mesh.size = Vector2(600, 600)
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color(0.35, 0.37, 0.33)
	g.material_override = gm
	r.add_child(g)
	var s := DirectionalLight3D.new()
	s.rotation_degrees = Vector3(-40, 35, 0)
	s.shadow_enabled = true
	s.light_energy = 1.3
	r.add_child(s)
	var w := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.62, 0.70, 0.78)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.7, 0.74, 0.8)
	e.ambient_light_energy = 0.6
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	w.environment = e
	r.add_child(w)
	var c := Camera3D.new()
	r.add_child(c)
	var v := Array(a[1].split(",")).map(func(q): return float(q))
	c.fov = 50
	c.look_at_from_position(Vector3(v[0], v[1], v[2]), Vector3(v[3], v[4], v[5]))
	c.make_current()

func _process(_d: float) -> bool:
	n += 1
	if n < 6: return false
	root.get_texture().get_image().save_jpg(OS.get_cmdline_user_args()[0], 0.9)
	return true
