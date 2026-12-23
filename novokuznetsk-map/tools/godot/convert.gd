extends SceneTree
# Turns the packs written by the Python pipeline into ordinary Godot scenes.
# godot --headless --path . --script tools/godot/convert.gd -- <pack dir> <out dir res://...> <part> <parts>

# Chunk scenes hold no references to other files, so the folder can live anywhere in a project.
func surface(mesh: ArrayMesh, d: Dictionary, name: String) -> void:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = d.v
	a[Mesh.ARRAY_INDEX] = d.i
	var flags := 0
	if d.has("n"):
		a[Mesh.ARRAY_NORMAL] = d.n
	if d.has("t"):
		a[Mesh.ARRAY_TANGENT] = d.t
		flags |= Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES
	if d.has("c"):
		var n: int = d.v.size()
		var src: PackedByteArray = d.c
		var col := PackedColorArray()
		col.resize(n)
		for i in n:
			col[i] = Color8(src[i * 4], src[i * 4 + 1], src[i * 4 + 2], src[i * 4 + 3])
		a[Mesh.ARRAY_COLOR] = col
	if d.has("u"):
		a[Mesh.ARRAY_TEX_UV] = d.u
	if d.has("w"):
		a[Mesh.ARRAY_TEX_UV2] = d.w
	if d.has("k"):
		a[Mesh.ARRAY_CUSTOM0] = d.k
		flags |= Mesh.ARRAY_CUSTOM_R_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, flags)
	mesh.surface_set_name(mesh.get_surface_count() - 1, d.get("m", name))   # the map script finds the material by this name

func build_mesh(d: Dictionary) -> ArrayMesh:
	var m := ArrayMesh.new()
	for k in d:
		surface(m, d[k], k)
	return m

func add(root: Node, n: Node, name: String) -> Node:
	n.name = name
	root.add_child(n)
	n.owner = root
	return n

func chunk(p: Dictionary) -> PackedScene:
	var root := Node3D.new()
	root.name = p.name
	for g in p.meshes:                       # {name, surfaces, near, far, shadow}
		var mi := MeshInstance3D.new()
		mi.mesh = build_mesh(g.surfaces)
		if g.has("pos"): mi.position = g.pos
		if g.get("far", 0.0) > 0.0:
			mi.visibility_range_end = g.far
			mi.visibility_range_end_margin = minf(g.far * 0.08, 15.0)
		if g.get("near", 0.0) > 0.0:
			mi.visibility_range_begin = g.near
			mi.visibility_range_begin_margin = g.near * 0.08
		if not g.get("shadow", true): mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add(root, mi, g.name)
	for g in p.get("multi", []):             # {name, model, buffer, count, color, far, near, shadow, aabb}
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = g.get("color", false)
		mm.use_custom_data = g.get("custom", false)
		mm.instance_count = g.count
		mm.buffer = g.buffer
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.set_meta("model", g.model)          # likewise the mesh, by the file name in models/
		if g.has("pos"): mi.position = g.pos
		if g.get("far", 0.0) > 0.0:
			mi.visibility_range_end = g.far
		if g.get("near", 0.0) > 0.0:
			mi.visibility_range_begin = g.near
		if g.has("aabb"): mi.custom_aabb = AABB(Vector3(g.aabb[0], g.aabb[1], g.aabb[2]), Vector3(g.aabb[3], g.aabb[4], g.aabb[5]))
		if not g.get("shadow", true): mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add(root, mi, g.name)
	for k in p.get("meta", {}):
		root.set_meta(k, p.meta[k])
	var s := PackedScene.new()
	var e := s.pack(root)
	if e != OK: printerr("pack failed ", p.name, " ", e)
	root.free()
	return s

func _init() -> void:
	var a := OS.get_cmdline_user_args()
	# <pack dir> <out dir> <part> <parts>; the result is an ordinary scene, mesh or table per pack
	var dir := a[0]
	var out := a[1]
	var part := int(a[2])
	var parts := int(a[3])
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out))
	var files := Array(DirAccess.get_files_at(dir)).filter(func(f): return f.ends_with(".pack"))
	files.sort()
	var t := Time.get_ticks_msec()
	var done := 0
	for i in files.size():
		if i % parts != part: continue
		var p: Dictionary = bytes_to_var(FileAccess.get_file_as_bytes(dir + "/" + files[i]))
		var e := OK
		if p.has("surfaces"):                 # a single model
			var m := build_mesh(p.surfaces)
			for k in ["height", "radius"]:
				if p.has(k): m.set_meta(k, p[k])
			e = ResourceSaver.save(m, out + "/" + files[i].get_basename() + ".res", ResourceSaver.FLAG_COMPRESS)
		elif p.has("data"):                   # plain data: a Resource whose metadata holds the tables
			var r := Resource.new()
			for k in p.data: r.set_meta(k, p.data[k])
			e = ResourceSaver.save(r, out + "/" + files[i].get_basename() + ".res", ResourceSaver.FLAG_COMPRESS)
		else:
			e = ResourceSaver.save(chunk(p), out + "/" + files[i].get_basename() + ".scn", ResourceSaver.FLAG_COMPRESS)
		if e != OK: printerr("save failed ", files[i], " ", e)
		done += 1
	print("converted ", done, " in ", Time.get_ticks_msec() - t, " ms")
	quit()
