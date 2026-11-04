extends Node
## 给所有使用 water.gdshader 的材质补上水面法线贴图。
##
## 水面材质由 TerrainBuilder 在 C++ 里创建，着色器里新增的 ripple_normal
## uniform 默认未绑定（采样到白图，法线会被整体掰歪）。下次编译 C++ 时应把
## 这一步移进 TerrainBuilder；在那之前由这个 autoload 在运行时补齐。

const TEX_PATH := "res://assets/textures/water_normal.png"
const TEX2_PATH := "res://assets/textures/water_normal2.png"

var _tex: Texture2D = null
var _tex2: Texture2D = null
var _bound := false

func _ready() -> void:
	_tex = load(TEX_PATH)
	_tex2 = load(TEX2_PATH)
	_bind_loop()

func _bind_loop() -> void:
	# Terrain 的材质在它 READY 时才建好；多等几帧，之后保持少量重试覆盖晚建的水面
	for i in range(180):
		var n := _bind_all(get_tree().root)
		if n > 0:
			_bound = true
		if _bound and i > 30:
			return
		await get_tree().process_frame

func _bind_all(node: Node) -> int:
	var found := 0
	if node is MeshInstance3D:
		var m: Mesh = (node as MeshInstance3D).mesh
		if m != null:
			for s in range(m.get_surface_count()):
				var mat = m.surface_get_material(s)
				if mat is ShaderMaterial and _is_water(mat):
					var sm := mat as ShaderMaterial
					if sm.get_shader_parameter("ripple_normal") == null:
						sm.set_shader_parameter("ripple_normal", _tex)
						sm.set_shader_parameter("ripple_normal2", _tex2)
						found += 1
	for c in node.get_children():
		found += _bind_all(c)
	return found

func _is_water(mat: ShaderMaterial) -> bool:
	var sh: Shader = mat.shader
	return sh != null and sh.resource_path.ends_with("water.gdshader")
