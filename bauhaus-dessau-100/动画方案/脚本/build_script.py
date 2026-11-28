"""由 script_data.json 生成分镜脚本和配音稿。

  python3 build_script.py

输出（与本文件同目录的上一级 动画方案/）：
  分镜脚本_{版本}.md        给人看：时间、画面、旁白、屏幕文字、依据、音乐
  旁白_配音用_{版本}.txt    给配音 AI：只有旁白，数字改成汉字读法
版本号取 script_data.json 里的 "version"。v1 的数据和脚本备份在 script_data_v1.json、build_script_v1.py。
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
MODE = {"3D": "三维", "2D": "平面", "3D+2D": "三维＋平面", "照片": "历史照片＋平面标注"}

DIGITS = "零一二三四五六七八九"


def num_cn(n: int) -> str:
    """0—99 的汉字读法。"""
    if n < 10:
        return DIGITS[n]
    tens, ones = divmod(n, 10)
    return ("" if tens == 1 else DIGITS[tens]) + "十" + (DIGITS[ones] if ones else "")


def for_tts(text: str) -> str:
    """把屏幕写法改成配音读法：年份逐位读，其余数字按数值读。"""
    text = re.sub(r"\s*BAUHAUS\s*", "包豪斯", text)
    text = re.sub(r"(\d{4})(?=年|到)", lambda m: "".join(DIGITS[int(d)] for d in m.group(1)), text)
    text = re.sub(r"\d{1,2}", lambda m: num_cn(int(m.group(0))), text)
    return text


def spoken_chars(text: str) -> int:
    return len(re.findall(r"[一-鿿A-Za-z]", for_tts(text)))


def tc(sec: float) -> str:
    m, s = divmod(int(round(sec)), 60)
    return f"{m}:{s:02d}"


def sec(x: float) -> str:
    """时长写法：整数原样，否则保留一位小数（实际时长是整帧，见 timeline.json）。"""
    return str(int(x)) if x == int(x) else f"{x:.1f}"


# ---- 计算时间码与统计 ----
t = 0
rows, warnings = [], []
total_chars = sec3d = secphoto = 0
for ch in data["chapters"]:
    ch["start"] = t
    for s in ch["shots"]:
        s["start"], s["end"] = t, t + s["dur"]
        s["chars"] = spoken_chars(s["vo"]) if s["vo"] else 0
        s["speak"] = s.get("vo_len") or s["chars"] / RATE  # 有实测配音长度就用实测
        total_chars += s["chars"]
        if s["mode"].startswith("3D"):
            sec3d += s["dur"]
        if s["mode"] == "照片":
            secphoto += s["dur"]
        # 旁白之外至少留 1.5 秒给动作和呼吸（成片不出章节卡，所有镜头同一标准）
        margin = 1.5
        if s["speak"] > s["dur"] - margin:
            warnings.append(f"{s['id']} 旁白约 {s['speak']:.1f} 秒，镜头 {sec(s['dur'])} 秒，偏紧")
        t += s["dur"]
    ch["end"] = t
    ch["dur"] = t - ch["start"]
total = t

# ---- 分镜脚本 ----
md = []
w = md.append
w(f"# 分镜脚本 {VER} · {data['title']}\n")
w(f"{data['date']} · 总长 {tc(total)} · 旁白约 {total_chars} 字 · 三维画面 {sec(sec3d)} 秒 · 历史照片 {sec(secphoto)} 秒\n")
w(data["intro"] + "改动时只改 `脚本/script_data.json`，再运行 `脚本/build_script.py`，时间码和字数会自动重算。\n")
w("## 怎样读\n")
w("- **时间**：已按定稿配音（Qwen3-TTS 1.7B，2026-11-10）的实测长度重排（`脚本/retime.py`）。镜头保留原来设计的动作和呼吸余量，只把旁白部分换成实测长度；剪辑点都对齐到音乐的拍子（一拍 15 帧）。逐帧的起止和旁白位置见 `脚本/timeline.json`。")
w("- **画面**：三维 = Blender 渲染；平面 = Remotion 里做的图形；三维＋平面 = 两层叠在一起；历史照片 = 老明信片或老照片，上面叠平面标注。")
w("- **依据**里的标记：")
w("  - 【史料】有具体出处的事实，方括号里是资料代码，见文末。")
w("  - 【分析】根据资料作的设计解释，出自讲义的哪一节写在后面。")
w("  - 【教学假设】为了比较而设想的方案，不是历史上存在过的方案。")
w("  - 【示意】【推定】动画里为了讲清楚而做的演示，或者模型里的推定部分，画面上要带标签。")
w("  - 【边界】这句话不能往外推的地方。")
w("- **屏幕文字**分两层：字幕跟着旁白走，放在底部；**重点句**每段最多一句，用大字放进画面构图。\n")

w("## 一、全片结构\n")
w("| 段落 | 时间 | 时长 | 观众的问题 | 看完应该明白 | 重点句 |")
w("|---|---|---|---|---|---|")
for ch in data["chapters"]:
    w(f"| {ch['name']} | {tc(ch['start'])}—{tc(ch['end'])} | {sec(ch['dur'])} 秒 | {ch['question']} | {ch['takeaway']} | {ch['key']} |")
w("")
w(f"合计 {tc(total)}。{data['structure_note']}\n")

w("## 二、逐镜头脚本\n")
for ch in data["chapters"]:
    w(f"### {ch['name']}（{tc(ch['start'])}—{tc(ch['end'])}，{sec(ch['dur'])} 秒）\n")
    if ch["question"] != "—":
        w(f"**问题**：{ch['question']}　**重点句**：{ch['key']}\n")
    w(f"**音乐**：{ch['music']}\n")
    for s in ch["shots"]:
        w(f"#### {s['id']} {s['title']} · {tc(s['start'])}—{tc(s['end'])} · {sec(s['dur'])} 秒 · {MODE[s['mode']]}\n")
        w(f"- **画面**：{s['picture']}")
        if s["vo"]:
            how = f"实测 {s['speak']:.1f} 秒，镜头第 {s['vo_start']:.1f} 秒开始" if s.get("vo_len") else f"约 {s['speak']:.0f} 秒"
            w(f"- **旁白**（{s['chars']} 字，{how}）：{s['vo']}")
        else:
            w("- **旁白**：无，只有音乐。")
        w(f"- **屏幕文字**：{s['screen']}")
        w(f"- **依据**：{s['basis']}")
        w(f"- **制作**：{s['status']}\n")

w("## 三、音乐\n")
w("建议自己写谱、在本机合成：用代码写出乐谱，再用免费的 FluidSynth 和免费音色库渲染。这样版权归你，音乐也能精确卡在剪辑点上。\n")
w("- **风格**：有节拍、偏机械感的极简音乐。乐器用钢琴、马林巴、钢片琴和拨弦，全片围绕一个短动机变化。")
w("- **速度**：每分钟 96 拍。一拍正好 15 帧，一小节正好 60 帧（2.5 秒），剪辑点可以落在小节线上。段落之间不停顿、不出章节卡，用音乐的走向和镜头运动换段。")
w("- **和配音的关系**：有旁白时音乐压低约 18—22 分贝，旁白停顿时抬回来。在 Remotion 里按帧控制音量。")
w("- **顺序**：配音定稿、画面时间排好以后再写音乐；每段的走向见上面各段的“音乐”一行。\n")

w("## 四、和上一版相比改了什么\n")
for x in data["changes"]:
    w(f"- {x}")
w("")

w("## 五、配音须知\n")
w(f"- 配音稿在 `旁白_配音用_{VER}.txt`，每段前面有镜头编号，生成音频时按段生成，文件名用镜头编号（如 `S03c.mp3`），我按编号对齐。")
w("- 年份已经改成逐位读法（一九二六年），避免读成“一千九百二十六年”。`BAUHAUS` 改成“包豪斯”。")
w("- 人名读音：格罗皮乌斯（Gropius）、舍佩尔（Hinnerk Scheper）；地名：德绍（Dessau）、萨克森（Sachsen）；法古斯（Fagus）。")
w("- 引号里的“学校宫殿”读的时候稍微停一下，像在引用别人的说法。")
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
    ("BKST", "Bauhaus Kooperation（德绍、魏玛、柏林三家包豪斯机构的联合平台），Bauhaus Stage, Dessau（舞台工坊在德绍校舍舞台上排练、演出；附 Erich Consemüller 1927 年照片）", "https://bauhauskooperation.de/en/knowledge/the-bauhaus/works/stage/bauhaus-stage-dessau"),
    ("FAG", "UNESCO，法古斯工厂列入名录的决定", "https://whc.unesco.org/en/decisions/4302/"),
    ("FAGPH", "法古斯工厂照片，Edmund Lill 摄，约 1912，Landesmuseum Oldenburg，CC BY-SA 3.0（必须署名）", "https://commons.wikimedia.org/wiki/File:1911-1914_durch_die_Architekten_Walter_Gropius_und_Adolf_Meyer_erbautes_Fagus-Werk_in_Alfeld_Leine,_Fotograf_Edmund_Lill,_Provenienz_Landesmuseum_Oldenburg.jpg"),
    ("PC", "Brück & Sohn Kunstverlag 学校明信片，1898—1918，Wikimedia Commons，CC0", "`素材_第0章/明信片清单_commons.json`"),
    ("BK", "Bauhaus Kooperation，Bauhaus building Dessau（开幕人数）", "https://bauhauskooperation.de/en/knowledge/the-bauhaus/works/architecture/bauhaus-building-dessau"),
    ("WDE", "德文维基百科 Bauhaus Dessau（无代表性正面；1931—1932 年纳粹党拆除要求与关闭）", "https://de.wikipedia.org/wiki/Bauhaus_Dessau"),
    ("MOMA38", "MoMA，《Bauhaus 1919–1928》展览目录，1938（PDF 页码）", "本地 `bauhaus_claude_handoff/05_原始文献/`"),
    ("MOMA32", "MoMA，Modern Architecture: International Exhibition，1932 巡展清单", "https://www.moma.org/docs/press_archives/71/releases/MOMA_1932_0008.pdf"),
    ("UNESCO 729", "UNESCO，Bauhaus and its Sites in Weimar, Dessau and Bernau", "https://whc.unesco.org/en/list/729"),
    ("HU", "Heinrich Hübsch，In welchem Style sollen wir bauen?，1828", "https://digi.ub.uni-heidelberg.de/diglit/huebsch1828"),
    ("GE", "盖尔森基兴文物档案 A247（1907 年学校）", "https://geodata.gelsenkirchen.de/medien/KU_Denkmalkataster/pdf/A247.pdf"),
    ("LE", "莱比锡 Hermann-Liebmann 中学修缮报道，2022", "https://www.l-iz.de/bildung/leipzig-bildet/2022/12/alle-unter-einem-dach-denkmalpflege-hermann-liebmann-oberschule-503867"),
    ("PL", "德累斯顿-普劳恩王家师范学校平面图、立面图（1897）与明信片（1905、1911）。平面图出自 A. Nitzelnadel《Erster Bericht über das königliche Lehrerseminar zu Plauen bei Dresden》，1897，Public domain", "https://commons.wikimedia.org/wiki/Category:Gymnasium_Dresden-Plauen"),
    ("LU", "Otto Lueger，《Lexikon der gesamten Technik》第 2 版，1904，“Schule”条", "http://www.zeno.org/Lueger-1904/A/Schule"),
    ("SH", "普鲁士 1895 年教室规定的介绍（二手）", "https://www.friedrich-verlag.de/friedrich-plus/schulleitung/unterrichts-schulentwicklung/scheinbar-simpel-in-wahrheit-ganz-schon-ausgetuftelt-18381"),
]
w("| 代码 | 资料 | 位置 |")
w("|---|---|---|")
for code, name, url in SOURCES:
    w(f"| {code} | {name} | {url} |")
w("\n讲义 = `bauhaus_claude_handoff/03_讲义与研究/设计讲义/包豪斯校舍设计讲义.md`；背景研究 = `动画方案/背景研究_1926以前.md`。\n")

w("## 七、统计\n")
spoken = sum(x["speak"] for ch in data["chapters"] for x in ch["shots"] if x["vo"])
w(f"- 总长 {tc(total)}，旁白 {total_chars} 字，实测共 {tc(spoken)}；其余时间是动作停顿和音乐。")
done_ids = [x["id"] for ch in data["chapters"] for x in ch["shots"] if x["status"].startswith("已渲")]
done = sum(x["dur"] for ch in data["chapters"] for x in ch["shots"] if x["id"] in done_ids)
todo = sec3d - done
w(f"- 三维画面 {sec(sec3d)} 秒。" + (f"其中 {sec(done)} 秒（{'、'.join(done_ids)}）直接用样片已渲的帧。" if done_ids else "重排时间后没有能直接沿用样片帧的镜头，全部重渲。"))
w(f"- 历史照片 {sec(secphoto)} 秒，不用渲染，只在 Remotion 里做推拉和标注。")
w(f"- 还要渲约 {sec(todo)} 秒、{round(todo * 24)} 帧（多层底片的镜头按层另算，见 `三维渲染/README.md`）；按 S03 样片实测每帧 {RENDER_S_PER_FRAME} 秒（M3 本机），约 {todo * 24 * RENDER_S_PER_FRAME / 3600:.0f} 小时。正式渲染打算租云端显卡，会快得多。")
if warnings:
    w("- 旁白偏紧、配音后要重点看的镜头：")
    for x in warnings:
        w(f"  - {x}")
w("")
(OUT / f"分镜脚本_{VER}.md").write_text("\n".join(md), encoding="utf-8")

# ---- 配音稿 ----
tts = [f"# 包豪斯校舍 1926 · 旁白配音稿 {VER}（{data['date']}）",
       "# 每段按镜头编号单独生成音频，文件名用编号。以 # 开头的行不要读。"]
if data.get("tts_note"):  # 可选的一行说明（v3 起），原样写在开头
    tts.append(data["tts_note"])
tts.append("")
for ch in data["chapters"]:
    tts.append(f"# —— {ch['name']} ——")
    for s in ch["shots"]:
        if s["vo"]:
            tts += [f"# {s['id']} {s['title']}", for_tts(s["vo"]), ""]
(OUT / f"旁白_配音用_{VER}.txt").write_text("\n".join(tts), encoding="utf-8")

print(f"总长 {tc(total)}，旁白 {total_chars} 字，三维 {sec3d} 秒")
for x in warnings:
    print("偏紧:", x)
