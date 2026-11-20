import AppKit
import ApplicationServices
import Observation
import SwiftUI

// Avoid the SDK's same-named State macro when building with Command Line Tools.
private typealias ViewState<Value> = SwiftUI.State<Value>

@Observable
final class ConnectionEditor {
    var connections = ConnectionStore.load()
    var draft: APIConnection
    var key = ""
    var hasSavedKey = false
    var notice = ""
    var isError = false
    var isTesting = false
    private var testID = UUID()

    init() {
        let all = ConnectionStore.load()
        draft = all.first { $0.id == ConnectionStore.activeID } ?? all.first ?? APIConnection()
    }
    var choices: [APIConnection] {
        connections.contains(where: { $0.id == draft.id }) ? connections : connections + [draft]
    }
    func select(_ id: String) {
        guard let c = choices.first(where: { $0.id == id }) else { return }
        draft = c; key = ""; notice = ""; refreshKey()
    }
    func add(_ template: ConnectionTemplate) {
        draft = template.makeConnection(); key = ""; hasSavedKey = false; notice = ""
    }
    func refreshKey() { hasSavedKey = ConnectionStore.hasKey(for: draft) }
    func save() {
        do {
            if draft.name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty { draft.name = "自定义连接" }
            try ConnectionStore.save(draft, typedKey: key, activate: true)
            connections = ConnectionStore.load(); key = ""; refreshKey()
            isError = false; notice = "已保存并设为当前连接"
        } catch { isError = true; notice = error.localizedDescription }
    }
    func test() {
        do {
            let config = try ConnectionStore.configuration(for: draft, typedKey: key)
            let started = Date(); let id = UUID(); testID = id
            isTesting = true; isError = false; notice = "正在用固定英文示例测试翻译…"
            let sample = CapturedText(target: "book", sentence: "I am reading a book.",
                context: "I am reading a book.", targetRect: .zero, scope: .word)
            TranslationAPI.translate(sample, configuration: config) { [weak self] result in
                DispatchQueue.main.async {
                    guard let self, self.testID == id else { return }
                    self.isTesting = false
                    switch result {
                    case .success(let translated):
                        self.isError = false
                        self.notice = String(format: "连接成功 · %.1f 秒\n测试译文：%@ %@\n%@",
                            Date().timeIntervalSince(started), translated.partOfSpeech,
                            translated.translation, translated.explanation)
                    case .failure(let error): self.isError = true; self.notice = error.localizedDescription
                    }
                }
            }
        } catch { isError = true; notice = error.localizedDescription }
    }
}

struct SettingsView: View {
    let close: () -> Void
    var body: some View {
        VStack(spacing: 0) {
            TabView {
                ConnectionSettingsView().tabItem { Label("API 连接", systemImage: "network") }
                ShortcutSettingsView().tabItem { Label("快捷键", systemImage: "keyboard") }
                PrivacySettingsView().tabItem { Label("权限与隐私", systemImage: "hand.raised") }
            }
            .padding(18)
            HStack { Spacer(); Button("关闭", action: close).keyboardShortcut(.cancelAction) }
                .padding(.horizontal, 20).padding(.bottom, 14)
        }
        .frame(width: 720, height: 680)
    }
}

struct ConnectionSettingsView: View {
    @ViewState private var editor = ConnectionEditor()
    @ViewState private var advanced = false

    var body: some View {
        @SwiftUI.Bindable<ConnectionEditor> var editor = editor
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Picker("我的连接", selection: Binding(get: { editor.draft.id }, set: { editor.select($0) })) {
                    ForEach(editor.choices) { c in
                        Text(c.name + (c.id == ConnectionStore.activeID ? " · 当前使用" : "")).tag(c.id)
                    }
                }
                Menu("新增连接") {
                    ForEach(ConnectionTemplate.allCases) { template in
                        Button(template.title) { editor.add(template) }
                    }
                }
            }
            .disabled(editor.isTesting)
            ScrollView {
                VStack(alignment: .leading, spacing: 12) {
                    field("配置名称", text: $editor.draft.name)
                    Picker("接口类型", selection: $editor.draft.apiProtocol) {
                        ForEach(APIProtocol.allCases) { p in Text(p.title).tag(p) }
                    }
                    Text("按服务商文档选择接口类型。模型来自哪家公司，不决定中转站提供哪种接口。")
                        .font(.caption).foregroundStyle(.secondary)
                    field("API 地址 · 基础地址或完整接口地址", text: $editor.draft.address)
                    field("模型 ID · 按服务商文档填写，支持自定义名称", text: $editor.draft.model)
                    Text("支持 GPT、Claude、Gemini、DeepSeek、GLM、Kimi、Qwen 等文字模型；无需等待软件更新模型名单。")
                        .font(.caption).foregroundStyle(.secondary)
                    if let url = editor.draft.resolvedURL() {
                        VStack(alignment: .leading, spacing: 3) {
                            Text("实际请求地址").font(.caption).foregroundStyle(.secondary)
                            Text(url.absoluteString).font(.system(size: 11, design: .monospaced))
                                .textSelection(.enabled).fixedSize(horizontal: false, vertical: true)
                        }
                    }
                    if editor.draft.auth != .none {
                        VStack(alignment: .leading, spacing: 4) {
                            Text(editor.hasSavedKey ? "API Key · 已保存，留空则保留" : "API Key")
                                .font(.caption).foregroundStyle(.secondary)
                            SecureField("粘贴此连接的密钥", text: $editor.key).textFieldStyle(.roundedBorder)
                        }
                    }
                    DisclosureGroup("高级设置", isExpanded: $advanced) {
                        VStack(alignment: .leading, spacing: 12) {
                            Picker("鉴权方式", selection: $editor.draft.authentication) {
                                ForEach(APIAuthentication.allCases) { a in Text(a.title).tag(a) }
                            }
                            Toggle("直接使用所填完整地址，不自动补全路径", isOn: $editor.draft.exactEndpoint)
                            Text("基础地址保留已有路径，仅追加所选接口。例如 /api/paas/v4 → /api/paas/v4/chat/completions。特殊路径请填完整地址并开启此项。")
                                .font(.caption).foregroundStyle(.secondary)
                            HStack {
                                Text("超时（秒）")
                                TextField("60", value: $editor.draft.timeout, format: .number).frame(width: 70)
                                Text("输出上限（含部分模型思考用量）")
                                TextField("4096", value: $editor.draft.outputTokens, format: .number).frame(width: 80)
                            }.textFieldStyle(.roundedBorder)
                            if editor.draft.apiProtocol == .chatCompletions {
                                Picker("输出限制参数", selection: $editor.draft.chatTokenParameter) {
                                    ForEach(ChatTokenParameter.allCases) { p in Text(p.title).tag(p) }
                                }
                                Text("自动模式为 OpenAI 官方及已知 GPT / o 系列新模型选择 max_completion_tokens。特殊模型或中转站可按文档覆盖。")
                                    .font(.caption).foregroundStyle(.secondary)
                            }
                            if [.responses, .chatCompletions].contains(editor.draft.apiProtocol) {
                                field("推理强度（可选，留空使用模型默认值）", text: $editor.draft.reasoningEffort)
                            }
                            if editor.draft.apiProtocol == .claudeMessages {
                                field("Workspace ID（可选）", text: $editor.draft.workspaceID)
                            }
                        }.padding(.top, 8)
                    }
                }
                .padding(2).disabled(editor.isTesting)
            }
            Text("测试会向上述地址发送固定英文示例，可能产生少量 API 费用；不会截屏，也不会发送你屏幕上的文字。")
                .font(.caption).foregroundStyle(.secondary)
            if !editor.notice.isEmpty {
                ScrollView {
                    Text(editor.notice).font(.callout)
                        .foregroundStyle(editor.isError ? Color.red : Color.secondary)
                        .frame(maxWidth: .infinity, alignment: .leading).textSelection(.enabled)
                }.frame(maxHeight: 100)
            }
            HStack {
                if editor.isTesting { ProgressView().controlSize(.small) }
                Button(editor.isTesting ? "正在测试…" : "测试连接") { editor.test() }
                Spacer()
                Button("保存并使用") { editor.save() }.buttonStyle(.borderedProminent)
            }.disabled(editor.isTesting)
        }
        .padding(14)
        .onAppear { editor.refreshKey() }
        .onChange(of: editor.draft) { _, _ in if !editor.isTesting { editor.notice = "" } }
        .onChange(of: editor.key) { _, _ in if !editor.isTesting { editor.notice = "" } }
    }
    private func field(_ title: String, text: Binding<String>) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(title).font(.caption).foregroundStyle(.secondary)
            TextField(title, text: text).textFieldStyle(.roundedBorder)
        }
    }
}

struct ShortcutSettingsView: View {
    @ViewState private var shortcut = ShortcutConfiguration.load()
    @ViewState private var notice = ""
    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            Text("取词快捷键").font(.title3.bold())
            Picker("触发方式", selection: $shortcut.mode) {
                ForEach(TriggerMode.allCases) { m in Text(m.title).tag(m) }
            }
            if shortcut.mode == .doubleTap {
                Picker("连续轻按两次", selection: $shortcut.modifier) {
                    ForEach(TapModifier.allCases) { m in Text(m.title).tag(m) }
                }
                Text("每次都需松开。与其他键组合使用时不会触发取词。")
                    .font(.callout).foregroundStyle(.secondary)
            }
            if shortcut.mode == .combination {
                HStack {
                    ForEach(TapModifier.allCases) { modifier in
                        Toggle(modifier.title, isOn: Binding(get: {
                            NSEvent.ModifierFlags(rawValue: shortcut.modifiers).contains(modifier.mask)
                        }, set: { enabled in
                            if enabled { shortcut.modifiers |= modifier.mask.rawValue }
                            else { shortcut.modifiers &= ~modifier.mask.rawValue }
                        }))
                    }
                }
                Picker("按键（键帽位置）", selection: $shortcut.keyCode) {
                    ForEach(ShortcutConfiguration.keys, id: \.1) { key in Text(key.0).tag(key.1) }
                }
                Text("请选择至少两个修饰键。软件只观察按键，不拦截系统或其他应用的快捷键；若组合已被其他应用使用，两者仍可能同时触发。")
                    .font(.callout).foregroundStyle(.secondary)
            }
            Text("当前选择：\(shortcut.title)").font(.headline)
            Button("保存快捷键") {
                do { try shortcut.save(); notice = "已生效" }
                catch { notice = error.localizedDescription }
            }.buttonStyle(.borderedProminent)
            Text(notice).font(.callout).foregroundStyle(.secondary)
            Spacer()
        }.padding(20)
        .onChange(of: shortcut) { _, _ in notice = "" }
    }
}

struct PrivacySettingsView: View {
    @ViewState private var accessibility = AXIsProcessTrusted()
    @ViewState private var screen = CGPreflightScreenCaptureAccess()
    @Environment(\.scenePhase) private var scenePhase
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                Text("权限状态").font(.title3.bold())
                permission("辅助功能", granted: accessibility,
                    detail: "观察全局快捷键，不阻止其他应用接收按键。", pane: "Privacy_Accessibility")
                permission("屏幕录制", granted: screen,
                    detail: "取词时截取光标附近画面，用本机 Vision 识别文字。", pane: "Privacy_ScreenCapture")
                Button("刷新状态") { refresh() }
                Divider()
                Text("数据如何处理").font(.title3.bold())
                Text("• 截图只在本机用于 OCR，不上传截图，不写入图片文件。\n• 触发翻译时，目标词／句子和附近上下文（最多约 1200 字符）会发往你当前选择的 API 地址。\n• 密钥保存在 macOS 钥匙串中；每套新连接使用独立密钥位置。\n• 连接测试只发送固定示例。应用没有翻译历史或遥测上传；运行日志不记录密钥和识别原文。\n• 所选服务商如何处理请求，以其隐私政策为准。")
                    .font(.callout).lineSpacing(6)
                Text("设置中显示的是系统当前报告的状态。如果刚修改权限，请退出并重新打开应用后再试。")
                    .font(.caption).foregroundStyle(.secondary)
            }.padding(20)
        }
        .onAppear { refresh() }
        .onChange(of: scenePhase) { _, phase in if phase == .active { refresh() } }
    }
    private func refresh() { accessibility = AXIsProcessTrusted(); screen = CGPreflightScreenCaptureAccess() }
    private func permission(_ title: String, granted: Bool, detail: String, pane: String) -> some View {
        HStack(alignment: .top) {
            Image(systemName: granted ? "checkmark.circle.fill" : "exclamationmark.circle")
                .foregroundStyle(granted ? Color.green : Color.orange)
            VStack(alignment: .leading, spacing: 4) {
                Text("\(title) · \(granted ? "已授权" : "未授权")").font(.headline)
                Text(detail).font(.caption).foregroundStyle(.secondary)
            }
            Spacer()
            Button("打开系统设置") {
                if let url = URL(string: "x-apple.systempreferences:com.apple.preference.security?\(pane)") {
                    NSWorkspace.shared.open(url)
                }
            }
        }
    }
}
