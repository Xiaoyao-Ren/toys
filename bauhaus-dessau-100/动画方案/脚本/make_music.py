#!/usr/bin/env python3
"""全片配乐：用代码写谱（MIDI），FluidSynth 加 MuseScore_General 音色库合成，再按旁白压低音量。

用法（在哪个文件夹里跑都行；要 numpy，用 asr 环境的 Python）：
  ~/.local/share/mamba/envs/asr/bin/python 动画方案/脚本/make_music.py

依据：分镜脚本 v3 每段的“音乐”一行和“三、音乐”一节——每分钟 96 拍，一拍 15 帧，一小节 60 帧；
有节拍、偏机械感的极简音乐，钢琴、马林巴、钢片琴、拨弦，全片围绕一个短动机变化。
全曲 D 大调。动机是 D–A–E–升F（主音、五度、九度、三度），在每个和弦上按同样的形状排开。
2026-11-26 按用户意见：整体音量抬一点；开头和结尾重写得更抓人、更好听（开头加轻的电子鼓和钟琴，
片尾改成钢琴旋律加弦乐、竖琴）。分镜脚本原来写的“片尾只留钢琴”不再照做。

时间点全部从 样片/remotion/src/film/data/film.json 取（镜头起点、旁白小句的起点），
改了时间表、重跑 make_rough.py 以后再跑这个脚本，音乐会跟着走。

输出：
  动画方案/配乐/配乐.mid            乐谱
  动画方案/配乐/配乐_未压低.wav      合成结果（48 kHz 立体声）
  动画方案/配乐/配乐_试听混音.wav    加上旁白的试听版
  样片/remotion/public/film/music.wav  按旁白压低后的配乐，精剪合成（Film.tsx）直接用
"""
import json
import math
import struct
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "动画方案/配乐"
PUB = ROOT / "样片/remotion/public/film"
SF = Path.home() / ".local/share/soundfonts/MuseScore_General.sf3"
FLUID = Path.home() / ".local/share/mamba/envs/music/bin/fluidsynth"
RATE = 48000

film = json.loads((ROOT / "样片/remotion/src/film/data/film.json").read_text(encoding="utf-8"))
TOTAL = film["total"]
SHOT = {s["id"]: s for s in film["shots"]}


def start(sid):
    return SHOT[sid]["from"]


def at(sid, part):
    """旁白念到某几个字的全片帧号。"""
    s = SHOT[sid]
    for c in s["clauses"]:
        if part in c["text"]:
            return s["from"] + c["from"]
    raise KeyError(f"{sid} 里找不到旁白“{part}”")


def at_end(sid, part):
    """旁白念完某一小句的全片帧号。"""
    s = SHOT[sid]
    for c in s["clauses"]:
        if part in c["text"]:
            return s["from"] + c["to"]
    raise KeyError(f"{sid} 里找不到旁白“{part}”")


# ── 时间：1 帧 = 32 tick，一拍 480 tick（15 帧），一小节 1920 tick（60 帧）
TPF = 32
BEAT = 480
BAR = 4 * BEAT
E8 = BEAT // 2
S16 = BEAT // 4


def tk(f):
    return int(round(f * TPF))


# ── 和弦与动机
PC = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def chord(name):
    if name.endswith("m"):
        return PC[name[:-1]], 3
    return PC[name], 4


def base(name):
    """和弦根音落在 G3—F#4 之间（55—66）。"""
    pc, _ = chord(name)
    return 55 + (pc - 7) % 12


def motif(name, octv=0):
    """动机形状：根音（高八度）、五度、九度、三度（高八度）。D 和弦上就是 D5 A4 E5 F#5。"""
    b = base(name) + 12 * octv
    third = chord(name)[1]
    return [b + 12, b + 7, b + 14, b + 12 + third]


def triad(name, octv=0):
    b = base(name) + 12 * octv
    return [b, b + chord(name)[1], b + 7]


# ── 乐器（GM 音色号从 0 数）
INSTR = {
    #  名字        通道 音色 音量 声像 混响
    "piano": (0, 0, 96, 60, 50),
    "marimba": (1, 12, 100, 50, 45),
    "celesta": (2, 8, 90, 82, 60),
    "strings": (3, 48, 80, 64, 70),
    "organ": (4, 19, 52, 64, 70),
    "pizz": (5, 45, 88, 40, 45),
    "bass": (6, 32, 100, 64, 30),
    "synbass": (7, 38, 70, 64, 30),
    "pad": (8, 89, 64, 64, 70),
    "wood": (10, 115, 60, 88, 35),
    "vibes": (11, 11, 80, 74, 55),
    "slowstr": (12, 49, 82, 56, 75),
    "glock": (13, 9, 72, 70, 60),
    "harp": (14, 46, 92, 58, 65),
    "timp": (15, 47, 96, 64, 50),
    "drums": (9, 0, 96, 64, 30),  # 第 10 通道是打击乐：36 底鼓、38 军鼓、42 闭镲、49 吊镲、70 沙锤
}
notes = {k: [] for k in INSTR}


def add(inst, t0, dur, pitch, vel, limit=None):
    if limit is not None:
        dur = min(dur, limit - t0)
    if dur <= 0 or vel <= 0:
        return
    notes[inst].append((t0, t0 + dur, int(pitch), int(max(1, min(127, vel)))))


def ramp(v, t, a, b):
    """v 是数字或 (起, 止)：在 [a, b) 里线性变化。"""
    if isinstance(v, (int, float)):
        return v
    x = (t - a) / max(1, b - a)
    return v[0] + (v[1] - v[0]) * x


def grid(f0, f1, sec, step):
    """从段落起点 sec（帧）开始的网格，取落在 [f0, f1) 里的点（tick）。"""
    t0, a, b = tk(sec), tk(f0), tk(f1)
    t = t0 + math.ceil((a - t0) / step) * step
    while t < b:
        yield t
        t += step


def chord_at(t, sec, prog):
    return prog[((t - tk(sec)) // BAR) % len(prog)]


# ── 织体
def arp(inst, f0, f1, sec, prog, vel, step=E8, octv=0, legato=0.85, pattern=None):
    a, b = tk(f0), tk(f1)
    for t in grid(f0, f1, sec, step):
        i = ((t - tk(sec)) // step) % 8
        if pattern is not None and i not in pattern:
            continue
        m = motif(chord_at(t, sec, prog), octv)
        add(inst, t, int(step * legato), m[i % 4], ramp(vel, t, a, b), b)


def pulse(inst, f0, f1, sec, prog, vel, step=S16, octv=-2, legato=0.5, accent=0):
    a, b = tk(f0), tk(f1)
    for t in grid(f0, f1, sec, step):
        v = ramp(vel, t, a, b) + (accent if (t - tk(sec)) % BEAT == 0 else 0)
        add(inst, t, int(step * legato), base(chord_at(t, sec, prog)) + 12 * octv, v, b)


def pad(inst, f0, f1, sec, prog, vel, octv=0, top=False):
    a, b = tk(f0), tk(f1)
    for t in grid(f0, f1, sec, BAR):
        tones = triad(chord_at(t, sec, prog), octv)
        if top:
            tones = tones + [tones[0] + 12]
        for p in tones:
            add(inst, t, BAR - 20, p, ramp(vel, t, a, b), b)
    # 段落不在小节线上开始时，补上第一个不完整小节
    first = next(grid(f0, f1, sec, BAR), b)
    if first > a:
        for p in triad(chord_at(a, sec, prog), octv):
            add(inst, a, first - a - 20, p, ramp(vel, a, a, b), b)


def bassline(inst, f0, f1, sec, prog, vel, style="whole", octv=-2):
    a, b = tk(f0), tk(f1)
    step = {"whole": BAR, "half": 2 * BEAT, "walk": BEAT, "quarter": BEAT}[style]
    for t in grid(f0, f1, sec, step):
        name = chord_at(t, sec, prog)
        r = base(name) + 12 * octv
        k = ((t - tk(sec)) % BAR) // step
        if style == "half":
            p = r if k == 0 else r + 7
        elif style == "walk":
            nxt = base(chord_at(t + BAR, sec, prog)) + 12 * octv
            p = [r, r + chord(name)[1], r + 7, nxt + (1 if nxt < r + 7 else -1)][k]
        else:
            p = r
        add(inst, t, int(step * 0.92), p, ramp(vel, t, a, b), b)


def motif_full(inst, f0, root=62, vel=80, octv=0, slow=1, limit=None):
    """完整的动机乐句（两小节）：D A E F# | A· F# E | D——。slow=2 时放慢一半（四小节）。"""
    r = root + 12 + 12 * octv
    seq = [(0, E8, 0), (E8, E8, -5), (BEAT, E8, 2), (BEAT + E8, E8, 4),
           (2 * BEAT, BEAT, 7), (3 * BEAT, E8, 4), (3 * BEAT + E8, E8, 2), (BAR, BAR, 0)]
    t0 = tk(f0)
    for off, dur, iv in seq:
        add(inst, t0 + off * slow, int(dur * slow * 0.95), r + iv, vel, tk(limit) if limit else None)


def run_up(inst, f0, f1, low=74, vel=(50, 80)):
    """D 大调音阶上行，十六分音符。"""
    scale = [0, 2, 4, 6, 7, 9, 11]
    a, b = tk(f0), tk(f1)
    i = 0
    for t in range(a, b, S16):
        p = low + 12 * (i // 7) + scale[i % 7]
        add(inst, t, S16 * 2, p, ramp(vel, t, a, b), b + BEAT)
        i += 1


def hits(insts, f0, f1, sec, prog, vel, octv=0):
    a, b = tk(f0), tk(f1)
    for t in grid(f0, f1, sec, BEAT):
        for inst in insts:
            for p in triad(chord_at(t, sec, prog), octv):
                add(inst, t, E8, p, ramp(vel, t, a, b), b)


def stride(f0, f1, sec, prog, vel):
    """1920 年代舞曲的左手：一、三拍低音，二、四拍和弦。"""
    a, b = tk(f0), tk(f1)
    for t in grid(f0, f1, sec, BEAT):
        name = chord_at(t, sec, prog)
        k = ((t - tk(sec)) % BAR) // BEAT
        v = ramp(vel, t, a, b)
        if k in (0, 2):
            add("piano", t, E8, base(name) - 12 - (0 if k == 0 else 5), v, b)
        else:
            for p in triad(name, 0):
                add("piano", t, E8 // 2 * 3 // 2, p, v - 12, b)


def pump(f0, f1, sec, prog, vel=1.0, octv=-1):
    """开场和 S08e 的合成贝斯：十六分音符，重拍重、弱拍轻，像电子乐里被底鼓“压”一下的感觉。"""
    a, b = tk(f0), tk(f1)
    shape = [74, 40, 54, 42]
    for t in grid(f0, f1, sec, S16):
        k = ((t - tk(sec)) // S16) % 4
        v = shape[k] * ramp(vel, t, a, b)
        p = base(chord_at(t, sec, prog)) + 12 * octv
        add("synbass", t, int(S16 * 0.5), p + (12 if k == 3 else 0), v, b)


def drums(f0, f1, sec, vel, kick=(0, 2), hat=True, shaker=False):
    """轻的电子律动：kick 是一小节里哪几拍打底鼓，闭镲打在每拍的后半拍，沙锤打十六分音符。"""
    a, b = tk(f0), tk(f1)
    for t in grid(f0, f1, sec, S16):
        k = ((t - tk(sec)) % BAR) // S16
        v = ramp(vel, t, a, b)
        if k % 4 == 0 and k // 4 in kick:
            add("drums", t, S16, 36, v + 8, b)
        if hat and k % 4 == 2:
            add("drums", t, S16, 42, v - 10, b)
        if shaker:
            add("drums", t, S16 // 2, 70, v - 24 + (6 if k % 2 == 0 else 0), b)


def snare_roll(f0, f1, vel=(18, 64)):
    a, b = tk(f0), tk(f1)
    for t in range(a, b, S16 // 2):
        add("drums", t, S16 // 2, 38, ramp(vel, t, a, b), b)


def phrase(inst, f0, seq, vel, octv=0, limit=None):
    """自由写的旋律：seq 是 (从第几拍开始, 几拍长, 音高)。"""
    t0 = tk(f0)
    for off, dur, p in seq:
        add(inst, t0 + int(off * BEAT), int(dur * BEAT * 0.95), p + 12 * octv, vel, tk(limit) if limit else None)


def roll(inst, f0, pitches, vel, until, gap=2):
    """像竖琴那样从低到高一个个拨出来的和弦，每个音隔 gap 帧，一直响到 until。"""
    for i, p in enumerate(pitches):
        add(inst, tk(f0 + i * gap), tk(until) - tk(f0 + i * gap), p, vel)


# ── 各段的和弦进行（一小节一个和弦）
MAIN = ["D", "Bm", "G", "A"]
OLD = ["D", "G", "A", "D", "Bm", "Em", "A", "D"]
LIGHT = ["G", "D", "Em", "A"]
DANCE = ["D", "Em", "A", "D"]
SOLO = ["Bm", "G", "D", "A"]
WARM = ["G", "A", "D", "Bm"]
MINOR = ["Bm", "Em", "G", "F#"]
DARK = ["Bm", "G", "Em", "F#"]
END = ["D", "G", "D", "D"]

# ══ 开场 S00（2026-11-26 重写，要更抓人）：“今天”的电子律动，一层层叠上来；
# 钟琴先完整奏一遍动机，四小节后高一点回应；说“凭什么”前两拍军鼓滚奏、钢片琴上行，然后全部停住；
# 片名卡一出现，镲、定音鼓和全体一起奏出动机。
s = start("S00a")
stop = at("S00b", "凭什么")
pump(0, stop, s, MAIN, vel=(0.85, 1.0))
pad("pad", 0, stop, s, MAIN, (40, 62))
drums(0, 60, s, 40, kick=(), hat=True)
drums(60, 120, s, 48, kick=(0, 2), hat=True)
drums(120, stop - 30, s, (50, 58), kick=(0, 2), hat=True, shaker=True)
arp("marimba", 0, stop, s, MAIN, (46, 60), pattern={0, 2, 3, 5, 6})
motif_full("glock", 0, vel=70)
phrase("glock", 240, [(0, 0.5, 78), (0.5, 0.5, 74), (1, 0.5, 81), (1.5, 0.5, 79), (2, 1, 78), (3, 0.5, 76), (3.5, 0.5, 74),
                      (4, 2, 76), (6, 1, 73), (7, 1, 74)], 64)
arp("pizz", start("S00b"), stop - 30, s, MAIN, 52, step=E8, octv=-1, legato=0.35, pattern={1, 3, 5, 7})
motif_full("glock", start("S00b") + 120, vel=58, limit=stop)
snare_roll(stop - 30, stop)
run_up("celesta", stop - 30, stop, low=74, vel=(40, 72))
# 片名卡
t = start("S00c")
h = start("H0a")
add("drums", tk(t), BAR, 49, 62)
add("drums", tk(t), BEAT, 36, 84)
add("timp", tk(t), BAR, 38, 84)
motif_full("marimba", t, vel=100, limit=h)
motif_full("piano", t, vel=80, octv=-1, limit=h)
motif_full("glock", t, vel=60, limit=h)
pad("strings", t, h, t, ["D"], 66, top=True)
add("bass", tk(t), 2 * BAR, 38, 84, tk(h))

# ══ H0：唯一用“旧”声音的一段。动机放慢一半，弦乐和管风琴，乐句对称、终止稳当；法古斯出现时露出机械脉冲
s = start("H0a")
e = start("S01b")
pad("strings", s, e, s, OLD, (40, 58))
pad("organ", s, e, s, OLD, 36, octv=-1)
arp("slowstr", s, e, s, OLD, (52, 64), step=BEAT, octv=0, legato=0.97)
bassline("bass", s, e, s, OLD, 48, style="half")
fag = at("H0f", "格罗皮乌斯1911年")
pulse("marimba", fag, e, s, OLD, (22, 58), step=E8, octv=0, legato=0.4)
pulse("wood", start("H0g"), e, s, OLD, (20, 45), step=BEAT, octv=0, legato=0.3)

# ══ S01：木块脉冲像搭积木；五个部分逐个抬起时，每抬一块加一个声部
s = start("S01b")
e = start("S02b")
pulse("wood", s, e, s, MAIN, (45, 55), step=BEAT, octv=0, legato=0.3)
arp("marimba", s, e, s, MAIN, (48, 62))
bassline("bass", s, e, s, MAIN, 60, style="whole")
c = start("S01c")
lifts = [c + round(x * 24) for x in (1.75, 2.5, 4.0, 4.75, 6.9)]
arp("celesta", lifts[0], e, s, MAIN, 52, step=BEAT, octv=1)
arp("pizz", lifts[1], e, s, MAIN, 58, step=E8, octv=-1, legato=0.4, pattern={1, 3, 5, 7})
pad("strings", lifts[2], e, s, MAIN, 44)
arp("vibes", lifts[3], e, s, MAIN, 46, step=BEAT, octv=0, pattern={0, 2})
bassline("piano", lifts[4], e, s, MAIN, 50, style="half", octv=-1)

# ══ S02：行走感的低音线；说到桥下的路时，低音下行一个八度
s = start("S02b")
e = start("S03b")
under = at("S02b", "桥下的路照样通行")
bassline("bass", s, under, s, MAIN, 66, style="walk", octv=-1)
bassline("bass", under, e, s, MAIN, 70, style="walk", octv=-2)
arp("marimba", s, e, s, MAIN, 54)
pad("strings", s, e, s, MAIN, 40)
pulse("wood", s, start("S02c"), s, MAIN, 36, step=BEAT, octv=0, legato=0.3)
motif_full("piano", start("S02e"), vel=62, limit=e)

# ══ S03：逐渐加厚；外皮移开时抽掉所有声部，只剩一个持续音；外皮装回时动机重新进入；窗扇一段用短促的拨弦
s = start("S03b")
e = start("S04b")
off = start("S03c") + round(0.9167 * 24)  # 外皮开始移开
back = start("S03e")
arp("marimba", s, off, s, MAIN, (48, 64))
bassline("bass", s, off, s, MAIN, (55, 68), style="half")
pad("strings", s, off, s, MAIN, (30, 52))
arp("piano", s + 120, off, s, MAIN, (30, 50), step=S16, octv=1, legato=0.6, pattern={0, 2, 4, 6})
add("strings", tk(off), tk(back) - tk(off), 62, 72)  # 持续音 D4
add("slowstr", tk(off), tk(back) - tk(off), 50, 54)  # 低八度垫一点
motif_full("marimba", back, vel=88, limit=e)
motif_full("piano", back, vel=60, octv=-1, limit=e)
arp("marimba", back + 120, e, s, MAIN, 58)
bassline("bass", back, e, s, MAIN, 62, style="half")
pad("strings", back + 120, e, s, MAIN, 44)
arp("pizz", start("S03g"), start("S03i"), s, MAIN, 70, step=E8, octv=0, legato=0.25)
arp("celesta", start("S03i"), e, s, MAIN, (40, 55), step=BEAT, octv=1)

# ══ S04：音区升高，钢片琴和弱奏弦乐，节奏放慢；光线箭头走过时一串上行音
s = start("S04b")
e = start("S05b")
arp("celesta", s, e, s, LIGHT, 66, step=BEAT, octv=1)
pad("slowstr", s, e, s, LIGHT, 54, octv=0, top=True)
bassline("bass", s, e, s, LIGHT, 44, style="whole", octv=-1)
run_up("celesta", at("S04b", "光先照进教室"), at("S04b", "走进走廊") + 30, low=74)

# ══ S05：最轻快的一段，带一点 1920 年代舞曲的切分；隔断收起、三间连成一片时节奏合拢
s = start("S05b")
e = start("S06b")
merge = at("S05c", "两边全打开")
stride(s, merge, s, DANCE, 70)
arp("marimba", s, merge, s, DANCE, 66, pattern={0, 3, 5, 6})
pulse("wood", s, merge, s, DANCE, 34, step=2 * BEAT, octv=0, legato=0.3)
hits(["piano", "pizz", "marimba"], merge, start("S05e"), s, DANCE, (50, 70))
stride(start("S05e"), e, s, DANCE, 64)
arp("marimba", start("S05e"), e, s, DANCE, 62, pattern={0, 3, 5, 6})
pad("strings", start("S05e"), e, s, DANCE, 40)

# ══ S06：独奏钢琴，安静；拉远到整栋楼时声部一层层加回来
s = start("S06b")
e = start("S07c")
arp("piano", s, e, s, SOLO, 64, step=BEAT, octv=0)
bassline("piano", s, e, s, SOLO, 58, style="whole", octv=-1)
wide = start("S06g") + round(2.29 * 24)
arp("marimba", wide, e, s, SOLO, (30, 54))
pad("strings", wide + 60, e, s, SOLO, (30, 48))
bassline("bass", wide + 120, e, s, SOLO, (40, 58), style="half")
arp("celesta", wide + 180, e, s, SOLO, (30, 48), step=BEAT, octv=1)

# ══ S07c：材质铺回去，全片最满、最暖的一段
s = start("S07c")
e = start("S07d")
sun = at("S07c", "下午的太阳")
pad("strings", s, e, s, WARM, (44, 70))
pad("pad", s, e, s, WARM, (30, 52))
arp("slowstr", s, e, s, WARM, (44, 66), step=BEAT, octv=0, legato=0.97)
arp("piano", s, e, s, WARM, (40, 58))
arp("marimba", at("S07c", "外墙抹灰"), e, s, WARM, (40, 62), step=S16, octv=0, legato=0.6)
bassline("bass", s, e, s, WARM, (55, 72), style="half")
arp("celesta", sun, e, s, WARM, 56, step=BEAT, octv=1)

# ══ S07d：讲代价，抽掉低音，转小调色彩
s = start("S07d")
e = start("S08a")
arp("piano", s, e, s, MINOR, 56, step=BEAT, octv=0)
pad("strings", s, e, s, MINOR, 48)

# ══ S08a—S08b：回到主调，轻
s = start("S08a")
e = start("S08c")
arp("marimba", s, e, s, MAIN, 50)
pad("strings", s, e, s, MAIN, 40)
bassline("bass", s, e, s, MAIN, 54, style="whole")
arp("piano", start("S08b"), e, s, MAIN, 40, step=BEAT, octv=0)

# ══ S08c—S08d：时间线用干净的节拍；讲纳粹时抽掉旋律，只留低音
s = start("S08c")
e = start("S08e")
nazi0 = at("S08d", "1931年")
nazi1 = at("S08d", "楼留了下来")
pulse("wood", s, nazi0, s, MAIN, 48, step=BEAT, octv=0, legato=0.3)
arp("marimba", s, nazi0, s, MAIN, 54)
bassline("bass", s, nazi0, s, MAIN, 60, style="quarter")
bassline("bass", nazi0, nazi1, s, DARK, 64, style="whole", octv=-2)
bassline("bass", nazi1, e, s, MAIN, 56, style="half")
pad("strings", nazi1, e, s, MAIN, (28, 44))
arp("celesta", nazi1 + 30, e, s, MAIN, (30, 46), step=BEAT, octv=1)

# ══ S08e：呼应开场的律动；动机最后一次完整出现，落在主音上，落下时一记轻镲
s = start("S08e")
e = start("S08f")
last = e - 120
pump(s, last, s, MAIN, vel=(0.8, 0.9))
drums(s, last, s, (40, 50), kick=(0, 2), hat=True)
pad("pad", s, e, s, MAIN, 50)
arp("marimba", s, last, s, MAIN, (48, 58), pattern={0, 2, 3, 5, 6})
motif_full("marimba", last, vel=96, limit=e + 60)
motif_full("glock", last, vel=60, limit=e + 60)
motif_full("piano", last, vel=70, octv=-1, limit=e + 60)
add("bass", tk(last), BAR, 43, 64)  # G
add("bass", tk(last + 60), BAR, 45, 64)  # A
add("drums", tk(e), BAR, 49, 46)
add("drums", tk(e), BEAT, 36, 56)

# ══ S08f：片尾（2026-11-26 重写，要好听、留个好印象）。钢琴主奏一段从动机长出来的旋律，左手八分音符分解和弦；
# 照片出现时弦乐进来；片名出现时竖琴从低到高拨一个 D 大九和弦，钢琴落主和弦，钢片琴最后轻轻弹一次动机，弦乐长音到结束。
s = start("S08f")
title = at_end("S08f", "记得绕着它走一圈") + 12  # 和画面上片名出现的时刻一致
CODA = ["D", "Bm", "G", "A", "D"]
for t in grid(s, title, s, E8):
    r = base(chord_at(t, s, CODA)) - 12
    k = ((t - tk(s)) % BAR) // E8
    third = chord(chord_at(t, s, CODA))[1]
    p = [r - 12, r - 5, r, r + third, r + 7, r + third, r, r - 5][k]
    add("piano", t, int(E8 * 1.6), p, 50 if k else 58, tk(title))
phrase("piano", s, [(0, 2, 78), (2, 1, 76), (3, 1, 74),
                    (4, 3, 74), (7, 1, 73),
                    (8, 1, 71), (9, 1, 74), (10, 2, 79),
                    (12, 1, 78), (13, 1, 76), (14, 2, 76),
                    (16, 2, 81), (18, 1, 78), (19, 1, 76)], 70, limit=title)
pad("slowstr", at("S08f", "楼里还在办展览"), title, s, CODA, (36, 52))
roll("harp", title, [38, 45, 50, 57, 62, 64, 66, 69, 74, 76, 78, 81], 72, TOTAL, gap=2)
for p in (38, 50, 57, 62, 66, 69, 74):
    add("piano", tk(title), tk(TOTAL) - tk(title), p, 62)
phrase("celesta", title + 24, [(0, 0.5, 86), (0.5, 0.5, 81), (1, 0.5, 88), (1.5, 0.5, 90), (2, 2, 86)], 52, limit=TOTAL)
for p in (50, 57, 62, 66):
    add("slowstr", tk(title), tk(TOTAL) - tk(title), p, 50)
add("strings", tk(title), tk(TOTAL) - tk(title), 38, 46)


# ── 写 MIDI
def vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def chunk(events):
    data, last = b"", 0
    for t, ev in sorted(events, key=lambda x: (x[0], x[1][0] & 0xF0 != 0x80)):
        data += vlq(t - last) + ev
        last = t
    data += vlq(0) + b"\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(data)) + data


tracks = [chunk([(0, b"\xff\x51\x03" + (625000).to_bytes(3, "big")), (0, b"\xff\x58\x04\x04\x02\x18\x08")])]
for name, (ch, prog, vol, pan, rev) in INSTR.items():
    ev = [(0, bytes([0xC0 | ch, prog])), (0, bytes([0xB0 | ch, 7, vol])), (0, bytes([0xB0 | ch, 10, pan])),
          (0, bytes([0xB0 | ch, 91, rev])), (0, bytes([0xB0 | ch, 93, 0]))]
    for t0, t1, p, v in notes[name]:
        ev.append((t0, bytes([0x90 | ch, p, v])))
        ev.append((t1, bytes([0x80 | ch, p, 0])))
    tracks.append(chunk(ev))
OUT.mkdir(parents=True, exist_ok=True)
mid = OUT / "配乐.mid"
mid.write_bytes(b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), 480) + b"".join(tracks))
print(f"乐谱：{sum(len(v) for v in notes.values())} 个音 -> {mid}")

# ── 合成
raw = OUT / "配乐_未压低.wav"
subprocess.run([str(FLUID), "-ni", "-q", "-g", "0.5", "-r", str(RATE), "-F", str(raw), str(SF), str(mid)], check=True)


def read_wav(p):
    with wave.open(str(p)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        return x.reshape(-1, w.getnchannels()), w.getframerate()


music, r = read_wav(raw)
assert r == RATE
n = round(TOTAL / 24 * RATE)
music = np.pad(music, ((0, max(0, n - len(music))), (0, 0)))[:n]
if music.shape[1] == 1:
    music = np.repeat(music, 2, axis=1)

# ── 旁白的包络：20 毫秒一格，有声就压低。提前 0.15 秒开始压，停了 0.5 秒后再抬回来。
vo, vr = read_wav(PUB / "vo_mix.wav")
vo = vo[:, 0]
hop = vr // 50
frames = len(vo) // hop
rms = np.sqrt(np.mean(vo[: frames * hop].reshape(frames, hop) ** 2, axis=1) + 1e-12)
speech = 20 * np.log10(rms) > -42
active = speech.copy()
for k in range(1, 26):  # 说完以后再压 0.5 秒（句中小停顿不抬）
    active[k:] |= speech[:-k]
for k in range(1, 9):  # 提前 0.16 秒开始压
    active[:-k] |= speech[k:]
DUCK = -13.5  # 有旁白时音乐压低 13.5 dB（2026-11-26：用户觉得整体偏小，从 14 改成 13.5）
gain_db = np.where(active, DUCK, 0.0)
# 平滑：压下去 0.12 秒，抬回来 0.6 秒
g = np.empty_like(gain_db)
cur = 0.0
for i, target in enumerate(gain_db):
    k = 0.15 if target < cur else 0.033
    cur += (target - cur) * k
    g[i] = cur
gain = 10 ** (np.interp(np.arange(n) / RATE, np.arange(frames) / 50, g) / 20)

# ── 音量：没有旁白的地方，音乐比旁白说话时的音量低约 4 dB；有旁白时再压 13.5 dB
# （2026-11-26 用户说整体偏小、但别大太多：没旁白处抬 2 dB，有旁白处抬约 2.5 dB）
voice_rms = np.sqrt(np.mean(vo[np.repeat(speech, hop)[: len(vo)]] ** 2))
mhop = RATE // 50
mf = n // mhop
mrms = np.sqrt(np.mean((music[: mf * mhop].mean(axis=1)).reshape(mf, mhop) ** 2, axis=1) + 1e-12)
loud = np.percentile(mrms[mrms > 1e-4], 75)
scale = voice_rms * 10 ** (-4 / 20) / loud
music *= scale
music *= gain[:, None]
# 片尾 1.5 秒淡出
fade = int(1.5 * RATE)
music[-fade:] *= np.linspace(1, 0, fade)[:, None]
# 限幅：只把超过 -2 dBFS 的那几处峰值压下去（5 毫秒一格，提前 10 毫秒压、0.15 秒放开），
# 不再把整条音乐按最高峰一起调低——那样会把全片都压小（2026-11-26 改）。
THR = 0.79
blk = RATE // 200
nb = n // blk
pk = np.abs(music[: nb * blk]).reshape(nb, blk, 2).max(axis=(1, 2))
want = np.minimum(1.0, THR / np.maximum(pk, 1e-9))
look = np.minimum.reduce([np.roll(want, -k) for k in range(3)])
gl = np.empty_like(look)
cur = 1.0
for i, w_ in enumerate(look):
    cur = w_ if w_ < cur else cur + (w_ - cur) * 0.033
    gl[i] = cur
lim = np.ones(n)
lim[: nb * blk] = np.repeat(gl, blk)
music *= lim[:, None]
print(f"限幅：最多压了 {-20 * np.log10(gl.min()):.1f} dB，压过的时间共 {np.sum(gl < 0.99) * blk / RATE:.1f} 秒")
print(f"音量：旁白说话时 {20 * np.log10(voice_rms):.1f} dBFS，音乐整体放大 {20 * np.log10(scale):+.1f} dB，峰值 {20 * np.log10(np.abs(music).max()):.1f} dBFS")


def write_wav(p, x):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


write_wav(PUB / "music.wav", music)
vo48 = np.interp(np.arange(n) / RATE, np.arange(len(vo)) / vr, vo)
write_wav(OUT / "配乐_试听混音.wav", music + vo48[:, None])
print(f"配乐 -> {PUB / 'music.wav'}（{n / RATE:.1f} 秒）；试听混音 -> {OUT / '配乐_试听混音.wav'}")
