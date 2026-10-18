import Foundation

enum TranslationParsing {
    static func parse(_ content: String) -> TranslationResult {
        let cleaned = content
            .replacingOccurrences(of: #"(?i)```\s*(?:json)?\s*"#, with: "", options: .regularExpression)
            .trimmingCharacters(in: .whitespacesAndNewlines)

        if let object = firstJSONObject(in: cleaned) {
            let result = makeResult(from: object)
            if !result.translation.isEmpty || !result.explanation.isEmpty { return result }
        }

        // Some models produce nearly valid JSON, for example a literal newline inside
        // a quoted explanation. Recover the fields rather than showing JSON as an error.
        let recovered: [String: Any] = [
            "part_of_speech": field("part_of_speech", in: cleaned) ?? "",
            "translation": field("translation", in: cleaned) ?? "",
            "explanation": field("explanation", in: cleaned) ?? "",
            "source_sentence": field("source_sentence", in: cleaned) ?? ""
        ]
        let result = makeResult(from: recovered)
        if !result.translation.isEmpty || !result.explanation.isEmpty { return result }

        return TranslationResult(partOfSpeech: "", translation: "",
                                 explanation: cleaned.isEmpty ? "模型没有返回翻译内容。" : cleaned)
    }

    private static func makeResult(from object: [String: Any]) -> TranslationResult {
        let translation = (object["translation"] as? String ?? "")
            .trimmingCharacters(in: .whitespacesAndNewlines)
        let explanation = (object["explanation"] as? String ?? "")
            .trimmingCharacters(in: .whitespacesAndNewlines)
        let partOfSpeech = normalizePartOfSpeech(object["part_of_speech"] as? String ?? "")
        return TranslationResult(partOfSpeech: partOfSpeech, translation: translation,
                                 explanation: explanation.isEmpty && !translation.isEmpty
                                    ? "已根据当前语境翻译。" : explanation,
                                 sourceSentence: object["source_sentence"] as? String)
    }

    private static func firstJSONObject(in text: String) -> [String: Any]? {
        let characters = Array(text)
        var start: Int?
        var depth = 0
        var inString = false
        var escaped = false
        for (index, character) in characters.enumerated() {
            if inString {
                if escaped { escaped = false }
                else if character == "\\" { escaped = true }
                else if character == "\"" { inString = false }
                continue
            }
            if character == "\"" { inString = true; continue }
            if character == "{" {
                if depth == 0 { start = index }
                depth += 1
            } else if character == "}", depth > 0 {
                depth -= 1
                if depth == 0, let start {
                    let fragment = String(characters[start...index])
                    if let object = try? JSONSerialization.jsonObject(with: Data(fragment.utf8)) as? [String: Any] {
                        return object
                    }
                }
            }
        }
        return nil
    }

    private static func field(_ key: String, in text: String) -> String? {
        let pattern = #"\""# + NSRegularExpression.escapedPattern(for: key) + #"\"\s*:\s*\"((?:\\.|[^\"\\])*)\""#
        guard let regex = try? NSRegularExpression(pattern: pattern),
              let match = regex.firstMatch(in: text, range: NSRange(text.startIndex..., in: text)),
              let range = Range(match.range(at: 1), in: text) else { return nil }
        let value = String(text[range])
        if let data = "[\"\(value)\"]".data(using: .utf8),
           let decoded = try? JSONSerialization.jsonObject(with: data) as? [String] {
            return decoded.first
        }
        return value.replacingOccurrences(of: "\\n", with: "\n")
    }

    private static func normalizePartOfSpeech(_ value: String) -> String {
        let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        switch trimmed {
        case "n", "n.", "noun", "名词": return "n."
        case "v", "v.", "verb", "动词": return "v."
        case "adj", "adj.", "adjective", "形容词": return "adj."
        case "adv", "adv.", "adverb", "副词": return "adv."
        case "pron", "pron.", "pronoun", "代词": return "pron."
        case "prep", "prep.", "preposition", "介词": return "prep."
        case "conj", "conj.", "conjunction", "连词": return "conj."
        case "interj", "interj.", "interjection", "感叹词": return "interj."
        case "det", "det.", "determiner", "限定词": return "det."
        default: return ""
        }
    }
}
