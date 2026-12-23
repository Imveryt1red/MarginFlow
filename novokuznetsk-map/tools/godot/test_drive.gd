extends SceneTree
# Drives the demo car along random routes of the street graph and reports bumps, falls and obstacles.
# godot --headless --fixed-fps 60 --path . --script tools/godot/test_drive.gd -- <seed> <seconds> [x,z of the start]
var demo: Node
var car: VehicleBody3D
var pts: PackedVector3Array
var e: PackedInt32Array
var adj := {}
var rng := RandomNumberGenerator.new()
var path: Array[Vector3] = []
var node := 0
var edge := -1
var t := 0.0
var dist := 0.0
var last := Vector3.ZERO
var vy := 0.0
var stuck := 0.0
var limit := 60.0
var bumps := []
var stats := {jolt = 0.0, falls = 0, stuck = 0, tilt = 1.0, air = 0, frames = 0, top = 0.0}
var surf := {}
var ready_ := false
var shift := 0.0                 # sideways, to pass parked cars

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	rng.seed = int(a[0])
	limit = float(a[1])
	demo = load("res://demo/demo.tscn").instantiate()
	root.add_child(demo)

func start() -> void:
	ready_ = true
	car = demo.car
	car.controls = false
	var r: Resource = load("res://novokuznetsk/data/roads.res")
	pts = demo.map.global_transform * r.get_meta("points")          # the table is in map coordinates
	e = r.get_meta("edges")
	for i in range(0, e.size(), 11):
		if e[i + 8] == 2: continue
		if not adj.has(e[i]): adj[e[i]] = []
		if not adj.has(e[i + 1]): adj[e[i + 1]] = []
		adj[e[i]].append([i, false])
		if e[i + 7] == 0: adj[e[i + 1]].append([i, true])
	var a := OS.get_cmdline_user_args()
	var best := INF
	if a.size() > 2:
		var q := a[2].split(",")
		for i in range(0, e.size(), 11):
			var p := pts[e[i + 2]]
			var d := Vector2(p.x, p.z).distance_to(Vector2(float(q[0]), float(q[1])))
			if d < best and e[i + 8] == 0 and e[i + 5] >= 3: best = d; edge = i; node = e[i]
	else:
		while edge < 0 or e[edge + 8] != 0 or e[edge + 5] < 4 or e[edge + 3] < 4: edge = rng.randi_range(0, e.size() / 11 - 1) * 11
		node = e[edge]
	append(edge, false)
	extend()
	var f := (path[1] - path[0]).normalized()
	demo.map.ensure_loaded(path[0], 200.0)
	car.place(Transform3D(Basis.looking_at(f), path[0]))
	last = path[0]

func append(i: int, back: bool) -> void:
	var l := pts.slice(e[i + 2], e[i + 2] + e[i + 3])
	if back: l.reverse()
	var off := 0.0 if e[i + 7] else e[i + 10] * 0.0025
	for k in l.size():
		var d := (l[mini(k + 1, l.size() - 1)] - l[maxi(k - 1, 0)]).normalized()
		path.append(l[k] + d.cross(Vector3.UP) * off)
	node = e[i] if back else e[i + 1]
	edge = i

func extend() -> void:
	while path.size() < 40:
		var o: Array = adj.get(node, []).filter(func(q): return q[0] != edge and e[q[0] + 5] >= 1)
		# no dead ends as long as there is another way
		var through := o.filter(func(q): return adj.get(e[q[0]] if q[1] else e[q[0] + 1], []).size() > 1)
		if not through.is_empty(): o = through
		if o.is_empty(): return
		# prefer streets to yards
		var top := -1.0
		var best := 0
		for k in o.size():
			var w: float = e[o[k][0] + 5] + rng.randf() * 3.0
			if w > top:
				top = w
				best = k
		append(o[best][0], o[best][1])

func _physics_process(dt: float) -> bool:
	if not ready_:
		if demo.is_node_ready(): start()
		return false
	t += dt
	var p := car.global_position
	while path.size() > 2 and Vector2(p.x, p.z).distance_to(Vector2(path[0].x, path[0].z)) < 5.0 + car.speed_kmh() * 0.09: path.pop_front()
	if path.size() < 10: extend()
	if path.size() <= 2: return finish("end of the road")
	# where to aim and how fast
	var local: Vector3 = car.global_transform.affine_inverse() * path[0]
	var free := []
	for x in [-1.0, 0.0, 1.0]: free.append(ahead(x))
	if free.min() < 1.0: shift = move_toward(shift, 2.4 if free[2] > free[0] + 0.05 else -2.4, dt * 4.0)
	else: shift = move_toward(shift, 0.0, dt * 0.9)
	local.x += shift
	var ang: float = atan2(-local.x, -local.z)
	car.steer_input = clampf(ang * 2.6, -1.0, 1.0)
	var turn := 0.0
	for k in mini(path.size() - 2, 5): turn = maxf(turn, (path[k + 1] - path[k]).normalized().angle_to((path[k + 2] - path[k + 1]).normalized()))
	var goal := clampf(62.0 - turn * 52.0 - absf(ang) * 40.0, 14.0, 60.0) * clampf(free.min() * 1.1, 0.25, 1.0)
	var v: float = car.speed_kmh()
	car.throttle = clampf((goal - v) * 0.12, 0.0, 1.0)
	car.brake_input = clampf((v - goal - 3.0) * 0.08, 0.0, 1.0)
	# what the suspension feels
	var ay := (car.linear_velocity.y - vy) / dt
	vy = car.linear_velocity.y
	if t > 2.0:
		stats.frames += 1
		stats.top = maxf(stats.top, v)
		surf[car.surface] = surf.get(car.surface, 0) + 1
		if absf(ay) > 22.0: bumps.append([snappedf(absf(ay), 0.1), Vector3i(p), roundi(v), String(car.surface)])
		stats.jolt = maxf(stats.jolt, absf(ay))
		stats.tilt = minf(stats.tilt, car.global_transform.basis.y.y)
		if car.surface == &"": stats.air += 1
		var h: float = demo.map.position.y + demo.map._grid_height(p.x, p.z)
		if p.y < h - 4.0: stats.falls += 1; return finish("fell through at %s" % p)
	dist += Vector2(p.x - last.x, p.z - last.z).length()
	stuck = stuck + dt if v < 2.0 and t > 3.0 else 0.0
	if stuck > 3.0:
		stats.stuck += 1
		var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 0.6, p + Vector3.UP * 0.6 - car.global_transform.basis.z * 4.0, 1, [car.get_rid()])
		var hit := root.get_world_3d().direct_space_state.intersect_ray(q)
		print("stuck at ", p.snapped(Vector3.ONE * 0.1), " street ", demo.map.street_at(p).get("name"), " in front: ", hit.collider.name if hit else "nothing", " aim ", path[0].snapped(Vector3.ONE * 0.1))
		stuck = 0.0
		for k in 3: if path.size() > 3: path.pop_front()
		while path.size() > 2 and Vector2(path[1].x - path[0].x, path[1].z - path[0].z).length() < 0.5: path.pop_front()      # two streets share the point of their junction
		demo.map.ensure_loaded(path[0], 60.0)
		car.place(Transform3D(Basis.looking_at((path[1] - path[0]) * Vector3(1, 0, 1)), path[0]))
	last = car.global_position
	return finish("time is up") if t > limit else false

## How free the way is in front of the car, 1 = nothing within the stopping distance.
func ahead(x: float) -> float:
	var g := car.global_transform
	var l: float = 6.0 + car.speed_kmh() * 0.22
	var q := PhysicsRayQueryParameters3D.create(g * Vector3(x, 0.75, -1.9), g * Vector3(x + shift * 0.5, 0.75, -1.9 - l), 1, [car.get_rid()])
	var h := root.get_world_3d().direct_space_state.intersect_ray(q)
	if not h or absf(h.normal.y) > 0.6: return 1.0
	return (h.position - q.from).length() / l


func finish(why: String) -> bool:
	bumps.sort_custom(func(a, b): return a[0] > b[0])
	print(why, " | km ", snappedf(dist / 1000.0, 0.01), " top ", roundi(stats.top), " max jolt ", snappedf(stats.jolt, 0.1), " bumps>22 ", bumps.size(), " stuck ", stats.stuck, " falls ", stats.falls, " min up ", snappedf(stats.tilt, 0.01), " in air ", snappedf(100.0 * stats.air / maxf(stats.frames, 1), 0.1), "% surfaces ", surf)
	for b in bumps.slice(0, 5): print("   ", b)
	return true
