"""核对 shots.json 的时长和三维镜头清单是否与 动画方案/脚本/script_data.json 一致。只在本机用。

  python3 tools/sync_check.py
"""
import json
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
spec = json.loads((PKG / "shots.json").read_text(encoding="utf-8"))
data = json.loads((PKG.parent / "动画方案/脚本/script_data.json").read_text(encoding="utf-8"))
script = {s["id"]: s for ch in data["chapters"] for s in ch["shots"] if "3D" in s["mode"]}
shots = {s["id"]: s for s in spec["shots"]}
ok = True
for i in sorted(set(script) | set(shots)):
    a, b = script.get(i), shots.get(i)
    if a is None:
        print(f"{i}: shots.json 有，脚本里已不是三维镜头"); ok = False
    elif b is None:
        print(f"{i}: 脚本里有，shots.json 缺"); ok = False
    elif a["dur"] != b["seconds"]:
        print(f"{i}: 脚本 {a['dur']} 秒，shots.json {b['seconds']} 秒"); ok = False
print("一致" if ok else "有出入")
print(f"三维镜头 {len(shots)} 个，共 {sum(s['seconds'] for s in spec['shots'])} 秒")
