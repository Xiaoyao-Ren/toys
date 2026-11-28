#!/usr/bin/env python3
"""给粗剪（全片动态分镜）准备素材。可以反复跑，只补做有变化的部分。

用法（在哪个文件夹里跑都行）：
  ~/.local/share/mamba/envs/asr/bin/python 动画方案/脚本/make_rough.py

做四件事，结果都放进 Remotion 工程（样片/remotion）：
1. 预演帧：三维渲染/previs_粗剪/<镜头>/####.png（透明底）垫上纸色，转成 JPG，
   放到 public/film/previs/<镜头>/####.jpg。源文件没了的 JPG 会删掉。
2. 照片：明信片用 素材_第0章/原图/ 里的 Commons 原图（2026-11-25 下载，每张约 1500×1000），
   裁掉四周白边后放到 public/film/photos/；原图缺哪张，就退回从联系表
   素材_第0章/明信片候选_36张.jpg 里裁缩略图。另有法古斯工厂照片（H0f）和
   校舍 2019 年夜景（S08f），长边缩到 2880 像素。
3. 旁白：按 timeline.json 把每段旁白放到它在全片里的位置，合成一条
   public/film/vo_mix.wav（24 kHz 单声道）。每段首尾各有 10 毫秒淡入淡出，防止爆音。
4. 数据：把 timeline.json、subs.json、script_data.json 和上面几项的清单合成
   src/film/data/film.json，粗剪合成（src/film/RoughCut.tsx）只读这一个文件。
5. 正式渲染帧（2026-11-25 加）：不复制，只在 public/film/renders 放一个指向
   三维渲染/renders 的链接；film.json 里每个三维镜头多记两项：renders（各层底片的
   起止帧）和 render_anchors（正式渲染算的逐帧锚点）。精剪合成（src/film/Film.tsx）用这两项。

改了配音、时间表、字幕或预演后，重跑这个脚本，再重渲粗剪。
"""
import array
import json
import shutil
import wave
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "动画方案/脚本"
PREVIS = ROOT / "三维渲染/previs_粗剪"
RENDERS = ROOT / "三维渲染/renders"
SHEET = ROOT / "动画方案/素材_第0章/明信片候选_36张.jpg"
ORIG = ROOT / "动画方案/素材_第0章/原图"
END_PHOTO = ROOT / "动画方案/素材_结尾"
PUB = ROOT / "样片/remotion/public/film"
DATA = ROOT / "样片/remotion/src/film/data/film.json"
PAPER = (0xEF, 0xEB, 0xE1)
RATE = 24000

timeline = json.loads((SCRIPT / "timeline.json").read_text(encoding="utf-8"))
subs = json.loads((SCRIPT / "subs.json").read_text(encoding="utf-8"))["shots"]
script = json.loads((SCRIPT / "script_data.json").read_text(encoding="utf-8"))
FPS = timeline["fps"]

# 分镜脚本里每个镜头的文字说明
script_shots = {}


def walk(o):
    if isinstance(o, dict):
        if "id" in o and "picture" in o:
            script_shots[o["id"]] = o
        for v in o.values():
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)


walk(script)
if isinstance(subs, list):
    subs = {s["id"]: s for s in subs}

# ── 1. 预演帧 ─────────────────────────────────────────────
previs_out = PUB / "previs"
previs_out.mkdir(parents=True, exist_ok=True)
plates = {}  # 文件夹名 -> 帧号列表
made = 0
for d in sorted(p for p in PREVIS.iterdir() if p.is_dir()) if PREVIS.exists() else []:
    out = previs_out / d.name
    out.mkdir(exist_ok=True)
    pngs = sorted(d.glob("[0-9][0-9][0-9][0-9].png"))
    keep = set()
    for png in pngs:
        jpg = out / (png.stem + ".jpg")
        keep.add(jpg.name)
        if jpg.exists() and jpg.stat().st_mtime >= png.stat().st_mtime:
            continue
        im = Image.open(png).convert("RGBA")
        bg = Image.new("RGBA", im.size, PAPER + (255,))
        Image.alpha_composite(bg, im).convert("RGB").save(jpg, quality=88)
        made += 1
    for old in out.glob("*.jpg"):
        if old.name not in keep:
            old.unlink()
    plates[d.name] = [int(p.stem) for p in pngs]
for old in previs_out.iterdir():
    if old.is_dir() and old.name not in plates:
        shutil.rmtree(old)
print(f"预演帧：{len(plates)} 个文件夹，共 {sum(map(len, plates.values()))} 帧，新转 {made} 帧")

# ── 2. 照片（明信片：联系表第几行、第几列，从 0 数；原图文件名前缀）────────────
TILES = {
    "pirna-1905": (1, 2, "皮尔纳 · 1905", "05912-Pirna"),
    "wurzen-1903": (0, 2, "武尔岑 · 1903", "02911-Wurzen"),
    "freiberg-1903": (0, 5, "弗赖贝格 · 1903", "03549-Freiberg"),
    "bischofswerda-1903": (1, 1, "比绍夫斯韦达 · 1903", "04615-Bischofswerda"),
    "meissen-1907": (1, 5, "迈森 · 1907", "08661-Mei"),
    "marienberg-1910": (3, 2, "马林贝格 · 1910", "11519-Marienberg"),
    "wittenberg-1911": (3, 5, "维滕贝格 · 1911", "12849-Wittenberg"),
    "hartha-1913": (5, 1, "哈尔塔 · 1913", "16659-Hartha"),
    "kamenz-1911": (3, 4, "卡门茨 · 1911", "12548-Kamenz"),
    "radeberg-1913": (4, 3, "拉德贝格 · 1913", "15483-Radeberg"),
}
photos = {}
photo_out = PUB / "photos"
photo_out.mkdir(parents=True, exist_ok=True)


def trim(im, level=18):
    """收紧四周接近白色的边。"""
    box = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).point(lambda v: 255 if v > level else 0).getbbox()
    return im.crop(box) if box else im


def put(name, im, caption, longest=None):
    if longest and max(im.size) > longest:
        im.thumbnail((longest, longest), Image.LANCZOS)
    im.save(photo_out / f"{name}.jpg", quality=92)
    photos[name] = {"src": f"film/photos/{name}.jpg", "w": im.width, "h": im.height, "caption": caption}


sheet = Image.open(SHEET).convert("RGB")
cw, ch = sheet.width / 6, sheet.height / 6
n_orig = 0
for name, (row, col, caption, prefix) in TILES.items():
    found = sorted(ORIG.glob(prefix + "*.jpg")) if ORIG.exists() else []
    if found:
        put(name, trim(Image.open(found[0]).convert("RGB")), caption)
        n_orig += 1
        continue
    # 没有原图：从联系表裁。每格下面约 30 像素是编号，裁掉；再把四周的白边收紧。
    cell = sheet.crop((round(col * cw) + 2, round(row * ch) + 2, round((col + 1) * cw) - 2, round((row + 1) * ch) - 32))
    put(name, trim(cell), caption)
print(f"明信片：{len(TILES)} 张，其中原图 {n_orig} 张" + ("" if n_orig == len(TILES) else "，其余是联系表缩略图"))
fagus = sorted(ORIG.glob("1911-1914*Fagus-Werk*.jpg")) if ORIG.exists() else []
if fagus:
    put("fagus-1912", Image.open(fagus[0]).convert("RGB"), "法古斯工厂，阿尔费尔德 · 约 1912", 2880)
night = sorted(END_PHOTO.glob("Erleuchtete Fassadenseite*.jpg")) if END_PHOTO.exists() else []
if night:
    put("bauhaus-2019-night", Image.open(night[0]).convert("RGB"), "包豪斯校舍 · 2019", 2880)
print("法古斯照片：" + ("有" if fagus else "缺") + "；校舍夜景：" + ("有" if night else "缺"))
# 开头 S00a 的三张现状照片（2026-11-26 加，旁白“白墙、平屋顶、一大面玻璃”时依次出现），裁成 3:2。
START_PHOTO = ROOT / "动画方案/素材_开头"
for name, fn, fx, fy, caption in (
    ("today-wall-2019", "Bauhausgebäude Dessau - Atelierhaus.jpg", 0.5, 0.5, "白墙"),
    ("today-roof-2020", "2020-09-18-Bauhaus-Dessau.jpg", 0.5, 0.35, "平屋顶"),
    ("today-glass-2019", "Fassade des Bauhausgebädes, Dessau 2019.jpg", 0.5, 0.3, "一大面玻璃"),
):
    if (START_PHOTO / fn).exists():
        im = Image.open(START_PHOTO / fn).convert("RGB")
        w, h = im.size
        cw, ch = (w, round(w / 1.5)) if w / h < 1.5 else (round(h * 1.5), h)
        x0 = round((w - cw) * fx)
        y0 = round((h - ch) * fy)
        put(name, im.crop((x0, y0, x0 + cw, y0 + ch)), caption, 1200)
# 普劳恩师范学校楼上、阁楼平面（H0d 右侧小图），从 1897 年原图裁出平面部分，不要图例。
PLAUEN = ROOT / "动画方案/素材_第0章/普劳恩师范学校"
for name, fn, box, caption in (
    ("plauen-upper-1897", "Gymnasium Dresden-Plauen 1897 Grundriss 03.jpg", (180, 250, 3330, 1600), "楼上平面 · 1897"),
    ("plauen-attic-1897", "Gymnasium Dresden-Plauen 1897 Grundriss 04.jpg", (780, 180, 1530, 1560), "阁楼平面 · 1897"),
):
    if (PLAUEN / fn).exists():
        put(name, Image.open(PLAUEN / fn).convert("RGB").crop(box), caption)
# 普劳恩的两张原图早就在 public/kit 里（组件库样张用的）。
photos["plauen-1905"] = {"src": "kit/plauen-1905-1.jpg", "w": 1600, "h": 1024, "caption": "普劳恩（德累斯顿）· 1905"}
photos["plauen-plan-1897"] = {"src": "kit/plauen-grundriss-02.jpg", "w": 2400, "h": 1742, "caption": "普劳恩王家师范学校 · 底层平面 · 1897"}

# ── 3. 旁白合成一条 ───────────────────────────────────────
total = timeline["total_frames"]
mix = array.array("h", bytes(2 * total * RATE // FPS))
FADE = RATE // 100
for sh in timeline["shots"]:
    vo = sh.get("vo")
    if not vo:
        continue
    with wave.open(str(ROOT / vo["file"])) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (RATE, 1, 2), vo["file"]
        src = array.array("h", w.readframes(w.getnframes()))
    a = round(vo["in_s"] * RATE)
    clip = src[a : a + round(vo["len_s"] * RATE)]
    for i in range(min(FADE, len(clip) // 2)):
        clip[i] = clip[i] * i // FADE
        clip[-1 - i] = clip[-1 - i] * i // FADE
    start = (sh["from"] + vo["at"]) * RATE // FPS
    assert start + len(clip) <= len(mix), sh["id"]
    mix[start : start + len(clip)] = clip
with wave.open(str(PUB / "vo_mix.wav"), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes(mix.tobytes())
print(f"旁白：{len(mix) / RATE:.1f} 秒 -> {PUB / 'vo_mix.wav'}")

# ── 5. 正式渲染帧：链接 + 清单 ─────────────────────────────
link = PUB / "renders"
if not link.is_symlink():
    link.symlink_to(Path("../../../../三维渲染/renders"))
renders = {}  # 文件夹名 -> (起帧, 止帧)
gaps = []
for d in sorted(p for p in RENDERS.iterdir() if p.is_dir()) if RENDERS.exists() else []:
    nums = sorted(int(p.stem) for p in d.glob("[0-9][0-9][0-9][0-9].png"))
    if not nums:
        continue
    if nums[-1] - nums[0] + 1 != len(nums):
        gaps.append(d.name)
    renders[d.name] = (nums[0], nums[-1])
print(f"正式渲染：{len(renders)} 个文件夹" + (f"，有缺帧：{' '.join(gaps)}" if gaps else "，没有缺帧"))


def anchor_rows(path):
    rows = json.loads(path.read_text(encoding="utf-8"))["frames"]
    frs = sorted(int(k) for k in rows)
    keys = list(rows[str(frs[0])])
    return {"frames": frs, "pts": {k: [rows[str(f)][k] for f in frs] for k in keys}}


# ── 4. 数据 ───────────────────────────────────────────────
shots, cues = [], []
for sh in timeline["shots"]:
    sid = sh["id"]
    txt = script_shots[sid]
    sub = subs.get(sid, {})
    tags = sorted(t for t in plates if t == sid or t.startswith(sid + "_"))
    row = {
        "id": sid,
        "title": txt["title"],
        "mode": sh["mode"],
        "from": sh["from"],
        "frames": sh["frames"],
        "picture": txt["picture"],
        "screen": txt.get("screen") or "",
        "clauses": [{"text": c["text"], "from": c["from"], "to": c["to"]} for c in sub.get("clauses", [])],
        # 多层底片按起始帧排序，合成里按这个顺序叠化。
        "plates": sorted(
            ({"tag": t, "lo": plates[t][0], "hi": plates[t][-1], "frames": plates[t]} for t in tags if plates[t]),
            key=lambda p: p["lo"],
        ),
    }
    anchors = PREVIS / sid / "anchors.json"
    if anchors.exists():
        row["anchors"] = anchor_rows(anchors)
    rtags = sorted(t for t in renders if t == sid or t.startswith(sid + "_"))
    row["renders"] = sorted(({"tag": t, "lo": renders[t][0], "hi": renders[t][1]} for t in rtags), key=lambda p: p["lo"])
    ranchors = RENDERS / sid / "anchors.json"
    if ranchors.exists():
        row["render_anchors"] = anchor_rows(ranchors)
    shots.append(row)
    for c in sub.get("cues", []):
        cues.append({"text": c["text"], "from": c["film_from"], "to": c["film_to"]})

DATA.parent.mkdir(parents=True, exist_ok=True)
DATA.write_text(
    json.dumps({"fps": FPS, "total": total, "shots": shots, "cues": cues, "photos": photos}, ensure_ascii=False, indent=1),
    encoding="utf-8",
)
missing = [s["id"] for s in shots if "3D" in s["mode"] and not s["plates"]]
print(f"数据：{len(shots)} 个镜头，{len(cues)} 条字幕 -> {DATA}")
if missing:
    print("还没有预演帧的三维镜头：" + " ".join(missing))
no_render = [s["id"] for s in shots if "3D" in s["mode"] and not s["renders"]]
if no_render:
    print("还没有正式渲染帧的三维镜头：" + " ".join(no_render))
