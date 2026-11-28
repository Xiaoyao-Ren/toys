"""逐镜头生成旁白：Qwen3-TTS 1.7B 声音克隆，参考声音是试听时选定的 01 号“设计男声”。

  python3 动画方案/脚本/make_vo.py            # 生成全部（已存在的跳过，可断点续跑）
  python3 动画方案/脚本/make_vo.py S03b H0c   # 只重做这几段（先删掉旧文件或加 --force）

- 参考声音：配音/参考声音/ref_01_qwen3设计男声_13s.wav（从 01 号试听截取前 13.45 秒）。
  每段都用同一段参考声音克隆，保证全片音色一致；不再用“文字描述设计声音”，那样每次生成的声音都不一样。
- 调用的是 Qwen 官方在 Hugging Face 上的免费演示（https://huggingface.co/spaces/Qwen/Qwen3-TTS），
  模型许可 Apache-2.0。演示有免费额度，用完会报错，过一段时间再跑即可（已生成的会跳过）。
- 输出：配音/v1_1.7B/<镜头>.wav（24 kHz 单声道，原样保存，不做处理）。
"""
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tts_gr as gr  # noqa: E402

PLAN = Path(__file__).resolve().parent.parent
# 环境变量 VO_SRC 可换成别的旁白稿（相对 动画方案/），例如 VO_SRC=旁白_配音用_v3.txt；check_vo.py 也读这里。
SRC = PLAN / os.environ.get("VO_SRC", "旁白_配音用_v2.txt")
OUT = PLAN / "配音" / "v1_1.7B"
REF = PLAN / "配音" / "参考声音" / "ref_01_qwen3设计男声_13s.wav"
REF_TEXT = "可它是世界文化遗产。一九三八年，纽约现代艺术博物馆的馆长写道：在建筑上，它是二十年代最重要的一座。这么普通的样子，凭什么？"
SPACE = "https://qwen-qwen3-tts.hf.space"


def segments(src=None):
    """读旁白稿，返回 [{id, title, text}]。src 不给就用 SRC。"""
    segs, cur = [], None
    for line in (src or SRC).read_text(encoding="utf-8").splitlines():
        m = re.match(r"#\s+([A-Z]\d+[a-z]?)\s+(.*)", line)
        if m:
            cur = {"id": m.group(1), "title": m.group(2), "text": ""}
            segs.append(cur)
        elif line.startswith("#") or not line.strip():
            cur = None if not line.strip() else cur
        elif cur is not None:
            cur["text"] += line.strip()
    return [s for s in segs if s["text"]]


def main(argv):
    force = "--force" in argv
    only = [a for a in argv if not a.startswith("--")]
    OUT.mkdir(parents=True, exist_ok=True)
    segs = segments()
    if only:
        segs = [s for s in segs if s["id"] in only]
    print(f"[vo] {len(segs)} 段", flush=True)
    for s in segs:
        out = OUT / f"{s['id']}.wav"
        if out.exists() and not force:
            continue
        for attempt in range(3):
            t0 = time.time()
            try:
                ref = gr.upload(SPACE, str(REF))
                gr.call(SPACE, "/generate_voice_clone", [ref, REF_TEXT, s["text"], "Chinese", False, "1.7B"], str(out))
                print(f"[vo] {s['id']} {len(s['text'])} 字 {time.time() - t0:.0f}s", flush=True)
                break
            except Exception as e:  # 额度用完或演示忙
                msg = str(e)
                print(f"[vo] {s['id']} 失败（第 {attempt + 1} 次）：{msg[:300]}", flush=True)
                if "quota" in msg.lower() or "exceeded" in msg.lower():
                    sys.exit("[vo] 免费额度用完，过一段时间再跑；已生成的会跳过")
                time.sleep(20 * (attempt + 1))
        time.sleep(2)


if __name__ == "__main__":
    main(sys.argv[1:])
