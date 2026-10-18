# CursorLingo

把鼠标停在外文上，获得结合语境的中文翻译与解释。一个轻量的 macOS 菜单栏工具。

Context-aware Chinese translations and explanations, right under your cursor.

[中文](#中文) · [English](#english)

## 效果展示 · In action

**词语翻译 · Word lookup**

识别目标词，显示当前语境下的译法、词性和解释。<br>
Look up a word with its contextual meaning, part of speech, and explanation.

<img src="docs/images/word-translation.png" alt="CursorLingo 词语翻译：parallelizable 的词性、中文译法与语境解释 / Word lookup with contextual Chinese translation" width="720">

**句子翻译 · Sentence translation**

切换到句子页，查看目标词所在句子的原文与中文翻译。<br>
Switch to the sentence page to read the source sentence and its Chinese translation.

<img src="docs/images/sentence-translation.png" alt="CursorLingo 句子翻译：英文论文原句与中文译文 / Sentence translation in an English research paper" width="720">

## 中文

### 功能

- **光标取词**：默认双击 Option，在目标词附近弹出翻译，无需复制粘贴。
- **语境优先**：结合附近文字给出适合当前语境的中文译法、词性和简短解释。
- **词语 / 句子**：点击底部按钮，或在弹窗内双指左滑查看句子、右滑返回词语。
- **本机 OCR**：识别网页、文档、图片和视频当前画面中的清晰文字。
- **自选模型**：支持多套 API 连接，可使用官方服务或提供兼容接口的中转站。

### 开始使用

需要 **macOS 27+** 和 Swift Command Line Tools（包含 macOS 27 SDK）。在项目目录执行：

```sh
./build.sh
```

解压 `dist/CursorLingo.app.zip`，将应用放入「应用程序」后打开。

1. 点击菜单栏 **译 → 设置 → API 连接**，选择服务预设，或新增自定义连接。
2. 填写 **接口类型、API 地址、模型 ID 和 API Key**。点击「测试连接」，成功后「保存并使用」。
3. 在「权限与隐私」中查看并授予辅助功能与屏幕录制权限。刚修改权限后，可能需要重新打开应用。
4. 把鼠标移到外文词语上，双击 **Option**。在弹窗底部切换词语与句子翻译。

### API 与快捷键

支持以下接口，模型名称可自行填写：

| 接口类型 | 用途 |
| --- | --- |
| OpenAI Chat Completions | OpenAI 兼容文字接口，包括提供该接口的 DeepSeek、GLM、Kimi、Qwen 等服务 |
| OpenAI Responses | 提供 Responses 接口的服务 |
| Anthropic Messages | Claude 官方或 Messages 兼容服务 |
| Gemini generateContent | Gemini 原生接口 |

预设地址均可修改；中转站应按其实际提供的接口选择类型。模型 ID 请从服务商文档复制，不需要等待软件更新模型名单。连接测试发送固定示例并显示译文、耗时或错误，可能产生少量 API 费用。

在「快捷键」中可改为双击 Option / Control / Command / Shift，或设置组合键，也可停用。监听只观察按键，不拦截其他应用的快捷键；请避免选择与其他软件重复的组合。

### 隐私与当前限制

截图在本机识别，不上传图片。翻译时，目标文字和附近上下文会发送至你配置的 API，密钥保存在 macOS 钥匙串中。应用不保存翻译历史。

识别效果取决于画面清晰度；句子翻译限于截图中可见的文字。目前界面以中文为主。

## English

### Features

- **Cursor lookup**: double-tap Option to open a translation near the target word, without copying and pasting.
- **Context-aware meanings**: get Chinese translations, parts of speech, and short explanations based on the surrounding text.
- **Word and sentence views**: use the bottom buttons, swipe left for the sentence, or swipe right to return to the word.
- **On-device OCR**: recognize clear text in webpages, documents, images, and current video frames.
- **Bring your own model**: save multiple API connections for official providers or compatible gateways.

### Getting started

Requires **macOS 27+** and Swift Command Line Tools with the macOS 27 SDK. From the project directory, run:

```sh
./build.sh
```

Extract `dist/CursorLingo.app.zip`, move the app to Applications, and open it.

1. Open **译 → 设置 → API 连接** from the menu bar. Choose a provider preset or add a custom connection.
2. Enter the **API format, URL, model ID, and API key**. Test the connection, then save and activate it.
3. Open the permissions tab (**权限与隐私**) and grant Accessibility and Screen Recording permissions. You may need to reopen the app after changing permissions.
4. Hover over a foreign-language word and double-tap **Option**. Use the bottom tabs to switch between word and sentence translation.

### APIs and shortcuts

Supported formats: **OpenAI Chat Completions, OpenAI Responses, Anthropic Messages, and Gemini generateContent**.

Presets include OpenAI, Claude, Gemini, DeepSeek, GLM, Kimi, Qwen, and OpenRouter. URLs are editable, and model IDs are not restricted to a built-in list. For gateways, choose the format they actually provide. Connection tests send a fixed example and show the translation, elapsed time, or error; normal provider charges may apply.

In the shortcuts tab (**快捷键**), choose a modifier to double-tap, configure a key combination, or disable the shortcut. The app observes events without intercepting other apps' shortcuts; avoid combinations already used by other software.

### Privacy and limitations

OCR runs locally; screenshots are not uploaded. The target text and nearby context are sent to your configured API. Keys are stored in macOS Keychain, and the app does not keep translation history.

Recognition depends on image clarity. Sentence translation is limited to text visible in the captured area. The app interface is currently primarily in Chinese.

## Development

```sh
./Tests/run.sh   # Run tests with mock API responses; no API key required.
./build.sh --help
```

## License

[MIT](LICENSE)
