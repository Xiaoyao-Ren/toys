"""核对生成的旁白，并拼一条试听音轨。

  python3 动画方案/脚本/check_vo.py v1_0.6B      # 参数是 配音/ 下的文件夹名

1. 逐段语音识别（Qwen3-ASR 官方免费演示），和配音稿逐字比对，结果缓存在 配音/v1/asr.json；
   重新生成某段后删掉它在 asr.json 里的条目再跑。
2. 量每段时长，和分镜脚本里这个镜头的时长比，余量小于 1.5 秒标“偏紧”，放不下标“超长”。
3. 每段统一响度（-16 LUFS，只用于试听，原文件不动），段内间隔 0.8 秒、换段落间隔 1.6 秒，
   拼成 配音/v1/全片旁白_试听.m4a，并写出每段在试听音轨里的起始时间，方便按时间提意见。
输出：配音/<文件夹>/核对.md、全片旁白_试听.m4a。
"""
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_vo  # noqa: E402
import tts_gr as gr  # noqa: E402

PLAN = Path(__file__).resolve().parent.parent
V = PLAN / "配音" / (sys.argv[1] if len(sys.argv) > 1 else "v1_0.6B")
BIN = Path(os.environ.get("MUSIC_ENV", Path.home() / ".local/share/mamba/envs/music")) / "bin"
FFMPEG, FFPROBE = str(BIN / "ffmpeg"), str(BIN / "ffprobe")
ASR = "https://qwen-qwen3-asr.hf.space"
MARGIN = 1.5
GAP_IN, GAP_SECTION = 0.8, 1.6
PUNCT = re.compile(r"[\s，。、；：？！“”‘’「」（）()…—\-·,.;:?!\"']")


def dur(p):
    return float(subprocess.check_output([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(p)]).decode())


def asr(p):
    """演示偶尔返回空错误（null），多半是免费 GPU 额度用完；重试两次就放弃，留到下次跑。"""
    for k in range(3):
        try:
            return _asr(p)
        except Exception:
            if k == 2:
                raise
            time.sleep(15)


def _asr(p):
    res = gr.call(ASR, "/transcribe", [gr.upload(ASR, str(p)), "Chinese", False])
    texts = [x for x in res if isinstance(x, str) and re.search(r"[一-鿿]", x)]
    return max(texts, key=len) if texts else ""


def diffs(a, b):
    a, b = PUNCT.sub("", a), PUNCT.sub("", b)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
        if op != "equal":
            out.append(f"{a[i1:i2] or '∅'}→{b[j1:j2] or '∅'}")
    return out, difflib.SequenceMatcher(None, a, b).ratio()


def tc(s):
    return f"{int(s // 60)}:{s % 60:04.1f}"


def main():
    data = json.loads((PLAN / "脚本" / "script_data.json").read_text(encoding="utf-8"))
    shot = {}
    for ch in data["chapters"]:
        for s in ch["shots"]:
            shot[s["id"]] = (s["dur"], ch["name"])
    cache_p = V / "asr.json"
    cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}

    rows, parts, t, prev_ch = [], [], 0.0, None
    tmp = Path(tempfile.mkdtemp())
    for s in make_vo.segments():
        p = V / f"{s['id']}.wav"
        if not p.exists():
            rows.append((s, None, None, "缺", "", 0))
            continue
        d = dur(p)
        if cache.get(s["id"]) is None:
            try:
                cache[s["id"]] = asr(p)
            except Exception as e:
                print(f"[check] {s['id']} 识别失败：{str(e)[:200]}", flush=True)
                cache[s["id"]] = None
            cache_p.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
        heard = cache[s["id"]]
        dl, ratio = diffs(s["text"], heard) if heard else (["（没识别）"], 0)
        sd, ch = shot.get(s["id"], (None, ""))
        # 试听音轨：统一响度
        n = tmp / f"{s['id']}.wav"
        subprocess.run([FFMPEG, "-v", "error", "-y", "-i", str(p), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-ar", "48000", "-ac", "1", str(n)], check=True)
        gap = 0 if prev_ch is None else (GAP_SECTION if ch != prev_ch else GAP_IN)
        if gap:
            g = tmp / f"gap_{len(parts)}.wav"
            subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
                            "-t", str(gap), str(g)], check=True)
            parts.append(g)
            t += gap
        start = t
        parts.append(n)
        t += dur(n)
        prev_ch = ch
        rows.append((s, d, sd, start, dl, ratio))

    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{x}'\n" for x in parts), encoding="utf-8")
    m4a = V / "全片旁白_试听.m4a"
    subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c:a", "aac", "-b:a", "160k", str(m4a)], check=True)

    size = (re.search(r"\d+(?:\.\d+)?B", V.name) or [V.name])[0]
    L = [f"# 旁白 {V.name} 核对", "",
         f"声音：Qwen3-TTS {size} 克隆，参考声音是试听 01 号“设计男声”的前 13.45 秒。",
         f"试听音轨：`全片旁白_试听.m4a`，共 {tc(t)}。段内间隔 {GAP_IN} 秒，换段落 {GAP_SECTION} 秒；响度统一到 -16 LUFS（只用于试听）。",
         f"“余量”= 镜头时长 − 这段旁白时长；少于 {MARGIN} 秒标“偏紧”，负数标“超长”，配音定稿后统一调镜头时长。",
         "“识别差异”是语音识别和配音稿对不上的字，箭头左边是稿子，右边是听到的；同音字多半是识别的问题，要以耳朵为准。", "",
         "| 试听时间 | 镜头 | 内容 | 字数 | 旁白秒 | 镜头秒 | 余量 | 识别差异 |", "|---|---|---|---|---|---|---|---|"]
    tight = over = 0
    for s, d, sd, start, dl, ratio in rows:
        if d is None:
            L.append(f"| — | {s['id']} | {s['title']} | {len(s['text'])} | 缺 | | | |")
            continue
        m = sd - d if sd else None
        flag = ""
        if m is not None and m < 0:
            flag, over = " **超长**", over + 1
        elif m is not None and m < MARGIN:
            flag, tight = " 偏紧", tight + 1
        L.append(f"| {tc(start)} | {s['id']} | {s['title']} | {len(PUNCT.sub('', s['text']))} | {d:.1f} | {sd} | "
                 f"{m:+.1f}{flag} | {'、'.join(dl) if dl else '—'} |")
    total_vo = sum(r[1] for r in rows if r[1])
    L += ["", f"旁白净时长 {tc(total_vo)}；偏紧 {tight} 段，超长 {over} 段。"]
    (V / "核对.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"[check] 试听音轨 {tc(t)}，旁白 {tc(total_vo)}，偏紧 {tight}，超长 {over}", flush=True)


if __name__ == "__main__":
    main()
