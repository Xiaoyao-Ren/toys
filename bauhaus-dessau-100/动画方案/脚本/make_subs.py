"""量出每一句旁白在音频里的起止时间，生成字幕。

  ~/.local/share/mamba/envs/asr/bin/python 动画方案/脚本/make_subs.py

做法（不用强制对齐模型，只用本机已有的 Qwen3-ASR-0.6B）：
1. 用 ffmpeg 的 silencedetect 找出每段旁白里的停顿（低于 -38 dB、长于 0.12 秒），把音频切成一段段连续的语音。
2. 每段语音单独做语音识别，识别结果缓存在 配音/<文件夹>/asr_chunks.json（重跑不再识别）。
3. 把识别出的字和配音稿逐字对齐，于是每个停顿都落在配音稿的某两个字之间。
   很短、识别不出字的小段（气口、底噪）不参与对齐。
4. 配音稿按标点分成小句。小句的边界正好有停顿的，用停顿的时间；没有停顿的，按字数在那段语音里折算。
5. 小句合并成一行不超过 MAX 个字的字幕。

输出：
- 动画方案/脚本/subs.json     小句时间、字幕（镜头内帧号和全片帧号），给 Remotion 和对齐三维动作用
- 动画方案/字幕_粗剪.srt       全片字幕，时间按 timeline.json 的全片时间
时间表（timeline.json）或配音变了就重跑。
"""
import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent
ROOT = PLAN.parent
TL = json.loads((HERE / "timeline.json").read_text(encoding="utf-8"))
FPS = TL["fps"]
VO = ROOT / TL["vo_folder"]
CACHE = VO / "asr_chunks.json"
BIN = Path(os.environ.get("MUSIC_ENV", Path.home() / ".local/share/mamba/envs/music")) / "bin"
FFMPEG = str(BIN / "ffmpeg")

NOISE_DB, MIN_PAUSE = -38, 0.12
MAX = 20  # 一行字幕最多几个字
LINGER = 0.30  # 一句说完后字幕再停多久（秒），不超过下一句开始
SPLIT = "，。；：？！、"
END = "。；：？！"
PUNCT = re.compile(r"[\s，。、；：？！“”‘’「」（）()…—\-·,.;:?!\"']")
DIGIT = str.maketrans("0123456789", "零一二三四五六七八九")


def norm(s):
    return PUNCT.sub("", s).translate(DIGIT)


def spoken_texts():
    """配音稿：读法（数字写成汉字）。版本跟 script_data.json 走（v3 起是 旁白_配音用_v3.txt）。"""
    ver = json.loads((HERE / "script_data.json").read_text(encoding="utf-8"))["version"]
    out, cur = {}, None
    for line in (PLAN / f"旁白_配音用_{ver}.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"#\s+([A-Z]\d+[a-z]?)\s+(.*)", line)
        if m:
            cur = m.group(1)
            out[cur] = ""
        elif line.startswith("#") or not line.strip():
            cur = None if not line.strip() else cur
        elif cur is not None:
            out[cur] += line.strip()
    return {k: v for k, v in out.items() if v}


def display_texts():
    """分镜脚本里的写法（数字用阿拉伯数字），字幕用这个。"""
    d = json.loads((HERE / "script_data.json").read_text(encoding="utf-8"))
    out = {}

    def walk(o):
        if isinstance(o, dict):
            if "id" in o and "picture" in o:
                out[o["id"]] = o.get("vo") or ""
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(d)
    return out


def clauses(text):
    """按标点切成小句，返回 [(文字, 结尾标点)]。引号跟着它所在的小句。"""
    out, buf = [], ""
    for ch in text:
        if ch in SPLIT:
            out.append([buf, ch])
            buf = ""
        elif ch in "”’" and not buf and out:
            out[-1][1] += ch  # 句号后面的后引号归上一句
        else:
            buf += ch
    if buf.strip():
        out.append([buf, ""])
    return [(a, b) for a, b in out if norm(a)]


def pauses(wav):
    log = subprocess.run([FFMPEG, "-hide_banner", "-i", str(wav), "-af",
                          f"silencedetect=noise={NOISE_DB}dB:d={MIN_PAUSE}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    total = re.search(r"Duration: (\d+):(\d+):([\d.]+)", log)
    total = int(total.group(1)) * 3600 + int(total.group(2)) * 60 + float(total.group(3))
    if len(ends) < len(starts):
        ends.append(total)
    return list(zip(starts, ends)), total


def speech_chunks(wav):
    ps, total = pauses(wav)
    chunks, t = [], 0.0
    for s, e in ps:
        if s - t > 0.05:
            chunks.append([round(t, 3), round(s, 3)])
        t = e
    if total - t > 0.05:
        chunks.append([round(t, 3), round(total, 3)])
    return chunks


def recognise(todo):
    """todo: {镜头: [[起, 止], …]}，返回 {镜头: [{s, e, text}, …]}。"""
    os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
    os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", "")
    import numpy as np
    import soundfile as sf
    import torch
    from qwen_asr import Qwen3ASRModel

    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    model = Qwen3ASRModel.from_pretrained("Qwen/Qwen3-ASR-0.6B", dtype=torch.bfloat16 if dev == "mps" else torch.float32,
                                          device_map=dev, max_inference_batch_size=4, max_new_tokens=128)
    out = {}
    for sid, chunks in todo.items():
        wav, sr = sf.read(str(VO / f"{sid}.wav"), dtype="float32")
        pad = np.zeros(int(0.25 * sr), dtype="float32")
        clips = []
        for s, e in chunks:
            a, b = max(0, int((s - 0.06) * sr)), min(len(wav), int((e + 0.06) * sr))
            clips.append((np.concatenate([pad, wav[a:b], pad]), sr))
        res = model.transcribe(audio=clips, language="Chinese")
        out[sid] = [{"s": s, "e": e, "text": r.text} for (s, e), r in zip(chunks, res)]
        print(f"[识别] {sid} " + " | ".join(x["text"] for x in out[sid]), flush=True)
    return out


def a_to_s(ops, i):
    """识别文字里的第 i 个字，对应配音稿里的第几个字。"""
    for tag, i1, i2, j1, j2 in ops:
        if i1 <= i < i2:
            if tag == "equal":
                return j1 + (i - i1)
            return j1 + round((i - i1) * (j2 - j1) / (i2 - i1))
        if i == i1 == i2:
            return j1
    return ops[-1][4] if ops else 0


def split_cues(sent):
    """一个整句里的小句合并成几行字幕：每行不超过 MAX，行与行尽量一样长，尽量不在顿号处断行。"""
    n = len(sent)
    ln = [len(c["text"]) + (1 if c["punct"] else 0) for c in sent]
    best = {n: (0.0, [])}
    for i in range(n - 1, -1, -1):
        cand = None
        for j in range(i + 1, n + 1):
            size = sum(ln[i:j])
            if size > MAX and j > i + 1:
                break
            cost = (MAX - min(size, MAX)) ** 2 + (30 if j < n and sent[j - 1]["punct"].startswith("、") else 0)
            cost += best[j][0]
            if cand is None or cost < cand[0]:
                cand = (cost, [j] + best[j][1])
        best[i] = cand
    cuts, out, i = best[0][1], [], 0
    for j in cuts:
        out.append(sent[i:j])
        i = j
    return out


def main():
    spoken, shown = spoken_texts(), display_texts()
    shots = [s for s in TL["shots"] if s.get("vo")]
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    todo = {s["id"]: speech_chunks(VO / f"{s['id']}.wav") for s in shots if s["id"] not in cache}
    if todo:
        print(f"[识别] {len(todo)} 段旁白，共 {sum(len(v) for v in todo.values())} 段语音", flush=True)
        cache.update(recognise(todo))
        CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")

    result = {"about": "由 动画方案/脚本/make_subs.py 生成，不要手改。t0/t1 是音频文件里的秒数；from/to 是镜头内帧号（从 0 开始，to 不含）；"
                       "film_from/film_to 是全片帧号。exact 表示这个边界正好落在一个停顿上（量出来的），否则是按字数折算的。",
              "fps": FPS, "shots": {}}
    srt, warn, n_exact, n_all = [], [], 0, 0
    for shot in shots:
        sid, vo = shot["id"], shot["vo"]
        # 气口、底噪被当成一小段语音时，识别结果是空的或只有一个“嗯”，不参与对齐。
        chunks = [c for c in cache[sid] if not (norm(c["text"]) in ("", "嗯", "呃", "啊") and c["e"] - c["s"] < 0.35)]
        sp, sh = clauses(spoken[sid]), clauses(shown.get(sid) or spoken[sid])
        if len(sp) != len(sh):
            warn.append(f"{sid}: 分镜脚本和配音稿的小句数不一样（{len(sh)} / {len(sp)}），字幕改用配音稿文字")
            sh = sp
        S = norm(spoken[sid])
        A = "".join(norm(c["text"]) for c in chunks)
        ratio = difflib.SequenceMatcher(None, A, S, autojunk=False).ratio()
        if ratio < 0.9:
            warn.append(f"{sid}: 分段识别和配音稿只有 {ratio:.0%} 一致，时间可能不准")
        ops = difflib.SequenceMatcher(None, A, S, autojunk=False).get_opcodes()
        # 每段语音在配音稿里的起止字号
        off, spans = 0, []
        for c in chunks:
            spans.append(a_to_s(ops, off))
            off += len(norm(c["text"]))
        spans.append(len(S))

        def time_at(k, side):
            """配音稿第 k 个字之前的那个时刻。side: 'end' 取前一段语音的结尾，'start' 取后一段的开头。"""
            for i in range(1, len(chunks)):
                if abs(spans[i] - k) <= 1:
                    return (chunks[i - 1]["e"] if side == "end" else chunks[i]["s"]), True
            for i, c in enumerate(chunks):
                a, b = spans[i], spans[i + 1]
                if a <= k <= b:
                    if k == a and i == 0:
                        return c["s"], True
                    if k == b and i == len(chunks) - 1:
                        return c["e"], True
                    return c["s"] + (c["e"] - c["s"]) * (k - a) / max(1, b - a), False
            return chunks[-1]["e"], False

        # 小句时间
        cl, k = [], 0
        for (stext, _), (dtext, punct) in zip(sp, sh):
            n = len(norm(stext))
            t0, e0 = time_at(k, "start")
            t1, e1 = time_at(k + n, "end")
            cl.append({"text": dtext, "punct": punct, "t0": round(t0, 3), "t1": round(max(t1, t0 + 0.05), 3), "exact": [e0, e1]})
            n_all += 2
            n_exact += e0 + e1
            k += n

        # 字幕
        sents, cur = [], []
        for c in cl:
            cur.append(c)
            if c["punct"][:1] in END or not c["punct"]:
                sents.append(cur)
                cur = []
        if cur:
            sents.append(cur)
        cues = []
        for sent in sents:
            for grp in split_cues(sent):
                text = "".join(c["text"] + c["punct"] for c in grp[:-1]) + grp[-1]["text"]
                tail = grp[-1]["punct"]
                text += "".join(ch for ch in tail if ch in "？！”’")
                cues.append({"text": text, "t0": grp[0]["t0"], "t1": grp[-1]["t1"]})

        def to_frame(t):
            return vo["at"] + round((t - vo["in_s"]) * FPS)

        for c in cl:
            c["from"], c["to"] = to_frame(c["t0"]), to_frame(c["t1"])
        for i, c in enumerate(cues):
            nxt = cues[i + 1]["t0"] if i + 1 < len(cues) else None
            end = c["t1"] + LINGER
            if nxt is not None:
                end = nxt if nxt - c["t1"] < 0.6 else min(end, nxt)
            c["from"] = max(0, to_frame(c["t0"]))
            c["to"] = min(shot["frames"], max(c["from"] + 1, to_frame(end)))
            c["film_from"], c["film_to"] = shot["from"] + c["from"], shot["from"] + c["to"]
            srt.append(c)
            if len(c["text"]) > MAX + 2:
                warn.append(f"{sid}: 字幕偏长（{len(c['text'])} 字）：{c['text']}")
        result["shots"][sid] = {"asr_match": round(ratio, 3), "chunks": [[c["s"], c["e"]] for c in chunks],
                                "clauses": cl, "cues": cues}

    (HERE / "subs.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

    def tc(f):
        ms = round(f * 1000 / FPS)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

    (PLAN / "字幕_粗剪.srt").write_text(
        "".join(f"{i}\n{tc(c['film_from'])} --> {tc(c['film_to'])}\n{c['text']}\n\n" for i, c in enumerate(srt, 1)),
        encoding="utf-8")
    print(f"[字幕] {len(result['shots'])} 段旁白，{len(srt)} 行字幕；小句边界 {n_all} 个，其中 {n_exact} 个正好落在停顿上")
    for w in warn:
        print("[注意]", w)


if __name__ == "__main__":
    main()
