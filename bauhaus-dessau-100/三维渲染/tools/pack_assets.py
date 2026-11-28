"""把 shots.json 用到的模型从各个素材包收进 三维渲染/assets/，让这个文件夹可以整个拷到云端。

  python3 tools/pack_assets.py
同一块硬盘上用硬链接（不占额外空间），否则复制。写 assets/SOURCES.json 记录来源和 SHA-256。
city_boxes.glb 由 tools/make_city.py 生成，不在这里收。
"""
import hashlib, json, os, shutil
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
ROOT = PKG.parent
R3 = "素材_Codex_第三轮/1926_第三轮补充"
SOURCES = {
    "bauhaus_1926_round3.glb": f"{R3}/models/bauhaus_1926_round3.glb",
    "site.glb": f"{R3}/models/site.glb",
    "trees.glb": f"{R3}/models/trees.glb",
    "auditorium.glb": f"{R3}/models/hero/auditorium.glb",
    "borrowed_light.glb": f"{R3}/models/hero/borrowed_light.glb",
    "borrowed_light_section.glb": f"{R3}/models/hero/borrowed_light_section.glb",
    "bridge_section_closed.glb": f"{R3}/models/hero/bridge_section_closed.glb",
    "workshop_nw_corner_face.glb": f"{R3}/models/hero/workshop_nw_corner_face.glb",
    "studio_room.glb": "素材_Codex_20261108/1926_室内近景版/models/hero/studio_room.glb",
    "Bauhaus_1926_neutral_materials.blend": f"{R3}/materials/Bauhaus_1926_neutral_materials.blend",
}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


out = PKG / "assets"
out.mkdir(exist_ok=True)
record = {}
for name, rel in SOURCES.items():
    src, dst = ROOT / rel, out / name
    if not src.exists():
        raise SystemExit(f"缺少 {src}")
    if not dst.exists():
        try:
            os.link(src, dst)
        except OSError:
            shutil.copy2(src, dst)
    record[name] = {"from": rel, "sha256": sha(dst), "bytes": dst.stat().st_size}
    print(f"{name:40s} {record[name]['bytes'] / 1e6:6.1f} MB")
(out / "SOURCES.json").write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
