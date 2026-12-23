@tool
extends Node3D
## Орджоникидзевский район Новокузнецка, масштаб 1:1 (1 единица = 1 метр, X - восток, -Z - север).
##
## Узел сам подгружает участки 500 x 500 м вокруг наблюдателя, строит под ним столкновения и прячет
## упрощённый дальний план там, где загружена подробная карта. Наблюдатель - узел из поля viewer,
## а если оно пустое - текущая камера. Папку карты можно положить в любое место проекта, а сам узел сдвинуть
## или повернуть вокруг вертикали. В сцене он опущен так, чтобы земля в начале координат была на высоте 0.

signal chunk_ready(cell: Vector2i)
signal chunk_removed(cell: Vector2i)

const CHUNK := 500.0
const CELL := 125.0
## Виды поверхности: их имя лежит в метаданных "surface" тела, в которое попал луч или колесо.
const SURFACES: Array[StringName] = [&"asphalt", &"gravel", &"dirt", &"pavement", &"grass", &"solid"]
const FRICTION: Array[float] = [1.0, 0.72, 0.62, 0.95, 0.55, 0.8]

## За кем следить: машина или игрок. Пусто - текущая камера.
@export var viewer: Node3D
## Радиус подробной карты, м.
@export_range(200.0, 1500.0, 10.0) var load_radius := 620.0
## Радиус, в котором построены столкновения, м.
@export_range(60.0, 400.0, 5.0) var collision_radius := 170.0
@export var collisions := true
## Насколько далеко видны подробные деревья, столбы, заборы, знаки и машины. 1 - обычно, меньше - быстрее.
@export_range(0.2, 2.0, 0.05) var detail := 1.0: set = set_detail
@export_flags_3d_physics var collision_layer := 1
@export_flags_3d_physics var collision_mask := 0
@export_group("Погода и время")
## 0 - день, 1 - ночь: окна, вывески, фонари.
@export_range(0.0, 1.0) var night := 0.0: set = set_night
@export_range(0.0, 1.0) var wetness := 0.0: set = set_wetness
@export_range(0.0, 3.0) var wind := 1.0: set = set_wind
## Сколько ближайших уличных фонарей по-настоящему освещают дорогу ночью. Под остальными рисуются световые пятна.
## В рендерерах Compatibility и Mobile работают только пятна: там на один объект приходится не больше 8 источников.
@export_range(0, 64) var lamp_lights := 18
@export_group("Редактор")
## Показывать карту прямо в редакторе вокруг его камеры.
@export var editor_preview := true

var _dir := ""
var _mats := {}
var _models := {}
var _index := {}            # все участки карты
var _chunks := {}           # Vector2i -> Node3D
var _loading := {}          # Vector2i -> путь
var _cols := {}             # Vector2i -> данные столкновений
var _bodies := {}           # Vector2i ячейки 125 м -> Array[StaticBody3D]
var _jobs := {}             # Vector2i ячейки -> {id, out}
var _phys_mats: Array[PhysicsMaterial] = []
var _focus: Array[Node3D] = []
var _far := {}
var _lamps: Array[SpotLight3D] = []
var _data: Resource
var _roads: Resource
var _heights := PackedByteArray()
var _grid := {}
var _timer := 0.0
var _lamp_timer := 0.0
var _many_lights := false


func _ready() -> void:
	_dir = (get_script() as Script).resource_path.get_base_dir().get_base_dir()
	for n in ["ground", "mark", "city", "water", "leaf", "sign", "impostor", "fence", "wire", "far", "pool"]:
		_mats[n] = load(_dir + "/materials/" + n + ".tres")
	_data = load(_dir + "/data/map.res")
	var c: Array = _data.get_meta("chunks")
	for i in range(0, c.size(), 2): _index[Vector2i(c[i], c[i + 1])] = true
	for f in FRICTION:
		var m := PhysicsMaterial.new()
		m.friction = f
		_phys_mats.append(m)
	if Engine.is_editor_hint() and not editor_preview:
		set_process(false)
		set_physics_process(false)
		return
	_load_far()
	set_night(night)
	set_wetness(wetness)
	set_wind(wind)
	_many_lights = RenderingServer.get_rendering_device() != null and ProjectSettings.get_setting_with_override("rendering/renderer/rendering_method") != "mobile"
	_mats.pool.set_shader_parameter("everywhere", 1.0)
	if Engine.is_editor_hint(): set_physics_process(false)


func _load_far() -> void:
	var s: PackedScene = load(_dir + "/far/far.scn")
	if s == null: return
	var root := s.instantiate()
	for m: MeshInstance3D in root.get_children():
		m.mesh.surface_set_material(0, _mats.far)
		if m.name.begins_with("f_"):
			var p := m.name.split("_")
			_far[Vector2i(int(p[1]), int(p[2]))] = m
	add_child(root, false, Node.INTERNAL_MODE_BACK)


# ------------------------------------------------------------------ подгрузка

## Точка, вокруг которой строится карта, в координатах карты.
func viewer_position() -> Vector3:
	if is_instance_valid(viewer): return to_local(viewer.global_position)
	var cam: Camera3D = null
	if Engine.is_editor_hint():
		if Engine.has_singleton("EditorInterface"): cam = Engine.get_singleton("EditorInterface").get_editor_viewport_3d(0).get_camera_3d()
	else: cam = get_viewport().get_camera_3d()
	return to_local(cam.global_position) if cam else Vector3.ZERO


static func _rect_distance(p: Vector3, c: Vector2i, size: float) -> float:
	var dx := maxf(maxf(c.x * size - p.x, p.x - (c.x + 1) * size), 0.0)
	var dz := maxf(maxf(c.y * size - p.z, p.z - (c.y + 1) * size), 0.0)
	return sqrt(dx * dx + dz * dz)


func _process(delta: float) -> void:
	_poll_loading()
	_timer -= delta
	if _timer <= 0.0:
		_timer = 0.2
		_update_chunks(viewer_position())
	if not Engine.is_editor_hint(): _update_lamps(delta)


func _update_chunks(p: Vector3) -> void:
	for c: Vector2i in _chunks.keys():
		if _rect_distance(p, c, CHUNK) > load_radius + 120.0: _drop(c)
	if _loading.size() >= 2: return
	var r := ceili(load_radius / CHUNK)
	var here := Vector2i(floori(p.x / CHUNK), floori(p.z / CHUNK))
	var want: Array[Vector2i] = []
	for x in range(here.x - r, here.x + r + 1):
		for y in range(here.y - r, here.y + r + 1):
			var c := Vector2i(x, y)
			if _index.has(c) and not _chunks.has(c) and not _loading.has(c) and _rect_distance(p, c, CHUNK) <= load_radius: want.append(c)
	want.sort_custom(func(a, b): return _rect_distance(p, a, CHUNK) + a.distance_squared_to(here) * 0.01 < _rect_distance(p, b, CHUNK) + b.distance_squared_to(here) * 0.01)
	for c in want.slice(0, 2 - _loading.size()):
		var path := _chunk_path(c)
		if DisplayServer.get_name() == "headless": _install(c, load(path))     # сервер без экрана: там загрузка в потоках небезопасна
		elif ResourceLoader.load_threaded_request(path) == OK: _loading[c] = path


func _chunk_path(c: Vector2i) -> String: return "%s/chunks/c_%d_%d.scn" % [_dir, c.x, c.y]


func _poll_loading() -> void:
	for c: Vector2i in _loading.keys():
		var st := ResourceLoader.load_threaded_get_status(_loading[c])
		if st == ResourceLoader.THREAD_LOAD_IN_PROGRESS: continue
		var path: String = _loading[c]
		_loading.erase(c)
		if st == ResourceLoader.THREAD_LOAD_LOADED: _install(c, ResourceLoader.load_threaded_get(path))
		else:
			push_warning("Карта: не загрузился участок " + path)
			_index.erase(c)
		return                                   # не больше одного участка за кадр


func _install(c: Vector2i, scene: PackedScene) -> void:
	if _chunks.has(c): return
	var n: Node3D = scene.instantiate()
	n.position = Vector3(c.x * CHUNK, 0.0, c.y * CHUNK)
	for m in n.get_children():
		if m is MeshInstance3D: _dress(m.mesh)
		elif m is MultiMeshInstance3D: m.multimesh.mesh = _model(m.get_meta("model"))
	if n.has_meta("col"): _cols[c] = n.get_meta("col")
	_add_pools(n, n.get_meta("lamps", PackedVector3Array()))
	_chunks[c] = n
	add_child(n, false, Node.INTERNAL_MODE_BACK)
	if detail != 1.0: _set_ranges(n)
	if _far.has(c): _far[c].visible = false
	chunk_ready.emit(c)


func set_detail(v: float) -> void:
	detail = v
	for n: Node3D in _chunks.values(): _set_ranges(n)


## Дальность считается до середины группы, поэтому меняется только та её часть, что больше размера самой группы.
## У дальних силуэтов сдвигается ближняя граница: там, где кончается подробная модель.
func _set_ranges(n: Node3D) -> void:
	for m in n.get_children():
		if not m is GeometryInstance3D or m.visibility_range_end <= 0.0: continue
		var silhouette: bool = m.visibility_range_begin > 0.0
		if not m.has_meta("range"): m.set_meta("range", m.visibility_range_begin if silhouette else m.visibility_range_end)
		var full: float = m.get_meta("range")
		var r := minf(m.get_aabb().size.length() / 2.0, full)
		if silhouette: m.visibility_range_begin = r + (full - r) * detail
		else: m.visibility_range_end = r + (full - r) * detail


## Пятна света на земле под фонарями: их видно издалека, когда настоящие источники ещё не включены.
func _add_pools(n: Node3D, lamps: PackedVector3Array) -> void:
	if lamps.is_empty(): return
	var q := PlaneMesh.new()
	q.size = Vector2(36.0, 36.0)
	q.material = _mats.pool
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = q
	mm.instance_count = lamps.size()
	for i in lamps.size():
		var p := lamps[i]
		var w := p + n.position
		var up := Vector3(_grid_height(w.x - 8.0, w.z) - _grid_height(w.x + 8.0, w.z), 16.0, _grid_height(w.x, w.z - 8.0) - _grid_height(w.x, w.z + 8.0)).normalized()
		var right := up.cross(Vector3.BACK).normalized()
		mm.set_instance_transform(i, Transform3D(Basis(right, up, right.cross(up)), Vector3(p.x, p.y - 8.75, p.z)))
	var m := MultiMeshInstance3D.new()
	m.name = "pools"
	m.multimesh = mm
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.visible = night > 0.01
	n.add_child(m)


func _drop(c: Vector2i) -> void:
	_chunks[c].queue_free()
	_chunks.erase(c)
	_cols.erase(c)
	if _far.has(c): _far[c].visible = true
	for k: Vector2i in _bodies.keys():
		if Vector2i(floori(k.x / 4.0), floori(k.y / 4.0)) == c: _free_cell(k)
	chunk_removed.emit(c)


func _dress(m: ArrayMesh) -> void:
	for i in m.get_surface_count(): m.surface_set_material(i, _mats[m.surface_get_name(i)])


func _model(file: String) -> ArrayMesh:
	if not _models.has(file):
		var m: ArrayMesh = load(_dir + "/models/" + file)
		_dress(m)
		_models[file] = m
	return _models[file]


## Загружает всё вокруг точки сразу, не дожидаясь фоновой подгрузки. Вызывайте перед переносом игрока.
func ensure_loaded(world_pos: Vector3, radius := 60.0) -> void:
	var p := to_local(world_pos)
	for x in range(floori((p.x - radius) / CHUNK), floori((p.x + radius) / CHUNK) + 1):
		for y in range(floori((p.z - radius) / CHUNK), floori((p.z + radius) / CHUNK) + 1):
			var c := Vector2i(x, y)
			if not _index.has(c) or _chunks.has(c): continue
			if _loading.has(c):
				_install(c, ResourceLoader.load_threaded_get(_loading[c]))
				_loading.erase(c)
			else: _install(c, load(_chunk_path(c)))
	if collisions:
		for k in _cells_around(p, radius): _build_now(k)


# ------------------------------------------------------------------ столкновения

## Дополнительный узел, вокруг которого тоже нужны столкновения (вторая машина, NPC).
func add_focus(n: Node3D) -> void:
	if not _focus.has(n): _focus.append(n)


func remove_focus(n: Node3D) -> void: _focus.erase(n)


func _cells_around(p: Vector3, r: float) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for x in range(floori((p.x - r) / CELL), floori((p.x + r) / CELL) + 1):
		for y in range(floori((p.z - r) / CELL), floori((p.z + r) / CELL) + 1):
			var k := Vector2i(x, y)
			if _rect_distance(p, k, CELL) <= r: out.append(k)
	return out


func _physics_process(_delta: float) -> void:
	if not collisions: return
	var pts: Array[Vector3] = [viewer_position()]
	for n in _focus:
		if is_instance_valid(n): pts.append(to_local(n.global_position))
	var need := {}
	for p in pts:
		for k in _cells_around(p, collision_radius):
			var d := _rect_distance(p, k, CELL)
			need[k] = minf(need.get(k, INF), d)
	for k: Vector2i in _bodies.keys():
		if need.has(k): continue
		var far := true
		for p in pts:
			if _rect_distance(p, k, CELL) < collision_radius + 60.0: far = false
		if far: _free_cell(k)
	# под самим наблюдателем столкновения обязаны быть всегда
	for k: Vector2i in need:
		if need[k] <= 4.0 and not _bodies.has(k):
			var c := Vector2i(floori(k.x / 4.0), floori(k.y / 4.0))
			if _index.has(c) and not _chunks.has(c): ensure_loaded(to_global(Vector3((k.x + 0.5) * CELL, 0.0, (k.y + 0.5) * CELL)), 1.0)
			_build_now(k)
	var built := false
	for k: Vector2i in _jobs.keys():
		var j: Dictionary = _jobs[k]
		if built or not WorkerThreadPool.is_task_completed(j.id): continue
		WorkerThreadPool.wait_for_task_completion(j.id)
		_jobs.erase(k)
		if not _bodies.has(k) and need.has(k): _make_bodies(k, j.out)
		built = true
	if _jobs.size() < 3:
		var list := need.keys().filter(func(k): return not _bodies.has(k) and not _jobs.has(k) and _source(k) != null)
		list.sort_custom(func(a, b): return need[a] < need[b])
		for k: Vector2i in list.slice(0, 3 - _jobs.size()):
			var out := {}
			var src: Variant = _source(k)
			_jobs[k] = {out = out, id = WorkerThreadPool.add_task(_decode.bind(src, posmod(k.y, 4) * 4 + posmod(k.x, 4), out))}


## Данные столкновений ячейки: участка карты или, за её пределами, сетка высот.
func _source(k: Vector2i) -> Variant:
	var c := Vector2i(floori(k.x / 4.0), floori(k.y / 4.0))
	if _index.has(c): return _cols.get(c)
	return {plain = k}


func _build_now(k: Vector2i) -> void:
	if _bodies.has(k): return
	var src: Variant = _source(k)
	if src == null: return
	var out := {}
	_decode(src, posmod(k.y, 4) * 4 + posmod(k.x, 4), out)
	_make_bodies(k, out)


## Разворачивает упакованные данные в треугольники; работает в фоновом потоке.
func _decode(d: Dictionary, k: int, out: Dictionary) -> void:
	if d.has("plain"):
		out[4] = _plain_faces(d.plain)
		return
	var v: PackedByteArray = d.v
	var y0: float = d.y0
	var ys: float = d.ys
	var cell: Dictionary = d.t[k]
	for type: int in cell:
		var idx: PackedByteArray = cell[type]
		var n := idx.size() / 2
		var f := PackedVector3Array()
		f.resize(n)
		for i in n:
			var o := idx.decode_u16(i * 2) * 6
			f[i] = Vector3(v.decode_u16(o) * 0.01 - 75.0, y0 + v.decode_u16(o + 2) * ys, v.decode_u16(o + 4) * 0.01 - 75.0)
		out[type] = f
	var s: PackedVector3Array = out.get(5, PackedVector3Array())
	if d.has("w"):
		var w: PackedByteArray = d.w[k]
		for o in range(0, w.size(), 12):
			var a := Vector3(w.decode_u16(o) * 0.02 - 400.0, y0 + w.decode_u16(o + 8) * ys, w.decode_u16(o + 2) * 0.02 - 400.0)
			var b := Vector3(w.decode_u16(o + 4) * 0.02 - 400.0, a.y, w.decode_u16(o + 6) * 0.02 - 400.0)
			_wall(s, a, b, y0 + w.decode_u16(o + 10) * ys)
	if d.has("p"):
		var q: PackedByteArray = d.p[k]
		for o in range(0, q.size(), 10):
			var c := Vector3(q.decode_u16(o) * 0.02 - 400.0, y0 + q.decode_u16(o + 4) * ys - 0.3, q.decode_u16(o + 2) * 0.02 - 400.0)
			var r := q.decode_u16(o + 6) * 0.01
			var top := c.y + 0.3 + q.decode_u16(o + 8) * 0.01
			var e := [c + Vector3(-r, 0, r), c + Vector3(r, 0, r), c + Vector3(r, 0, -r), c + Vector3(-r, 0, -r)]
			for i in 4: _wall(s, e[i], e[(i + 1) % 4], top)
	if s.size(): out[5] = s


static func _wall(s: PackedVector3Array, a: Vector3, b: Vector3, top: float) -> void:
	var a1 := Vector3(a.x, top, a.z)
	var b1 := Vector3(b.x, top, b.z)
	s.append(a); s.append(a1); s.append(b1)
	s.append(a); s.append(b1); s.append(b)


func _plain_faces(k: Vector2i) -> PackedVector3Array:
	var f := PackedVector3Array()
	var o := Vector3(floori(k.x / 4.0) * CHUNK, 0.0, floori(k.y / 4.0) * CHUNK)
	var s := CELL / 5.0
	for i in 5:
		for j in 5:
			var p := [Vector2(k.x * CELL + i * s, k.y * CELL + j * s), Vector2(k.x * CELL + (i + 1) * s, k.y * CELL + j * s), Vector2(k.x * CELL + (i + 1) * s, k.y * CELL + (j + 1) * s), Vector2(k.x * CELL + i * s, k.y * CELL + (j + 1) * s)]
			var q := p.map(func(e): return Vector3(e.x, _grid_height(e.x, e.y), e.y) - o)
			for t in [0, 1, 2, 0, 2, 3]: f.append(q[t])
	return f


func _make_bodies(k: Vector2i, faces: Dictionary) -> void:
	var list: Array[StaticBody3D] = []
	var o := Vector3(floori(k.x / 4.0) * CHUNK, 0.0, floori(k.y / 4.0) * CHUNK)
	for type: int in faces:
		if faces[type].is_empty(): continue
		var sh := ConcavePolygonShape3D.new()
		sh.backface_collision = type == 5
		sh.set_faces(faces[type])
		var cs := CollisionShape3D.new()
		cs.shape = sh
		var b := StaticBody3D.new()
		b.name = "%s_%d_%d" % [SURFACES[type], k.x, k.y]
		b.position = o
		b.collision_layer = collision_layer
		b.collision_mask = collision_mask
		b.physics_material_override = _phys_mats[type]
		b.set_meta("surface", SURFACES[type])
		b.add_to_group(&"map_ground" if type < 5 else &"map_solid")
		b.add_child(cs)
		add_child(b, false, Node.INTERNAL_MODE_BACK)
		list.append(b)
	_bodies[k] = list


func _free_cell(k: Vector2i) -> void:
	for b in _bodies[k]: b.queue_free()
	_bodies.erase(k)


# ------------------------------------------------------------------ погода, ночь, фонари

func set_night(v: float) -> void:
	night = v
	for n in ["city", "sign", "far", "pool"]:
		if _mats.has(n): _mats[n].set_shader_parameter("night", v)
	for c: Node3D in _chunks.values():
		if c.has_node("pools"): c.get_node("pools").visible = v > 0.01


func set_wetness(v: float) -> void:
	wetness = v
	for n in ["city", "ground", "mark"]:
		if _mats.has(n): _mats[n].set_shader_parameter("wetness", v)


func set_wind(v: float) -> void:
	wind = v
	if _mats.has("leaf"): _mats.leaf.set_shader_parameter("wind", v)


func _update_lamps(delta: float) -> void:
	_lamp_timer -= delta
	if _lamp_timer > 0.0: return
	_lamp_timer = 0.25
	var on := night > 0.25 and lamp_lights > 0 and _many_lights
	_mats.pool.set_shader_parameter("everywhere", 0.0 if on else 1.0)
	if not on and _lamps.is_empty(): return
	var p := viewer_position()
	var best := []
	if on:
		for c: Vector2i in _chunks:
			if _rect_distance(p, c, CHUNK) > 170.0: continue
			var o := Vector3(c.x * CHUNK, 0, c.y * CHUNK)
			for l: Vector3 in _chunks[c].get_meta("lamps", PackedVector3Array()):
				var d := (l + o).distance_squared_to(p)
				if d < 170.0 * 170.0: best.append([d, l + o])
		best.sort_custom(func(a, b): return a[0] < b[0])
		best = best.slice(0, lamp_lights)
	while _lamps.size() < best.size():
		var s := SpotLight3D.new()
		s.light_color = Color(1.0, 0.80, 0.54)
		s.spot_range = 30.0
		s.spot_angle = 73.0
		s.spot_angle_attenuation = 0.7
		s.spot_attenuation = 0.6
		s.light_specular = 0.3
		s.rotation_degrees.x = -90.0
		add_child(s, false, Node.INTERNAL_MODE_BACK)
		_lamps.append(s)
	for i in _lamps.size():
		_lamps[i].visible = i < best.size()
		if i < best.size():
			_lamps[i].position = best[i][1]
			_lamps[i].light_energy = 9.0 * night * clampf(2.0 - sqrt(best[i][0]) / 85.0, 0.0, 1.0)


# ------------------------------------------------------------------ справочные функции

func _grid_height(x: float, z: float) -> float:
	if _heights.is_empty(): _heights = _data.get_meta("heights")
	var st: float = _data.get_meta("step")
	var cols: int = _data.get_meta("cols")
	var rows: int = _data.get_meta("rows")
	var u := clampf((x - float(_data.get_meta("x0"))) / st, 0.0, cols - 1.001)
	var v := clampf((z - float(_data.get_meta("z0"))) / st, 0.0, rows - 1.001)
	var i := int(v)
	var j := int(u)
	var at := func(r: int, c: int) -> float: return _heights.decode_u16((r * cols + c) * 2)
	var h := lerpf(lerpf(at.call(i, j), at.call(i, j + 1), u - j), lerpf(at.call(i + 1, j), at.call(i + 1, j + 1), u - j), v - i)
	return lerpf(_data.get_meta("low"), _data.get_meta("high"), h / 65535.0)


## Высота земли в точке. Рядом с наблюдателем точная (лучом), дальше - по сетке 10 м.
func get_height(world_pos: Vector3) -> float:
	var p := to_local(world_pos)
	var hit := ground_hit(world_pos)
	return hit.position.y if hit else to_global(Vector3(p.x, _grid_height(p.x, p.z), p.z)).y


## Луч сверху вниз: словарь intersect_ray или пустой, если столкновения здесь ещё не построены.
func ground_hit(world_pos: Vector3) -> Dictionary:
	if not is_inside_tree(): return {}
	var p := to_local(world_pos)
	var y := _grid_height(p.x, p.z)
	var q := PhysicsRayQueryParameters3D.create(to_global(Vector3(p.x, y + 60.0, p.z)), to_global(Vector3(p.x, y - 30.0, p.z)), collision_layer)
	var skip: Array[RID] = []
	for i in 8:                                  # пропускаем крыши и стены, нужна земля
		q.exclude = skip
		var hit := get_world_3d().direct_space_state.intersect_ray(q)
		if hit.is_empty(): return {}
		if hit.collider is Node and hit.collider.is_in_group(&"map_ground"): return hit
		skip.append(hit.rid)
	return {}


## Покрытие под точкой: asphalt, gravel, dirt, pavement, grass.
func get_surface(world_pos: Vector3) -> StringName:
	var hit := ground_hit(world_pos)
	return hit.collider.get_meta("surface", &"") if hit else &""


func _road_table() -> void:
	if _roads: return
	_roads = load(_dir + "/data/roads.res")
	var pts: PackedVector3Array = _roads.get_meta("points")
	var e: PackedInt32Array = _roads.get_meta("edges")
	var st: int = _roads.get_meta("stride")
	for i in range(0, e.size(), st):
		for k in range(e[i + 2], e[i + 2] + e[i + 3] - 1):
			var a := pts[k]
			var b := pts[k + 1]
			for x in range(floori(minf(a.x, b.x) / 50.0), floori(maxf(a.x, b.x) / 50.0) + 1):
				for z in range(floori(minf(a.z, b.z) / 50.0), floori(maxf(a.z, b.z) / 50.0) + 1):
					var c := Vector2i(x, z)
					if not _grid.has(c): _grid[c] = PackedInt32Array()
					_grid[c].append(i)
					_grid[c].append(k)


## Ближайшая дорога: {name, class, speed_limit, oneway, width, distance, point, direction, edge} или пустой словарь.
func street_at(world_pos: Vector3, max_distance := 25.0) -> Dictionary:
	_road_table()
	var p := to_local(world_pos)
	var q := Vector2(p.x, p.z)
	var pts: PackedVector3Array = _roads.get_meta("points")
	var e: PackedInt32Array = _roads.get_meta("edges")
	var best := max_distance
	var out := {}
	var c := Vector2i(floori(p.x / 50.0), floori(p.z / 50.0))
	for x in range(c.x - 1, c.x + 2):
		for z in range(c.y - 1, c.y + 2):
			var l: PackedInt32Array = _grid.get(Vector2i(x, z), PackedInt32Array())
			for i in range(0, l.size(), 2):
				var a := pts[l[i + 1]]
				var b := pts[l[i + 1] + 1]
				var h := Geometry2D.get_closest_point_to_segment(q, Vector2(a.x, a.z), Vector2(b.x, b.z))
				var d := maxf(h.distance_to(q) - e[l[i] + 10] * 0.005, 0.0) + h.distance_to(q) * 0.01
				if d < best:
					best = d
					out = {edge = l[i], point = to_global(Vector3(h.x, a.y, h.y)), direction = (global_basis * (b - a)).normalized(), distance = h.distance_to(q)}
	if out:
		var i: int = out.edge
		out.name = _roads.get_meta("names")[e[i + 4]]
		out["class"] = _roads.get_meta("classes")[e[i + 5]]
		out.speed_limit = e[i + 6]
		out.oneway = e[i + 7] == 1
		out.width = e[i + 10] * 0.01
	return out


## Готовые точки старта на дорогах: [{name, street, transform}].
func places() -> Array:
	return _data.get_meta("places").map(func(p): return {name = p.name, street = p.street, transform = global_transform * Transform3D(Basis(Vector3.UP, p.yaw), p.position)})


## Широта и долгота (WGS84) -> точка карты на земле.
func geo_to_world(lat: float, lon: float) -> Vector3:
	var f := deg_to_rad(lat)
	var dl := deg_to_rad(lon - float(_data.get_meta("lon0")))
	const A := 6378137.0
	const E2 := 0.00669437999014
	var n := A / sqrt(1.0 - E2 * sin(f) * sin(f))
	var t := tan(f) * tan(f)
	var h := E2 / (1.0 - E2) * cos(f) * cos(f)
	var g := dl * cos(f)
	var x := n * (g + (1.0 - t + h) * g * g * g / 6.0)
	var y := _meridian(f) - _meridian(deg_to_rad(_data.get_meta("lat0"))) + n * tan(f) * (g * g / 2.0 + (5.0 - t + 9.0 * h) * pow(g, 4) / 24.0)
	return to_global(Vector3(x, _grid_height(x, -y), -y))


## Точка карты -> {lat, lon}, WGS84. Словарь, а не Vector2: тому не хватает точности, ошибка дошла бы до полуметра.
func world_to_geo(world_pos: Vector3) -> Dictionary:
	var p := to_local(world_pos)
	var lat: float = _data.get_meta("lat0")
	var lon: float = _data.get_meta("lon0")
	for i in 6:                                  # обращаем прямую формулу поправками
		var q := to_local(geo_to_world(lat, lon))
		lat += (q.z - p.z) / 111290.0
		lon += (p.x - q.x) / (111320.0 * cos(deg_to_rad(lat)))
	return {lat = lat, lon = lon}


static func _meridian(f: float) -> float:
	const A := 6378137.0
	const E := 0.00669437999014
	return A * ((1.0 - E / 4.0 - 3.0 * E * E / 64.0 - 5.0 * E * E * E / 256.0) * f - (3.0 * E / 8.0 + 3.0 * E * E / 32.0 + 45.0 * E * E * E / 1024.0) * sin(2.0 * f) + (15.0 * E * E / 256.0 + 45.0 * E * E * E / 1024.0) * sin(4.0 * f) - (35.0 * E * E * E / 3072.0) * sin(6.0 * f))


func loaded_chunks() -> Array: return _chunks.keys()
func is_busy() -> bool: return not _loading.is_empty() or not _jobs.is_empty()


func _exit_tree() -> void:
	for k in _jobs: WorkerThreadPool.wait_for_task_completion(_jobs[k].id)
	_jobs.clear()
