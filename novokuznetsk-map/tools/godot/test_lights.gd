extends SceneTree
# Checks the traffic lights: godot --headless --path . --script tools/godot/test_lights.gd
var bad := 0
var tl: Node3D
var got: Array = []


func check(ok: bool, what: String) -> void:
	if not ok:
		bad += 1
		if bad < 25: print("  FAIL ", what)


func _initialize() -> void:
	tl = load("res://novokuznetsk/scripts/traffic_lights.gd").new()
	root.add_child(tl)
	await process_frame
	tl.set_process(false)
	var go := [tl.State.GREEN, tl.State.GREEN_BLINK, tl.State.YELLOW]
	print("junctions ", tl.junctions.size())
	for i in tl.junctions.size():
		# --- one whole cycle in steps of 0.05 s
		var c: float = tl.cycle(i)
		var seq := {"A": [], "B": []}
		var both := 0
		var gap := 0.0
		var gmin := 1e9
		for k in int(c / 0.05) * 2:
			tl.clock = k * 0.05
			var a: int = tl.state(i, "A")
			var b: int = tl.state(i, "B")
			if a in go and b in go: both += 1
			if not a in go and not b in go: gap += 0.05
			elif gap > 0.0:
				if k * 0.05 > gap + 0.1: gmin = minf(gmin, gap)
				gap = 0.0
			for ax in ["A", "B"]:
				var s: int = tl.state(i, ax)
				if seq[ax].is_empty() or seq[ax][-1] != s: seq[ax].append(s)
				var t0: float = tl.time_left(i, ax)
				check(t0 >= -0.001 and t0 <= c, "time_left %d %s %f" % [i, ax, t0])
				tl.clock += t0 + 0.02
				var now_go: bool = tl.state(i, ax) in [tl.State.GREEN, tl.State.GREEN_BLINK]
				check(now_go != (s in [tl.State.GREEN, tl.State.GREEN_BLINK]), "time_left does not end in a change: %d %s" % [i, ax])
				tl.clock = k * 0.05
		check(both == 0, "both axes open at %s" % tl.junctions[i].key)
		check(gmin >= tl.all_red - 0.11, "gap %.2f at %s" % [gmin, tl.junctions[i].key])
		for ax in ["A", "B"]:
			for q in range(1, seq[ax].size()):
				var next := {tl.State.RED: tl.State.RED_YELLOW, tl.State.RED_YELLOW: tl.State.GREEN, tl.State.GREEN: tl.State.GREEN_BLINK, tl.State.GREEN_BLINK: tl.State.YELLOW, tl.State.YELLOW: tl.State.RED}
				check(next[seq[ax][q - 1]] == seq[ax][q], "order %s %s" % [tl.junctions[i].key, str(seq[ax])])
		# --- what a driver sees
		var j: Dictionary = tl.junctions[i]
		var n := 0
		for a: Dictionary in j.approaches:
			var right: Vector3 = a.dir.cross(Vector3.UP)
			for d in [6.0, 25.0, 60.0]:
				var r: Dictionary = tl.signal_for(a.stop - a.dir * d, a.dir)
				check(not r.is_empty() and r.junction == i and r.axis == a.axis and absf(r.distance - d) < 4.0,         # two lanes of one fork may answer for each other
					 "signal_for %s %s %.0f m -> %s" % [j.key, a.street, d, str(r.get("name", "-"))])
			var back: Dictionary = tl.signal_for(a.stop - a.dir * 25.0, -a.dir)
			check(back.is_empty() or back.stop.distance_to(a.stop) > 2.0, "sees the light from behind")
			# every approach has a head that faces the driver
			var eye: Vector3 = a.stop - a.dir * 18.0 + Vector3.UP * 1.3
			var seen := 0
			for h in tl.find_children("*", "MeshInstance3D", true, false): pass
			for l: MeshInstance3D in tl._heads["%d:%s" % [i, a.axis]][0]:
				var to: Vector3 = eye - l.global_position
				if to.length() > 60.0: continue
				if (-l.global_basis.z).dot(to.normalized()) > 0.80: seen += 1
			check(seen >= 1, "no head faces %s %s" % [j.key, a.street])
			n += seen
		print("%s: cycle %.0f s, approaches %d, heads towards drivers %d, crossings %d, all red %.2f s" % [j.key, c, j.approaches.size(), n, j.crossings.size(), gmin])
	# --- a car passes the stop line on red and on green
	tl.red_light_passed.connect(func(_n: Node3D, info: Dictionary) -> void: got.append(info))
	var car := Node3D.new()
	root.add_child(car)
	var hits := {true: 0, false: 0}
	for i in tl.junctions.size():
		for a: Dictionary in tl.junctions[i].approaches:
			for red in [true, false]:
				tl.clock = 0.0
				while (tl.state(i, a.axis) == tl.State.RED) != red or (not red and tl.state(i, a.axis) != tl.State.GREEN) or tl.time_left(i, a.axis) < 5.0: tl.clock += 0.5
				car.global_position = a.stop - a.dir * 4.0
				tl.watch(car)
				got.clear()
				for k in 20:
					car.global_position += a.dir * 0.4
					tl._physics_process(0.02)
				tl.unwatch(car)
				check(got.size() == (1 if red else 0), "red light signal %s red=%s -> %d" % [tl.junctions[i].key, red, got.size()])
				hits[red] += got.size()
	print("violations reported: on red ", hits[true], ", on green ", hits[false])
	# --- modes
	tl.set_mode(tl.Mode.YELLOW_BLINK)
	check(tl.state(0, "A") == tl.State.YELLOW_BLINK and tl.signal_for(tl.junctions[0].approaches[0].stop - tl.junctions[0].approaches[0].dir * 10.0, tl.junctions[0].approaches[0].dir).can_go, "blink mode")
	tl.set_mode(tl.Mode.AUTO)
	print("FAILED %d" % bad if bad else "traffic lights OK")
	quit(1 if bad else 0)
