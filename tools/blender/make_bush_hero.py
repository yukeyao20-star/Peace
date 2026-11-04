"""Blender -> glTF：一丛叶片分明的灌木（可带浆果）。

用法：
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
      --python tools/blender/make_bush_hero.py
产物：project/assets/models/bush_hero.glb
"""
import bpy
import math
import os
import random
import mathutils

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX = os.path.join(ROOT, "project", "assets", "textures")
OUT = os.path.join(ROOT, "project", "assets", "models", "bush_hero.glb")

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def load_img(name):
    img = bpy.data.images.load(os.path.join(TEX, name), check_existing=True)
    img.pack()
    return img

leaf_img = load_img("leaves.png")

def mat_leaf(name, tint):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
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

m_leaf = mat_leaf("Leaves", (1.0, 1.0, 1.0))
m_leaf_dark = mat_leaf("LeavesDark", (0.78, 0.86, 0.72))

m_berry = bpy.data.materials.new("Berries")
m_berry.use_nodes = True
_bb = m_berry.node_tree.nodes.get("Principled BSDF")
_bb.inputs["Base Color"].default_value = (0.78, 0.12, 0.15, 1)
_bb.inputs["Roughness"].default_value = 0.55

m_bark = bpy.data.materials.new("Bark")
m_bark.use_nodes = True
_bk = m_bark.node_tree.nodes.get("Principled BSDF")
_bk.inputs["Base Color"].default_value = (0.28, 0.20, 0.13, 1)
_bk.inputs["Roughness"].default_value = 0.9

rng = random.Random(88123)

LEAF_TPL = [
    (0.0, 0.082, 0.0),
    (0.040, 0.012, 0.0),
    (0.0, -0.050, 0.0),
    (-0.040, 0.012, 0.0),
    (0.0, 0.012, 0.011),
]
LEAF_FACES = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]

clusters = [
    (0.0, 0.0, 0.72, 0.88, 0.52, 0.88),
    (0.62, 0.15, 0.62, 0.60, 0.42, 0.60),
    (-0.58, -0.22, 0.64, 0.60, 0.42, 0.60),
    (0.10, -0.60, 0.55, 0.55, 0.38, 0.55),
    (0.05, 0.62, 0.60, 0.55, 0.38, 0.55),
    (0.00, 0.00, 1.05, 0.50, 0.36, 0.50),
]

N = 2200
verts, faces, mat_idx, tints = [], [], [], []
for i in range(N):
    cx, cy, cz, rx, ry, rz = clusters[i % len(clusters)]
    while True:
        ux, uy, uz = rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)
        if ux * ux + uy * uy + uz * uz <= 1.0:
            break
    rr = rng.uniform(0.35, 1.0)
    pos = mathutils.Vector((cx + ux * rx * rr, cy + uy * ry * rr, cz + uz * rz * rr))
    rot = mathutils.Euler((rng.uniform(0, 6.283), rng.uniform(0, 6.283), rng.uniform(0, 6.283)))
    scale = rng.uniform(0.75, 1.10)
    m = mathutils.Matrix.Translation(pos) @ rot.to_matrix().to_4x4() @ mathutils.Matrix.Scale(scale, 4)
    base = len(verts)
    for (vx, vy, vz) in LEAF_TPL:
        co = m @ mathutils.Vector((vx, vy, vz))
        verts.append((co.x, co.y, co.z))
    dark = (i % 4) == 0
    for f in LEAF_FACES:
        faces.append(tuple(base + k for k in f))
        mat_idx.append(1 if dark else 0)
    tints.append(rng.uniform(0.80, 1.20))

mesh = bpy.data.meshes.new("BushLeaves")
mesh.from_pydata(verts, [], faces)
mesh.validate()
col = mesh.color_attributes.new(name="Color", type='FLOAT_COLOR', domain='CORNER')
for p_i in range(len(mesh.polygons)):
    leaf_id = p_i // len(LEAF_FACES)
    v = tints[leaf_id]
    c = (v * 0.98, v, v * 0.92, 1.0)
    for li in mesh.polygons[p_i].loop_indices:
        col.data[li].color = c

leaves = bpy.data.objects.new("BushLeaves", mesh)
bpy.context.collection.objects.link(leaves)
leaves.data.materials.append(m_leaf)
leaves.data.materials.append(m_leaf_dark)
for poly, idx in zip(mesh.polygons, mat_idx):
    poly.material_index = idx

# 几根短枝
for i, (x, y, ang, ln) in enumerate([(0.0, 0.0, 0.25, 0.55), (0.12, 0.05, -0.35, 0.5), (-0.1, 0.08, 0.5, 0.48)]):
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.045, depth=ln,
                                        location=(x, y, ln * 0.5))
    o = bpy.context.active_object
    o.name = "Stem"
    o.rotation_euler = (ang * 0.4, ang * 0.5, 0)
    o.data.materials.append(m_bark)

# 浆果
for i in range(46):
    cx, cy, cz, rx, ry, rz = clusters[i % len(clusters)]
    th = rng.uniform(0, 6.283)
    ph = rng.uniform(0.2, 1.4)
    px = cx + math.cos(th) * math.sin(ph) * rx * 0.95
    py = cy + math.sin(th) * math.sin(ph) * ry * 0.95
    pz = cz + math.cos(ph) * rz * 0.95
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.032, location=(px, py, pz))
    o = bpy.context.active_object
    o.name = "Berry"
    o.data.materials.append(m_berry)

bpy.ops.object.select_all(action='DESELECT')
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = leaves
bpy.ops.object.join()
bush = bpy.context.active_object
bush.name = "BushHero"

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB',
                          use_selection=True, export_apply=True, export_yup=True,
                          export_vertex_color='ACTIVE')
print("EXPORTED", OUT)
