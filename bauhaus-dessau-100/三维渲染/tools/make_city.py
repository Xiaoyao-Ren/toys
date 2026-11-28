"""生成开场和结尾用的“今天的常见楼”：一圈白色方盒子，每层一条玻璃带。示意，不对应德绍真实街区。

  blender -b --factory-startup --python tools/make_city.py
输出 assets/city_boxes.glb（glTF 坐标，米，Y 向上，与校舍模型同一原点）。
随机数固定种子，每次生成结果相同。每栋楼是一个物体（名字 city__box_###），方便逐栋下沉、升起。
材质名用 plaster_ext 和 glass，shot.py 会换成和校舍相同的白模材质。
"""
import random
from pathlib import Path

import bpy

PKG = Path(__file__).resolve().parent.parent
OUT = PKG / "assets" / "city_boxes.glb"
random.seed(1926)

# glTF 平面坐标 (x, z)。校舍在 X -48…49、Z -38…37；留出校舍和场地道路。
KEEP_OUT = (-58, 58, -48, 47)  # x0, x1, z0, z1
ROADS = [(-23, -9, -999, 999), (-999, 999, 43, 58)]  # 南北向道路、东西向道路（延长到画面外）
EXTENT = 215
GAP = 9
FLOOR_H = 3.3


def overlaps(a, b, gap=0):
    return not (a[1] + gap <= b[0] or b[1] + gap <= a[0] or a[3] + gap <= b[2] or b[3] + gap <= a[2])


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
mat_wall = bpy.data.materials.new("plaster_ext")
mat_glass = bpy.data.materials.new("glass")


def cuboid(x0, x1, y0, y1, z0, z1):
    """glTF 坐标的长方体，返回 Blender 坐标的顶点和面。"""
    vs = []
    for y in (y0, y1):
        for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)):
            vs.append((x, -z, y))
    fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return vs, fs


placed = []
tries = 0
while len(placed) < 64 and tries < 20000:
    tries += 1
    w = random.uniform(16, 36)
    d = random.uniform(12, 26)
    if random.random() < 0.5:
        w, d = d, w
    cx = random.uniform(-EXTENT, EXTENT)
    cz = random.uniform(-EXTENT, EXTENT)
    r = (cx - w / 2, cx + w / 2, cz - d / 2, cz + d / 2)
    if overlaps(r, KEEP_OUT, 0) or any(overlaps(r, road) for road in ROADS):
        continue
    if any(overlaps(r, p[0], GAP) for p in placed):
        continue
    floors = random.choice([3, 4, 4, 5, 5, 6, 7, 8])
    placed.append((r, floors))

for i, (r, floors) in enumerate(placed):
    x0, x1, z0, z1 = r
    h = floors * FLOOR_H + 0.6
    verts, faces, mats = [], [], []
    v, f = cuboid(x0, x1, 0, h, z0, z1)
    verts += v
    faces += f
    mats += [0] * len(f)
    for k in range(floors):
        y0 = k * FLOOR_H + 1.0
        v, f = cuboid(x0 - 0.06, x1 + 0.06, y0, y0 + 1.5, z0 - 0.06, z1 + 0.06)
        base = len(verts)
        verts += v
        faces += [tuple(base + j for j in face) for face in f]
        mats += [1] * len(f)
    me = bpy.data.meshes.new(f"city__box_{i:03d}")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat_wall)
    me.materials.append(mat_glass)
    for poly, m in zip(me.polygons, mats):
        poly.material_index = m
    me.update()
    o = bpy.data.objects.new(f"city__box_{i:03d}", me)
    o["note"] = "今天的常见楼（示意），不对应真实街区"
    scene.collection.objects.link(o)
    # 原点放在楼底中心，下沉/升起时按原点移动
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    me.transform(__import__("mathutils").Matrix.Translation((-cx, cz, 0)))
    o.location = (cx, -cz, 0)

OUT.parent.mkdir(exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format="GLB", export_extras=True, export_yup=True)
print(f"[city] {len(placed)} 栋 → {OUT}")
