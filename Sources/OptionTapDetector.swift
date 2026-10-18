import AppKit

/// Observes events only. A shortcut never consumes, modifies, or synthesizes a key event.
struct OptionTapDetector {
    var modifier: TapModifier = .option
    private var pressedAt: TimeInterval?
    private var lastReleasedAt: TimeInterval?
    private var tapWasModified = false
    private let maximumTapDuration: TimeInterval = 0.32
    private let doubleTapInterval: TimeInterval = 0.45

    mutating func flagsChanged(keyCode: UInt16, flags: NSEvent.ModifierFlags,
                               timestamp: TimeInterval) -> Bool {
        let otherModifiers = ShortcutConfiguration.relevant.subtracting(modifier.mask)
        let hasOtherModifier = !flags.intersection(otherModifiers).isEmpty
        guard modifier.keyCodes.contains(keyCode) else {
            if hasOtherModifier { cancel() }
            return false
        }

        if flags.contains(modifier.mask) {
            if pressedAt == nil {
                pressedAt = timestamp
                tapWasModified = hasOtherModifier
                if hasOtherModifier { lastReleasedAt = nil }
            } else if hasOtherModifier {
                tapWasModified = true
                lastReleasedAt = nil
            }
            return false
        }

        guard let pressedAt else { return false }
        self.pressedAt = nil
        let valid = !tapWasModified && !hasOtherModifier &&
            timestamp - pressedAt <= maximumTapDuration
        tapWasModified = false
        guard valid else { lastReleasedAt = nil; return false }
        if let previous = lastReleasedAt,
           timestamp - previous <= doubleTapInterval {
            lastReleasedAt = nil
            return true
        }
        lastReleasedAt = timestamp
        return false
    }

    mutating func keyDown() { cancel() }
    mutating func mouseDown() { cancel() }

    private mutating func cancel() {
        tapWasModified = true
        lastReleasedAt = nil
    }
}
