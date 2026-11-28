# 三维渲染包

全片 28 个三维镜头的渲染包。本机做预演；正式渲染原计划租云端显卡，2026-11-24 起改在本机（Mac mini）跑，已渲完。整个文件夹自带全部素材，路径都是相对的，不需要账号、网络或本机的其他文件。

## 里面有什么

| 路径 | 内容 |
|---|---|
| `shots.json` | 镜头表：时长、用哪些模型、隐藏什么、动作、机位、标注锚点。**改机位、改时长只改这里** |
| `blender/shot.py` | 按镜头表搭场景、出图。预演、正式渲染、算锚点都用它 |
| `assets/` | 模型（glb）、材质库（blend）、`SOURCES.json`（每个文件的来源和校验值） |
| `tools/pack_assets.py` | 从 `素材_Codex_第三轮` 把模型收进 `assets/`。模型更新后在本机重跑；云端不用跑 |
| `tools/make_city.py` | 生成开头的“今天的方盒子楼”（`assets/city_boxes.glb`），固定随机种子 |
| `tools/sync_check.py` | 核对镜头表和分镜脚本的时长是否一致 |
| `tools/previs_all.sh` | 本机预演：每个镜头出首、中、尾三帧，拼成 `previs/总览.jpg` |
| `tools/previs_steps.py` | 本机步进预演：每个镜头每 6 帧出一张（每秒 4 张），给全片粗剪用，结果在 `previs_粗剪/` |
| `tools/render_all.sh` | 云端正式渲染：全部镜头逐帧出图，再算锚点 |
| `previs/` | 预演结果（本机） |
| `previs_粗剪/` | 步进预演结果（本机）：`previs_粗剪/<镜头>[_<底片>]/####.png`、带标注镜头的 `anchors.json`、`log.txt` |
| `renders/` | 正式渲染结果：`renders/<镜头>[_<底片>]/####.png` 和 `anchors.json` |

## 本机预演

需要 Blender 4.5 LTS。预演用 Workbench，每帧几秒；渲染时不要开 Remotion Studio 和浏览器（8 GB 内存不够）。

```bash
tools/previs_all.sh            # 全部镜头，约半小时
tools/previs_all.sh S03d S06g  # 只重做这几个
python3 tools/sync_check.py    # 改过时长后核对
```

## 给粗剪出步进预演（2026-11-10）

全片粗剪（动态分镜）不用逐帧画面，每 6 帧一张就够看机位和节奏。`shot.py` 加了 `--step N`：只出每隔 N 帧的那些帧，再加上最后一帧，三种模式（预演、正式渲染、算锚点）都能用。

```bash
python3 tools/previs_steps.py            # 全部三维镜头，两个 Blender 同时跑；已经出过的帧会跳过
python3 tools/previs_steps.py S01c S02b  # 只做这几个
# 带标注的镜头（S01c、S03c、S03d、S05b）再算一遍锚点，和预演帧同步：
$BLENDER -b --factory-startup --python blender/shot.py -- --shot S01c --mode anchors --step 6 --out previs_粗剪
# 把预演帧、旁白、字幕收进 Remotion 工程（样片/remotion），生成 src/film/data/film.json：
~/.local/share/mamba/envs/asr/bin/python ../动画方案/脚本/make_rough.py
```

用时参考（M3 8 GB，两个进程同时跑，2026-11-10 实测）：每张从 0.3 秒到 11 秒不等，差别主要看镜头里显示多少模型。快的如 S04d（49 张 12 秒）、S03f（56 张 30 秒）、S05e（59 张 69 秒）；慢的如 S07c（106 张 824 秒，带材质）、S06g（79 张 714 秒）、S01d（59 张 633 秒）、S00b（59 张 610 秒）。27 个三维镜头共 1630 张，合计约 2.8 小时进程时间。粗剪合成是 `样片/remotion/src/film/RoughCut.tsx`，合成名 `RoughCut`。

改了镜头时长或机位后：删掉 `previs_粗剪/` 里对应镜头的文件夹，重跑上面三步，再重渲粗剪。

## 本机（Mac mini）正式渲染实测（2026-11-24）

机器：Apple M4（10 核显卡），24 GB 内存，Blender 4.5.15，Cycles 走 Metal，默认 64 采样加 OIDN 降噪，1920×1080。

| 镜头 | 内容 | 每帧 |
|---|---|---|
| S03d | 全楼外景 | 约 11 秒 |
| S05b | 礼堂剖切（单独模型） | 约 6.5 秒 |
| S07c | 材质铺上以后、下午斜阳 | 约 22 秒 |
| S08f | 全楼加方盒子楼、下午斜阳 | 约 10—13 秒 |

- 第一次在一台机器上渲 Cycles 要先编译显卡内核，多约 40 秒，以后有缓存。
- 每个 Blender 进程最多约 3 GB 内存。每张 PNG 约 1.5—2.1 MB。
- 全片 28 个三维镜头，多层底片按各自的帧范围算，共约 9,730 帧。按上面的速度估：本机连续跑约 27 小时，存约 18 GB。
- 渲的时候不要让电脑睡眠（例如用 `caffeinate -i tools/render_all.sh`）。显卡会一直满载，别的重活会变慢。
- 本机跑 `render_all.sh` 要先设 `BLENDER=/Applications/Blender.app/Contents/MacOS/Blender`。

**实际跑完（2026-11-24 17:13 — 11-25 18:46）**：31 个文件夹（28 个镜头，多层底片分开），共 9,702 帧，没有缺帧；纯出图 25.3 小时，平均每帧 9.4 秒，加上每个镜头导入模型，全程约 25.5 小时；`renders/` 共 17 GB。日志 `renders/log.txt` 里没有报错。抽帧总览在 `检查_正式渲染/`。

渲完后发现并重渲的：

- **S02c 第一层（A_full）**：机位在职业学校顶层里面，近裁切面把墙和屋顶切开，左下角露出黑色的墙体内部（预演用 Workbench 看不出来，只是一块灰）。改成这一层把职业学校整栋藏掉，机位不变，133 帧重渲。旧帧在 `renders_旧帧/S02c_A_full_黑角/`。
- 前后推拉机位不管用：正交相机往前推会切到连桥，往后拉职业学校屋顶会挡住半个画面。
- **S00a、S00b（630 帧，11-26）**：用户觉得开头纯白太单调，改成“今天的外观”。新动作 `today_look` 换掉校舍、场地、树和周边楼的材质（颜色在 `shot.py` 的 `TODAY`、`CITY_FACADES` 里），再加一块向远处渐隐的城市地面；`ground_fade_to` / `ground_fade_t` 让地面随时间往里收。新灯光 `today` 是 Nishita 天空加暖色太阳。S00b 的 `shift_x` 加了 `shift_x_from` / `shift_x_t`，开头 2.5 秒从 0 过渡到 0.16，接上 S00a 不再横跳。每帧约 10 秒。旧帧在 `renders_旧帧/S00a_白模/`、`S00b_白模/`。
- **S08e、S08f（720 帧，11-26）**：片尾也改成今天的外观（`today_look`），灯光换成新加的 `sunset`：太阳仰角约 9°、南偏东约 25°，暖橙色。方向是为画面定的示意光——S08f 结尾机位在东边，真按西边的夕阳打光会整片背光。`today_look` 加了 `ground_fade` 参数（地面起始的渐隐半径）。旧帧在 `renders_旧帧/S08e_白模/`、`S08f_白模外景光/`。
- **S03i 整段（270 帧）**：原来相机仰拍，竖线往上收，墙看着是斜的。改成相机放平，加 `shift_y` 0.23（镜头上移）。`shift_x`、`shift_y` 写在 `camera` 里，单位是画幅宽度的比例。旧帧在 `renders_旧帧/S03i_仰拍/`。
- **S08f 整段（420 帧）**：原来 1—9 秒从外景光渐变到 `late_afternoon`，结尾机位在东边、太阳在西偏南，楼正面背光，阴影偏蓝灰，和全片的暖纸色不搭。用户 11-25 定：去掉换光，全程外景光（阴影偏暖灰）。旧帧在 `renders_旧帧/S08f_傍晚光/`。

## 云端正式渲染

1. **租机器**：一张 NVIDIA 显卡即可（例如 RTX 5090），Linux。脚本按 OPTIX → CUDA → HIP → ONEAPI → METAL 的顺序自动选显卡，不用设置。
2. **装 Blender 4.5 LTS**：从 blender.org 下载 Linux 版压缩包，解开即可用，不用安装。
3. **上传本文件夹**：打包成 zip 上传后解开。素材约 31 MB。文件夹名有中文，如果云端解压后名字乱码，改成英文名（例如 `bauhaus3d`）也没关系，里面全是相对路径。
4. **先试一个镜头，量一下速度**：

   ```bash
   BLENDER=~/blender-4.5/blender
   $BLENDER -b --factory-startup --python blender/shot.py -- --shot S03d --mode render --frames 1,120
   ```

   日志里每帧会打印用时。全片约 9,560 帧（27 个镜头，多层底片按层算；2026-11-10 按定稿配音重排后的时长，S03c 也要重渲），按这个用时估算总时长和租金。
5. **全部渲染**：

   ```bash
   BLENDER=~/blender-4.5/blender tools/render_all.sh
   ```

   - 断了重跑同一条命令，已存在的帧自动跳过。
   - 一台机器有多张卡：每张卡开一个进程，分不同镜头，例如 `CUDA_VISIBLE_DEVICES=0 tools/render_all.sh S00a S00b …` 和 `CUDA_VISIBLE_DEVICES=1 tools/render_all.sh S05b …`。
   - 一个长镜头拆给几台机器：`--range 起帧 止帧`（镜头内帧号，从 1 开始）。
   - 想要更干净的画面：加 `--samples 128`（默认 64，已开 OIDN 降噪）。
   - 只想快速看几帧：加 `--scale 50`（画面缩到一半）和 `--out 某个文件夹`（存到别处，不动 `renders/`）。已存在的帧会跳过，改了镜头表再试要换一个 `--out` 文件夹或先删旧帧。
6. **下载 `renders/`**：PNG 带透明通道，每帧大约几 MB，全片可能有几十 GB（没实测，按 S03 样片的帧大小估）。可以先在云端打包再下载。

## 封面用的模型图（2026-11-27）

封面另渲了五张静帧，不进片子，配置在 `封面配置/`：`spec_白天.json`（CVA、CVC、CVD，夕阳 golden），`spec_蓝调.json`（CVB、CVE，蓝调时刻 bluehour，曝光 +0.6，室内亮灯）。
材质用 S07c 的材质库（`material_reveal`，时间全设 0），场地用 `today_look`（地面颜色由 `ground_colors` 指定），背景是真实天空（`film_transparent` 关掉），不放树。
用到两个新动作或参数：`interior_glow`（天花、室内抹灰加暖色自发光），渲染设置里的 `exposure`。

```bash
$BLENDER -b --factory-startup --python blender/shot.py -- --shot CVA --mode render --frames 1 --scale 150 --samples 256 --spec 封面配置/spec_白天.json --out 封面输出
```

每张 2880×1620，256 采样，约 70—100 秒。

## 渲出来的帧怎么用

- 帧号是整个镜头的帧号，多层底片（例如 S04b 的 A_exterior、B_section）各层共用同一时间轴，Remotion 里直接叠化。
- 调色（微暖 B 档）在 Remotion 里统一加（`样片/remotion/src/kit/WarmGrade.tsx`），Blender 里不调，改色不用重渲。
- `anchors.json` 是标注锚点在画面上的坐标，给 Remotion 的 `Label` 用。
- 锚点的名字和某个会动的体块同名时，程序会让锚点跟着那个体块一起动（例如 S01c 的五块抬起 4 米）。所以 `shots.json` 里这类锚点要写体块**没动时**的位置，不要把位移先加进去，否则标注点会多飘出一段。

## S07c 的两个动作（2026-11-10 写好）

**`material_reveal`：材质一层层铺到白模上。** 在 `shots.json` 里这样写：

| 字段 | 意思 |
|---|---|
| `library` | 材质库在 `assets` 里的名字（`materials_library`） |
| `assets` | 给哪些模型上材质，默认 `main`。场地和树不在里面，所以一直是白模 |
| `layers` | 每层一条：`name`（只用于日志）、`slots`（材质槽名，`"*"` 表示其他层没点名的全部槽）、`t`（开始和结束的秒数） |
| `from` | 可选。材质从这一点向外铺开（glTF 坐标）。不写就是整层同时淡入 |
| `soft` | 铺开时边缘的过渡宽度，单位米，默认 12 |
| `glow` | 可选。铺开的前沿加一条很淡的亮边，数值是亮度；0 或不写就没有。只在玻璃上看得出来 |

- 槽名要和材质库里的材质同名。库里没有的槽、模型里没用到的槽，日志会提示，那一部分保持白模。
- 预演（Workbench）只能显示颜色淡入，看不出铺开的方向和玻璃的反射，要看效果得用 Cycles 试渲。

**`light_blend`：从一套灯光过渡到另一套。** 写 `from`、`to`（`shots.json` 里 `lights` 的名字）和 `t`。太阳的方向、强度、颜色和环境光一起渐变。预演里看不出来，会跳过。

**`late_afternoon` 灯光**：S07c 结尾用。太阳在西偏南、仰角约 22°，环境光用 Blender 自带的 Nishita 物理天空。这是示意照明，不是按 1926 年某一天推算的光照。画面背景是透明的，所以天空只在玻璃的反射和透过玻璃的地方看得到。

S07c 现在的顺序和时间（秒，镜头内）：7.2–9.8 外墙抹灰和勒脚，8.6–12.2 钢窗，12.1–14.5 玻璃，13.0–16.0 室内抹灰、水磨石和其余，16.0–23.5 换光。时间是按定稿旁白念到“钢窗、玻璃、抹灰、水磨石”的位置定的。材质库里的颜色都是中性灰，只说明材料类型，不是核定色号。

本机试渲（半尺寸、32 采样，10 张单帧，已垫纸色）在 `previs/S07c_试渲_20261110/`。重做的命令：

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/shot.py -- --shot S07c --mode render --frames 1,215,240,265,300,330,360,390,480,630 --scale 50 --samples 32 --out /tmp/s07c_test
```

## 还没做完

- 机位都是草稿，以预演总览确认后的 `status` 为准。
- S03f 柱顶有黑色小方块：柱子被剖切面切开后露出的内部，看着像制图里的涂黑截面，暂时保留。
