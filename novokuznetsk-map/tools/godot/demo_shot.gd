extends SceneTree
# Screenshots of the demo scene: godot --path . --script tools/godot/demo_shot.gd -- <prefix> "<place or x,y,z,yaw>;<hour>;<view>;<wet>|..."
var shots := []
var demo: Node
var k := -1
var n := 0

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	for s in a[1].split("|"): shots.append(s.split(";"))
	demo = load("res://demo/demo.tscn").instantiate()
	root.add_child(demo)

func _process(_d: float) -> bool:
	n += 1
	if k < 0:
		if n > 2: next()
		return false
	if demo.map.is_busy() and n < 400: return false
	if n < 14: return false
	var c: VehicleBody3D = demo.car
	print(k, " car ", c.global_position.snapped(Vector3.ONE * 0.01), " up ", snappedf(c.global_transform.basis.y.y, 0.001), " surface ", c.surface, " street ", demo.map.street_at(c.global_position).get("name"), " chunks ", demo.map.loaded_chunks().size(), " frame ", n, " fps ", Engine.get_frames_per_second(), " draw ", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), " tris ", Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
	root.get_texture().get_image().save_jpg("%s%d.jpg" % [OS.get_cmdline_user_args()[0], k], 0.92)
	return next()

func next() -> bool:
	k += 1
	n = 0
	if k >= shots.size(): return true
	var s = shots[k]
	if "," in s[0]:
		var v = Array(s[0].split(",")).map(func(x): return float(x))
		demo.map.ensure_loaded(Vector3(v[0], v[1], v[2]), 200.0)
		demo.car.place(Transform3D(Basis(Vector3.UP, deg_to_rad(v[3])), Vector3(v[0], v[1], v[2])))
	else: demo.go_to(int(s[0]))
	demo.set_hour(float(s[1]))
	demo.view = int(s[2])
	demo.map.wetness = float(s[3]) if s.size() > 3 else 0.0
	demo._hud.help.visible = false
	return false
