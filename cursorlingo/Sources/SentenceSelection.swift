import Foundation
import CoreGraphics
import NaturalLanguage

enum SentenceSelection {
    static func containing(lineIndex: Int, tokenRange: NSRange, lines: [String],
                           bounds: [CGRect] = []) -> String {
        guard lines.indices.contains(lineIndex) else { return "" }
        let fallback = lines[lineIndex].trimmingCharacters(in: .whitespacesAndNewlines)
        var lower = lineIndex
        var upper = lineIndex + 1
        while lower > max(0, lineIndex - 3),
              continuesParagraph(from: lower - 1, to: lower, lines: lines, bounds: bounds) {
            lower -= 1
        }
        while upper < min(lines.count, lineIndex + 4),
              continuesParagraph(from: upper - 1, to: upper, lines: lines, bounds: bounds) {
            upper += 1
        }
        let nearby = Array(lines[lower..<upper])
        let text = nearby.joined(separator: " ")
        let prefix = nearby.prefix(lineIndex - lower)
        let prefixLength = prefix.reduce(0) { $0 + ($1 as NSString).length + 1 }
        let targetOffset = prefixLength + tokenRange.location
        let targetEnd = targetOffset + tokenRange.length

        let tokenizer = NLTokenizer(unit: .sentence)
        tokenizer.string = text
        var selected: String?
        tokenizer.enumerateTokens(in: text.startIndex..<text.endIndex) { range, _ in
            let utf16Range = NSRange(range, in: text)
            if utf16Range.location <= targetOffset,
               NSMaxRange(utf16Range) >= targetEnd {
                selected = String(text[range]).trimmingCharacters(in: .whitespacesAndNewlines)
                return false
            }
            return true
        }
        guard let selected, !selected.isEmpty, selected.count <= 500 else { return fallback }
        return selected
    }

    // Vision has no paragraph metadata. Use text geometry before sentence tokenization,
    // so an unpunctuated heading cannot become the beginning of a body sentence.
    private static func continuesParagraph(from previous: Int, to next: Int,
                                          lines: [String], bounds: [CGRect]) -> Bool {
        let before = lines[previous].trimmingCharacters(in: .whitespacesAndNewlines)
        let after = lines[next].trimmingCharacters(in: .whitespacesAndNewlines)
        if before.isEmpty || after.isEmpty { return false }
        if before.hasSuffix(":") || before.hasSuffix("：") { return false }
        if after.range(of: #"^(?:[•●▪◦]|[-*]\s|\d+[.)、]\s)"#,
                       options: .regularExpression) != nil { return false }
        guard bounds.count == lines.count else { return true }
        let a = bounds[previous], b = bounds[next] // Screenshot points, top-left origin.
        let height = max(1, min(a.height, b.height))
        let gap = b.minY - a.maxY
        if b.midY - a.midY < height * 0.6 { return false } // Adjacent columns/labels.
        if gap > max(8, height * 0.8) { return false } // Paragraph spacing.
        if max(a.height, b.height) / height > 1.35 { return false } // Heading size.
        let overlap = max(0, min(a.maxX, b.maxX) - max(a.minX, b.minX))
        if overlap < min(a.width, b.width) * 0.3 { return false }
        if abs(a.minX - b.minX) > height * 2.5 { return false }
        if a.width < b.width * 0.65, before.count < 60, gap > height * 0.3 {
            return false // Short heading or previous paragraph's final line.
        }
        return true
    }
}
