extends SceneTree
# Renders every tree model from two sides into textures for the distant billboards.
const SPECIES := ["birch", "poplar", "maple", "apple", "pine", "spruce", "shrub"]
var vps := []
var n := 0

func _initialize() -> void:
	var leaf: Material = load("res://novokuznetsk/materials/leaf.tres").duplicate()
	leaf.set_shader_parameter("wind", 0.0)
	for i in SPECIES.size():
		var mesh: ArrayMesh = load("res://novokuznetsk/models/%s.res" % SPECIES[i])
		var h: float = mesh.get_meta("height")
		var s: float = max(h, 2.0 * float(mesh.get_meta("radius"))) * 1.06
		for k in 2:
			var vp := SubViewport.new()
			vp.size = Vector2i(1024, 1024)
			vp.transparent_bg = true
			vp.own_world_3d = true
			vp.debug_draw = Viewport.DEBUG_DRAW_UNSHADED
			vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
			root.add_child(vp)
			var mi := MeshInstance3D.new()
			mi.mesh = mesh
			mi.material_override = leaf
			mi.rotation.y = k * PI / 2
			vp.add_child(mi)
			var c := Camera3D.new()
			c.projection = Camera3D.PROJECTION_ORTHOGONAL
			c.size = s
			c.position = Vector3(0, s / 2.0, 40)
			c.far = 100
			vp.add_child(c)
			c.make_current()
			vps.append(vp)

func _process(_d: float) -> bool:
	n += 1
	if n < 5: return false
	for i in vps.size(): vps[i].get_texture().get_image().save_png(OS.get_cmdline_user_args()[0] + "/imp_%d.png" % i)
	return true
