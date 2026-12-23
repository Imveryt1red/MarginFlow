@tool
extends Node3D
## Рабочие светофоры семи регулируемых перекрёстков района.
##
## Каждый перекрёсток живёт по общим часам clock: зелёный, 3 с мигающий зелёный, жёлтый, красный,
## красный с жёлтым. Пешеходы идут вместе с параллельным потоком машин. Для сетевой игры достаточно
## синхронизировать одно число - clock.

## Сменился сигнал у направления "A" или "B" перекрёстка.
signal state_changed(junction: int, axis: String, state: int)
## Машина из watch() пересекла стоп-линию на красный.
signal red_light_passed(node: Node3D, info: Dictionary)

enum State { RED, RED_YELLOW, GREEN, GREEN_BLINK, YELLOW, YELLOW_BLINK, OFF }
enum Mode { AUTO, YELLOW_BLINK, OFF }

const NAMES: Array[String] = ["красный", "красный с жёлтым", "зелёный", "мигающий зелёный", "жёлтый", "жёлтый мигающий", "выключен"]

@export_range(0.0, 6.0) var green_blink := 3.0
@export_range(1.0, 6.0) var yellow := 3.0
@export_range(0.0, 5.0) var all_red := 2.0
@export_range(0.0, 3.0) var red_yellow := 1.5
## Во сколько раз быстрее реального времени идут часы светофоров.
@export_range(0.0, 10.0) var time_scale := 1.0
@export var solid_poles := true
@export_flags_3d_physics var collision_layer := 1

var clock := 0.0
var junctions: Array = []        # данные перекрёстков из data/lights.res
var _mode := {}
var _heads := {}                 # "индекс:ось" -> [секции машин, секции пешеходов]
var _shown := {}
var _states := {}
var _watch := {}
var _on: Material
var _off: Material


func _ready() -> void:
	var dir := (get_script() as Script).resource_path.get_base_dir().get_base_dir()
	junctions = (load(dir + "/data/lights.res") as Resource).get_meta("junctions")
	_on = load(dir + "/materials/lens_on.tres")
	_off = load(dir + "/materials/lens_off.tres")
	var city: Material = load(dir + "/materials/city.tres")
	var mesh := {}
	for n in ["light_pole", "light_car", "light_ped", "light_car_lens", "light_ped_lens"]:
		mesh[n] = load("%s/models/%s.res" % [dir, n])
		if not n.ends_with("lens"): mesh[n].surface_set_material(0, city)
	for i in junctions.size():
		for ax in ["A", "B"]: _heads["%d:%s" % [i, ax]] = [[], []]
		_build(i, junctions[i], mesh)
	_refresh(true)


func _build(i: int, j: Dictionary, mesh: Dictionary) -> void:
	var root := Node3D.new()
	root.name = j.key
	add_child(root, false, Node.INTERNAL_MODE_BACK)
	var poles: Array[Vector3] = []
	var pole := func(p: Vector3, reuse: float) -> Vector3:
		for q in poles:
			if q.distance_to(p) < reuse: return q
		var m := MeshInstance3D.new()
		m.mesh = mesh.light_pole
		m.visibility_range_end = 450.0
		m.position = p
		root.add_child(m)
		if solid_poles and not Engine.is_editor_hint():
			var b := StaticBody3D.new()
			b.collision_layer = collision_layer
			b.collision_mask = 0
			b.set_meta("surface", &"solid")
			var c := CollisionShape3D.new()
			c.shape = CylinderShape3D.new()
			c.shape.radius = 0.09
			c.shape.height = 4.0
			c.position.y = 2.0
			b.add_child(c)
			m.add_child(b)
		poles.append(p)
		return p
	var head := func(kind: String, p: Vector3, face: Vector3, bottom: float, axis: String) -> void:
		var h := MeshInstance3D.new()
		h.mesh = mesh[kind]
		h.visibility_range_end = 450.0
		h.transform = Transform3D(Basis.looking_at(face, Vector3.UP), p + face * 0.36 + Vector3.UP * bottom)
		var l := MeshInstance3D.new()
		l.mesh = mesh[kind + "_lens"]
		l.visibility_range_end = 700.0
		l.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		h.add_child(l)
		root.add_child(h)
		_heads["%d:%s" % [i, axis]][0 if kind == "light_car" else 1].append(l)
	for a: Dictionary in j.approaches:
		head.call("light_car", pole.call(a.pole, 1.0), -a.dir, 2.75, a.axis)
		if a.has("far"): head.call("light_car", pole.call(a.far, 1.2), -a.dir, 2.75, a.axis)
	for x: Dictionary in j.crossings:
		for s in [-1.0, 1.0]:
			var p: Vector3 = x.center + x.across * s * (x.width * 0.5 + 0.9) + x.along * 1.7
			p.y += 0.12
			head.call("light_ped", pole.call(p, 3.4), -x.across * s, 2.1, x.group)


func _process(delta: float) -> void:
	clock += delta * time_scale
	_refresh(false)


func _physics_process(_delta: float) -> void:
	for n: Node3D in _watch.keys():
		if not is_instance_valid(n):
			_watch.erase(n)
			continue
		var p := to_local(n.global_position)
		var last: Vector3 = _watch[n]
		_watch[n] = p
		if p.distance_squared_to(last) > 100.0: continue          # телепорт
		for i in junctions.size():
			var j: Dictionary = junctions[i]
			if j.center.distance_squared_to(p) > 6400.0: continue
			for a: Dictionary in j.approaches:
				var s0: float = (last - a.stop).dot(a.dir)
				var s1: float = (p - a.stop).dot(a.dir)
				if s0 >= 0.0 or s1 < 0.0 or absf((p - a.stop).dot(a.dir.cross(Vector3.UP))) > a.width * 0.5 + 0.5: continue
				if state(i, a.axis) in [State.RED, State.RED_YELLOW]: red_light_passed.emit(n, _info(i, a, p))


# ------------------------------------------------------------------ время и сигналы

func cycle(i: int) -> float: return junctions[i].green_a + junctions[i].green_b + 2.0 * (yellow + all_red)


func _phase(i: int, axis: String) -> float:
	var j: Dictionary = junctions[i]
	return fposmod(clock + j.offset - (0.0 if axis == "A" else j.green_a + yellow + all_red), cycle(i))


## Сигнал для машин на оси "A" или "B" перекрёстка с номером i.
func state(i: int, axis: String) -> State:
	match _mode.get(i, Mode.AUTO):
		Mode.YELLOW_BLINK: return State.YELLOW_BLINK
		Mode.OFF: return State.OFF
	var g: float = junctions[i].green_a if axis == "A" else junctions[i].green_b
	var t := _phase(i, axis)
	if t < g - green_blink: return State.GREEN
	if t < g: return State.GREEN_BLINK
	if t < g + yellow: return State.YELLOW
	return State.RED if t < cycle(i) - red_yellow else State.RED_YELLOW


## Сколько секунд осталось до смены "можно" на "нельзя" или наоборот.
func time_left(i: int, axis: String) -> float:
	if _mode.get(i, Mode.AUTO) != Mode.AUTO: return INF
	var g: float = junctions[i].green_a if axis == "A" else junctions[i].green_b
	var t := _phase(i, axis)
	return g - t if t < g else cycle(i) - t


## Режим перекрёстка; i = -1 - все сразу. Ночью удобно включать Mode.YELLOW_BLINK.
func set_mode(mode: Mode, i := -1) -> void:
	for k in ([i] if i >= 0 else range(junctions.size())): _mode[k] = mode
	_refresh(true)


## Светофор, который относится к машине: ближайшая стоп-линия впереди по ходу движения.
## Возвращает {junction, name, axis, state, time_left, distance, stop, can_go} или пустой словарь.
func signal_for(world_pos: Vector3, forward: Vector3, max_distance := 80.0) -> Dictionary:
	var p := to_local(world_pos)
	var f := (global_transform.basis.inverse() * forward).normalized()
	var best := max_distance
	var out := {}
	for i in junctions.size():
		if junctions[i].center.distance_to(p) > max_distance + 40.0: continue
		for a: Dictionary in junctions[i].approaches:
			var d: float = (a.stop - p).dot(a.dir)
			if d < -0.5 or d > best or a.dir.dot(f) < 0.75 or absf((p - a.stop).dot(a.dir.cross(Vector3.UP))) > a.width * 0.5 + 1.5 + d * 0.12: continue
			best = d
			out = _info(i, a, p)
	return out


func _info(i: int, a: Dictionary, p: Vector3) -> Dictionary:
	var s := state(i, a.axis)
	return {junction = i, name = junctions[i].name, axis = a.axis, state = s, state_name = NAMES[s], time_left = time_left(i, a.axis), distance = (a.stop - p).dot(a.dir), stop = to_global(a.stop), can_go = s in [State.GREEN, State.GREEN_BLINK, State.YELLOW_BLINK, State.OFF]}


## Следить, не проезжает ли машина на красный (сигнал red_light_passed).
func watch(n: Node3D) -> void: _watch[n] = to_local(n.global_position)
func unwatch(n: Node3D) -> void: _watch.erase(n)


func _refresh(force: bool) -> void:
	var blink := fposmod(clock, 1.0) < 0.5
	for i in junctions.size():
		for ax: String in ["A", "B"]:
			var k := "%d:%s" % [i, ax]
			var s := state(i, ax)
			var car: int = [1, 3, 4, 4 if blink else 0, 2, 2 if blink else 0, 0][s]          # биты: красный, жёлтый, зелёный
			var ped: int = [1, 1, 2, 2 if blink else 0, 1, 0, 0][s]
			if _states.get(k, -1) != s:
				_states[k] = s
				if not force: state_changed.emit(i, ax, s)
			if not force and _shown.get(k, -1) == car * 8 + ped: continue
			_shown[k] = car * 8 + ped
			for l: MeshInstance3D in _heads[k][0]:
				for q in 3: l.set_surface_override_material(q, _on if car & (1 << q) else _off)
			for l: MeshInstance3D in _heads[k][1]:
				for q in 2: l.set_surface_override_material(q, _on if ped & (1 << q) else _off)
