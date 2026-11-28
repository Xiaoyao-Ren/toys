# toys

Small things I make, one folder each.

我做的小东西，一样一个文件夹。

[English](#english) · [中文](#中文)

## English

| Folder | What it does | Runs on |
|---|---|---|
| [`keytone/`](keytone/) | Plays mechanical keyboard sounds as you type. 10 recorded keyboards, with separate sounds for Tab, Shift, Enter, Space and more. | macOS 13+, Apple Silicon |
| [`cursorlingo/`](cursorlingo/) | Double-tap Option over a foreign word to get a Chinese translation that fits the sentence it is in. Uses on-device OCR and an LLM API you choose. | macOS 27+ |
| [`brushlog/`](brushlog/) | Oil paintings made by AI models (Claude and Codex), with every brushstroke recorded. Open a page to replay the painting one stroke at a time. [Gallery](https://xiaoyao-ren.github.io/toys/brushlog/) | Any recent browser |
| [`clash-traffic-monitor/`](clash-traffic-monitor/) | Records how much traffic each app, domain and proxy node uses, read from Clash Verge's core. Local SQLite plus a browser dashboard. | macOS with Clash Verge Rev |
| [`bauhaus-dessau-100/`](bauhaus-dessau-100/) | Source for a 9-minute Chinese explainer film on the Bauhaus building in Dessau, 100 years after it opened: the 3D model of the 1926 building, the Blender shot list and render scripts, a Remotion project, and the scripts that made the narration, subtitles and music. | Blender 4.5, Node.js 20+, Python |

### Using one

Each folder is a self-contained project. Clone this repository, go into the folder, and follow its README:

```sh
git clone https://github.com/Xiaoyao-Ren/toys.git
cd toys/keytone
```

The macOS apps are built from source with the scripts in each folder. There are no prebuilt downloads yet. Clash Traffic Monitor is a Python script; its `install.sh` sets it up. Brushlog needs no build: its pages open directly in a browser. The Bauhaus film folder leaves out the 17 GB of rendered frames and the finished video; its README says how to render them again.

### History

KeyTone and CursorLingo used to have their own repositories. They were moved here with their full commit history; the old repositories are archived.

### License

Each folder has its own license file. Anything without one is under the [MIT license](LICENSE).

## 中文

| 文件夹 | 做什么 | 运行环境 |
|---|---|---|
| [`keytone/`](keytone/) | 打字时发出机械键盘的声音。内置 10 种录好的键盘声，Tab、Shift、回车、空格等键有单独的声音。 | macOS 13 以上，Apple 芯片 |
| [`cursorlingo/`](cursorlingo/) | 鼠标停在外文词上，双击 Option，弹出结合所在句子的中文翻译和解释。用本机 OCR 识别文字，翻译用自己配置的大模型接口。 | macOS 27 以上 |
| [`brushlog/`](brushlog/) | AI（Claude 和 Codex）画的数字油画，每一笔都记了下来。打开页面就能一笔一笔回放作画过程。[在线看](https://xiaoyao-ren.github.io/toys/brushlog/) | 较新的浏览器 |
| [`clash-traffic-monitor/`](clash-traffic-monitor/) | 从 Clash Verge 内核读数据，记录每个应用、每个域名、每个代理节点各用了多少流量，存在本机，用网页看。 | macOS，装了 Clash Verge Rev |
| [`bauhaus-dessau-100/`](bauhaus-dessau-100/) | 包豪斯校舍 100 周年科普短片（9 分钟）的全部源码：1926 年校舍的三维模型、Blender 镜头表和出图脚本、Remotion 合成工程，以及生成旁白、字幕、配乐的脚本。 | Blender 4.5、Node.js 20 以上、Python |

### 怎么用

每个文件夹是一个独立的项目。克隆这个仓库，进到对应文件夹，按里面的 README 操作：

```sh
git clone https://github.com/Xiaoyao-Ren/toys.git
cd toys/keytone
```

两个 macOS 应用目前都需要用文件夹里的脚本从源码构建，还没有现成的安装包。Clash 流量监测是 Python 脚本，运行文件夹里的 `install.sh` 就装好。Brushlog 不用构建，页面直接用浏览器打开。包豪斯短片的文件夹没有收 17 GB 的渲染帧和成片视频，怎么重新渲染写在它的 README 里。

### 来历

KeyTone 和 CursorLingo 原来各有一个仓库，搬到这里时保留了全部提交记录，旧仓库已归档。

### 许可证

每个文件夹有自己的许可证文件；没有单独许可证的部分按根目录的 [MIT 许可证](LICENSE)。
