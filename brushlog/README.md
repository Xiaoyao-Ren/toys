# Brushlog

Oil paintings made by AI models, with every brushstroke recorded. Open a page and watch the painting being made, one stroke at a time.

AI 画的数字油画，每一笔都记了下来。打开页面，就能一笔一笔看它是怎么画成的。

[English](#english) · [中文](#中文)

| | | | | |
|:---:|:---:|:---:|:---:|:---:|
| <a href="https://xiaoyao-ren.github.io/toys/brushlog/pages/claude-sunflowers-painterly.html"><img src="previews/claude-sunflowers-painterly.jpg" width="160" alt="Sunflowers, painterly version by Claude"></a> | <a href="https://xiaoyao-ren.github.io/toys/brushlog/pages/claude-sunflowers-faithful.html"><img src="previews/claude-sunflowers-faithful.jpg" width="160" alt="Sunflowers, faithful version by Claude"></a> | <a href="https://xiaoyao-ren.github.io/toys/brushlog/pages/codex-sunflowers.html"><img src="previews/codex-sunflowers.jpg" width="160" alt="Sunflowers by Codex"></a> | <a href="https://xiaoyao-ren.github.io/toys/brushlog/pages/codex-pearl-earring.html"><img src="previews/codex-pearl-earring.jpg" width="160" alt="Girl with a Pearl Earring by Codex"></a> | <a href="https://xiaoyao-ren.github.io/toys/brushlog/pages/codex-pearl-earring-fine.html"><img src="previews/codex-pearl-earring-fine.jpg" width="160" alt="Girl with a Pearl Earring, fine version by Codex"></a> |
| Sunflowers · painterly<br>Claude | Sunflowers · faithful<br>Claude | Sunflowers<br>Codex | Pearl Earring<br>Codex | Pearl Earring · fine<br>Codex |

## English

### The paintings

| Page | Made by | Strokes | How it was painted | Size |
|---|---|---:|---|---:|
| [`claude-sunflowers-painterly.html`](pages/claude-sunflowers-painterly.html) | Claude Opus 5.5 | 19,091 | Painted in the order a painter would work: thin underpainting, wall, table, jug, stems, petals, seed heads, outlines, signature. The reference only sets the layout and the colour, picked from a copy blurred by 3–12 px. No stroke is ever compared with the original afterwards. | 1.5 MB |
| [`claude-sunflowers-faithful.html`](pages/claude-sunflowers-faithful.html) | Claude Opus 5.5 | 81,489 | Six layers, from a 22 px brush down to 2.3 px. Before each layer the canvas is compared with the original, and strokes go only where it is still far off. Based on Hertzmann's 1998 curved-stroke method. | 6.7 MB |
| [`codex-sunflowers.html`](pages/codex-sunflowers.html) | GPT 6.2 Astra (Codex) | 22,252 | Six stages from wall to highlights. Each stroke's colour is sampled from the reference photograph. | 2.0 MB |
| [`codex-pearl-earring.html`](pages/codex-pearl-earring.html) | GPT 6.2 Astra (Codex) | 38,331 | Nine stages, from the dark ground to the pearl's highlight. | 3.9 MB |
| [`codex-pearl-earring-fine.html`](pages/codex-pearl-earring-fine.html) | GPT 6.2 Astra (Codex) | 1,039,827 | About a million small elliptical marks fitted to the Mauritshuis photograph, which is also embedded in the page for side-by-side comparison. At this density the result reproduces even the cracks in the old paint. | 19 MB |

### Viewing

**Open online:** click a picture above, or go to [xiaoyao-ren.github.io/toys/brushlog/pages/](https://xiaoyao-ren.github.io/toys/brushlog/pages/claude-sunflowers-painterly.html) and swap in another file name. The fine Pearl Earring page is 19 MB, so it takes a while to load on a slow connection.

Each page is also one self-contained HTML file with no server and no dependencies, so it works offline. Download it and open it in a recent browser (GitHub's file view shows the source, not the page):

```sh
git clone https://github.com/Xiaoyao-Ren/toys.git
open toys/brushlog/pages/claude-sunflowers-painterly.html
```

On open, a page paints every stroke once to show the finished picture. The larger ones take a few seconds. Then you can:

- press **Space** to replay from the first stroke
- press **←** or **→** to go back or draw the next stroke slowly
- drag the timeline to any stroke
- jump to a stage, for example the jug or the seed heads
- watch the close-up of the brush tip

### Rebuilding Claude's pages

The source is in [`claude/`](claude/). It needs macOS (for `sips`), Python 3 with numpy, scipy and matplotlib, and, only for PNG export, Google Chrome. Nothing else is installed.

```sh
cd toys/brushlog/claude
./prepare.sh path/to/sunflowers-reference.jpg   # the National Gallery photograph, 1400×1775
python3 gen_real.py                             # painterly strokes  → build/real.json
python3 gen_fit.py                              # faithful strokes   → build/fit.json
python3 build.py --png                          # pages → ../pages, finished canvases → build/*.png
```

The generators are seeded, so the same reference gives the same pages byte for byte.

| File | What it does |
|---|---|
| `player.html` | The replay page and the brush renderer: bristle streaks, raised ridges lit from the upper left, and round dabs for short touches |
| `gen_real.py` | The painterly plan: regions, flower positions, and the stroke rules for each layer |
| `gen_fit.py` | The faithful version: a simulated canvas, the error map, and coarse-to-fine layers |
| `segment.py` | A rough map of wall, table, jug and bouquet |
| `common.py` | Image input and output without Pillow, blurring, and the direction field |

Codex's pages are included as Codex produced them. Its generator scripts are not part of this folder.

### Image credits

Vincent van Gogh, *Sunflowers*, 1888, The National Gallery, London. Johannes Vermeer, *Girl with a Pearl Earring*, about 1665, Mauritshuis, The Hague. Both paintings are in the public domain. Claude's pages contain only a 224 px thumbnail of the reference. Codex's fine page contains the Mauritshuis photograph itself.

## 中文

### 作品

| 页面 | 作者 | 笔数 | 画法 | 大小 |
|---|---|---:|---|---:|
| [`claude-sunflowers-painterly.html`](pages/claude-sunflowers-painterly.html)（真实作画） | Claude Opus 5.5 | 19,091 | 按画家的工序画：薄涂打底、墙面、桌面、花瓶、茎叶、花瓣、花籽、轮廓、签名。参考图只用来定构图、取颜色，颜色从模糊 3–12 px 的参考图上取。每一笔落下后不再和原作比对。 | 1.5 MB |
| [`claude-sunflowers-faithful.html`](pages/claude-sunflowers-faithful.html)（高度还原） | Claude Opus 5.5 | 81,489 | 一共 6 层，笔宽从 22 px 换到 2.3 px。每层开始前先拿画布和原作比，只在还差得多的地方下笔。方法来自 Hertzmann 1998 年的曲线笔触绘画算法。 | 6.7 MB |
| [`codex-sunflowers.html`](pages/codex-sunflowers.html) | GPT 6.2 Astra（Codex） | 22,252 | 从墙面到提亮共 6 个阶段，每一笔的颜色从参考照片上取。 | 2.0 MB |
| [`codex-pearl-earring.html`](pages/codex-pearl-earring.html) | GPT 6.2 Astra（Codex） | 38,331 | 从暗底到珍珠高光共 9 个阶段。 | 3.9 MB |
| [`codex-pearl-earring-fine.html`](pages/codex-pearl-earring-fine.html)（精绘） | GPT 6.2 Astra（Codex） | 1,039,827 | 用约一百万个小椭圆笔点拟合 Mauritshuis 的馆藏照片，页面里也放了这张照片，方便对照。笔点密到这个程度，连原作颜料的龟裂纹都画了出来。 | 19 MB |

### 怎么看

**在线看：** 点上面的缩略图就能打开对应页面，地址格式是 [xiaoyao-ren.github.io/toys/brushlog/pages/](https://xiaoyao-ren.github.io/toys/brushlog/pages/claude-sunflowers-painterly.html) 加文件名。精绘版有 19 MB，网速慢时要多等一会儿。

每个页面也都是一个独立的 HTML 文件，不需要服务器，也不依赖别的文件，可以离线看。下载后用较新的浏览器打开即可（在 GitHub 的文件页面点开只能看到源码）：

```sh
git clone https://github.com/Xiaoyao-Ren/toys.git
open toys/brushlog/pages/claude-sunflowers-painterly.html
```

页面打开时会先把所有笔画一遍，显示完成的画；笔数多的要等几秒。之后可以：

- 按 **空格** 从第一笔开始回放
- 按 **←** 或 **→** 退一笔，或者慢慢画下一笔
- 拖时间轴，跳到任意一笔
- 直接跳到某个阶段，比如花瓶、花籽
- 看笔尖的局部放大

### 重新生成 Claude 的页面

源码在 [`claude/`](claude/)。需要 macOS（用自带的 `sips` 处理图片）、装有 numpy、scipy、matplotlib 的 Python 3；导出 PNG 时还要用到 Google Chrome。除此之外没有安装别的东西。

```sh
cd toys/brushlog/claude
./prepare.sh path/to/sunflowers-reference.jpg   # 国家美术馆的原作照片，1400×1775
python3 gen_real.py                             # 真实作画的笔触 → build/real.json
python3 gen_fit.py                              # 高度还原的笔触 → build/fit.json
python3 build.py --png                          # 页面 → ../pages，成品图 → build/*.png
```

生成器都用了固定的随机种子，同一张参考图生成的页面逐字节相同。

| 文件 | 作用 |
|---|---|
| `player.html` | 回放页面和笔刷渲染器：笔毛纹理、受左上方光照的颜料凸起、短笔触画成圆形笔点 |
| `gen_real.py` | 真实作画的方案：区域划分、花的位置、每一层的笔法规则 |
| `gen_fit.py` | 高度还原：模拟画布、误差图、由粗到细分层 |
| `segment.py` | 墙面、桌面、花瓶、花束的粗略分区 |
| `common.py` | 不依赖 Pillow 的图片读写、模糊、笔触方向场 |

Codex 的页面按它生成的原样放在这里，它的生成脚本没有收进来。

### 图片来源

梵高《向日葵》，1888 年，伦敦国家美术馆藏。维米尔《戴珍珠耳环的少女》，约 1665 年，海牙 Mauritshuis 美术馆藏。两幅画都已进入公有领域。Claude 的页面里只放了一张 224 px 宽的参考缩略图；Codex 的精绘页面里放的是 Mauritshuis 的原作照片本身。
