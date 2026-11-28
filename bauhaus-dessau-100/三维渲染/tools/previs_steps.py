#!/usr/bin/env python3
"""粗剪用的步进预演：每个镜头每隔几帧出一帧（Workbench，960×540），存到 previs_粗剪/<镜头>[_<底片>]/####.png。

用法（在“三维渲染”文件夹里）：
  python3 tools/previs_steps.py              全部镜头，每 6 帧一帧，同时开 2 个 Blender
  python3 tools/previs_steps.py S01c S02b    只做这几个
  STEP=12 JOBS=1 python3 tools/previs_steps.py

已存在的帧会跳过，所以断了可以接着跑。改过镜头表里某个镜头的机位、动作或时长后，先删掉它在
previs_粗剪/ 里的文件夹再跑。每个 Blender 约占 1.7 GB 内存（2026-11-10 在 S02b 上量的），
8 GB 的机器最多同时开 2 个，同时不要开 Remotion Studio 和浏览器。
"""
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
BL = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
STEP = int(os.environ.get("STEP", 6))
JOBS = int(os.environ.get("JOBS", 2))
OUT = PKG / "previs_粗剪"

spec = json.loads((PKG / "shots.json").read_text(encoding="utf-8"))
ids = sys.argv[1:] or [s["id"] for s in spec["shots"]]
# 长镜头先跑，两个进程的总时间更均匀
ids.sort(key=lambda i: -next(s["seconds"] for s in spec["shots"] if s["id"] == i))
OUT.mkdir(exist_ok=True)
log = (OUT / "log.txt").open("a", encoding="utf-8")


def run(sid):
    t = time.time()
    p = subprocess.run(
        [BL, "-b", "--factory-startup", "--python", "blender/shot.py", "--",
         "--shot", sid, "--mode", "previs", "--step", str(STEP), "--out", str(OUT)],
        cwd=PKG, capture_output=True, text=True)
    lines = [l for l in p.stdout.splitlines() if "[shot]" in l or "Error" in l or "Traceback" in l]
    bad = p.returncode != 0 or any("Error" in l or "Traceback" in l for l in lines)
    log.write("\n".join(lines) + "\n")
    log.flush()
    print(f"{'失败' if bad else '完成'} {sid}  {time.time() - t:.0f} 秒  {sum('用时' in l for l in lines)} 帧", flush=True)
    return bad


with ThreadPoolExecutor(JOBS) as ex:
    failed = [i for i, bad in zip(ids, ex.map(run, ids)) if bad]
print("全部完成" if not failed else f"失败的镜头：{' '.join(failed)}（看 {OUT / 'log.txt'}）", flush=True)
sys.exit(1 if failed else 0)
