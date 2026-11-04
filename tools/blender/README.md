# Blender → Godot 资产管线

这个目录用来放 **Blender 建模 + 贴图** 的源脚本与导出物。游戏本身不再只靠 C++ 拼盒子：
Godot 原生支持 glTF 2.0，Blender 里做好模型/材质/贴图后导出 `.glb`，丢进 `project/assets/models/` 就能用。

## 已验证的流程

```bash
# 1) 用 Blender 无头跑一个建模脚本（示例：木桶，带程序化木纹贴图）
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
    --python tools/blender/make_test_barrel.py

# 2) 让 Godot 重新导入资源
godot --headless --editor --quit --path project

# 3) 运行时加载（GDScript 或 C++ 都一样）
var scene = load("res://assets/models/barrel_test.glb").instantiate()
add_child(scene)
```

产物：
- `project/assets/models/barrel_test.glb` —— 模型 + 材质 + 贴图全部打包在一个文件里
- Godot 导入时会自动把贴图抽成 `project/assets/models/barrel_test_BarrelWood.png`

## 约定

- **单位与朝向**：Blender 里 1 m = 1 单位；导出 glTF（Y 轴向上）后，Godot 里模型脚底放在 y=0。
- **原点**：物件原点放在底面中心，方便按地形高度摆位。
- **贴图**：尽量用手绘/程序化贴图 + 简单 PBR（albedo + roughness），单张 512–1024 足够；
  glb 里打包，避免额外文件。
- **命名**：`<类别>_<名字>.glb`，例如 `prop_barrel.glb`、`ship_hull.glb`。
- **风格**：低多边形 + 暖色、少高光；和现有卡通着色（`toon.gdshader`）保持同一套配色。

## 注意

- Blender 里生成图像贴图时，**颜色空间要在写像素之前设置**（`img.colorspace_settings.name`），
  之后再改会重新生成图像、把像素清空——这是踩过的坑，脚本里已按正确顺序写。
- 贴图生成后先 `img.save()` 落盘，再 `img.pack()`；否则 glTF 里打包进去的可能是空图。
- 新增/修改 `.glb` 后必须跑一次 Godot 编辑器导入（上面的第 2 步），游戏才能加载。


## 已接入的模型

| 脚本 | 产物 | 用途 |
| --- | --- | --- |
| `make_test_barrel.py` | `barrel_test.glb` | 管线验证 + 河滩营地摆件 |
| `make_ship_hull.py` | `ship_stage1..6.glb` | 主船按装配阶段拆成 5 个 glb（Stage5 的帆仍由 C++ 生成） |
| `make_tree_hero.py` | `tree_hero.glb` | 主景树：2400 片独立叶片 + 树皮贴图 |
| `make_bush_hero.py` | `bush_hero.glb` | 主景灌木：2200 片叶片 + 浆果 |

贴图由 `tools/textures/make_surface_textures.py` / `make_water_normal.py` 生成，
不放 2K/4K 大图，整套 new 资产约 5MB。

## 风与运行时材质

树/灌木的叶片材质在导入后是 StandardMaterial3D，无法做顶点风摆。
`project/scripts/tree_wind_binder.gd`（autoload）会在运行时把材质名以
`Leaves` 开头的 surface 换成 `assets/leaf_wind.gdshader` 的材质；树干和浆果保持原样。
同理 `water_normal_binder.gd` 给 C++ 创建的水面材质补上法线贴图。

> 下一次编译 C++ 时，建议把这两步挪进 TerrainBuilder / 材质创建处，
> autoload 只作为过渡。


## 主船的阶段拆分

`make_ship_hull.py` 会把零件分到 6 个装配阶段，导出 `ship_stage1/2/3/4/6.glb`
（阶段 5 是帆与帆索，仍由 C++ 生成以保留布面 shader 与 Peace 文字）：

| 阶段 | 内容 |
| --- | --- |
| 1 | 龙骨、船首/船尾柱、9 根肋材 |
| 2 | 弧面船壳、舷沿压条、板缝、船首斜桅、舷墙立柱与扶手 |
| 3 | 甲板、舱室、屋顶、门窗、台阶、烟囱 |
| 4 | 桅杆、横桁、桅箍、后支索、缆绳盘 |
| 6 | 舵轮与轮毂、舵柄、尾舵、船灯、船名牌 |

C++ 侧 `ShipQuest::build_ship()` 按 `ship_stageN.glb` 加载，安装进度到了就把对应
节点设为可见；存档只存“已安装数量”，读档后按同一套阈值恢复。
