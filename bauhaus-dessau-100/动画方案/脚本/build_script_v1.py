"""由 script_data.json 生成分镜脚本和配音稿。

  python3 build_script.py

输出（与本文件同目录的上一级 动画方案/）：
  分镜脚本_v1.md        给人看：时间、画面、旁白、屏幕文字、依据、音乐
  旁白_配音用_v1.txt    给配音 AI：只有旁白，数字改成汉字读法
改脚本时只改 script_data.json，再运行本文件；时间码会自动重算。
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE.parent
data = json.loads((HERE / "script_data.json").read_text(encoding="utf-8"))
VER = data["version"]

RATE = 250 / 60  # 中文 AI 配音的常见语速：每分钟约 250 字
RENDER_S_PER_FRAME = 11.6  # S03 样片实测（Cycles，GPU，32 采样）
MODE = {"3D": "三维", "2D": "平面", "3D+2D": "三维＋平面"}

DIGITS = "零一二三四五六七八九"


def num_cn(n: int) -> str:
    """0—99 的汉字读法。"""
    if n < 10:
        return DIGITS[n]
    tens, ones = divmod(n, 10)
    return ("" if tens == 1 else DIGITS[tens]) + "十" + (DIGITS[ones] if ones else "")


def for_tts(text: str) -> str:
    """把屏幕写法改成配音读法：年份逐位读，其余数字按数值读。"""
    text = text.replace("BAUHAUS", "包豪斯")
    text = re.sub(r"(\d{4})(?=年|到)", lambda m: "".join(DIGITS[int(d)] for d in m.group(1)), text)
    text = re.sub(r"\d{1,2}", lambda m: num_cn(int(m.group(0))), text)
    return text


def spoken_chars(text: str) -> int:
    return len(re.findall(r"[一-鿿A-Za-z]", for_tts(text)))


def tc(sec: float) -> str:
    m, s = divmod(int(round(sec)), 60)
    return f"{m}:{s:02d}"


# ---- 计算时间码与统计 ----
t = 0
rows, warnings = [], []
total_chars = sec3d = 0
for ch in data["chapters"]:
    ch["start"] = t
    for s in ch["shots"]:
        s["start"], s["end"] = t, t + s["dur"]
        s["chars"] = spoken_chars(s["vo"]) if s["vo"] else 0
        s["speak"] = s["chars"] / RATE
        total_chars += s["chars"]
        if s["mode"].startswith("3D"):
            sec3d += s["dur"]
        # 旁白之外至少留 1.5 秒给动作和呼吸；章节卡只读问题，留 1 秒即可
        margin = 1.0 if s["title"] == "章节卡" else 1.5
        if s["speak"] > s["dur"] - margin:
            warnings.append(f"{s['id']} 旁白约 {s['speak']:.1f} 秒，镜头 {s['dur']} 秒，偏紧")
        t += s["dur"]
    ch["end"] = t
    ch["dur"] = t - ch["start"]
total = t

# ---- 分镜脚本 ----
md = []
w = md.append
w(f"# 分镜脚本 {VER} · {data['title']}\n")
w(f"{data['date']} · 总长 {tc(total)} · 旁白约 {total_chars} 字 · 三维画面 {sec3d} 秒\n")
w("这份脚本把动画方案 v2 的分镜表和旁白合在一起。改动时只改 `脚本/script_data.json`，再运行 `脚本/build_script.py`，时间码和字数会自动重算。\n")
w("## 怎样读\n")
w("- **时间**：按每分钟约 250 字的配音语速估算。你用 AI 配完音以后，我按实际音频长度重排时间，镜头长短会跟着变。")
w("- **画面**：三维 = Blender 渲染；平面 = Remotion 里做的图形；三维＋平面 = 两层叠在一起。")
w("- **依据**里的标记：")
w("  - 【史料】有具体出处的事实，方括号里是资料代码，见文末。")
w("  - 【分析】根据资料作的设计解释，出自讲义的哪一节写在后面。")
w("  - 【教学假设】为了比较而设想的方案，不是历史上存在过的方案。")
w("  - 【示意】【推定】动画里为了讲清楚而做的演示，或者模型里的推定部分，画面上要带标签。")
w("  - 【边界】这句话不能往外推的地方。")
w("- **屏幕文字**分两层：字幕跟着旁白走，放在底部；**重点句**每章最多一句，用大字放进画面构图。\n")

w("## 一、全片结构\n")
w("| 段落 | 时间 | 时长 | 观众的问题 | 看完应该明白 | 重点句 |")
w("|---|---|---|---|---|---|")
for ch in data["chapters"]:
    w(f"| {ch['name']} | {tc(ch['start'])}—{tc(ch['end'])} | {ch['dur']} 秒 | {ch['question']} | {ch['takeaway']} | {ch['key']} |")
w("")
w(f"合计 {tc(total)}。开头约 8 秒就出现最抓人的画面（玻璃外皮整片移开），再出片名；原方案片头要 35 秒才进入正题。\n")

w("## 二、逐镜头脚本\n")
for ch in data["chapters"]:
    w(f"### {ch['name']}（{tc(ch['start'])}—{tc(ch['end'])}，{ch['dur']} 秒）\n")
    if ch["question"] != "—":
        w(f"**问题**：{ch['question']}　**重点句**：{ch['key']}\n")
    w(f"**音乐**：{ch['music']}\n")
    for s in ch["shots"]:
        w(f"#### {s['id']} {s['title']} · {tc(s['start'])}—{tc(s['end'])} · {s['dur']} 秒 · {MODE[s['mode']]}\n")
        w(f"- **画面**：{s['picture']}")
        if s["vo"]:
            w(f"- **旁白**（{s['chars']} 字，约 {s['speak']:.0f} 秒）：{s['vo']}")
        else:
            w("- **旁白**：无，只有音乐。")
        w(f"- **屏幕文字**：{s['screen']}")
        w(f"- **依据**：{s['basis']}")
        w(f"- **制作**：{s['status']}\n")

w("## 三、音乐\n")
w("建议自己写谱、在本机合成：用代码写出乐谱，再用免费的 FluidSynth 和免费音色库渲染。这样版权归你，音乐也能精确卡在剪辑点上。\n")
w("- **风格**：有节拍、偏机械感的极简音乐。乐器用钢琴、马林巴、钢片琴和拨弦，全片围绕一个短动机变化。")
w("- **速度**：每分钟 96 拍。一拍正好 15 帧，一小节正好 60 帧（2.5 秒），剪辑点可以落在小节线上。章节卡 5 秒正好两小节。")
w("- **和配音的关系**：有旁白时音乐压低约 18—22 分贝，旁白停顿时抬回来。在 Remotion 里按帧控制音量。")
w("- **顺序**：配音定稿、画面时间排好以后再写音乐；每章的走向见上面各章的“音乐”一行。\n")

w("## 四、和动画方案 v2 分镜表相比改了什么\n")
w("- **开场**：新增 22 秒冷开场，复用 S03 样片已经渲好的帧；片头从 35 秒的慢节奏改成先抓人、再出问题。")
w("- **原 S00c 南立面横移**挪到第 3 章（新 S03i），用来说明“大玻璃只在工坊的几个面上”。")
w("- **两张待清权的历史照片镜头**（原 S01e 鸟瞰、原 S03i 夜间骨架）换成自己做的画面，不再卡在图片权利上。")
w("- **原 S06f 折桌展开**删掉：讲义和材质证据里都没有找到折桌的依据。")
w("- **新增**：S07e“今天的玻璃墙不是原件”（讲义 14.3 认为最值得讲的历史变化），S07f 节能改造，S08b“它没有发明什么”。")
w("- **S03 样片**：S03d、S03e 比样片各长 4 秒和 8 秒，要补渲两段；样片上的字会改成字幕加重点句两层。")
w("- **原 S07d 的措辞**按讲义保留“2011 年评估”和“传输热损失”两个限定。\n")

w("## 五、配音须知\n")
w(f"- 配音稿在 `旁白_配音用_{VER}.txt`，每段前面有镜头编号，生成音频时按段生成，文件名用镜头编号（如 `S03c.mp3`），我按编号对齐。")
w("- 年份已经改成逐位读法（一九二六年），避免读成“一千九百二十六年”。`BAUHAUS` 改成“包豪斯”。")
w("- 人名读音：格罗皮乌斯（Gropius）、欣纳克·舍佩尔（Hinnerk Scheper）；地名：德绍（Dessau）；法古斯（Fagus）。")
w("- 语气：平静、清楚，像在模型旁边讲给朋友听；语速每分钟 240—260 字。破折号处停顿稍长。")
w("- 字幕用 `script_data.json` 里的原文（年份写阿拉伯数字），不要用配音稿。\n")

w("## 六、资料代码\n")
SOURCES = [
    ("FD", "包豪斯德绍基金会，建筑介绍（英文）", "https://bauhaus-dessau.de/en/venues/bauhaus-building/"),
    ("FDde", "包豪斯德绍基金会，建筑详细页（德文，含历史）", "https://bauhaus-dessau.de/orte/bauhausgebaeude/"),
    ("G19 G22 G32 G53 G54 G71", "Walter Gropius，《Bauhausbauten Dessau》，1930（数字为书页或图号，见讲义）", "https://luc.devroye.org/Bauhaus/WalterGropius-BauhausbautenDessau-1930.pdf"),
    ("CMP CMP33 CMP35 CMP43 CMP45", "Bauhaus Dessau Conservation Management Plan，2022（数字为 PDF 页）", "https://whc.unesco.org/document/207227"),
    ("LDA", "萨克森—安哈尔特州文保局，工作室宿舍专题，Uwe Steinecke，2019", "https://www.lda-lsa.de/denkmalpflege/denkmal-des-monats/2019/august-2019"),
    ("MG", "Monika Markgraf，节能改善研究，第 191—196 页", "讲义附录 D 第 5 条"),
    ("MG20", "Markgraf 2020 年讲座整理（历次外窗）", "讲义 14.3"),
    ("KR", "Robin Krause，Die Farbgebung des Bauhausgebäudes in Dessau，Architectus 2000", "https://dbc.wroc.pl/Content/42605/architectus_2000_1_15.pdf"),
    ("B26", "《bauhaus》杂志 1926 年第 1 期", "https://www.bauhaus-bookshelf.org/bauhaus_zeitschrift_1_1926"),
    ("FEST", "Anja Guttenberger，包豪斯节庆文化研究，2019", "讲义附录 D.2"),
    ("FAG", "UNESCO，法古斯工厂列入名录的决定", "https://whc.unesco.org/en/decisions/4302/"),
]
w("| 代码 | 资料 | 位置 |")
w("|---|---|---|")
for code, name, url in SOURCES:
    w(f"| {code} | {name} | {url} |")
w("\n讲义 = `bauhaus_claude_handoff/03_讲义与研究/设计讲义/包豪斯校舍设计讲义.md`。\n")

w("## 七、统计\n")
w(f"- 总长 {tc(total)}，旁白 {total_chars} 字，按每分钟 250 字约 {total_chars / RATE / 60:.1f} 分钟；其余时间是动作停顿、章节卡和音乐。")
done = sum(x["dur"] for ch in data["chapters"] for x in ch["shots"] if x["id"] in ("S00a", "S03b", "S03c"))
todo = sec3d - done
w(f"- 三维画面 {sec3d} 秒。其中 {done} 秒（S00a、S03b、S03c）直接用样片已渲的帧；S03d、S03e 只补渲多出来的部分。")
w(f"- 还要渲约 {todo} 秒、{todo * 24} 帧；按 S03 样片实测每帧 {RENDER_S_PER_FRAME} 秒，约 {todo * 24 * RENDER_S_PER_FRAME / 3600:.0f} 小时，室内镜头可能更慢。")
if warnings:
    w("- 旁白偏紧、配音后要重点看的镜头：")
    for x in warnings:
        w(f"  - {x}")
w("")
(OUT / f"分镜脚本_{VER}.md").write_text("\n".join(md), encoding="utf-8")

# ---- 配音稿 ----
tts = [f"# 包豪斯校舍 1926 · 旁白配音稿 {VER}（{data['date']}）",
       "# 每段按镜头编号单独生成音频，文件名用编号。以 # 开头的行不要读。", ""]
for ch in data["chapters"]:
    tts.append(f"# —— {ch['name']} ——")
    for s in ch["shots"]:
        if s["vo"]:
            tts += [f"# {s['id']} {s['title']}", for_tts(s["vo"]), ""]
(OUT / f"旁白_配音用_{VER}.txt").write_text("\n".join(tts), encoding="utf-8")

print(f"总长 {tc(total)}，旁白 {total_chars} 字，三维 {sec3d} 秒")
for x in warnings:
    print("偏紧:", x)
