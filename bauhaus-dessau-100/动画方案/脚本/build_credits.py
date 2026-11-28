"""生成 `动画方案/资料与许可清单.md`：视频简介用的资料出处与图片许可。不进成片。

  python3 动画方案/脚本/build_credits.py

- 文字资料从 build_script.py 的 SOURCES 表读取（只读不执行），保证和分镜脚本的代码一致；
  其中指向本地讲义的条目，在这里换成公开链接。
- 历史图片从两份 Commons 清单读取作者、年份、许可、文件页。
- 定剪后只需改下面的 PHOTOS（实际出现的图片和镜头），重跑即可。
"""
import ast
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent
OUT = PLAN / "资料与许可清单.md"
BLURB = PLAN / "投稿简介.txt"  # 简介正文 + 第一节短版，整段贴进 B 站 / YouTube 简介
DATE = "2026-11-27"

# ---- 实际用到的历史图片（按镜头）。定剪后删掉没用上的，重跑。 ----
# (Commons 文件名, 用在哪些镜头, 画面里怎么用)
PHOTOS = [
    ("05912-Pirna-1905-Realschule-Brück & Sohn Kunstverlag.jpg", "H0a H0b H0c S01b", "推近；H0c 叠加红黄蓝标注线；S01b 角落小图"),
    ("02911-Wurzen-1903-Gymnasium-Brück & Sohn Kunstverlag.jpg", "H0b", "明信片排开"),
    ("03549-Freiberg-1903-Bürgerschule-Brück & Sohn Kunstverlag.jpg", "H0b", "明信片排开"),
    ("04615-Bischofswerda-1903-Neue Bürgerschule-Brück & Sohn Kunstverlag.jpg", "H0b", "明信片排开"),
    ("12849-Wittenberg-1911-Neue Bürgerschule-Brück & Sohn Kunstverlag.jpg", "H0b", "明信片排开"),
    ("16659-Hartha-1913-Bürgerschule-Brück & Sohn Kunstverlag.jpg", "H0b H0e", "明信片排开；H0e 慢推"),
    ("08661-Meißen-1907-II. Bürgerschule (Johannesschule)-Brück & Sohn Kunstverlag.jpg", "H0b", "明信片排开"),
    ("11519-Marienberg-1910-Bürgerschule-Brück & Sohn Kunstverlag.jpg", "H0b", "明信片排开"),
    ("12548-Kamenz-1911-Neue Realschule-Brück & Sohn Kunstverlag.jpg", "H0f", "两张并排，慢推"),
    ("15483-Radeberg-1913-Neue Realschule-Brück & Sohn Kunstverlag.jpg", "H0f", "两张并排，慢推"),
    ("1905-dresden-plauen-lehrerseminar-1.jpg", "H0b H0d H0g", "明信片"),
    ("Gymnasium Dresden-Plauen 1897 Grundriss 02.jpg", "H0d H0g S01d S03b S05b", "H0d 平面图上叠加色块（一层）；其余镜头作角落小图"),
    ("Gymnasium Dresden-Plauen 1897 Grundriss 03.jpg", "H0d", "裁出平面部分作右上角小图，礼堂涂蓝"),
    ("Gymnasium Dresden-Plauen 1897 Grundriss 04.jpg", "H0d", "裁出校舍部分作右下角小图，宿舍涂蓝"),
]

FAGUS = {
    "file": "1911-1914 durch die Architekten Walter Gropius und Adolf Meyer erbautes Fagus-Werk in Alfeld Leine, Fotograf Edmund Lill, Provenienz Landesmuseum Oldenburg.jpg",
    "shots": "H0f",
    "use": "慢推，红框圈出玻璃转角",
}

# 今天的校舍：S08f 结尾“楼里还在办展览，宿舍的房间还能住人”时整页出现（2026-11-25 加，用户要求结尾放一张现状照片）
NIGHT = {
    "file": "Erleuchtete Fassadenseite des Bauhausgebäudes in Dessau, 2019.jpg",
    "shots": "S08f",
    "use": "整页照片，慢推",
}

# 开头 S00a 的三张现状小照片（2026-11-26 加，用户想在开头放一点校舍照片、但不挡主体建筑）
OPENING = [
    {"file": "Bauhausgebäude Dessau - Atelierhaus.jpg", "author": "Michael Deutsch", "year": "2019", "what": "工作室宿舍楼的白墙和小阳台"},
    {"file": "2020-09-18-Bauhaus-Dessau.jpg", "author": "Gunnar Klack", "year": "2020", "what": "校舍一组楼和平屋顶"},
    {"file": "Fassade des Bauhausgebädes, Dessau 2019.jpg", "author": "Leojng", "year": "2019", "what": "工坊翼的玻璃转角"},
]

# 投稿封面（2026-11-27 用户从 11 张候选里选定）：整张现状照片放在封面右侧，左边纸色竖板写标题
COVER = {
    "file": "2020-09-18-Bauhaus-Dessau-Werkstattfluegel-Ecke-2.jpg",
    "author": "Gunnar Klack",
    "year": "2020",
    "use": "投稿封面右侧（16:9 和 4:3 各裁一次），左边纸色竖板写标题，照片本身没改",
}
# 备选封面（照片 3，精剪/封面备选_照片3_*）用的是结尾那张夜景（NIGHT，Leojng）。改用它时，把上面 COVER 换成 NIGHT 的文件、作者、年份，重跑。

# 简介正文（2026-11-27 拟，内容按 旁白_配音用_v3.txt；改片子内容时一起改）
INTRO = """2026 年 12 月 4 日，德绍的包豪斯校舍落成满 100 年。

白墙、平屋顶、一大面玻璃，这样的楼今天随处可见。可它是世界文化遗产。1938 年，纽约现代艺术博物馆的馆长写道：在建筑上，它是二十年代最重要的一座。它凭什么这么有名？

片子先回到 1926 年以前，看看那时德国的学校长什么样，再用三维模型把校舍一处一处拆开看：
· 一所学校为什么拆成五块高低不同的楼
· 连桥怎样跨过公共道路，把两所学校连起来
· 工坊的玻璃为什么能整片挂在骨架外面
· 夹在教室中间的走廊，光从哪里来
· 食堂、舞台和礼堂怎样共用一套空间
· 一间间小宿舍，怎样既能一个人待着，又不跟大家隔开
· 这么多玻璃，要付出什么代价
最后回到开头那个问题，也讲到 1932 年学校被迫离开德绍以后的事。"""

# Commons 说明字段被截断或不清楚的，在这里改写
DESC = {
    "1905-dresden-plauen-lehrerseminar-1.jpg": "Königliches Lehrerseminar Dresden-Plauen（今 Gymnasium Dresden-Plauen）",
}

# ---- 指向本地文件的资料，换成公开链接或完整出处 ----
PUBLIC = {
    "MG": ("Monika Markgraf，关于包豪斯校舍节能改善的概念研究，第 191—196 页（下载到的摘页没有写出版年，这里不替它定年）",
           "https://www.gdynia.pl/modernizm/module/Files/controller/Default/action/downloadFile/hash/7fbe62e30d4b3507f1d7f08f63b84745"),
    "MG20": ("Monika Markgraf，Das Bauhausgebäude in Dessau，讲座整理文，2020（历次外窗与修缮）",
             "https://www.moderne-regional.de/fachbeitrag-das-bauhausgebaeude-in-dessau/"),
    "FEST": ("Anja Guttenberger，包豪斯节庆文化研究，2019，Bauhaus Kooperation",
             "https://bauhauskooperation.de/wissen/artikel/artikel-detail/artikel-165?cHash=2574a56531b12fad331c6c92a93edc15"),
    "MOMA38": ("MoMA，Bauhaus 1919–1928 展览目录，1938（片中引文为本片自译）",
               "https://www.moma.org/documents/moma_catalogue_2735_300190238.pdf"),
    "PC": ("Brück & Sohn Kunstverlag Meißen 学校明信片，Wikimedia Commons，CC0（逐张见上一节）",
           "https://commons.wikimedia.org/wiki/Category:Postcards_published_by_Br%C3%BCck_%26_Sohn"),
}


def load_sources():
    tree = ast.parse((HERE / "build_script.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "SOURCES" for t in node.targets):
            return ast.literal_eval(node.value)
    raise SystemExit("build_script.py 里没找到 SOURCES")


def load_commons():
    idx = {}
    for p in [PLAN / "素材_第0章/明信片清单_commons.json",
              PLAN / "素材_第0章/补充候选_清单.json",
              PLAN / "素材_第0章/普劳恩师范学校/清单_commons.json"]:
        for it in json.loads(p.read_text(encoding="utf-8")):
            name = it["t"].removeprefix("File:")
            idx.setdefault(name, it)
    return idx


def file_page(name):
    return "https://commons.wikimedia.org/wiki/File:" + quote(name.replace(" ", "_"), safe="_-.,()")


def clean_artist(a):
    a = a.replace("&amp;", "&")
    return "佚名" if a.startswith("Unknown author") else a


commons = load_commons()
sources = load_sources()
missing = [n for n, _, _ in PHOTOS if n not in commons]
if missing:
    raise SystemExit(f"清单里找不到：{missing}")
bad = [n for n, _, _ in PHOTOS if commons[n]["lic"] not in ("CC0", "Public domain")]
if bad:
    raise SystemExit(f"这些图不是 CC0 / 公有领域，需要单独署名：{bad}")

L = []
w = L.append
w(f"# 资料与许可清单（视频简介用）\n")
w(f"{DATE} · 由 `脚本/build_credits.py` 生成，改图片或资料后重跑，不要手改本文件。\n")
w("这份清单**不进成片**，发布时贴到简介（或置顶评论）。第一节是可以直接粘贴的短版；后面是逐张、逐条的详版，链接都在里面。")
w("本清单是按公开许可条款整理的，**不是法律意见**。\n")

# ---- 一、短版 ----
w("## 一、简介短版（直接粘贴）\n")
w("```text")
w("关于画面")
w("· 三维模型是根据公开历史资料做的 1926 年空间关系重建，部分尺寸和细节是推定的，不是测绘图或修缮图。")
w("· 片中材质颜色只表示材料类型，不是核定的历史色号。开头的“今天的方盒子楼”是示意，不对应真实街区。")
w("· 原理图、标注、时间线和法古斯工厂线稿为本片自绘。")
w("")
w("历史图片")
w("· 学校明信片（1903—1913）：Brück & Sohn Kunstverlag Meißen，Wikimedia Commons，CC0")
w("· 德累斯顿-普劳恩王家师范学校：平面图 A. Nitzelnadel，1897；明信片 1905；Wikimedia Commons，公有领域")
w("· 法古斯工厂照片：Edmund Lill 摄，约 1912，Landesmuseum Oldenburg，CC BY-SA 3.0，via Wikimedia Commons。"
  "片中加了红框标注，带标注的画面同样按 CC BY-SA 3.0 提供。")
w("")
w("今天的照片")
w("· 开头三张：Michael Deutsch 摄（2019）、Gunnar Klack 摄（2020）、Leojng 摄（2019），均为 CC BY-SA 4.0，via Wikimedia Commons")
w("· 结尾夜景（2019）：Leojng 摄，CC BY-SA 4.0，via Wikimedia Commons")
w("· 封面照片（2020）：Gunnar Klack 摄，CC BY-SA 4.0，via Wikimedia Commons")
w("")
w("主要资料")
w("· Walter Gropius：Bauhausbauten Dessau，1930")
w("· Bauhaus Dessau Conservation Management Plan，2022")
w("· 包豪斯德绍基金会：包豪斯校舍介绍")
w("· Uwe Steinecke：工作室宿舍专题，萨克森-安哈尔特州文保局，2019")
w("· Robin Krause：Die Farbgebung des Bauhausgebäudes in Dessau，Architectus，2000")
w("· Monika Markgraf：包豪斯校舍节能改善研究；2020 年讲座整理")
w("· 《bauhaus》杂志 1926 年第 1 期；MoMA《Bauhaus 1919–1928》目录，1938")
w("· UNESCO：世界遗产 729 号；法古斯工厂列入名录的决定")
w("引文为本片自译。完整出处和链接见置顶评论。")
w("")
w("制作")
w("· 三维：Blender　动画与排版：Remotion　剪辑与编码：FFmpeg")
w("· 字体：Jost、Noto Sans SC（SIL Open Font License 1.1）")
w("· 配音：AI 合成（Qwen3-TTS，Apache-2.0）")
w("· 音乐：本片自制（FluidSynth，MuseScore_General 音色库）")
w("```\n")
short_len = len("\n".join(L[L.index("```text") + 1:]))
w(f"短版约 {round(short_len, -2)} 字，B 站简介（2000 字以内）和 YouTube 简介（5000 字符以内）都放得下。")
w("详版链接多，建议放置顶评论或外链页面。\n")

# ---- 二、历史图片 ----
w("## 二、历史图片（逐张）\n")
w("片中和封面只用了下面这些图片；全部来自 Wikimedia Commons。CC0 和公有领域的图片法律上不要求署名，这里仍按惯例写明。最后五行是今天的照片（开头三张、结尾夜景、封面），其余是历史图片。\n")
w("| 镜头 | 图片 | 作者 / 出版者 | 年份 | 许可 | 文件页 | 画面处理 |")
w("|---|---|---|---|---|---|---|")
for name, shots, use in PHOTOS:
    it = commons[name]
    year = it["date"][:4] if not it["date"].startswith("2014") else "1897"
    lic = "公有领域" if it["lic"] == "Public domain" else it["lic"]
    desc = DESC.get(name) or it.get("desc") or name
    w(f"| {shots} | {desc} | {clean_artist(it['artist'])} | {year} | {lic} | {file_page(name)} | {use} |")
w(f"| {FAGUS['shots']} | 法古斯工厂，阿尔费尔德 | Edmund Lill 摄；藏 Landesmuseum Oldenburg | 约 1912 | **CC BY-SA 3.0** | {file_page(FAGUS['file'])} | {FAGUS['use']} |")
for o in OPENING:
    w(f"| S00a | 包豪斯校舍，{o['what']} | {o['author']} 摄（自己的作品） | {o['year']} | **CC BY-SA 4.0** | {file_page(o['file'])} | 右侧小照片，裁成 3:2 |")
w(f"| {NIGHT['shots']} | 包豪斯校舍工坊翼夜景，德绍 | Leojng 摄（自己的作品） | 2019 | **CC BY-SA 4.0** | {file_page(NIGHT['file'])} | {NIGHT['use']} |")
w(f"| 封面 | 包豪斯校舍工坊翼和塔楼，从东南方向拍 | {COVER['author']} 摄（自己的作品） | {COVER['year']} | **CC BY-SA 4.0** | {file_page(COVER['file'])} | {COVER['use']} |")
w("")
w("说明：\n")
w("- 普劳恩平面图出自 A. Nitzelnadel，《Erster Bericht über das königliche Lehrerseminar zu Plauen bei Dresden》，1897。"
  "Grundriss 04 在 Commons 上的“日期”字段是上传日期 2014-10-10，原图同为 1897 年。")
w("- **需要署名的图片有六张：法古斯照片、开头三张现状小照片、结尾的校舍夜景、封面照片。** **画面里和封面上都不写署名小字（2026-11-26 用户定：影响观感），署名全部写在简介里（第一节短版已列出作者和许可）。**"
  "夜景照片没有改动画面内容，只裁成画框比例、慢慢推近；CC BY-SA 4.0 同样要求署名、注明许可，改编部分按相同许可提供。"
  "（2026-11-25 在 Commons 文件页核对：CC BY-SA 4.0，作者 Leojng，2019-11-16 拍摄。）")
w("- 法古斯照片："
  "CC BY-SA 3.0 的“相同方式共享”要求：加了红框的那个画面属于改编，改编部分也按 CC BY-SA 3.0 提供；"
  "整部片子把它当作多件作品之一放进来，一般不因此要求整片改用这个许可。这是按条款字面的理解，不是法律意见。"
  "Edmund Lill（1874—1958）的照片在德国可能仍在著作权保护期内，所以只按上面的许可使用，不当作公有领域。"
  "（2026-11-09 已在 Commons 文件页核对：CC BY-SA 3.0，作者 Edmund Lill，约 1912，来源 Landesmuseum Oldenburg。）")
w("- 明信片清单里还有几张 CC BY-SA 的（例如 Radeberg 1925、1928，Meißen 1997 年重印本），**片中没用**。"
  "以后换图时如果用到它们，要像法古斯照片一样署名。`build_credits.py` 遇到非 CC0、非公有领域的图片会直接报错提醒。")
w("- 封面另有一张备选（`精剪/封面备选_照片3_*`），用的是结尾那张夜景（Leojng 摄，CC BY-SA 4.0）。"
  "如果投稿改用备选，短版里“封面照片”那一行改成“封面照片（2019）：Leojng 摄，CC BY-SA 4.0，via Wikimedia Commons”。")
w("- 发布前在各文件页再看一眼许可，Commons 偶尔会更正许可信息。\n")

# ---- 三、文字资料 ----
w("## 三、文字资料（片中说法的依据）\n")
w("代码和 `分镜脚本_v2.md` 每个镜头“依据”一栏里的代码一一对应，方便有人问起某句话的出处时查。\n")
w("| 代码 | 资料 | 链接 |")
w("|---|---|---|")
for code, name, url in sources:
    key = code.split()[0]
    if key in PUBLIC:
        name, url = PUBLIC[key]
    name = name.replace("，见讲义", "")
    url = url.strip("`")
    w(f"| {code} | {name} | {url} |")
w("")
w("说明：\n")
w("- 原始资料和研究文献的扫描图、照片**没有放进片子**，片中只引用其中的事实，画面用自绘图和三维模型表达。")
w("- Gropius 1930 年的书是设计者本人的说明，片中当作“设计者怎么说”来引用，不当作建成当天的测绘记录。")
w("- 宿舍面积等几处数字各资料说法不一，片中保留分歧，不选一个当定论。\n")

# ---- 四、模型 ----
w("## 四、三维模型\n")
w("- 校舍、场地、树木和局部剖切模型：本片自建，是 **1926 年空间关系重建**，不是测绘复原，也不是修缮图。")
w("- 主要依据：Gropius 1930 年书中图版（平面、剖面、图 53 走廊借光、图 56 礼堂座椅、图 69 食堂、图 71 宿舍）、"
  "2022 年保护管理计划第 33—45 页、州文保局 2019 年工作室宿舍专题。")
w("- 推定部分：第一轮楼体尺度按比例推定；连桥截面只用来解释空间，没有补造钢筋和墙内构造；"
  "礼堂折叠墙的板片数、开度和座椅排法是示意；材质库的颜色是“非核定色号”。")
w("- 开头的方盒子楼群是程序随机生成的示意（`三维渲染/tools/make_city.py`），不对应德绍的真实街区。")
w("- 建议片尾或简介保留一句：**“1926 空间关系重建 · 部分细节推定”**。\n")

# ---- 五、工具、字体、声音 ----
w("## 五、工具、字体、声音\n")
w("| 项目 | 用了什么 | 许可 | 要注意的 |")
w("|---|---|---|---|")
w("| 三维 | Blender | GPL-3.0 | 渲染出来的画面不受 GPL 约束，可以随意使用 |")
w("| 动画与排版 | Remotion 4 | Remotion License（源码公开，非开源） | 个人、3 人以内的公司、非营利组织可免费使用，包括商用。"
  "如果以后由 4 人以上的营利公司来做，需要买公司许可 |")
w("| 编码 | FFmpeg | LGPL / GPL | 只用作工具，无额外要求 |")
w("| 字体 | Jost（Indestructible Type*） | SIL OFL 1.1 | 可用于视频，不要求署名 |")
w("| 字体 | Noto Sans SC（Google、Adobe） | SIL OFL 1.1 | 可用于视频，不要求署名 |")
w("| 配音 | Qwen3-TTS 1.7B（克隆 Qwen3 设计的男声，本机生成） | Apache-2.0 | "
  "在国内平台发布时，按 2025 年 9 月起施行的《人工智能生成合成内容标识办法》，"
  "建议在简介写“配音由 AI 合成”，并在投稿页勾选平台的 AI 生成内容声明 |")
w("| 音乐 | 本片自制：代码写谱（`动画方案/脚本/make_music.py`），FluidSynth 合成 | FluidSynth：LGPL-2.1；音色库 MuseScore_General：MIT | 简介写“音乐：本片自制（FluidSynth，MuseScore_General 音色库）” |")
w("")

# ---- 六、发布前核对 ----
w("## 六、发布前核对\n")
w("- [x] 对照成片核对 `PHOTOS`：历史图片 16 张都在片中出现，镜头号已按成片更新；开头另加三张现状照片（2026-11-26）")
w("- [x] 画面里不写署名小字（用户定）；简介短版已列出全部需要署名的照片的作者和许可（2026-11-26）")
w("- [x] 各 Commons 文件页的许可已用 Commons 接口查过：10 张 CC0、4 张公有领域、法古斯 CC BY-SA 3.0、开头三张和夜景 CC BY-SA 4.0，和本表一致（2026-11-26）。"
  "如果离发布还有很久，发布前再查一次")
w("- [ ] 平台的 AI 生成内容声明已勾选")

OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
i = L.index("```text")
short = "\n".join(L[i + 1:L.index("```\n", i)])
blurb = INTRO + "\n\n" + "—" * 12 + "\n\n" + short + "\n"
BLURB.write_text(blurb, encoding="utf-8")
print(f"写好 {BLURB.relative_to(PLAN.parent)}：{len(blurb)} 字（B 站简介上限 2000）")
print(f"写好 {OUT.relative_to(PLAN.parent)}：{len(PHOTOS) + 3 + len(OPENING)} 张图片，{len(sources)} 条资料")
