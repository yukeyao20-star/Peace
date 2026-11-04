"""Blender -> glTF：一棵带树皮/树叶贴图的低模主景树。

用法：
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
      --python tools/blender/make_tree_hero.py
产物：project/assets/models/tree_hero.glb
"""
import bpy
import bmesh
import math
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX = os.path.join(ROOT, "project", "assets", "textures")
OUT = os.path.join(ROOT, "project", "assets", "models", "tree_hero.glb")

# 清掉默认场景
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# ---------- 贴图 ----------
def load_img(name):
    img = bpy.data.images.load(os.path.join(TEX, name), check_existing=True)
    img.pack()
    return img

bark_img = load_img("bark.png")
bark_n = load_img("bark_normal.png")
leaf_img = load_img("leaves.png")

# ---------- 材质 ----------
def mat_bark():
    m = bpy.data.materials.new("Bark")
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bark_img
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    ntx = nt.nodes.new("ShaderNodeTexImage"); ntx.image = bark_n
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.0
    nt.links.new(ntx.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.9
    return m

def mat_leaf(name, tint):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = leaf_img
    mul = nt.nodes.new("ShaderNodeMixRGB"); mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1.0
    mul.inputs[2].default_value = (*tint, 1.0)
    nt.links.new(tx.outputs["Color"], mul.inputs[1])
    nt.links.new(mul.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92
    return m

m_bark = mat_bark()
m_leaf = mat_leaf("Leaves", (1.0, 1.0, 1.0))
m_canopy = bpy.data.materials.new("CanopyInner")
m_canopy.use_nodes = True
m_canopy.use_backface_culling = False
_cb = m_canopy.node_tree.nodes.get("Principled BSDF")
_cb.inputs["Base Color"].default_value = (0.10, 0.20, 0.09, 1)
_cb.inputs["Roughness"].default_value = 0.95
m_leaf_dark = mat_leaf("LeavesDark", (0.78, 0.86, 0.72))

# ---------- 树干（锥形 + 轻微弯曲） ----------
bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.30, radius2=0.12, depth=3.4,
                                location=(0, 0, 1.7))
trunk = bpy.context.active_object
trunk.name = "Trunk"
# 弯曲：按高度做小幅 X 偏移
for v in trunk.data.vertices:
    t = (v.co.z + 1.7) / 3.4
    v.co.x += 0.18 * t * t
trunk.data.materials.append(m_bark)

# ---------- 主枝 ----------
def add_branch(x0, y0, z0, dx, dy, dz, length, r0, r1):
    mx, my, mz = x0 + dx * length * 0.5, y0 + dy * length * 0.5, z0 + dz * length * 0.5
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=r0, radius2=r1, depth=length,
                                    location=(mx, my, mz))
    o = bpy.context.active_object
    # 让锥体沿方向 (dx,dy,dz) 对齐（默认沿 Z）
    import mathutils
    d = mathutils.Vector((dx, dy, dz)).normalized()
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    o.data.materials.append(m_bark)
    return o

add_branch(0.1, 0.0, 2.1, 0.75, 0.2, 0.65, 1.25, 0.07, 0.035)
add_branch(0.15, 0.0, 2.5, -0.55, -0.55, 0.62, 1.15, 0.065, 0.032)
add_branch(0.18, 0.0, 2.8, -0.15, 0.75, 0.62, 1.0, 0.06, 0.03)
add_branch(0.1, 0.0, 3.0, 0.35, -0.35, 0.87, 0.9, 0.05, 0.025)

# ---------- 树冠：一片片独立叶片（真实几何，不用透明贴图） ----------
import random
import mathutils

rng = random.Random(20261104)

# 叶片模板（局部 XY 平面，Z 方向微微起拱）
LEAF_TPL = [
    (0.0, 0.082, 0.0),    # 叶尖
    (0.040, 0.012, 0.0),  # 右缘
    (0.0, -0.050, 0.0),   # 叶柄
    (-0.040, 0.012, 0.0), # 左缘
    (0.0, 0.012, 0.011),  # 中脊抬起
]
LEAF_FACES = [
    (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4),
]

leaf_verts = []
leaf_faces = []
leaf_mat_idx = []

# 七八个叶簇中心，叶片撒在椭球里；两档绿色随机分布
clusters = [
    (0.0, 0.0, 4.05, 1.15, 0.85, 1.15),
    (0.95, 0.35, 3.75, 0.85, 0.70, 0.85),
    (-0.90, -0.45, 3.85, 0.85, 0.70, 0.85),
    (0.20, -1.00, 3.65, 0.80, 0.65, 0.80),
    (0.25, 1.00, 3.70, 0.80, 0.65, 0.80),
    (0.15, 0.00, 4.85, 0.80, 0.65, 0.80),
    (-0.60, 0.75, 4.30, 0.70, 0.60, 0.70),
    (0.70, -0.55, 4.35, 0.70, 0.60, 0.70),
]

LEAVES_PER_TREE = 4500
for i in range(LEAVES_PER_TREE):
    cx, cy, cz, rx, ry, rz = clusters[i % len(clusters)]
    # 椭球内随机点（偏外层：r 的 0.55~1.0）
    while True:
        ux, uy, uz = rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)
        if ux * ux + uy * uy + uz * uz <= 1.0:
            break
    rr = rng.uniform(0.35, 1.0)
    pos = mathutils.Vector((cx + ux * rx * rr, cy + uy * ry * rr, cz + uz * rz * rr))
    rot = mathutils.Euler((rng.uniform(0, 6.283), rng.uniform(0, 6.283), rng.uniform(0, 6.283)))
    scale = rng.uniform(0.95, 1.50)
    m = mathutils.Matrix.Translation(pos) @ rot.to_matrix().to_4x4() @ mathutils.Matrix.Scale(scale, 4)
    base = len(leaf_verts)
    for (vx, vy, vz) in LEAF_TPL:
        co = m @ mathutils.Vector((vx, vy, vz))
        leaf_verts.append((co.x, co.y, co.z))
    dark = (i % 5) < 2
    for f in LEAF_FACES:
        leaf_faces.append(tuple(base + k for k in f))
        leaf_mat_idx.append(1 if dark else 0)

lm = bpy.data.meshes.new("LeavesMesh")
lm.from_pydata(leaf_verts, [], leaf_faces)
lm.validate()
# 每片叶子给一个顶点色，微风下明暗有层次（glTF 导出为 COLOR_0）
col = lm.color_attributes.new(name="Color", type='FLOAT_COLOR', domain='CORNER')
tint = []
for i in range(LEAVES_PER_TREE):
    v = rng.uniform(0.78, 1.18)
    tint.append((v * rng.uniform(0.94, 1.04), v, v * rng.uniform(0.90, 1.02), 1.0))
for poly_i in range(len(lm.polygons)):
    leaf_id = poly_i // len(LEAF_FACES)
    t = tint[leaf_id]
    for li in lm.polygons[poly_i].loop_indices:
        col.data[li].color = t
leaves = bpy.data.objects.new("Leaves", lm)
bpy.context.collection.objects.link(leaves)
leaves.data.materials.append(m_leaf)
leaves.data.materials.append(m_leaf_dark)
for poly, idx in zip(lm.polygons, leaf_mat_idx):
    poly.material_index = idx
# 叶片两面都可见
m_leaf.use_backface_culling = False
m_leaf_dark.use_backface_culling = False

# ---------- 合并导出 ----------
bpy.ops.object.select_all(action='DESELECT')
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = trunk
bpy.ops.object.join()
tree = bpy.context.active_object
tree.name = "TreeHero"

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB',
                          use_selection=True, export_apply=True, export_yup=True,
                          export_vertex_color='ACTIVE')
print("EXPORTED", OUT)
