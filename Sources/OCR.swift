import AppKit
import NaturalLanguage
import Vision

enum OCR {
    private struct Segment {
        let text: String
        let box: CGRect // Vision normalized coordinates, origin at bottom left.
        let line: Int
        let range: NSRange
    }

    static func extract(from image: CGImage, captureRect: CGRect, pointer: CGPoint) throws -> CapturedText {
        let request = VNRecognizeTextRequest()
        request.recognitionLevel = .accurate
        request.usesLanguageCorrection = true
        request.automaticallyDetectsLanguage = true
        try VNImageRequestHandler(cgImage: image).perform([request])

        let observations = (request.results ?? []).sorted {
            if abs($0.boundingBox.midY - $1.boundingBox.midY) > 0.025 {
                return $0.boundingBox.midY > $1.boundingBox.midY
            }
            return $0.boundingBox.minX < $1.boundingBox.minX
        }
        var lines: [String] = []
        var lineBounds: [CGRect] = []
        var segments: [Segment] = []
        for observation in observations {
            guard let recognized = observation.topCandidates(1).first else { continue }
            let line = recognized.string
            guard !line.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { continue }
            let lineIndex = lines.count
            lines.append(line)
            let lineBox = observation.boundingBox
            lineBounds.append(CGRect(x: lineBox.minX * captureRect.width,
                                     y: (1 - lineBox.maxY) * captureRect.height,
                                     width: lineBox.width * captureRect.width,
                                     height: lineBox.height * captureRect.height))

            let tokenizer = NLTokenizer(unit: .word)
            tokenizer.string = recognized.string
            var count = 0
            tokenizer.enumerateTokens(in: recognized.string.startIndex..<recognized.string.endIndex) { range, _ in
                let word = String(recognized.string[range]).trimmingCharacters(in: .punctuationCharacters)
                if !word.isEmpty {
                    let detectedBox = try? recognized.boundingBox(for: range)?.boundingBox
                    let box = tokenBox(for: range, in: recognized.string,
                                       lineBox: observation.boundingBox, detectedBox: detectedBox)
                    segments.append(Segment(text: word, box: box, line: lineIndex,
                                            range: NSRange(range, in: recognized.string)))
                    count += 1
                }
                return true
            }
            if count == 0 {
                segments.append(Segment(text: line, box: observation.boundingBox, line: lineIndex,
                                        range: NSRange(location: 0, length: (line as NSString).length)))
            }
        }

        guard !segments.isEmpty else { throw AppError.noText }
        let normalized = CGPoint(x: (pointer.x - captureRect.minX) / captureRect.width,
                                 y: 1 - (pointer.y - captureRect.minY) / captureRect.height)
        func distance(to box: CGRect) -> CGFloat {
            let dx = max(box.minX - normalized.x, 0, normalized.x - box.maxX)
            let dy = max(box.minY - normalized.y, 0, normalized.y - box.maxY)
            return hypot(dx * captureRect.width, dy * captureRect.height)
        }
        guard let chosen = segments.min(by: { distance(to: $0.box) < distance(to: $1.box) }),
              distance(to: chosen.box) < 48 else { throw AppError.noText }

        let lower = max(0, chosen.line - 3)
        let upper = min(lines.count, chosen.line + 4)
        let context = (lower..<upper).map { index in
            index == chosen.line ? "[光标所在行] \(lines[index])" : lines[index]
        }.joined(separator: "\n").prefix(1200)
        let sentence = SentenceSelection.containing(lineIndex: chosen.line,
                                                     tokenRange: chosen.range, lines: lines,
                                                     bounds: lineBounds)
        let box = chosen.box
        let targetRect = CGRect(x: captureRect.minX + box.minX * captureRect.width,
                                y: captureRect.minY + (1 - box.maxY) * captureRect.height,
                                width: box.width * captureRect.width,
                                height: box.height * captureRect.height)
        return CapturedText(target: chosen.text, sentence: sentence, context: String(context),
                            targetRect: targetRect, scope: .word)
    }

    private static func tokenBox(for range: Range<String.Index>, in text: String,
                                 lineBox: CGRect, detectedBox: CGRect?) -> CGRect {
        let font = NSFont.systemFont(ofSize: 16)
        let attributes: [NSAttributedString.Key: Any] = [.font: font]
        let fullWidth = (text as NSString).size(withAttributes: attributes).width
        guard fullWidth > 0 else { return detectedBox ?? lineBox }
        let prefixWidth = (String(text[..<range.lowerBound]) as NSString)
            .size(withAttributes: attributes).width
        let tokenWidth = (String(text[range]) as NSString).size(withAttributes: attributes).width
        let fraction = tokenWidth / fullWidth
        if let detectedBox,
           !(fraction < 0.9 && abs(detectedBox.minX - lineBox.minX) < 0.005
             && abs(detectedBox.width - lineBox.width) < 0.005) {
            return detectedBox
        }
        return CGRect(x: lineBox.minX + prefixWidth / fullWidth * lineBox.width,
                      y: lineBox.minY,
                      width: fraction * lineBox.width,
                      height: lineBox.height)
    }
}
