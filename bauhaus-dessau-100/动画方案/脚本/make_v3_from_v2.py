"""把旁白 v3（2026-11-10 改稿）并进 script_data.json（一次性脚本，2026-11-24 运行，留作记录）。

  python3 动画方案/脚本/make_v3_from_v2.py

改什么，依据 `动画方案/改稿_v3_对照.md`：
- 20 段旁白换成 v3（屏幕写法：年份、日期、28 间用阿拉伯数字，和 v2 一样），镜头名和段落名跟 旁白_配音用_v3.txt 一致；
- 删掉 S07e；
- 画面上去掉所有“示意”“推定”标签和确定性说明；S05c、S06g 换重点句；S07d 换数据卡；
- S07d 的重点句“好看，不等于全年舒适。”是“A 不等于 B”句式，一起删掉；
- S08f 改成新的三维镜头（落成一百年），S07c、S08f 用 dur_min 定最短时长；
- 顺手统一两处叫法：S01c 标注“职业技术学校”→“市立职业学校”，S02e 重点句“也是能用的面积”→“也成了能用的面积”（都跟旁白走）；
- 依据栏补上 v3 新事实的出处。

每段 v3 屏幕写法都会核对：按 build_script.py 的规则转成读法后，必须和 旁白_配音用_v3.txt 一字不差。
改之前的文件在 备份_v3改稿前_20261124/。以后直接改 script_data.json，不要再运行本文件。
"""
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "script_data.json"
data = json.loads(DATA.read_text(encoding="utf-8"))
if data["version"] != "v2":
    sys.exit(f"script_data.json 已经是 {data['version']}，不再运行。")

# build_script.py 的读法规则（原样取来，保证核对和生成配音稿用的是同一套）
src = (HERE / "build_script.py").read_text(encoding="utf-8")
ns = {"re": re}
exec(src[src.index("DIGITS ="):src.index("def spoken_chars")], ns)
for_tts = ns["for_tts"]

os.environ["VO_SRC"] = "旁白_配音用_v3.txt"
sys.path.insert(0, str(HERE))
import make_vo  # noqa: E402

V3 = {s["id"]: s for s in make_vo.segments()}

# 读法 → 屏幕写法：只改 v2 也写成阿拉伯数字的那几类（年份、日期、28 间）
CN = "零一二三四五六七八九"


def to_display(t):
    t = re.sub(r"([零一二三四五六七八九]{4})(?=年|到)", lambda m: "".join(str(CN.index(c)) for c in m.group(1)), t)
    t = t.replace("十二月四日", "12月4日").replace("二十八间", "28间")
    return t


shots = {s["id"]: s for ch in data["chapters"] for s in ch["shots"]}
NEW_VO = ["H0e", "S02c", "S03d", "S03e", "S04b", "S04d", "S05b", "S05c", "S05e", "S06b", "S06d", "S06g",
          "S07c", "S07d", "S08a", "S08b", "S08c", "S08d", "S08e", "S08f"]
for sid in NEW_VO:
    shown = to_display(V3[sid]["text"])
    assert for_tts(shown) == V3[sid]["text"], f"{sid} 读法对不上：{for_tts(shown)}"
    shots[sid]["vo"] = shown
for sid, s in V3.items():  # 镜头名跟配音稿一致
    shots[sid]["title"] = s["title"]


def edit(sid, **kw):
    shots[sid].update(kw)


def add_basis(sid, text):
    b = shots[sid]["basis"]
    shots[sid]["basis"] = text if b in ("", "—") else f"{b}{text}"


# ---- 画面字 ----
edit("S00a", screen="左上角小字：1926 · 德绍；周围楼带标签：今天的常见楼")
edit("S01c", screen="标注：工坊 / 市立职业学校 / 连桥 / 礼堂·舞台·食堂 / 工作室宿舍")
edit("S02c", screen="—")
edit("S02e", screen="重点句：连接本身，也成了能用的面积。")
edit("S03c", screen="重点句：楼还站着。")
edit("S04b", screen="重点句：光走了第二段路。")
edit("S05c", screen="重点句：隔断一收，连成一片。")
edit("S05e", screen="—")
edit("S06d", screen="—")
edit("S06g", screen="重点句：关门独处，开门见人。")
edit("S07c", screen="—")
edit("S07d", screen="数据卡：大字“约 1/2”，下面一行“外表面散热 · 经由玻璃”，角标“2011 年测算”。",
     picture="平面图形：建筑外轮廓，热量箭头从外表面散出，其中约一半从玻璃面出去。")

# ---- 依据 ----
add_basis("H0e", "v3 去掉“公平地说”，改成“这些学校并不差”。")
add_basis("S03d", "v3 旁白删去“局部还有砖墙参与承重”半句：说法没错，为简洁省略。")
add_basis("S04b", "v3 画面不再打“光线示意”标签，上面的边界照旧只记在这里。")
edit("S04d", basis="【史料】图 53 图注［G53］：高窗是双层玻璃，用来减少教室之间的声音干扰。旁白只说设计意图，不说效果。"
                   "【边界】没有同期照度、隔声测量：讲义 6.3。")
edit("S05b", basis=shots["S05b"]["basis"] + "v3 改成“前面那所师范学校……各在各的地方”，仍只说这一所。")
add_basis("S05c", "v3 画面不再打“开合示意”标签。")
edit("S05e", basis="【史料】金属节（Metallisches Fest），1929 年 2 月 9 日在德绍校舍举行。滑梯：V&A 博物馆博客说客人顺着长长的金属滑梯进场；"
                   "Heinze-Greenberg 的书里有一张 1929 年照片，图注是“经滑梯入场”；另一篇论文说滑梯连着两栋楼。"
                   "【待核】滑梯的确切位置，所以旁白只说“滑进会场”，不说从哪里滑到哪里。"
                   "【待核】舞台工坊（施莱默）在德绍校舍舞台上排练、演出：常见说法，还没找到一手出处，核不到就删掉后半句。"
                   "固定座椅与今日重建布置：保护管理计划第 45 页［CMP45］。")
add_basis("S06d", "【推定】柜门开向（v3 画面不再打标签）。")
add_basis("S06g", "v3 删掉“当然，排班、噪声和邻里摩擦……”一句。")
edit("S07c", basis="【史料】材料类型：保护管理计划第 35、37、41、61 页［CMP］。【推定】所有色值：材质库只确认了材料类型，颜色是中性值。"
                   "v3 旁白和画面不提色彩方案和舍佩尔（颜色没核过，一提就像在说画面上的颜色是他定的）。"
                   "材料铺上去的顺序和念到的词对齐：抹灰和勒脚、钢窗、玻璃、室内抹灰和水磨石。"
                   "旁白约 17 秒，画面保持约 26 秒（dur_min），后面留给音乐。",
     dur_min=26)
edit("S07d", basis="【史料】Markgraf，第 192 页［MG］，讲义 12.1：2011 年的测算，经外表面传出的热（传输热损失）里约一半经由玻璃。"
                   "旁白用“二零一一年”“从外表面散掉的热”两处把范围说清，不另加说明句；不是 1926 年的数据，也不是总能耗的一半。"
                   "v3 删掉重点句“好看，不等于全年舒适。”。")
add_basis("S08b", "v3 删掉“它没有发明什么……它新在……”。")
add_basis("S08c", "开幕日期：背景研究第五节（1926 年 12 月 4 日，庆典两天）；德绍包豪斯基金会百年活动页也写 4.12.1926。")
add_basis("S08d", "v3 删掉“这座楼成了一个象征”。")
edit("S08f", mode="3D", status="新写：机位待写，要出预演；正式渲染多约 420 帧",
     picture="城市里的方盒子楼退下去，镜头贴着人眼高度绕校舍慢慢走半圈（白模，下午的光）；最后一句念完，"
             "画面上出一行字，然后淡到纸色。资料和许可全放简介，片子里不出。",
     screen="最后一行字：包豪斯校舍　1926—2026",
     basis="【史料】德绍包豪斯基金会 2025/26 年百年纪念活动：校舍里的主展览 2026 年 3 月 28 日开到 2027 年 1 月 10 日；"
           "工作室宿舍 2006 年按原状修复后对外开放住宿。落成日期见 S08c。最后一句回扣 S01b“要绕着它走一圈，才看得懂”。",
     dur_min=17.5)

# ---- 删掉 S07e ----
for ch in data["chapters"]:
    ch["shots"] = [s for s in ch["shots"] if s["id"] != "S07e"]

# ---- 段落 ----
chap = {ch["id"]: ch for ch in data["chapters"]}
chap["S07"].update(name="第 7 章 材料与代价", question="它好看在哪里，又要付出什么？",
                   key="这么多玻璃，也有代价。",
                   takeaway="材料和光把白模变回建筑；大玻璃也带来散热和日晒的代价")
chap["S08"].update(name="结尾 它为什么有名 · 一百年", key="我们站在一百年之后。",
                   takeaway="回答开场的问题：楼本身的组合；新做法凑成一整所学校；一出生就有人看；被赶走，楼留下；"
                            "后来的普及让它显得普通；落成一百年，回扣“绕着它走一圈”")

data["version"] = "v3"
data["date"] = "2026-11-24"
data["tts_note"] = "# v3 相对 v2：后半段（S04 起）重写，删掉 S07e；前半段只改 H0e、S02c、S03d、S03e 四句。对照见 改稿_v3_对照.md。"
data["changes"].insert(0, (
    "**旁白 v3 并入（2026-11-24）**：后半段旁白重写，去掉免责句和“不是 A，而是 B”一类句式；删掉 S07e；结尾 S08f 改成落成一百年的新三维镜头。"
    "画面上去掉所有“示意”“推定”标签，S05c、S06g 换重点句，S07d 换数据卡并删掉重点句。20 段在 Mac mini 上用 1.7B 重配，"
    "和沿用的 18 段合在 `配音/v3_1.7B_全片/`。逐句对照见 `改稿_v3_对照.md`；改之前的文件在 `脚本/备份_v3改稿前_20261124/`。"))

DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
n = sum(len(ch["shots"]) for ch in data["chapters"])
print(f"已写 script_data.json：v3，{n} 个镜头，旁白换了 {len(NEW_VO)} 段")
