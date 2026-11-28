"""按定稿配音的实际长度重排镜头时间。

  python3 动画方案/脚本/retime.py            # 只打印新旧时长对照，不改文件
  python3 动画方案/脚本/retime.py --write    # 写回 script_data.json、三维渲染/shots.json，生成 timeline.json，再重出分镜脚本

定稿配音：配音/v3_1.7B_全片/（Qwen3-TTS 1.7B；2026-11-24 起是 v3：20 段在 Mac mini 上重配，18 段沿用 v1_1.7B_全片）。

规则：
- 镜头原来的时长（dur_plan）是按“每分钟 250 字”估的旁白长度，加上动作和呼吸的余量。
  新时长 = 原时长 + （实测旁白 − 估算旁白），即保留原来设计的余量，只把旁白部分换成实测。
  dur_plan 是按 v2 旁白稿设计的，所以“估算旁白”一直按 旁白_配音用_v2.txt 的字数算（EST_SRC），
  旁白换成 v3 以后余量照旧。
- 镜头可以在 script_data.json 里写 "dur_min": 秒数，表示最短多长（例如 S07c 旁白后要留给音乐、S08f 是重新设计的镜头）。
- 实测旁白 = 音频里第一个有声处到最后一个有声处（前留 0.05 秒、后留 0.15 秒），开头和结尾的空白不算。
- 旁白在镜头里的起点：一般 0.6 秒；每段落第一个镜头 1.2 秒，让镜头运动和音乐先把段落接过来。
  个别镜头要改，在 script_data.json 的该镜头里加 "vo_at": 秒数，再运行一次。
- 旁白结束后至少留 1.0 秒（加上起点，旁白之外合计至少 1.6 秒，不低于脚本原来 1.5 秒的标准）。
- 时长对齐到音乐的拍子：每分钟 96 拍，一拍 = 15 帧（24 帧/秒），所有剪辑点都落在拍点上。
- 三维镜头的相机关键帧、动作、多层底片的时间，按“新时长 ÷ 旧时长”等比缩放，再对齐到整帧。
  shots.json 只改数字，不动排版。重复运行结果不变（比例为 1 时不改）。

输出 timeline.json（给 Remotion 粗剪和成片用）：每个镜头的起始帧、帧数，旁白文件、在镜头里的起始帧、从音频文件第几秒开始取、取多长。
改之前的文件备份在 备份_重排时间前_20261110/。
"""
import array
import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent
ROOT = PLAN.parent
sys.path.insert(0, str(HERE))
from make_vo import segments  # noqa: E402  只读配音稿，不调用在线演示

VO_DIR = PLAN / "配音" / "v3_1.7B_全片"
EST_SRC = PLAN / "旁白_配音用_v2.txt"  # dur_plan 设计时依据的旁白稿
DATA = HERE / "script_data.json"
SHOTS = ROOT / "三维渲染" / "shots.json"
TIMELINE = HERE / "timeline.json"

FPS = 24
BEAT = 15  # 帧；96 拍/分钟
RATE = 250 / 60  # 原来估时长用的语速（字/秒），和 build_script.py 一致
LEAD, LEAD_SECTION = 0.6, 1.2
MIN_TAIL = 1.0
PRE, POST = 0.05, 0.15
SILENCE_DB = -45
TIME_KEYS = {"t", "range", "unhide_at", "each"}


def speech_span(path):
    """返回（第一个有声处，最后一个有声处），单位秒；20 毫秒一格，低于 -45 dBFS 算静音。"""
    with wave.open(str(path)) as w:
        sr, n, width, ch = w.getframerate(), w.getnframes(), w.getsampwidth(), w.getnchannels()
        assert width == 2 and ch == 1, f"{path.name}：只支持 16 位单声道"
        x = array.array("h", w.readframes(n))
    hop = int(sr * 0.02)
    active = []
    for i in range(0, len(x) - hop + 1, hop):
        seg = x[i:i + hop]
        rms = math.sqrt(sum(v * v for v in seg) / hop) / 32768
        active.append(20 * math.log10(rms + 1e-9) > SILENCE_DB)
    idx = [i for i, a in enumerate(active) if a]
    dur = n / sr
    if not idx:
        return 0.0, dur, dur
    return max(0.0, idx[0] * 0.02 - PRE), min(dur, (idx[-1] + 1) * 0.02 + POST), dur


def snap(frames_target, frames_min):
    f = max(BEAT, int(round(frames_target / BEAT)) * BEAT)
    if f < frames_min:
        f = int(math.ceil(frames_min / BEAT)) * BEAT
    return f


def secs(frames):
    return round(frames / FPS, 4)


def plan():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    tts = {s["id"]: s["text"] for s in segments(EST_SRC)}
    rows, t = [], 0
    for ch in data["chapters"]:
        for k, s in enumerate(ch["shots"]):
            old = s.get("dur_plan", s["dur"])
            r = {"id": s["id"], "chapter": ch["id"], "mode": s["mode"], "plan": old, "cur": s["dur"], "from": t}
            if s["vo"]:
                wav = VO_DIR / f"{s['id']}.wav"
                a, b, full = speech_span(wav)
                speech = b - a
                est = len(re.findall(r"[一-鿿A-Za-z]", tts[s["id"]])) / RATE
                lead = s.get("vo_at", LEAD_SECTION if k == 0 else LEAD)
                fmin = max(math.ceil((lead + speech + MIN_TAIL) * FPS), math.ceil(s.get("dur_min", 0) * FPS))
                frames = snap((old + speech - est) * FPS, fmin)
                at = round(lead * FPS)
                r.update(est=est, speech=speech, lead=lead, vo={
                    "file": f"{VO_DIR.relative_to(ROOT).as_posix()}/{wav.name}",
                    "at": at, "in_s": round(a, 3), "len_s": round(speech, 3),
                    "len": int(math.ceil(speech * FPS)), "file_s": round(full, 3)})
                r["tail"] = frames / FPS - lead - speech
            else:
                frames = snap(old * FPS, BEAT)
            r["frames"] = frames
            r["dur"] = secs(frames)
            rows.append(r)
            t += frames
    return data, rows, t


# ---- shots.json：只替换数字，保留手工排版 ----
def parse_with_spans(text):
    """极简 JSON 解析：返回结构，数字替换成 (值, 起, 止) 三元组的 Num 对象。"""
    i = 0

    class Num:
        __slots__ = ("v", "a", "b")

        def __init__(self, v, a, b):
            self.v, self.a, self.b = v, a, b

    def ws():
        nonlocal i
        while text[i] in " \t\r\n":
            i += 1

    def val():
        nonlocal i
        ws()
        c = text[i]
        if c == "{":
            i += 1
            o = {}
            ws()
            if text[i] == "}":
                i += 1
                return o
            while True:
                ws()
                k = val()
                ws()
                assert text[i] == ":"
                i += 1
                o[k] = val()
                ws()
                if text[i] == ",":
                    i += 1
                    continue
                assert text[i] == "}"
                i += 1
                return o
        if c == "[":
            i += 1
            o = []
            ws()
            if text[i] == "]":
                i += 1
                return o
            while True:
                o.append(val())
                ws()
                if text[i] == ",":
                    i += 1
                    continue
                assert text[i] == "]"
                i += 1
                return o
        if c == '"':
            m = re.compile(r'"(?:[^"\\]|\\.)*"').match(text, i)
            i = m.end()
            return json.loads(m.group(0))
        m = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?|true|false|null").match(text, i)
        i = m.end()
        tok = m.group(0)
        if tok in ("true", "false", "null"):
            return json.loads(tok)
        return Num(json.loads(tok), m.start(), m.end())

    return val(), Num


def fmt_num(x):
    x = round(x, 4)
    return str(int(x)) if x == int(x) else f"{x:.4f}".rstrip("0").rstrip(".")


def retime_shots(new_secs, write):
    text = SHOTS.read_text(encoding="utf-8")
    root, Num = parse_with_spans(text)
    edits, report = [], []

    def scale_t(n, f, old, new):
        v = new if n.v == old else round(n.v * f * FPS) / FPS
        if fmt_num(v) != text[n.a:n.b]:
            edits.append((n.a, n.b, fmt_num(v)))

    def walk(o, f, old, new, key=None):
        if isinstance(o, Num):
            if key in TIME_KEYS:
                scale_t(o, f, old, new)
            return
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "keys" and isinstance(v, list) and v and isinstance(v[0], list):
                    for pair in v:  # 动作关键帧 [[秒, 值], ...]
                        scale_t(pair[0], f, old, new)
                elif k in TIME_KEYS and isinstance(v, list):
                    for n in v:
                        scale_t(n, f, old, new)
                else:
                    walk(v, f, old, new, k)
        elif isinstance(o, list):
            for v in o:
                walk(v, f, old, new, key)

    for s in root["shots"]:
        sid = s["id"]
        if sid not in new_secs:
            report.append(f"{sid}：脚本里没有，未改")
            continue
        old, new = s["seconds"].v, new_secs[sid]
        if abs(old - new) < 1e-6:
            continue
        f = new / old
        n = s["seconds"]
        edits.append((n.a, n.b, fmt_num(new)))
        for k, v in s.items():
            if k != "seconds":
                walk(v, f, old, new, k)
        report.append(f"{sid}：{fmt_num(old)} → {fmt_num(new)} 秒（时间 ×{f:.3f}）")
    out = text
    for a, b, rep in sorted(edits, reverse=True):
        out = out[:a] + rep + out[b:]
    json.loads(out)  # 确认还是合法 JSON
    if write and out != text:
        SHOTS.write_text(out, encoding="utf-8")
    return report


def main(argv):
    write = "--write" in argv
    data, rows, total = plan()
    print(f"{'镜头':5} {'原':>5} {'估旁白':>6} {'实测':>5} {'新':>7} {'旁白起':>5} {'尾空':>5}")
    for r in rows:
        if "vo" in r:
            print(f"{r['id']:5} {r['plan']:>5} {r['est']:6.1f} {r['speech']:5.1f} {r['dur']:7.3f} {r['lead']:5.1f} {r['tail']:5.1f}")
        else:
            print(f"{r['id']:5} {r['plan']:>5} {'—':>6} {'—':>5} {r['dur']:7.3f}")
    old_total = sum(r["plan"] for r in rows)
    print(f"原总长 {old_total // 60}:{old_total % 60:02.0f}；新总长 {int(total / FPS) // 60}:{total / FPS % 60:04.1f}（{total} 帧）")

    new_secs = {r["id"]: r["dur"] for r in rows if "3D" in r["mode"]}
    rep = retime_shots(new_secs, write)
    print("\n三维镜头表：" + ("已写回" if write else "预览"))
    for x in rep:
        print("  " + x)
    if not write:
        print("\n只是预览。确认后加 --write 写回。")
        return

    if not any(x.startswith("**按 v3 配音重排时间") for x in data["changes"]):
        data["changes"].insert(0, (
            "**按 v3 配音重排时间（2026-11-24）**：规则和 11-10 那次一样（`脚本/retime.py`），配音换成 `配音/v3_1.7B_全片/`；"
            "余量仍按 v2 稿的估算算，S07c、S08f 另用 dur_min 定最短时长；"
            f"总长 → {int(round(total / FPS)) // 60}:{int(round(total / FPS)) % 60:02d}。三维镜头的机位和动作时间等比缩放。"
            "改之前的文件在 `脚本/备份_v3改稿前_20261124/`。"))
    if not any(x.startswith("**按定稿配音重排时间") for x in data["changes"]):
        data["changes"].insert(0, (
            "**按定稿配音重排时间（2026-11-10）**：配音定稿用 Qwen3-TTS 1.7B（克隆 01 号设计男声，`配音/v1_1.7B_全片/`）。"
            "每个镜头保留原来设计的动作和呼吸余量，只把估算的旁白长度换成实测（`脚本/retime.py`），剪辑点对齐到每分钟 96 拍的拍点；"
            f"总长 {old_total // 60}:{old_total % 60:02.0f} → {int(round(total / FPS)) // 60}:{int(round(total / FPS)) % 60:02d}。"
            "三维镜头的机位和动作时间等比缩放。原时长记在各镜头的 dur_plan；改之前的文件在 `脚本/备份_重排时间前_20261110/`。"))
    by_id = {r["id"]: r for r in rows}
    for ch in data["chapters"]:
        for s in ch["shots"]:
            r = by_id[s["id"]]
            s.setdefault("dur_plan", s["dur"])
            s["dur"] = r["dur"]
            if "vo" in r:
                s["vo_len"] = round(r["speech"], 2)
                s["vo_start"] = round(r["vo"]["at"] / FPS, 3)
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    tl = {
        "about": "由 动画方案/脚本/retime.py 生成，不要手改。帧数都按 24 帧/秒；from 是全片帧号（从 0 开始），"
                 "vo.at 是旁白在镜头内的起始帧，vo.in_s 是从音频文件第几秒开始取，vo.len_s 是取多长（秒）。",
        "fps": FPS, "beat_frames": BEAT, "total_frames": total,
        "vo_folder": VO_DIR.relative_to(ROOT).as_posix(),
        "shots": [{"id": r["id"], "chapter": r["chapter"], "mode": r["mode"], "from": r["from"],
                   "frames": r["frames"], **({"vo": r["vo"]} if "vo" in r else {})} for r in rows],
    }
    TIMELINE.write_text(json.dumps(tl, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"\n已写：{DATA.name}、{SHOTS.relative_to(ROOT)}、{TIMELINE.name}")
    subprocess.run([sys.executable, str(HERE / "build_script.py")], check=True)


if __name__ == "__main__":
    main(sys.argv[1:])
