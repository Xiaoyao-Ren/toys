"""按 shots.json 搭一个三维镜头并渲染。本机预演和云端正式渲染用同一个脚本。

用法（在“三维渲染”文件夹里运行；Blender 4.5 LTS）：
  blender -b --factory-startup --python blender/shot.py -- --shot S03b --mode previs
      预演：Workbench 快速出图（960×540），默认取首、中、尾三帧，存到 previs/<镜头>/。
  blender -b --factory-startup --python blender/shot.py -- --shot S03b --mode render
      正式渲染：Cycles，逐帧存到 renders/<镜头>/####.png；已存在的帧跳过，可断点续渲。
      可加 --range 起帧 止帧（镜头内帧号，从 1 开始），把一个镜头拆给几张显卡。
  blender -b --factory-startup --python blender/shot.py -- --shot S03c --mode anchors
      只算标注锚点的画面坐标，写 renders/<镜头>/anchors.json，给 Remotion 的 Label 用。
其他参数：--plate 名字（只做某一层底片）、--frames 1,120,240、--samples 128、
  --step 6（每 6 帧出一帧，外加最后一帧；粗剪用的步进预演，已存在的帧跳过）、
  --scale 50（正式渲染按百分比缩小画面，本机试渲用）、--out 文件夹（改存到别处，不动 renders/）。

约定：
- 所有坐标用 glTF 世界坐标（Y 向上），导入 Blender 后为 (x, -z, y)。
- 时间 t 是镜头内的秒数；帧 = round(t × fps) + 1。多层底片（plates）的帧号也用整个镜头的帧号，
  这样 Remotion 里各层直接按同一时间轴叠化。
- 路径全部相对于“三维渲染”文件夹，不依赖本机绝对路径、网络或账号。
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Quaternion, Vector

PKG = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------- 参数
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--shot", required=True)
ap.add_argument("--mode", choices=["previs", "render", "anchors"], default="previs")
ap.add_argument("--plate")
ap.add_argument("--frames")
ap.add_argument("--range", nargs=2, type=int)
ap.add_argument("--step", type=int)
ap.add_argument("--samples", type=int)
ap.add_argument("--scale", type=int, default=100)
ap.add_argument("--out")
ap.add_argument("--spec", default=str(PKG / "shots.json"))
args = ap.parse_args(argv)

SPEC = json.loads(Path(args.spec).read_text(encoding="utf-8"))
FPS = SPEC["fps"]
SHOT = next((s for s in SPEC["shots"] if s["id"] == args.shot), None)
if SHOT is None:
    sys.exit(f"[shot] shots.json 里没有 {args.shot}")
N = round(SHOT["seconds"] * FPS)


def g2b(v):
    return Vector((v[0], -v[2], v[1]))


def frame_of(t):
    return min(N, max(1, round(t * FPS) + 1))


def ease(u, kind="inout"):
    u = max(0.0, min(1.0, u))
    if kind == "linear":
        return u
    if kind == "in":
        return u * u * u
    if kind == "out":
        return 1 - (1 - u) ** 3
    return u * u * (3 - 2 * u)


def log(*a):
    print("[shot]", *a, flush=True)


# ---------------------------------------------------------------- 物体筛选
def tag(o, k):
    n = o
    while n is not None:
        if k in n.keys():
            return n[k]
        n = n.parent
    return None


def skin_face(o):
    f = tag(o, "face")
    if f:
        return f
    f = tag(o, "facade")
    return f if f in ("west", "north") else None


def as_list(v):
    return v if isinstance(v, list) else [v]


def match(o, f):
    for k, v in f.items():
        if k == "all_assets":
            continue
        if k == "asset":
            if o.get("_asset") not in as_list(v):
                return False
        elif k == "name_contains":
            if not any(s in o.name for s in as_list(v)):
                return False
        elif k == "skin_face":
            if skin_face(o) != v:
                return False
        elif k == "floor_gt":
            fl = tag(o, "floor")
            if fl is None or fl <= v:
                return False
        elif k == "floor_lt":
            fl = tag(o, "floor")
            if fl is None or fl >= v:
                return False
        elif k == "x_gt":
            if o.matrix_world.translation.x <= v:
                return False
        elif k in ("wing", "group", "category", "hero"):
            if tag(o, k) not in as_list(v):
                return False
        else:
            raise ValueError(f"未知筛选条件 {k}")
    return True


def select(scene_objs, f):
    """返回满足条件的最上层物体（祖先已被选中的不再重复返回）。"""
    if f.get("all_assets"):
        return [o for o in scene_objs if o.parent is None and not o.get("_helper")]
    hit = {o for o in scene_objs if not o.get("_helper") and match(o, f)}
    top = []
    for o in hit:
        p, covered = o.parent, False
        while p is not None:
            if p in hit:
                covered = True
                break
            p = p.parent
        if not covered:
            top.append(o)
    return top


def descendants(o):
    out = [o]
    for c in o.children:
        out += descendants(c)
    return out


# ---------------------------------------------------------------- 白模材质（与 S03 样片相同）
WARM = (0.87, 0.85, 0.79, 1)
SLOTS = {
    "glass": dict(color=(0.60, 0.66, 0.66, 1), rough=0.12, alpha=0.38),
    "steel_frame": dict(color=(0.43, 0.46, 0.44, 1), rough=0.6),
    "rail_tube": dict(color=(0.57, 0.60, 0.57, 1), rough=0.6),
    "radiator": dict(color=(0.62, 0.64, 0.61, 1), rough=0.6),
    "roof": dict(color=(0.82, 0.82, 0.77, 1)),
    "site_grass": dict(color=(0.79, 0.81, 0.74, 1)),
    "site_road": dict(color=(0.76, 0.76, 0.73, 1)),
    "tree": dict(color=(0.81, 0.83, 0.75, 1)),
    "section_cap": dict(color=(0.35, 0.35, 0.34, 1)),
}
_made = {}


def white_material(slot):
    if slot in _made:
        return _made[slot]
    s = SLOTS.get(slot, {})
    m = bpy.data.materials.new(f"wm_{slot}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = s.get("color", WARM)
    b.inputs["Roughness"].default_value = s.get("rough", 0.68)
    m.diffuse_color = s.get("color", WARM)  # Workbench 预演用
    if "alpha" in s:
        b.inputs["Alpha"].default_value = s["alpha"]
        m.surface_render_method = "BLENDED"
        m.diffuse_color = (*s["color"][:3], s["alpha"])
    _made[slot] = m
    return m


def simple_material(name, color, holdout=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    if holdout:
        for n in list(nt.nodes):
            if n.type != "OUTPUT_MATERIAL":
                nt.nodes.remove(n)
        h = nt.nodes.new("ShaderNodeHoldout")
        nt.links.new(h.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    else:
        nt.nodes["Principled BSDF"].inputs["Base Color"].default_value = color
        nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
    m.diffuse_color = color
    return m


# ---------------------------------------------------------------- 搭场景
def build(plate):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _made.clear()
    scene = bpy.context.scene
    t0 = time.time()
    keys = (plate or {}).get("assets") or SHOT["assets"]
    for key in keys:
        path = PKG / SPEC["assets"][key]
        if not path.exists():
            sys.exit(f"[shot] 缺资产 {key}: {path}（先运行 blender/pack_assets.py 或 make_city.py）")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        for o in set(bpy.data.objects) - before:
            o["_asset"] = key
    for o in scene.objects:
        if o.animation_data:
            o.animation_data_clear()  # 不用 GLB 自带的折叠动画，全部由 shots.json 驱动
    log(f"导入 {keys}，{len(scene.objects)} 个物体，{time.time() - t0:.0f}s")

    for o in scene.objects:
        if o.type != "MESH":
            continue
        for ms in o.material_slots:
            if ms.material and ms.material.name.startswith("wm_"):
                continue
            base = ms.material.name.split(".")[0] if ms.material else "plaster_ext"
            ms.material = white_material(base)

    objs = list(scene.objects)
    hidden = 0
    for f in SHOT.get("hide", []):
        for o in select(objs, f):
            for d in descendants(o):
                d.hide_render = True
                d.hide_viewport = True
                hidden += 1
    # 底片自己的隐藏：可以用 unhide_at（秒）在镜头中途重新显示。
    # 按楼层从低到高依次出现，每层间隔 unhide_step 秒（默认 0.4），像把楼一层层摞回去。
    back = (plate or {}).get("unhide_at")
    step = (plate or {}).get("unhide_step", 0.4)
    again = []
    for f in (plate or {}).get("hide", []):
        for o in select(objs, f):
            for d in descendants(o):
                d.hide_render = True
                d.hide_viewport = True
                hidden += 1
                if back is not None:
                    again.append(d)
    if again:
        floors = sorted({tag(d, "floor") for d in again if tag(d, "floor") is not None})
        for d in again:
            fl = tag(d, "floor")
            rank = floors.index(fl) if fl in floors else len(floors)  # 没有楼层的（屋顶等）最后出现
            fr = frame_of(back + step * rank)
            for k, v in ((1, True), (fr, False)):
                d.hide_render = d.hide_viewport = v
                d.keyframe_insert("hide_render", frame=k)
                d.keyframe_insert("hide_viewport", frame=k)
        log(f"底片隐藏的 {len(again)} 个物体从第 {back}s 起按楼层 {floors}+屋顶 依次显示")
    if hidden:
        log(f"隐藏 {hidden} 个物体")
    return scene


_rig = {}  # 当前场景的世界和太阳，light_blend 要用


def fill_background(nt, bg, L):
    """按一套灯光设置环境光：带 sky 的用 Nishita 物理天空，否则是一个均匀的颜色。

    天空不画太阳圆面，直射光仍由太阳灯给；太阳方位和太阳灯一致。
    """
    sky = L.get("sky")
    if not sky:
        bg.inputs["Color"].default_value = (*L["world"], 1)
        bg.inputs["Strength"].default_value = L["world_strength"]
        return
    d = g2b(L["sun_from"]).normalized()
    tex = nt.nodes.new("ShaderNodeTexSky")
    try:
        tex.sky_type = "NISHITA"
    except TypeError:  # Blender 5 起改了名字
        tex.sky_type = "MULTIPLE_SCATTERING"
    tex.sun_disc = False
    tex.sun_elevation = math.asin(d.z)
    tex.sun_rotation = math.atan2(d.x, d.y)  # 转角 0 时太阳在 +Y，正值转向 +X（4.5 里开太阳圆面试渲核对过）
    tex.altitude = sky.get("altitude", 60)
    tex.air_density = sky.get("air", 1.0)
    tex.ozone_density = sky.get("ozone", 1.0)
    if hasattr(tex, "dust_density"):
        tex.dust_density = sky.get("dust", 1.0)
    nt.links.new(tex.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = sky["strength"]


def setup_light(scene, name):
    L = SPEC["lights"][name]
    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    fill_background(world.node_tree, world.node_tree.nodes["Background"], L)
    sd = bpy.data.lights.new("sun", "SUN")
    sd.energy = L["sun_energy"]
    sd.angle = math.radians(L["sun_angle_deg"])
    sd.color = L["sun_color"]
    sun = bpy.data.objects.new("sun", sd)
    sun["_helper"] = True
    scene.collection.objects.link(sun)
    sun.rotation_mode = "QUATERNION"
    sun.rotation_quaternion = g2b(L["sun_from"]).normalized().to_track_quat("Z", "Y")
    _rig.update(world=world, sun=sun)


def add_plane(scene, name, y, size, mat):
    me = bpy.data.meshes.new(name)
    h = size / 2
    me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(name, me)
    o["_helper"] = True
    o.location = (0, 0, y)
    o.data.materials.append(mat)
    scene.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- 动作
_movers = []  # (empty, select 条件)


def key_every_frame(fr0, fr1, setter):
    for fr in range(max(1, fr0), min(N, fr1) + 1):
        setter(fr)


def action_move(scene, a, previs):
    objs = select(list(scene.objects), a["select"])
    if not objs:
        log("警告：move 没选中物体", a["select"])
        return
    e = bpy.data.objects.new("mover", None)
    e["_helper"] = True
    e["_action_empty"] = True
    scene.collection.objects.link(e)
    for o in objs:
        top = o
        while top.parent is not None and top.parent.get("_action_empty"):
            top = top.parent
        mw = top.matrix_world.copy()
        top.parent = e
        top.matrix_world = mw
    p0, p1 = g2b(a["from"]), g2b(a["to"])
    t0, t1 = a["t"]
    f0, f1 = frame_of(t0), frame_of(t1)
    kind = a.get("ease", "inout")

    def setter(fr):
        u = 0.0 if f1 == f0 else (fr - f0) / (f1 - f0)
        e.location = p0.lerp(p1, ease(u, kind))
        e.keyframe_insert("location", frame=fr)

    key_every_frame(1, N, setter)
    if a.get("hide_after"):
        for o in objs:
            for d in descendants(o):
                d.hide_render = False
                d.keyframe_insert("hide_render", frame=f1)
                d.hide_render = True
                d.keyframe_insert("hide_render", frame=min(N, f1 + 1))
    _movers.append((e, a["select"]))
    log(f"move {a['select']}：{len(objs)} 组，{t0}—{t1}s")


def action_sink_city(scene, a, previs):
    boxes = [o for o in scene.objects if o.get("_asset") == "city" and o.type == "MESH"]
    if not previs:
        add_plane(scene, "ground_holdout", -0.03, 3000, simple_material("holdout", (1, 1, 1, 1), holdout=True))
    if not boxes:
        log("警告：sink_city 没找到 city 资产里的楼")
        return
    boxes.sort(key=lambda o: o.matrix_world.translation.length, reverse=(a.get("stagger") == "由远到近"))
    t0, t1 = a["t"]
    dur = 1.2
    span = max(0.0, (t1 - t0) - dur)
    depth = a["depth"]
    rev = a.get("reverse", False)
    for i, o in enumerate(boxes):
        s = t0 + span * (i / max(1, len(boxes) - 1))
        f0, f1 = frame_of(s), frame_of(s + dur)
        base = o.location.copy()
        down = base - Vector((0, 0, depth))

        def setter(fr, o=o, f0=f0, f1=f1, base=base, down=down):
            u = ease((fr - f0) / max(1, f1 - f0))
            a_, b_ = (down, base) if rev else (base, down)
            o.location = a_.lerp(b_, u)
            o.keyframe_insert("location", frame=fr)

        key_every_frame(1, N, setter)
        # 沉到底以后（升起之前）整栋隐藏：预演没有遮罩地面也看得对，正式渲染省时间
        hide_from, hide_to = (1, f0 - 1) if rev else (f1 + 1, N)
        for fr in range(1, N + 1):
            if fr in (1, hide_from, hide_to + 1):
                o.hide_render = o.hide_viewport = hide_from <= fr <= hide_to
                o.keyframe_insert("hide_render", frame=fr)
                o.keyframe_insert("hide_viewport", frame=fr)
    log(f"sink_city：{len(boxes)} 栋，{'升起' if rev else '下沉'}")


def action_table_holdout(scene, a, previs):
    if previs:
        return  # Workbench 不认遮罩材质，预演里略过
    add_plane(scene, "table_holdout", a["y"], a["size"], simple_material("holdout", (1, 1, 1, 1), holdout=True))


def action_baseboard(scene, a, previs):
    th = a["thickness"]
    me = bpy.data.meshes.new("baseboard")
    x0, x1, z0, z1 = -78.0, 78.0, -67.0, 67.0  # site.glb 底板的范围（glTF）
    top, bot = -0.32, -0.32 - th
    vs = []
    for y in (top, bot):
        for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)):
            vs.append(tuple(g2b((x, y, z))))
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    me.from_pydata(vs, [], faces)
    o = bpy.data.objects.new("baseboard", me)
    o["_helper"] = True
    o.data.materials.append(simple_material("board_edge", (0.86, 0.84, 0.78, 1)))
    scene.collection.objects.link(o)


def _interp_keys(keys, t):
    """keys: [[t, v], ...]，分段平滑插值。"""
    if t <= keys[0][0]:
        return keys[0][1]
    for (ta, va), (tb, vb) in zip(keys, keys[1:]):
        if ta <= t <= tb:
            return va + (vb - va) * ease((t - ta) / (tb - ta) if tb > ta else 1)
    return keys[-1][1]


def action_fold(scene, a, previs):
    hinges = [o for o in scene.objects if o.get("fold_hinge")]
    for o in hinges:
        o.rotation_mode = "QUATERNION"

    def setter(fr):
        frac = _interp_keys(a["keys"], (fr - 1) / FPS)
        for o in hinges:
            ang = math.radians(o.get("max_degrees", 80)) * frac * o["coefficient"]
            o.rotation_quaternion = Quaternion((0, 0, 1), ang)
            o.keyframe_insert("rotation_quaternion", frame=fr)

    key_every_frame(1, N, setter)
    log(f"fold：{len(hinges)} 个铰链")


def action_joint(scene, a, previs):
    movers = []
    for o in scene.objects:
        pv = o.get("pivot")
        if pv is None:
            continue
        p = pv.to_dict() if hasattr(pv, "to_dict") else dict(pv)
        if p.get("joint") != a["joint"]:
            continue
        d = p.get("direction") or p.get("axis")
        o.rotation_mode = "QUATERNION"
        movers.append((o, o.rotation_quaternion.copy(), Vector((d[0], -d[2], d[1])).normalized()))

    def setter(fr):
        deg = _interp_keys(a["keys"], (fr - 1) / FPS)
        for o, q0, axis in movers:
            o.rotation_quaternion = q0 @ Quaternion(axis, math.radians(deg))
            o.keyframe_insert("rotation_quaternion", frame=fr)

    key_every_frame(1, N, setter)
    log(f"joint {a['joint']}：{len(movers)} 个部件")


def key_span(f0, f1, setter):
    """只在变化的那一段逐帧打关键帧，首尾各补一帧；前后两段的值不变。"""
    for fr in sorted({1, N} | set(range(max(1, f0), min(N, f1) + 1))):
        setter(fr, 0.0 if fr < f0 else 1.0 if fr >= f1 else (fr - f0) / (f1 - f0))


def action_material_reveal(scene, a, previs):
    """白模材质一层层换成材质库里的材质（S07c）。

    layers：[{"name": 说明, "slots": [槽名…], "t": [起, 止]}]，槽名 "*" 指没点名的其余所有槽。
    from（glTF 坐标）：材质从这一点向外铺开，前沿是 soft 米宽的柔边；不写就整体淡入。
    glow：前沿柔边上加一道很淡的亮带（自发光强度），白墙换成浅色抹灰这类前后差别小的地方
    也能看出材质扫到了哪里；不写或写 0 就没有。
    只换 assets 指定的资产（默认 main），场地和树保持白模。
    材质库里的颜色是“非核定色号”，这里原样使用，不另外调色。
    预演（Workbench）不认节点，只做颜色的整体渐变，用来看时间。
    """
    lib = PKG / SPEC[a.get("library", "materials_library")]
    if not lib.exists():
        sys.exit(f"[shot] 缺材质库 {lib}")
    keys = as_list(a.get("assets", "main"))
    meshes = [o for o in scene.objects if o.type == "MESH" and o.get("_asset") in keys]
    used = {}  # 槽名 -> 用到它的材质槽
    for o in meshes:
        for ms in o.material_slots:
            if ms.material and ms.material.name.startswith("wm_"):
                used.setdefault(ms.material.name[3:], []).append(ms)
    named = {x for L in a["layers"] for x in L["slots"] if x != "*"}
    layer_of = {}
    for L in a["layers"]:
        for x in L["slots"]:
            if x != "*" and x not in used:
                log(f"警告：material_reveal 的槽 {x} 在模型里没有用到")
            for slot in ([u for u in used if u not in named] if x == "*" else [x]):
                if slot in used:
                    layer_of[slot] = L
    want = sorted(layer_of)
    with bpy.data.libraries.load(str(lib), link=False) as (src, dst):
        have = [x for x in want if x in src.materials]
        dst.materials = list(have)
    mats = dict(zip(have, dst.materials))
    if set(want) - set(have):
        log(f"警告：材质库里没有 {sorted(set(want) - set(have))}，这些槽保持白模")

    origin = a.get("from")
    soft = a.get("soft", 12.0)
    if origin:
        p0 = g2b(origin)
        reach = max(((o.matrix_world @ Vector(c)) - p0).length for o in meshes for c in o.bound_box) + soft

    for slot, m in mats.items():
        L = layer_of[slot]
        f0, f1 = frame_of(L["t"][0]), frame_of(L["t"][1])
        w = SLOTS.get(slot, {})
        c0 = (*w.get("color", WARM)[:3], w.get("alpha", 1.0))
        c1 = list(m.diffuse_color)
        if m.get("shader_style") == "glass":
            c1[3] = 0.22  # 预演里玻璃保持透明
        m.name = f"rv_{slot}"
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        real = out.inputs["Surface"].links[0].from_socket
        wb = nt.nodes.new("ShaderNodeBsdfPrincipled")  # 白模那一层，和 white_material 的参数相同
        wb.inputs["Base Color"].default_value = w.get("color", WARM)
        wb.inputs["Roughness"].default_value = w.get("rough", 0.68)
        wb.inputs["Alpha"].default_value = w.get("alpha", 1.0)
        mix = nt.nodes.new("ShaderNodeMixShader")
        prog = nt.nodes.new("ShaderNodeValue")
        prog.label = "reveal"
        nt.links.new(wb.outputs[0], mix.inputs[1])
        nt.links.new(real, mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        if origin:
            # 混合系数 = smoothstep((前沿半径 − 到起点的距离) / soft)，前沿半径 = 进度 × reach
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            dist = nt.nodes.new("ShaderNodeVectorMath")
            dist.operation = "DISTANCE"
            dist.inputs[1].default_value = p0
            nt.links.new(geo.outputs["Position"], dist.inputs[0])
            front = nt.nodes.new("ShaderNodeMath")
            front.operation = "MULTIPLY"
            front.inputs[1].default_value = reach
            nt.links.new(prog.outputs[0], front.inputs[0])
            gap = nt.nodes.new("ShaderNodeMath")
            gap.operation = "SUBTRACT"
            nt.links.new(front.outputs[0], gap.inputs[0])
            nt.links.new(dist.outputs["Value"], gap.inputs[1])
            edge = nt.nodes.new("ShaderNodeMapRange")
            edge.interpolation_type = "SMOOTHSTEP"
            edge.inputs["From Min"].default_value = 0.0
            edge.inputs["From Max"].default_value = soft
            nt.links.new(gap.outputs[0], edge.inputs["Value"])
            nt.links.new(edge.outputs["Result"], mix.inputs[0])
            if a.get("glow"):
                # 亮带强度 = glow × 4s(1−s)，s 是柔边里的混合系数：两头是 0，中间最亮
                inv = nt.nodes.new("ShaderNodeMath")
                inv.operation = "SUBTRACT"
                inv.inputs[0].default_value = 1.0
                nt.links.new(edge.outputs["Result"], inv.inputs[1])
                band = nt.nodes.new("ShaderNodeMath")
                band.operation = "MULTIPLY"
                nt.links.new(edge.outputs["Result"], band.inputs[0])
                nt.links.new(inv.outputs[0], band.inputs[1])
                amp = nt.nodes.new("ShaderNodeMath")
                amp.operation = "MULTIPLY"
                amp.inputs[1].default_value = 4.0 * a["glow"]
                nt.links.new(band.outputs[0], amp.inputs[0])
                em = nt.nodes.new("ShaderNodeEmission")
                em.inputs["Color"].default_value = WARM
                nt.links.new(amp.outputs[0], em.inputs["Strength"])
                add = nt.nodes.new("ShaderNodeAddShader")
                nt.links.new(mix.outputs[0], add.inputs[0])
                nt.links.new(em.outputs[0], add.inputs[1])
                nt.links.new(add.outputs[0], out.inputs["Surface"])
        else:
            nt.links.new(prog.outputs[0], mix.inputs[0])

        def setter(fr, u, m=m, prog=prog, c0=c0, c1=c1):
            if previs:
                e = ease(u)
                m.diffuse_color = [x + (y - x) * e for x, y in zip(c0, c1)]
                m.keyframe_insert("diffuse_color", frame=fr)
            else:
                prog.outputs[0].default_value = u if origin else ease(u)
                prog.outputs[0].keyframe_insert("default_value", frame=fr)

        key_span(f0, f1, setter)
        for ms in used[slot]:
            ms.material = m
    for L in a["layers"]:
        got = sorted(x for x in mats if layer_of[x] is L)
        log(f"material_reveal {L.get('name', '')} {L['t'][0]}—{L['t'][1]}s：{got}")
    if previs:
        log("material_reveal：预演只做颜色渐变，铺开的方向和真实质感要看正式渲染")


def action_light_blend(scene, a, previs):
    """从一套灯光过渡到另一套（S07c 末尾：白模灯光 → 傍晚前的斜阳）。

    太阳的方向、强度、颜色、圆面大小逐帧过渡；环境光用两个 Background 混合。
    目标灯光带 sky 时是物理天空（见 fill_background），玻璃上才有天空的明暗可反射。
    预演（Workbench）用固定棚灯，看不出这个变化。
    """
    if previs:
        log("light_blend：预演看不出光线变化，略过")
        return
    A, B = SPEC["lights"][a["from"]], SPEC["lights"][a["to"]]
    world, sun = _rig["world"], _rig["sun"]
    nt = world.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    bg_a = nt.nodes["Background"]
    bg_b = nt.nodes.new("ShaderNodeBackground")
    da, db = g2b(A["sun_from"]).normalized(), g2b(B["sun_from"]).normalized()
    fill_background(nt, bg_b, B)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(bg_a.outputs[0], mix.inputs[1])
    nt.links.new(bg_b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    sd = sun.data

    def setter(fr, u):
        e = ease(u, a.get("ease", "inout"))
        mix.inputs[0].default_value = e
        mix.inputs[0].keyframe_insert("default_value", frame=fr)
        sun.rotation_quaternion = da.slerp(db, e).to_track_quat("Z", "Y")
        sun.keyframe_insert("rotation_quaternion", frame=fr)
        sd.energy = A["sun_energy"] + (B["sun_energy"] - A["sun_energy"]) * e
        sd.angle = math.radians(A["sun_angle_deg"] + (B["sun_angle_deg"] - A["sun_angle_deg"]) * e)
        sd.color = [x + (y - x) * e for x, y in zip(A["sun_color"], B["sun_color"])]
        for path in ("energy", "angle", "color"):
            sd.keyframe_insert(path, frame=fr)

    t0, t1 = a["t"]
    key_span(frame_of(t0), frame_of(t1), setter)
    log(f"light_blend {a['from']} → {a['to']}：{t0}—{t1}s")


# ---------------------------------------------------------------- 今天的外观（开头 S00a、S00b 和片尾 S08e、S08f 用，2026-11-26 加）
# 开头讲的是“放进今天的城市里”，所以不用白模，换成今天看得到的样子：白色抹灰、深色钢窗、反光的深色玻璃、
# 深灰勒脚、红色入口门；草地、柏油路、铺地；周边方盒子楼每栋随机一种低饱和外墙色；外加一块向远处渐隐的地面。
# 颜色是照着今天的照片定的示意色，不是 1926 年的原色（那段历史在片中一直用白模讲）。
TODAY = {
    # 槽名: (颜色, 粗糙度, 金属度, 颜色起伏)
    "plaster_ext": ((0.84, 0.84, 0.81, 1), 0.78, 0.0, 0.05),
    "plinth": ((0.20, 0.21, 0.22, 1), 0.85, 0.0, 0.08),
    "steel_frame": ((0.05, 0.055, 0.06, 1), 0.45, 0.35, 0.0),
    "rail_tube": ((0.22, 0.24, 0.25, 1), 0.5, 0.5, 0.0),
    "roof": ((0.16, 0.16, 0.16, 1), 0.92, 0.0, 0.06),
    "door": ((0.55, 0.07, 0.05, 1), 0.55, 0.0, 0.0),
    "letter": ((0.08, 0.08, 0.08, 1), 0.4, 0.6, 0.0),
    "site_grass": ((0.11, 0.21, 0.07, 1), 0.95, 0.0, 0.25),
    "site_road": ((0.11, 0.11, 0.12, 1), 0.85, 0.0, 0.18),
    "site_walk": ((0.56, 0.55, 0.51, 1), 0.85, 0.0, 0.10),
    "site_path": ((0.52, 0.47, 0.38, 1), 0.9, 0.0, 0.12),
}
CITY_FACADES = [(0.80, 0.76, 0.68), (0.68, 0.68, 0.66), (0.78, 0.62, 0.52), (0.86, 0.84, 0.79),
                (0.60, 0.63, 0.61), (0.74, 0.70, 0.62), (0.55, 0.37, 0.29), (0.82, 0.80, 0.72)]


def _today_mat(name, color, rough, metal, vary, scale=0.35):
    """Principled，颜色按世界坐标的噪声上下浮动 vary（比例），远看像有一点旧和不均匀。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = color
    if vary <= 0:
        b.inputs["Base Color"].default_value = color
        return m
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 6
    nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    lo = [max(0.0, c * (1 - vary)) for c in color[:3]]
    hi = [min(1.0, c * (1 + vary)) for c in color[:3]]
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[0].color = (*lo, 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (*hi, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def _random_palette_mat(name, palette, rough, by_object=True):
    """每个物体从调色板里随机取一种颜色（Object Info 的 Random）。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    info = nt.nodes.new("ShaderNodeObjectInfo")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT" if by_object else "LINEAR"
    els = ramp.color_ramp.elements
    while len(els) < len(palette):
        els.new(0.5)
    for i, c in enumerate(palette):
        els[i].position = i / len(palette)
        els[i].color = (*c, 1)
    nt.links.new(info.outputs["Random"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    m.diffuse_color = (*palette[0], 1)
    return m


def _glass_today(name, tint=(0.10, 0.115, 0.13, 1)):
    """白天从外面看的玻璃：深色、光滑，主要反射天空。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = tint
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["IOR"].default_value = 1.52
    m.diffuse_color = tint
    return m


def action_today_look(scene, a, previs):
    mats = {k: _today_mat(f"today_{k}", *v) for k, v in TODAY.items()}
    glass = _glass_today("today_glass")
    city_wall = _random_palette_mat("today_city_wall", CITY_FACADES, 0.8)
    city_glass = _glass_today("today_city_glass", (0.08, 0.095, 0.115, 1))
    trees = _random_palette_mat("today_tree", [(0.10, 0.22, 0.06), (0.16, 0.30, 0.08), (0.20, 0.33, 0.10)], 0.85)
    n = 0
    for o in scene.objects:
        if o.type != "MESH":
            continue
        asset = o.get("_asset")
        for ms in o.material_slots:
            if not ms.material or not ms.material.name.startswith("wm_"):
                continue
            slot = ms.material.name[3:]
            new = None
            if asset == "city":
                new = city_glass if slot == "glass" else city_wall
            elif asset == "trees":
                new = trees
            elif slot == "glass":
                new = glass
            elif slot in mats:
                new = mats[slot]
            if new is not None:
                ms.material = new
                n += 1
    # 地面：城市的灰色地面，离中心 r0 米以外逐渐透明，r1 米处完全透明，画面四周还是纸色。
    r0, r1 = a.get("ground_fade", [170, 300])
    gm = bpy.data.materials.new("today_ground")
    gm.use_nodes = True
    nt = gm.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.9
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    length = nt.nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    nt.links.new(geo.outputs["Position"], length.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = r0
    mr.inputs["From Max"].default_value = r1
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    nt.links.new(length.outputs["Value"], mr.inputs["Value"])
    # 地面可以随时间往里收：ground_fade_to 是收完以后的 [r0, r1]，ground_fade_t 是 [开始秒, 结束秒]。
    # S00b 用它：方盒子楼沉下去的同时，城市地面收到只剩校舍的场地，接后面白模镜头的“模型放在纸上”。
    if "ground_fade_to" in a and not previs:
        g0, g1 = a["ground_fade_to"]
        t0, t1 = a["ground_fade_t"]
        f0, f1 = frame_of(t0), frame_of(t1)
        for fr in range(1, N + 1):
            x = min(1.0, max(0.0, (fr - f0) / max(1, f1 - f0)))
            x = x * x * (3 - 2 * x)
            mr.inputs["From Min"].default_value = r0 + (g0 - r0) * x
            mr.inputs["From Max"].default_value = r1 + (g1 - r1) * x
            mr.inputs["From Min"].keyframe_insert("default_value", frame=fr)
            mr.inputs["From Max"].keyframe_insert("default_value", frame=fr)
    nt.links.new(mr.outputs["Result"], b.inputs["Alpha"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.08
    nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    gc = a.get("ground_colors", [[0.28, 0.275, 0.265], [0.38, 0.37, 0.355]])  # 封面可以换地面颜色
    ramp.color_ramp.elements[0].color = (*gc[0], 1)
    ramp.color_ramp.elements[1].color = (*gc[1], 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    gm.diffuse_color = (0.42, 0.41, 0.39, 1)
    add_plane(scene, "today_ground", -0.02, 2 * max(r1, a.get("ground_fade_to", [0, 0])[1]) + 40, gm)
    log(f"today_look：换了 {n} 个材质槽，地面 {r0}—{r1} 米渐隐")


def action_interior_glow(scene, a, previs):
    """室内亮灯（2026-11-27 封面用）：把天花、室内抹灰这些槽的材质加上暖色自发光，
    蓝调时刻从外面看，玻璃幕墙后面透出灯光。slots 是槽名，材质名可能是 rv_/today_/wm_ 开头。"""
    slots = a.get("slots", ["ceiling", "plaster_int"])
    color = (*a.get("color", [1.0, 0.78, 0.52]), 1)
    strength = a.get("strength", 3.0)
    names = {f"{p}{x}" for x in slots for p in ("rv_", "today_", "wm_")}
    n = 0
    for m in bpy.data.materials:
        if m.name.split(".")[0] not in names or not m.use_nodes:
            continue
        for node in m.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                node.inputs["Emission Color"].default_value = color
                node.inputs["Emission Strength"].default_value = strength
                n += 1
    log(f"interior_glow：{n} 个材质节点加了自发光，强度 {strength}")


ACTIONS = {
    "move": action_move,
    "sink_city": action_sink_city,
    "table_holdout": action_table_holdout,
    "baseboard": action_baseboard,
    "fold": action_fold,
    "joint": action_joint,
    "material_reveal": action_material_reveal,
    "light_blend": action_light_blend,
    "today_look": action_today_look,
    "interior_glow": action_interior_glow,
}


# ---------------------------------------------------------------- 相机
def hermite(keys, t, fields):
    """多关键帧平滑插值：两端缓入缓出，中间关键帧处速度连续。
    切线用单调保形（Fritsch—Butland）：前后两段方向相反或有一段不动时切线取 0，
    所以不会冲过关键帧的值（例如从高空降到人眼高度后不会钻到地面以下）。"""
    ts = [k["t"] for k in keys]
    if len(keys) == 1 or t <= ts[0]:
        return {f: keys[0][f] for f in fields}
    if t >= ts[-1]:
        return {f: keys[-1][f] for f in fields}
    i = max(j for j in range(len(ts) - 1) if ts[j] <= t)
    ta, tb = ts[i], ts[i + 1]
    h = tb - ta
    u = (t - ta) / h
    h00, h10, h01, h11 = 2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u, -2 * u**3 + 3 * u**2, u**3 - u**2
    out = {}
    for f in fields:
        def val(j):
            return keys[j][f]

        def mono(a, b, c, h0, h1):
            d0, d1 = (b - a) / h0, (c - b) / h1
            if d0 * d1 <= 0:
                return 0.0
            w0, w1 = 2 * h1 + h0, h1 + 2 * h0
            return (w0 + w1) / (w0 / d0 + w1 / d1)

        def slope(j):
            if j == 0 or j == len(keys) - 1:
                return 0 if not isinstance(val(j), list) else [0] * len(val(j))
            h0, h1 = ts[j] - ts[j - 1], ts[j + 1] - ts[j]
            a, b, c = val(j - 1), val(j), val(j + 1)
            if isinstance(a, list):
                return [mono(x, y, z, h0, h1) for x, y, z in zip(a, b, c)]
            return mono(a, b, c, h0, h1)

        va, vb, ma, mb = val(i), val(i + 1), slope(i), slope(i + 1)
        if isinstance(va, list):
            out[f] = [h00 * a + h10 * h * c + h01 * b + h11 * h * d for a, b, c, d in zip(va, vb, ma, mb)]
        else:
            out[f] = h00 * va + h10 * h * ma + h01 * vb + h11 * h * mb
    return out


def camera_at(cam_spec, t):
    typ = cam_spec["type"]
    keys = cam_spec["keys"]
    if typ == "orbit":
        c = cam_spec["center"]
        off = cam_spec.get("target_offset", [0, 0, 0])
        k = hermite(keys, t, ["az", "dist", "height", "target_y"])
        r = math.radians(k["az"])
        pos = [c[0] + k["dist"] * math.cos(r), k["height"], c[2] + k["dist"] * math.sin(r)]
        tgt = [c[0] + off[0], k["target_y"], c[2] + off[2]]
        return pos, tgt, cam_spec.get("lens", 40), None, cam_spec.get("up")
    fields = ["pos", "target"] + (["scale"] if typ == "ortho" else []) + (["lens"] if "lens" in keys[0] else [])
    k = hermite(keys, t, fields)
    lens = k.get("lens", cam_spec.get("lens", 40))
    return k["pos"], k["target"], lens, k.get("scale"), keys[0].get("up", cam_spec.get("up"))


def look_matrix(pos, tgt, up_g):
    p, q = g2b(pos), g2b(tgt)
    f = (q - p).normalized()
    up = g2b(up_g) if up_g else Vector((0, 0, 1))
    if abs(f.dot(up.normalized())) > 0.999:
        up = Vector((0, 1, 0))
    x = f.cross(up).normalized()
    y = x.cross(f).normalized()
    rot = Matrix((x, y, -f)).transposed()
    return Matrix.Translation(p) @ rot.to_4x4()


def setup_camera(scene, cam_spec):
    cd = bpy.data.cameras.new("cam")
    cd.sensor_width = 36
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = 0.05
    cd.clip_end = 3000
    cd.shift_x = cam_spec.get("shift_x", 0)
    cd.shift_y = cam_spec.get("shift_y", 0)
    if cam_spec["type"] == "ortho":
        cd.type = "ORTHO"
    cam = bpy.data.objects.new("cam", cd)
    cam["_helper"] = True
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.rotation_mode = "QUATERNION"
    # 镜头横移可以随时间变：shift_x_from 是起始值，shift_x_t 是 [开始秒, 结束秒]，期间平滑过渡到 shift_x。
    # 用来接上前一个镜头（例如 S00b 接 S00a：前一镜没有横移，这一镜开头两秒里慢慢移到 0.16）。
    sx_to = cam_spec.get("shift_x", 0)
    sx_from = cam_spec.get("shift_x_from", sx_to)
    sx_t = cam_spec.get("shift_x_t", [0, 0])
    for fr in range(1, N + 1):
        pos, tgt, lens, scale, up = camera_at(cam_spec, (fr - 1) / FPS)
        cam.matrix_world = look_matrix(pos, tgt, up)
        cam.keyframe_insert("location", frame=fr)
        cam.keyframe_insert("rotation_quaternion", frame=fr)
        if sx_from != sx_to:
            t = (fr - 1) / FPS
            x = min(1.0, max(0.0, (t - sx_t[0]) / max(1e-6, sx_t[1] - sx_t[0])))
            cd.shift_x = sx_from + (sx_to - sx_from) * x * x * (3 - 2 * x)
            cd.keyframe_insert("shift_x", frame=fr)
        if cam_spec["type"] == "ortho":
            cd.ortho_scale = scale
            cd.keyframe_insert("ortho_scale", frame=fr)
        else:
            cd.lens = lens
            cd.keyframe_insert("lens", frame=fr)
    return cam


# ---------------------------------------------------------------- 渲染设置
def setup_render(scene, previs):
    R = SPEC["render"]
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, N
    scene.render.film_transparent = R["film_transparent"]
    scene.view_settings.view_transform = R["view_transform"]
    scene.view_settings.look = R["look"]
    scene.view_settings.exposure = R.get("exposure", 0.0)  # 封面的蓝调时刻要提亮一点；镜头表没写就是 0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.compression = 15
    if previs:
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.render.resolution_x, scene.render.resolution_y = 960, 540
        sh = scene.display.shading
        sh.light = "STUDIO"
        sh.color_type = "MATERIAL"
        sh.show_shadows = True
        sh.show_cavity = True
        scene.display.render_aa = "8"
        return
    scene.render.engine = "CYCLES"
    scene.render.resolution_x, scene.render.resolution_y = SPEC["resolution"]
    scene.render.resolution_percentage = args.scale
    c = scene.cycles
    c.samples = args.samples or R["samples"]
    c.use_adaptive_sampling = True
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces = R["max_bounces"]
    c.transparent_max_bounces = R["transparent_max_bounces"]
    scene.render.use_persistent_data = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            c.device = "GPU"
            log(f"显卡 {kind}：{[d.name for d in gpus]}")
            break
    else:
        log("没有可用显卡，用 CPU")


# ---------------------------------------------------------------- 锚点
def resolve_anchor(scene, name, spec):
    follow = None
    if isinstance(spec, list):
        point = g2b(spec)
        follow = name
    elif "object" in spec:
        o = bpy.data.objects[spec["object"]]
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        point = sum(pts, Vector()) / 8
        if "y" in spec:
            point.z = spec["y"]
    else:
        point = g2b(spec["point"])
        follow = spec.get("follows")
    empty = None
    for e, sel in _movers:
        if follow and (sel.get("wing") == follow or f"skin_face:{sel.get('skin_face')}" == follow):
            empty = e
    return point, empty


def write_anchors(scene, frames, out):
    anchors = SHOT.get("anchors")
    if not anchors:
        return
    pts = {k: resolve_anchor(scene, k, v) for k, v in anchors.items()}
    rows = {}
    for fr in frames:
        scene.frame_set(fr)
        row = {}
        for k, (p, e) in pts.items():
            q = p + (e.location if e else Vector())
            v = world_to_camera_view(scene, scene.camera, q)
            row[k] = [round(v.x, 4), round(1 - v.y, 4), v.z > 0]
        rows[fr] = row
    out.mkdir(parents=True, exist_ok=True)
    (out / "anchors.json").write_text(json.dumps({"fps": FPS, "frames": rows}, ensure_ascii=False))
    log(f"锚点写入 {out / 'anchors.json'}")


# ---------------------------------------------------------------- 主流程
def plate_frames(plate):
    if plate and "range" in plate:
        a, b = plate["range"]
        return frame_of(a), (N if b >= SHOT["seconds"] else frame_of(b))
    return 1, N


plates = SHOT.get("plates") or [None]
if args.plate:
    plates = [p for p in plates if p and p["name"] == args.plate]
    if not plates:
        sys.exit(f"[shot] {args.shot} 没有底片 {args.plate}")

for plate in plates:
    previs = args.mode == "previs"
    _movers.clear()
    scene = build(plate)
    setup_light(scene, (plate or {}).get("light") or SHOT.get("light", "exterior"))
    for a in SHOT.get("actions", []) + (plate or {}).get("actions", []):
        ACTIONS[a["type"]](scene, a, previs)
    setup_camera(scene, (plate or {}).get("camera") or SHOT["camera"])
    setup_render(scene, previs)

    tag_name = args.shot + (f"_{plate['name']}" if plate else "")
    lo, hi = plate_frames(plate)
    if args.range:
        lo, hi = max(lo, args.range[0]), min(hi, args.range[1])
    if args.frames:
        frames = [int(x) for x in args.frames.split(",")]
    elif args.step:
        frames = sorted(set(range(lo, hi + 1, args.step)) | {hi})
    elif previs:
        frames = sorted({lo, (lo + hi) // 2, hi})
    else:
        frames = list(range(lo, hi + 1))

    if args.mode == "anchors":
        write_anchors(scene, frames, Path(args.out or PKG / "renders") / tag_name)
        continue
    out = Path(args.out or PKG / ("previs" if previs else "renders")) / tag_name
    out.mkdir(parents=True, exist_ok=True)
    if not previs and SHOT.get("anchors"):
        write_anchors(scene, frames, out)
    for fr in frames:
        target = out / f"{fr:04d}.png"
        if (not previs or args.step) and target.exists():
            continue
        t = time.time()
        scene.frame_set(fr)
        scene.render.filepath = str(target)
        bpy.ops.render.render(write_still=True)
        log(f"{tag_name} 帧 {fr} 用时 {time.time() - t:.1f}s")
