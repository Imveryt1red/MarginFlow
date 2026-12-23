extends VehicleBody3D
## Простая машина для проверки карты. Перед - ось -Z. Стрелки или WASD, пробел - ручник.

const WHEELBASE := 2.44

@export var engine_power := 62000.0      # Вт
@export var max_force := 5200.0
@export var top_speed := 158.0           # км/ч
@export var max_steer := 0.56
@export var controls := true

## Для автопилота и проверок: газ и руль снаружи, пока controls выключено.
var throttle := 0.0
var steer_input := 0.0
var brake_input := 0.0
var surface: StringName = &""
var _wheels: Array[VehicleWheel3D] = []
var _grip := {}


func _ready() -> void:
	var paint: Material = load("res://novokuznetsk/materials/city.tres")
	for m in find_children("*", "MeshInstance3D", true, false): m.set_surface_override_material(0, paint)
	for w in get_children():
		if w is VehicleWheel3D:
			_wheels.append(w)
			_grip[w] = w.wheel_friction_slip


func speed_kmh() -> float: return linear_velocity.length() * 3.6
func forward_speed() -> float: return -global_transform.basis.z.dot(linear_velocity)


func _physics_process(delta: float) -> void:
	if controls: _read_input()
	var v := forward_speed()
	var a := absf(v)
	# мощность постоянна, поэтому тяга падает со скоростью
	var force := minf(max_force, engine_power / maxf(a, 3.0)) * clampf((top_speed / 3.6 - a) / 6.0, 0.0, 1.0)
	var back := 0.0
	var push := throttle
	if brake_input > 0.0:
		if v > 0.8: back = brake_input
		else: push = -brake_input * 0.45
	elif throttle > 0.0 and v < -0.8:
		back = throttle
		push = 0.0
	engine_force = -push * force
	brake = back * 28.0
	if absf(push) < 0.01 and back == 0.0: brake = 0.6 + a * 0.02
	# на скорости руль поворачивается ровно настолько, насколько держат шины
	var lim := minf(max_steer, atan(WHEELBASE * 10.5 / maxf(a * a, 1.0)))
	steering = move_toward(steering, steer_input * lim, delta * (1.6 if absf(steer_input) > 0.01 else 2.6))
	apply_central_force(-linear_velocity * linear_velocity.length() * 0.42)       # воздух
	# сцепление зависит от покрытия под колёсами
	surface = &""
	for w in _wheels:
		var k := 1.0
		var b := w.get_contact_body()
		if b and b.has_meta("surface"):
			surface = b.get_meta("surface")
			k = {&"asphalt": 1.0, &"pavement": 0.95, &"gravel": 0.70, &"dirt": 0.62, &"grass": 0.55}.get(surface, 0.9)
		var hand := controls and Input.is_physical_key_pressed(KEY_SPACE)
		w.wheel_friction_slip = _grip[w] * k * (0.45 if hand and not w.use_as_steering else 1.0)
		if hand and not w.use_as_steering: w.brake = 30.0


func _read_input() -> void:
	var key := func(a: Key, b: Key) -> float: return 1.0 if Input.is_physical_key_pressed(a) or Input.is_physical_key_pressed(b) else 0.0
	throttle = maxf(key.call(KEY_W, KEY_UP), Input.get_joy_axis(0, JOY_AXIS_TRIGGER_RIGHT))
	brake_input = maxf(key.call(KEY_S, KEY_DOWN), Input.get_joy_axis(0, JOY_AXIS_TRIGGER_LEFT))
	var j := Input.get_joy_axis(0, JOY_AXIS_LEFT_X)
	steer_input = key.call(KEY_A, KEY_LEFT) - key.call(KEY_D, KEY_RIGHT) - (j if absf(j) > 0.12 else 0.0)


## Ставит машину в точку и гасит движение.
func place(t: Transform3D) -> void:
	linear_velocity = Vector3.ZERO
	angular_velocity = Vector3.ZERO
	global_transform = Transform3D(t.basis.orthonormalized(), t.origin + Vector3.UP * 0.45)
	force_update_transform()                     # иначе перенос из обработчика клавиш затрёт ближайший шаг физики
	reset_physics_interpolation()
