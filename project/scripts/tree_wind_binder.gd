extends Node
## 给树/灌木的叶片换上海风着色器（模型来自 Blender 的 glb）。
## 树干表面不动，只替换材质名含 "Leaves" 的 surface；场景里的实例只需在
## world.tscn 中实例化 glb，不需要额外脚本。

const SHADER_PATH := "res://assets/leaf_wind.gdshader"
const MODELS := ["tree_hero.glb", "bush_hero.glb"]

var _shader: Shader = null
var _cache := {}

func _ready() -> void:
	_shader = load(SHADER_PATH)
	_bind_loop()

func _bind_loop() -> void:
	for i in range(120):
		var n := _bind_all(get_tree().root)
		if n > 0:
			return
		await get_tree().process_frame

func _bind_all(node: Node) -> int:
	var count := 0
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		var mesh: Mesh = mi.mesh
		if mesh != null and _is_wind_model(mesh):
			for s in range(mesh.get_surface_count()):
				var mat := mesh.surface_get_material(s)
				if mat == null:
					continue
				var mname: String = mat.resource_name
				if mname.begins_with("Leaves"):
					mi.set_surface_override_material(s, _leaf_material(mname))
					count += 1
	for c in node.get_children():
		count += _bind_all(c)
	return count

func _is_wind_model(mesh: Mesh) -> bool:
	var path := mesh.resource_path
	for m in MODELS:
		if path.contains(m):
			return true
	return false

func _leaf_material(name: String) -> ShaderMaterial:
	var key := "dark" if name.contains("Dark") else "light"
	if _cache.has(key):
		return _cache[key]
	var sm := ShaderMaterial.new()
	sm.shader = _shader
	sm.set_shader_parameter("leaf_color", Color(0.17, 0.31, 0.12) if key == "dark" else Color(0.30, 0.48, 0.19))
	sm.set_shader_parameter("wind_strength", 0.075)
	sm.set_shader_parameter("height_norm", 5.0)
	_cache[key] = sm
	return sm
