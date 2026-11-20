import AppKit

enum TriggerMode: String, Codable, CaseIterable, Identifiable {
    case doubleTap, combination, disabled
    var id: String { rawValue }
    var title: String {
        switch self {
        case .doubleTap: return "双击修饰键"
        case .combination: return "组合快捷键"
        case .disabled: return "停用快捷键（仍可通过菜单取词）"
        }
    }
}

enum TapModifier: String, Codable, CaseIterable, Identifiable {
    case option, control, command, shift
    var id: String { rawValue }
    var title: String { rawValue.capitalized }
    var mask: NSEvent.ModifierFlags {
        switch self {
        case .option: return .option
        case .control: return .control
        case .command: return .command
        case .shift: return .shift
        }
    }
    var keyCodes: [UInt16] {
        switch self {
        case .option: return [58, 61]
        case .control: return [59, 62]
        case .command: return [55, 54]
        case .shift: return [56, 60]
        }
    }
}

struct ShortcutConfiguration: Codable, Equatable {
    var mode: TriggerMode = .doubleTap
    var modifier: TapModifier = .option
    var modifiers: UInt = NSEvent.ModifierFlags([.control, .option]).rawValue
    var keyCode: UInt16 = 17
    static let keys: [(String, UInt16)] = [("空格", 49), ("A", 0), ("B", 11), ("C", 8),
        ("D", 2), ("E", 14), ("F", 3), ("G", 5), ("H", 4), ("I", 34), ("J", 38),
        ("K", 40), ("L", 37), ("M", 46), ("N", 45), ("O", 31), ("P", 35), ("Q", 12),
        ("R", 15), ("S", 1), ("T", 17), ("U", 32), ("V", 9), ("W", 13), ("X", 7),
        ("Y", 16), ("Z", 6)]
    static let relevant: NSEvent.ModifierFlags = [.command, .option, .control, .shift, .function]
    var title: String {
        switch mode {
        case .disabled: return "快捷键已停用"
        case .doubleTap: return "双击 \(modifier.title)"
        case .combination:
            let flags = NSEvent.ModifierFlags(rawValue: modifiers)
            let prefix = [(NSEvent.ModifierFlags.control, "⌃"), (.option, "⌥"), (.shift, "⇧"), (.command, "⌘")]
                .filter { flags.contains($0.0) }.map { $0.1 }.joined()
            return prefix + (Self.keys.first { $0.1 == keyCode }?.0 ?? "?")
        }
    }
    func matches(keyCode: UInt16, flags: NSEvent.ModifierFlags, isRepeat: Bool) -> Bool {
        mode == .combination && !isRepeat && keyCode == self.keyCode
            && flags.intersection(Self.relevant).rawValue == modifiers
    }
    static func load() -> ShortcutConfiguration {
        guard let data = UserDefaults.standard.data(forKey: "captureShortcut.v1"),
              let saved = try? JSONDecoder().decode(Self.self, from: data) else { return Self() }
        return saved
    }
    func save() throws {
        if mode == .combination {
            let flags = NSEvent.ModifierFlags(rawValue: modifiers)
            guard TapModifier.allCases.filter({ flags.contains($0.mask) }).count >= 2,
                  Self.keys.contains(where: { $0.1 == keyCode }) else {
                throw AppError.badResponse("组合键请选择至少两个修饰键和一个字母／空格，以减少与常用系统快捷键冲突。")
            }
        }
        UserDefaults.standard.set(try JSONEncoder().encode(self), forKey: "captureShortcut.v1")
        NotificationCenter.default.post(name: ConnectionStore.didChange, object: nil)
    }
}
