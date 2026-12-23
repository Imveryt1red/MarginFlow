extends SceneTree
# Free camera over the whole running map, heights are metres above the ground:
# godot --path . --script tools/godot/view.gd -- <prefix> "x,h,z,tx,th,tz;hour;wet;clock;fov|..."
var shots := []
var demo: Node
var cam: Camera3D
var k := -1
var n := 0
var t0 := 0

func _initialize() -> void:
	for s in OS.get_cmdline_user_args()[1].split("|"): shots.append(s.split(";"))
	demo = load("res://demo/demo.tscn").instantiate()
	root.add_child(demo)
	cam = Camera3D.new()
	cam.far = 9000.0
	root.add_child(cam)

func _process(_d: float) -> bool:
	n += 1
	if k < 0:
		if n > 2: next()
		return false
	if demo.map.is_busy() and n < 500: return false
	if t0 == 0: t0 = n
	if n < t0 + 6: return false
	print(k, " chunks ", demo.map.loaded_chunks().size(), " draw ", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), " tris ", Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
	root.get_texture().get_image().save_jpg("%s%d.jpg" % [OS.get_cmdline_user_args()[0], k], 0.93)
	return next()

func next() -> bool:
	k += 1
	n = 0
	t0 = 0
	if k >= shots.size(): return true
	var s = shots[k]
	var v = Array(s[0].split(",")).map(func(x): return float(x))
	var a := Vector3(v[0], 0, v[2])
	var b := Vector3(v[3], 0, v[5])
	a.y = demo.map.position.y + demo.map._grid_height(a.x, a.z) + v[1]
	b.y = demo.map.position.y + demo.map._grid_height(b.x, b.z) + v[4]
	demo.set_process(false)
	demo._hud.values().map(func(c): if c is CanvasItem: c.visible = false)
	demo.map.viewer = null
	cam.look_at_from_position(a, b)
	cam.fov = float(s[4]) if s.size() > 4 else 62.0
	cam.make_current()
	demo.map.ensure_loaded(a.lerp(b, 0.4), 250.0)
	demo.set_hour(float(s[1]) if s.size() > 1 else 13.0)
	demo.map.wetness = float(s[2]) if s.size() > 2 else 0.0
	if s.size() > 3 and s[3] != "": demo.lights.clock = float(s[3])
	return false
