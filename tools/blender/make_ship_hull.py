"""Blender -> glTF：Peace 号船体原型（带手绘感木板贴图）。

坐标约定（与 C++ 里的船体一致）：
  Godot: +Z 船头，原点在船体参考点（龙骨附近），y 向上。
  Blender: Z 向上；导出 glTF 时 Blender -Y 会变成 Godot +Z，所以船头朝 -Y。

用法：
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
      --python tools/blender/make_ship_hull.py
产物：project/assets/models/ship_hull_test.glb
"""
import bpy
import bmesh
import math
import os
import random

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "project", "assets", "models", "ship_hull_test.glb")
TEX_DIR = os.path.join(ROOT, "tools", "blender", "out")

# ---------------- 木板贴图 ----------------
def make_wood_image(name, n_planks=9, base=(0.48, 0.33, 0.19), seed=11):
    S = 512
    rng = random.Random(seed)
    paints = []
    for _ in range(n_planks):
        k = 0.86 + rng.random() * 0.22
        paints.append((base[0] * k, base[1] * k, base[2] * k))
    knots = [(rng.random(), rng.random(), rng.uniform(0.006, 0.013)) for _ in range(16)]
    pixels = [0.0] * (S * S * 4)
    band_h = S / n_planks
    for y in range(S):
        band = min(int(y / band_h), n_planks - 1)
        local = y - band * band_h
        seam = local < 2.0 or local > band_h - 2.0
        pc = paints[band]
        v = y / (S - 1)
        for x in range(S):
            u = x / (S - 1)
            warp = math.sin(v * 40.0 + band * 1.3) * 0.03
            grain = math.sin((u * 7.0 + warp) * 60.0 + band * 9.0) * 0.5 + 0.5
            fine = math.sin((u * 20.0 + v * 4.0) * 160.0 + band * 3.0) * 0.5 + 0.5
            f = 0.80 + 0.20 * grain + 0.06 * fine
            r, g, b = pc[0] * f, pc[1] * f, pc[2] * f
            # 结疤
            for kx, ky, kr in knots:
                d = math.hypot(u - kx, v - ky)
                if d < kr:
                    q = 1.0 - d / kr
                    r *= 1.0 - 0.55 * q
                    g *= 1.0 - 0.60 * q
                    b *= 1.0 - 0.65 * q
            if seam:
                r, g, b = r * 0.42, g * 0.42, b * 0.42
            i = (y * S + x) * 4
            pixels[i] = min(r, 1.0)
            pixels[i + 1] = min(g, 1.0)
            pixels[i + 2] = min(b, 1.0)
            pixels[i + 3] = 1.0
    img = bpy.data.images.new(name, width=S, height=S, alpha=False)
    img.colorspace_settings.name = 'sRGB'  # 必须在写像素前设置
    img.pixels.foreach_set(pixels)
    img.update()
    os.makedirs(TEX_DIR, exist_ok=True)
    img.filepath_raw = os.path.join(TEX_DIR, name + ".png")
    img.file_format = 'PNG'
    img.save()
    img.pack()
    return img

# ---------- 清空场景（factory-startup 自带默认方块） ----------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

wood_img = make_wood_image("ship_planks")

# ---------------- 材质 ----------------
def mat_wood(name, img, tint=(1, 1, 1), rough=0.78):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = 'Linear'
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1.0
    mul.inputs[2].default_value = (*tint, 1.0)
    nt.links.new(tex.outputs["Color"], mul.inputs[1])
    nt.links.new(mul.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    return m

mat_hull = mat_wood("HullPlanks", wood_img, (1.0, 1.0, 1.0), 0.82)
mat_deck = mat_wood("DeckPlanks", wood_img, (1.16, 1.06, 0.92), 0.78)
mat_deck.use_backface_culling = False
mat_trim = mat_wood("Trim", wood_img, (0.72, 0.58, 0.44), 0.7)
mat_trim.use_backface_culling = False

# 舱室刷成奶白漆面，和深色船壳拉开层次
mat_paint = bpy.data.materials.new("CabinPaint")
mat_paint.use_nodes = True
mat_paint.use_backface_culling = True
_pb = mat_paint.node_tree.nodes.get("Principled BSDF")
_pb.inputs["Base Color"].default_value = (0.86, 0.80, 0.66, 1)
_pb.inputs["Roughness"].default_value = 0.62

mat_dark = bpy.data.materials.new("DarkWood")
mat_dark.use_nodes = True
mat_dark.use_backface_culling = True
_db = mat_dark.node_tree.nodes.get("Principled BSDF")
_db.inputs["Base Color"].default_value = (0.16, 0.10, 0.06, 1)
_db.inputs["Roughness"].default_value = 0.7

mat_glass = bpy.data.materials.new("Window")
mat_glass.use_nodes = True
mat_glass.use_backface_culling = True
_gb = mat_glass.node_tree.nodes.get("Principled BSDF")
_gb.inputs["Base Color"].default_value = (0.45, 0.66, 0.72, 1)
_gb.inputs["Roughness"].default_value = 0.25
_gb.inputs["Metallic"].default_value = 0.1

mat_iron = bpy.data.materials.new("Iron")
mat_iron.use_nodes = True
mat_iron.use_backface_culling = True
_ib = mat_iron.node_tree.nodes.get("Principled BSDF")
_ib.inputs["Base Color"].default_value = (0.32, 0.30, 0.26, 1)
_ib.inputs["Metallic"].default_value = 0.7
_ib.inputs["Roughness"].default_value = 0.45

# ---------------- 阶段收集表 ----------------
parts = {1: [], 2: [], 3: [], 4: [], 6: []}

# ---------------- 船体截面（Godot 坐标） ----------------
SEC = [
    (-3.70, 0.70, 2.00), (-3.15, 1.10, 2.00), (-2.10, 1.22, 2.01),
    (0.00, 1.25, 2.03), (1.60, 1.17, 2.09), (2.60, 0.90, 2.15),
    (3.30, 0.42, 2.21), (3.72, 0.05, 2.26),
]

def prof(hw, top, j):
    if j == 0: return hw, top
    if j == 1: return hw * 0.97, 1.30
    if j == 2: return hw * 0.80, 0.90
    if j == 3: return hw * 0.38, 0.62
    return 0.0, 0.50

def g2b(x, y, z):
    """Godot(x,y,z) -> Blender(x, -z, y)"""
    return (x, -z, y)

# 顶点 + 面
verts = []
faces = []
for (z, hw, top) in SEC:
    for side in (1, -1):
        for j in range(5):
            x, y = prof(hw, top, j)
            verts.append(g2b(side * x, y, z))

def idx(i, side, j):
    return i * 10 + (0 if side == 1 else 5) + j

for i in range(len(SEC) - 1):
    for side in (0, 1):  # 0 = +X, 1 = -X
        for j in range(4):
            a = idx(i, side, j); b = idx(i + 1, side, j)
            c = idx(i + 1, side, j + 1); d = idx(i, side, j + 1)
            faces.append((a, b, c, d))

# 船尾封板
ring = [idx(0, 0, j) for j in range(5)] + [idx(0, 1, j) for j in range(4, -1, -1)]
# 用 n-gon 封尾
faces.append(tuple(ring))

mesh = bpy.data.meshes.new("HullMesh")
mesh.from_pydata(verts, [], faces)
mesh.validate()
obj = bpy.data.objects.new("Hull", mesh)
bpy.context.collection.objects.link(obj)
obj.data.materials.append(mat_hull)
parts[2].append(obj)

# 法线朝外 + 倒角
bm = bmesh.new(); bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(mesh); bm.free()

mod = obj.modifiers.new("Bevel", 'BEVEL')
mod.width = 0.018
mod.segments = 2
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.modifier_apply(modifier=mod.name)

# UV：u 沿船长（Godot z），v 沿截面轮廓（按高度粗算）
uv = obj.data.uv_layers.new(name="UVMap")
for poly in mesh.polygons:
    for li in poly.loop_indices:
        v = mesh.vertices[mesh.loops[li].vertex_index].co
        gz = -v.y  # Blender y = -godot z
        u = (gz + 3.72) / 7.44
        vv = (v.z - 0.45) / 1.9
        uv.data[li].uv = (u * 2.4, vv)

# ---------------- 甲板 ----------------
deck_verts = []
deck_faces = []
for (z, hw, top) in SEC:
    for side in (1, -1):
        deck_verts.append(g2b(side * (hw - 0.05), 1.97, z))
for i in range(len(SEC) - 1):
    a = i * 2; b = (i + 1) * 2; c = (i + 1) * 2 + 1; d = i * 2 + 1
    deck_faces.append((a, b, c, d))
dm = bpy.data.meshes.new("DeckMesh")
dm.from_pydata(deck_verts, [], deck_faces)
dm.validate()
deck = bpy.data.objects.new("Deck", dm)
bpy.context.collection.objects.link(deck)
deck.data.materials.append(mat_deck)
parts[3].append(deck)
uvd = deck.data.uv_layers.new(name="UVMap")
for poly in dm.polygons:
    for li in poly.loop_indices:
        v = dm.vertices[dm.loops[li].vertex_index].co
        uv.data  # noqa
        uvd.data[li].uv = ((-v.y + 3.72) / 7.44 * 2.4, (v.x + 1.25) / 2.5)

# ---------------- 舷墙扶手 ----------------
def add_box(name, size, loc, mat, rot=(0, 0, 0)):
    """size 用 Godot 轴 (x 宽, y 高, z 长)；这里直接建网格，避开 Blender 操作符的缩放轴序坑。"""
    me = bpy.data.meshes.new(name + "Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[2]
        v.co.z *= size[1]
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.location = g2b(*loc)
    o.rotation_euler = (rot[0], -rot[2], rot[1])
    o.data.materials.append(mat)
    return o

# 舷沿压条：沿截面顶部两侧
cap_verts = []
cap_faces = []
for (z, hw, top) in SEC:
    cap_verts.append(g2b(hw, top, z))
    cap_verts.append(g2b(hw - 0.12, top - 0.03, z))
    cap_verts.append(g2b(-hw + 0.12, top - 0.03, z))
    cap_verts.append(g2b(-hw, top, z))
for i in range(len(SEC) - 1):
    for k in range(3):
        a = i * 4 + k; b = (i + 1) * 4 + k; c = (i + 1) * 4 + k + 1; d = i * 4 + k + 1
        cap_faces.append((a, b, c, d))
cm = bpy.data.meshes.new("CapMesh")
cm.from_pydata(cap_verts, [], cap_faces)
cm.validate()
cap = bpy.data.objects.new("Gunwale", cm)
bpy.context.collection.objects.link(cap)
cap.data.materials.append(mat_trim)
parts[2].append(cap)

# ---------------- 舷墙立柱 + 扶手 ----------------
for side in (1, -1):
    for (z, hw, top) in SEC:
        parts[2].append(add_box("RailingPost", (0.07, 0.46, 0.07),
                (side * (hw - 0.05), top + 0.23, z), mat_trim))
    for i in range(len(SEC) - 1):
        z0, hw0, t0 = SEC[i]
        z1, hw1, t1 = SEC[i + 1]
        x0 = side * (hw0 - 0.05)
        x1 = side * (hw1 - 0.05)
        yaw = math.atan2(x1 - x0, z1 - z0)
        length = math.hypot(x1 - x0, z1 - z0)
        parts[2].append(add_box("Railing", (0.05, 0.05, length),
                ((x0 + x1) / 2, (t0 + t1) / 2 + 0.44, (z0 + z1) / 2),
                mat_trim, (0.0, yaw, 0.0)))

# 船首斜桅
parts[2].append(add_box("Bowsprit", (0.07, 0.07, 1.5), (0, 2.4, 4.0), mat_trim, (0.42, 0.0, 0.0)))

# ---------------- 舱室 ----------------
cabin = add_box("Cabin", (1.70, 0.95, 1.90), (0, 2.44, -1.45), mat_paint)
parts[3].append(cabin)
roof = add_box("CabinRoof", (1.94, 0.12, 2.14), (0, 2.96, -1.45), mat_dark)
parts[3].append(roof)
door = add_box("CabinDoor", (0.56, 0.66, 0.06), (0, 2.28, -0.47), mat_dark)
parts[3].append(door)
win1 = add_box("CabinWinL", (0.34, 0.28, 0.05), (-0.48, 2.60, -2.42), mat_glass)
parts[3].append(win1)
win2 = add_box("CabinWinR", (0.34, 0.28, 0.05), (0.48, 2.60, -2.42), mat_glass)
parts[3].append(win2)

# ---------------- 桅杆 / 横桁 ----------------
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.10, depth=5.2, location=g2b(0, 4.55, 0.70))
mast = bpy.context.active_object
mast.name = "Mast"
mast.scale = (0.9, 0.9, 1.0)
bpy.ops.object.transform_apply(scale=True)
mast.data.materials.append(mat_trim)
parts[4].append(mast)

yard = add_box("Yard", (3.7, 0.12, 0.12), (0, 6.55, 0.70), mat_trim)
parts[4].append(yard)

# ---------------- 舵轮 ----------------
bpy.ops.mesh.primitive_torus_add(major_radius=0.34, minor_radius=0.05, major_segments=16,
                                 minor_segments=6, location=g2b(0, 2.95, -2.80),
                                 rotation=(math.radians(90), 0, 0))
wheel = bpy.context.active_object
wheel.name = "Wheel"
wheel.data.materials.append(mat_iron)
parts[6].append(wheel)
for a in (0, 45, 90, 135):
    ang = math.radians(a)
    bpy.ops.mesh.primitive_cube_add(size=1, location=g2b(0, 2.95, -2.80))
    s = bpy.context.active_object
    s.name = "Spoke"
    s.scale = (0.34, 0.035, 0.035)
    s.rotation_euler = (0, ang, 0)
    bpy.ops.object.transform_apply(rotation=True, scale=True)
    s.data.materials.append(mat_trim)
    parts[6].append(s)


# ---------------- 阶段 1：龙骨与肋材 ----------------
parts[1].append(add_box("Keel", (0.34, 0.40, 7.2), (0, 0.55, 0), mat_trim))
parts[1].append(add_box("StemPost", (0.36, 1.50, 0.36), (0, 1.10, 3.35), mat_trim))
parts[1].append(add_box("SternPost", (0.36, 1.10, 0.30), (0, 1.00, -3.40), mat_trim))
for i in range(7):
    parts[1].append(add_box("Rib%d" % i, (1.60, 0.20, 0.22), (0, 1.05, -2.7 + 0.9 * i), mat_trim))

# ---------------- 按阶段分组 & 导出 ----------------
# ---------------- 细节零件 ----------------
def add_rod(name, p0, p1, radius, mat):
    import mathutils as mu
    a = mu.Vector(g2b(*p0)); b = mu.Vector(g2b(*p1))
    d = b - a
    ln = d.length
    mid = (a + b) * 0.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=radius, depth=ln, location=mid)
    o = bpy.context.active_object
    o.name = name
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    o.data.materials.append(mat)
    return o

# 阶段 2：船尾上沿压条、船首柱头
parts[2].append(add_box("TransomTrim", (1.5, 0.10, 0.12), (0, 2.0, -3.66), mat_trim))
parts[2].append(add_box("StemCap", (0.22, 0.22, 0.22), (0, 2.32, 3.68), mat_trim))

# 阶段 3：台阶、烟囱、门把
parts[3].append(add_box("DoorStep", (0.74, 0.12, 0.38), (0, 2.02, -0.22), mat_dark))
parts[3].append(add_box("Chimney", (0.22, 0.52, 0.22), (0.48, 3.28, -1.95), mat_dark))
parts[3].append(add_box("ChimneyCap", (0.30, 0.08, 0.30), (0.48, 3.56, -1.95), mat_trim))
bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.032,
                                     location=g2b(0.20, 2.28, -0.44))
_handle = bpy.context.active_object
_handle.name = "DoorHandle"
_handle.data.materials.append(mat_iron)
parts[3].append(_handle)

# 阶段 4：桅箍、绳索、缆绳盘
for zz in (4.15, 5.55):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.115, minor_radius=0.018,
                                     major_segments=12, minor_segments=5,
                                     location=g2b(0, zz, 0.70))
    _band = bpy.context.active_object
    _band.name = "MastBand"
    _band.data.materials.append(mat_iron)
    parts[4].append(_band)
# 只保留帆面背后的两根后支索：前排绳索会横穿 Peace 字样
for sx in (-1.85, 1.85):
    parts[4].append(add_rod("RopeB", (sx, 6.55, 0.70), (0.0, 2.30, -3.45), 0.014, mat_dark))
bpy.ops.mesh.primitive_torus_add(major_radius=0.20, minor_radius=0.045,
                                 major_segments=14, minor_segments=6,
                                 location=g2b(0.55, 2.04, 0.55))
_coil = bpy.context.active_object
_coil.name = "RopeCoil"
_coil.data.materials.append(mat_dark)
parts[4].append(_coil)

# 阶段 6：轮毂、尾舵、舵柄、船灯、船名牌
bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.075, depth=0.09,
                                    location=g2b(0, 2.95, -2.80),
                                    rotation=(math.radians(90), 0, 0))
_hub = bpy.context.active_object
_hub.name = "WheelHub"
_hub.data.materials.append(mat_iron)
parts[6].append(_hub)
parts[6].append(add_box("Rudder", (0.10, 1.30, 0.52), (0, 0.95, -3.62), mat_trim))
parts[6].append(add_box("Tiller", (0.08, 0.08, 1.05), (0, 2.28, -3.15), mat_trim, (0.45, 0.0, 0.0)))

mat_lamp = bpy.data.materials.new("Lantern")
mat_lamp.use_nodes = True
_lb = mat_lamp.node_tree.nodes.get("Principled BSDF")
_lb.inputs["Base Color"].default_value = (1.0, 0.82, 0.5, 1)
_lb.inputs["Emission Color"].default_value = (1.0, 0.72, 0.35, 1)
_lb.inputs["Emission Strength"].default_value = 2.2
parts[6].append(add_box("Lantern", (0.18, 0.24, 0.18), (0, 2.32, -3.52), mat_lamp))
parts[6].append(add_box("LanternCap", (0.24, 0.06, 0.24), (0, 2.47, -3.52), mat_dark))
parts[6].append(add_box("NamePlate", (0.92, 0.30, 0.05), (0, 1.62, -3.70), mat_dark))

# ---------------- 按阶段合并 & 导出 ----------------
def join_group(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o

os.makedirs(os.path.dirname(OUT), exist_ok=True)
for stage_no in (1, 2, 3, 4, 6):
    mesh_obj = join_group(parts[stage_no], "Stage%dMesh" % stage_no)
    bpy.ops.object.select_all(action='DESELECT')
    mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_obj
    out_path = os.path.join(os.path.dirname(OUT), "ship_stage%d.glb" % stage_no)
    bpy.ops.export_scene.gltf(filepath=out_path, export_format='GLB',
                              use_selection=True, export_apply=True, export_yup=True)
    print("EXPORTED", out_path)
