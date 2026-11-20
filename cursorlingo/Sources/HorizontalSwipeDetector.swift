import AppKit

struct HorizontalSwipeDetector {
    private var accumulated: CGFloat = 0
    private var triggered = false
    private var lastTimestamp: TimeInterval = 0

    mutating func reset() {
        accumulated = 0
        triggered = false
        lastTimestamp = 0
    }

    mutating func scope(for event: NSEvent) -> TranslationScope? {
        let direction: CGFloat = event.isDirectionInvertedFromDevice ? -1 : 1
        if event.type == .swipe {
            let movement = event.deltaX * direction
            if movement > 0 { return .sentence }
            if movement < 0 { return .word }
            return nil
        }
        guard event.type == .scrollWheel, event.hasPreciseScrollingDeltas,
              event.momentumPhase.isEmpty else { return nil }
        if event.timestamp - lastTimestamp > 0.4 || event.phase.contains(.began) {
            accumulated = 0
            triggered = false
        }
        lastTimestamp = event.timestamp
        let horizontal = event.scrollingDeltaX * direction
        guard abs(horizontal) > abs(event.scrollingDeltaY) * 1.2 else { return nil }
        accumulated += horizontal
        guard !triggered, abs(accumulated) > 35 else { return nil }
        triggered = true
        return accumulated > 0 ? .sentence : .word
    }
}
