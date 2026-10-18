import AppKit

enum TranslationScope: String {
    case word
    case sentence
}

struct CapturedText {
    let target: String
    let sentence: String
    let context: String
    let targetRect: CGRect // Global Core Graphics coordinates, origin at top left.
    let scope: TranslationScope
    var anchorWord: String = ""

    func focused(on scope: TranslationScope) -> CapturedText {
        CapturedText(target: scope == .word ? target : sentence,
                     sentence: sentence, context: context,
                     targetRect: targetRect, scope: scope,
                     anchorWord: anchorWord.isEmpty ? target : anchorWord)
    }
}

struct TranslationResult {
    let partOfSpeech: String
    let translation: String
    let explanation: String
    var sourceSentence: String? = nil
}

enum AppError: LocalizedError {
    case noText
    case missingKey
    case invalidEndpoint
    case badResponse(String)

    var errorDescription: String? {
        switch self {
        case .noText: return "光标附近没有识别到清晰文字。请把光标移到词语上再试。"
        case .missingKey: return "请先在设置中填写 API Key。"
        case .invalidEndpoint: return "API 地址无效。"
        case .badResponse(let message): return message
        }
    }
}
