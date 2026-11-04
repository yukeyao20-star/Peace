"""Blender -> glTF 管线验证：生成一个带手绘感木纹贴图的木桶并导出 .glb。

用法（headless）：
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
      --python tools/blender/make_test_barrel.py

产物：project/assets/models/barrel_test.glb（贴图打包在 glb 内）
"""
import bpy
import bmesh
import math
import os
import random

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "project", "assets", "models", "barrel_test.glb")

# ---------- 清空场景 ----------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# ---------- 程序化木纹贴图（512x512，竖向木板 + 纹理 + 板缝） ----------
S = 512
rng = random.Random(7)
pixels = [0.0] * (S * S * 4)
planks = 6
for y in range(S):
    for x in range(S):
        u = x / (S - 1)
        v = y / (S - 1)
        # 木板分区与板缝
        pl = int(u * planks)
        seam = abs((u * planks) % 1.0 - 0.5) > 0.465
        # 木纹：低频弯曲 + 高频细纹
        warp = math.sin(v * 9.0 + pl * 1.7) * 0.08
        grain = math.sin((u + warp) * 90.0 + pl * 13.0) * 0.5 + 0.5
        fine = math.sin((u * 2.0 + v * 0.35) * 210.0 + pl * 7.0) * 0.5 + 0.5
        n = rng.random() * 0.05
        base = 0.42 + 0.10 * grain + 0.05 * fine + n
        r = base * 1.55
        g = base * 0.95
        b = base * 0.52
        if seam:
            r, g, b = r * 0.45, g * 0.45, b * 0.45
        # 少量划痕与结疤
        if (x * 7 + y * 13) % 997 < 2:
            r, g, b = r * 0.7, g * 0.7, b * 0.7
        i = (y * S + x) * 4
        pixels[i] = min(r, 1.0)
        pixels[i + 1] = min(g, 1.0)
        pixels[i + 2] = min(b, 1.0)
        pixels[i + 3] = 1.0

img = bpy.data.images.new("BarrelWood", width=S, height=S, alpha=False)
# 颜色空间必须在写像素之前设置：之后改会重新生成图像、把像素清空
img.colorspace_settings.name = 'sRGB'
img.pixels.foreach_set(pixels)
img.update()
# 生成图像必须先落盘再 pack，否则 glTF 里打包进去的是一张空图
_tex_out = os.path.join(ROOT, "tools", "blender", "out")
os.makedirs(_tex_out, exist_ok=True)
img.filepath_raw = os.path.join(_tex_out, "barrel_wood.png")
img.file_format = 'PNG'
img.save()
img.pack()
print("TEXTURE", img.filepath_raw, os.path.getsize(img.filepath_raw))

# ---------- 木桶主体 ----------
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.36, depth=0.86, end_fill_type='NGON', location=(0, 0, 0.43))
barrel = bpy.context.active_object
barrel.name = "Barrel"

# 鼓腹：按高度做正弦缩放
me = barrel.data
bm = bmesh.new()
bm.from_mesh(me)
for v in bm.verts:
    t = (v.co.z + 0.43) / 0.86
    bulge = 1.0 + 0.10 * math.sin(math.pi * t)
    v.co.x *= bulge
    v.co.y *= bulge
bm.to_mesh(me)
bm.free()

# 倒角（圆润边缘）
mod = barrel.modifiers.new("Bevel", 'BEVEL')
mod.width = 0.012
mod.segments = 2
bpy.ops.object.modifier_apply(modifier=mod.name)

# UV
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.2, island_margin=0.03)
bpy.ops.object.mode_set(mode='OBJECT')

# 木纹材质
mat = bpy.data.materials.new("BarrelWoodMat")
mat.use_nodes = True
mat.use_backface_culling = True
nt = mat.node_tree
bsdf = nt.nodes.get("Principled BSDF")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
tex.interpolation = 'Linear'
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.78
barrel.data.materials.append(mat)

# ---------- 三道铁箍 ----------
hoops = []
for z in (0.14, 0.43, 0.72):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.375, minor_radius=0.018,
                                     major_segments=32, minor_segments=6,
                                     location=(0, 0, z))
    h = bpy.context.active_object
    h.name = "Hoop"
    hoops.append(h)

bpy.ops.object.select_all(action='DESELECT')
for h in hoops:
    h.select_set(True)
bpy.context.view_layer.objects.active = hoops[0]
bpy.ops.object.join()
hoop = bpy.context.active_object
hoop.name = "Hoops"

imetal = bpy.data.materials.new("IronMat")
imetal.use_nodes = True
imetal.use_backface_culling = True
mb = imetal.node_tree.nodes.get("Principled BSDF")
mb.inputs["Base Color"].default_value = (0.20, 0.21, 0.23, 1.0)
mb.inputs["Metallic"].default_value = 0.85
mb.inputs["Roughness"].default_value = 0.42
hoop.data.materials.append(imetal)

# ---------- 合并为一个对象（两个材质槽） ----------
bpy.ops.object.select_all(action='DESELECT')
barrel.select_set(True)
hoop.select_set(True)
bpy.context.view_layer.objects.active = barrel
bpy.ops.object.join()
barrel = bpy.context.active_object
barrel.name = "Barrel"
barrel.location = (0, 0, 0)

# 导出前把原点放在桶底
bpy.ops.object.mode_set(mode='OBJECT')
barrel.select_set(True)
bpy.context.view_layer.objects.active = barrel
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# 顶点整体下移，让桶底位于 z=0
for v in barrel.data.vertices:
    v.co.z -= 0.0  # 桶底本来就是 0（圆柱从 0 到 0.86）

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=OUT,
    export_format='GLB',
    use_selection=True,
    export_apply=True,
    export_yup=True,
)
print("EXPORTED", OUT)
