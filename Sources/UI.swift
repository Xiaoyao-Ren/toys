import AppKit
import SwiftUI

struct PopupPageData {
    var target = ""
    var partOfSpeech = ""
    var translation = ""
    var explanation = ""
    var status = "正在识别…"
    var isError = false
    var isLoading = false
    var hasRequested = false
}
final class PopupModel: ObservableObject {
    @Published var activeScope: TranslationScope = .word
    @Published var word = PopupPageData()
    @Published var sentence = PopupPageData()

    var currentPage: PopupPageData { activeScope == .word ? word : sentence }

    func reset() {
        activeScope = .word
        word = PopupPageData()
        sentence = PopupPageData()
    }

    func prepare(word target: String, sentence sentenceText: String) {
        activeScope = .word
        word = PopupPageData(target: target, status: "正在结合语境翻译…",
                             isLoading: true, hasRequested: true)
        sentence = PopupPageData(target: sentenceText, status: "正在翻译整句…")
    }

    func startSentence() {
        var page = sentence
        page.isLoading = true
        page.hasRequested = true
        page.status = "正在翻译整句…"
        page.isError = false
        sentence = page
    }

    func finish(_ scope: TranslationScope, with result: TranslationResult) {
        var page = scope == .word ? word : sentence
        page.hasRequested = true
        if scope == .sentence, let source = result.sourceSentence, !source.isEmpty {
            page.target = source
        }
        page.partOfSpeech = result.partOfSpeech
        page.translation = result.translation
        page.explanation = result.explanation
        page.isLoading = false
        page.isError = false
        if scope == .word { word = page } else { sentence = page }
    }

    func fail(_ scope: TranslationScope, message: String) {
        var page = scope == .word ? word : sentence
        if page.target.isEmpty { page.target = "无法取词" }
        page.partOfSpeech = ""
        page.translation = ""
        page.explanation = ""
        page.status = message
        page.isLoading = false
        page.isError = true
        page.hasRequested = true
        if scope == .word { word = page } else { sentence = page }
    }
}

final class NonActivatingPopupPanel: NSPanel {
    override var canBecomeKey: Bool { false }
    override var canBecomeMain: Bool { false }
}

struct PopupView: View {
    @ObservedObject var model: PopupModel
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    let close: () -> Void
    let selectScope: (TranslationScope) -> Void

    private var pageIndex: CGFloat { model.activeScope == .word ? 0 : 1 }
    private var pagingAnimation: Animation? {
        let slowDemo = CommandLine.arguments.contains("--demo-popup")
            && CommandLine.arguments.contains("--slow-demo-animation")
        return reduceMotion ? nil : .easeInOut(duration: slowDemo ? 3 : 0.3)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .top) {
                Text(model.activeScope == .word ? "词语翻译" : "句子翻译")
                    .font(.system(size: 12, weight: .medium))
                    .foregroundStyle(.secondary)
                Spacer(minLength: 8)
                Button(action: close) { Image(systemName: "xmark.circle.fill")
                    .font(.system(size: 15)).foregroundStyle(.secondary) }
                    .buttonStyle(.plain).help("关闭")
            }
            Rectangle().fill(.primary.opacity(0.12)).frame(height: 1)
            GeometryReader { viewport in
                // Keep both pages in one strip. A single offset moves them together,
                // preserving their left/right positions throughout the animation.
                HStack(spacing: 0) {
                    pageView(scope: .word)
                        .frame(width: viewport.size.width, height: viewport.size.height)
                        .allowsHitTesting(model.activeScope == .word)
                        .accessibilityHidden(model.activeScope != .word)
                    pageView(scope: .sentence)
                        .frame(width: viewport.size.width, height: viewport.size.height)
                        .allowsHitTesting(model.activeScope == .sentence)
                        .accessibilityHidden(model.activeScope != .sentence)
                }
                .frame(width: viewport.size.width * 2, height: viewport.size.height,
                       alignment: .leading)
                .offset(x: -pageIndex * viewport.size.width)
                .animation(pagingAnimation, value: pageIndex)
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .clipped()
            scopeSelector
        }
        .padding(18)
        .frame(width: 420, height: 290, alignment: .topLeading)
        .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 15, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 15).strokeBorder(.primary.opacity(0.11)))
    }

    private var scopeSelector: some View {
        ZStack(alignment: .leading) {
            GeometryReader { track in
                let buttonWidth = (track.size.width - 3) / 2
                // One persistent floating selection capsule follows the same page index.
                RoundedRectangle(cornerRadius: 7)
                    .fill(.primary.opacity(0.12))
                    .overlay(RoundedRectangle(cornerRadius: 7)
                        .strokeBorder(.primary.opacity(0.06)))
                    .shadow(color: .black.opacity(0.08), radius: 2, x: 0, y: 1)
                    .frame(width: buttonWidth, height: track.size.height)
                    .offset(x: pageIndex * (buttonWidth + 3))
                    .animation(pagingAnimation, value: pageIndex)
            }
            .allowsHitTesting(false)
            .accessibilityHidden(true)
            HStack(spacing: 3) {
                scopeButton("词语", scope: .word)
                scopeButton("句子", scope: .sentence)
            }
        }
        .frame(height: 28)
        .padding(3)
        .background(.primary.opacity(0.06), in: RoundedRectangle(cornerRadius: 9))
    }

    private func pageView(scope: TranslationScope) -> some View {
        let page = scope == .word ? model.word : model.sentence
        return ScrollView {
                VStack(alignment: .leading, spacing: 12) {
                    Text(page.target.isEmpty ? "光标取词" : page.target)
                        .font(.system(size: scope == .word ? 22 : 15,
                                      weight: .semibold, design: .rounded))
                        .textSelection(.enabled)
                    if !page.translation.isEmpty {
                        HStack(alignment: .firstTextBaseline, spacing: 6) {
                            if !page.partOfSpeech.isEmpty && scope == .word {
                                Text(page.partOfSpeech)
                                    .font(.system(size: 14, weight: .medium))
                                    .foregroundStyle(.secondary)
                            }
                            Text(page.translation)
                                .font(.system(size: scope == .word ? 19 : 16,
                                              weight: .medium))
                                .foregroundStyle(.primary)
                        }
                        .textSelection(.enabled)
                    }
                    HStack(alignment: .top, spacing: 8) {
                        Text(page.explanation.isEmpty ? page.status : page.explanation)
                            .font(.system(size: 13))
                            .foregroundStyle(page.isError ? Color.red : Color.secondary)
                            .fixedSize(horizontal: false, vertical: true)
                            .textSelection(.enabled)
                        if page.isLoading { ProgressView().controlSize(.small) }
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }

    private func scopeButton(_ title: String, scope: TranslationScope) -> some View {
        Button { selectScope(scope) } label: {
            Text(title)
                .font(.system(size: 12, weight: .medium))
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .foregroundStyle(model.activeScope == scope ? Color.primary : Color.secondary)
                .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .disabled(scope == .sentence && model.sentence.target.isEmpty)
        .help(scope == .sentence ? "双指向左滑也可切换到句子" : "切换到词语")
    }
}
