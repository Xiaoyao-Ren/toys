import AppKit
import ApplicationServices
import ScreenCaptureKit
import SwiftUI
import os

final class AppDelegate: NSObject, NSApplicationDelegate, NSWindowDelegate {
    private var statusItem: NSStatusItem!
    private var popup: NSPanel?
    private var settingsWindow: NSWindow?
    private var appBeforeSettings: NSRunningApplication?
    private let popupModel = PopupModel()
    private var monitors: [Any] = []
    private var optionDetector = OptionTapDetector()
    private var shortcut = ShortcutConfiguration.load()
    private var settingsObserver: NSObjectProtocol?
    private var swipeDetector = HorizontalSwipeDetector()
    private var capturedText: CapturedText?
    private var requestID = 0
    private let captureLog = Logger(subsystem: "local.cursorlingo.app", category: "capture")

    func applicationDidFinishLaunching(_ notification: Notification) {
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        statusItem.button?.title = "译"
        let menu = NSMenu()
        menu.addItem(NSMenuItem(title: "取词（双击 Option）", action: #selector(manualCapture), keyEquivalent: ""))
        menu.addItem(NSMenuItem(title: "设置…", action: #selector(showSettings), keyEquivalent: ""))
        menu.addItem(NSMenuItem(title: "检查辅助功能权限…", action: #selector(checkAccessibility), keyEquivalent: ""))
        menu.addItem(.separator())
        menu.addItem(NSMenuItem(title: "退出 CursorLingo", action: #selector(quit), keyEquivalent: ""))
        for item in menu.items { item.target = self }
        statusItem.menu = menu
        reloadShortcut()
        settingsObserver = NotificationCenter.default.addObserver(forName: ConnectionStore.didChange,
            object: nil, queue: .main) { [weak self] _ in self?.reloadShortcut() }

        // Global monitors only receive copies of events and cannot block the active app's shortcuts.
        let mask: NSEvent.EventTypeMask = [.flagsChanged, .keyDown, .leftMouseDown, .rightMouseDown]
        if let global = NSEvent.addGlobalMonitorForEvents(matching: mask, handler: { [weak self] event in
            DispatchQueue.main.async { self?.handle(event) }
        }) { monitors.append(global) }
        if let local = NSEvent.addLocalMonitorForEvents(matching: [.scrollWheel, .swipe], handler: { [weak self] event in
            self?.handlePopupSwipe(event)
            return event
        }) { monitors.append(local) }
        if CommandLine.arguments.contains("--open-settings") {
            DispatchQueue.main.async { self.showSettings() }
        }
        if CommandLine.arguments.contains("--demo-popup") {
            DispatchQueue.main.async {
                let sentence = "The applicant must complete the pre-requirements before enrollment."
                self.popupModel.prepare(word: "requirements", sentence: sentence)
                self.popupModel.finish(.word, with: TranslationResult(
                    partOfSpeech: "n.", translation: "要求",
                    explanation: "这里指入学前需要满足的条件。"))
                self.popupModel.finish(.sentence, with: TranslationResult(
                    partOfSpeech: "", translation: "申请人必须在入学前完成先修要求。",
                    explanation: "结合上下文，pre-requirements 指入学前的条件。"))
                self.showPopup(near: NSEvent.mouseLocation)
            }
        }
    }

    private func handle(_ event: NSEvent) {
        if event.type == .leftMouseDown || event.type == .rightMouseDown {
            optionDetector.mouseDown()
            if let popup, popup.isVisible, !popup.frame.contains(NSEvent.mouseLocation) { popup.orderOut(nil) }
            return
        }
        if event.type == .keyDown {
            if event.keyCode == 53 { popup?.orderOut(nil) }
            optionDetector.keyDown()
            if shortcut.matches(keyCode: event.keyCode, flags: event.modifierFlags, isRepeat: event.isARepeat) { capture() }
            return
        }
        guard event.type == .flagsChanged, shortcut.mode == .doubleTap else { return }
        if optionDetector.flagsChanged(keyCode: event.keyCode,
                                       flags: event.modifierFlags,
                                       timestamp: event.timestamp) { capture() }
    }

    private func reloadShortcut() {
        shortcut = ShortcutConfiguration.load()
        optionDetector = OptionTapDetector(modifier: shortcut.modifier)
        statusItem.menu?.items.first?.title = "取词（\(shortcut.title)）"
    }

    @objc private func manualCapture() { capture() }
    @objc private func quit() { NSApp.terminate(nil) }
    @objc private func checkAccessibility() {
        _ = AXIsProcessTrustedWithOptions([kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String: true] as CFDictionary)
    }

    @objc private func showSettings() {
        if let settingsWindow { settingsWindow.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true); return }
        appBeforeSettings = NSWorkspace.shared.frontmostApplication
        let view = SettingsView { [weak self] in self?.settingsWindow?.close() }
        let window = NSWindow(contentRect: CGRect(x: 0, y: 0, width: 720, height: 680),
                              styleMask: [.titled, .closable], backing: .buffered, defer: false)
        window.isReleasedWhenClosed = false
        window.delegate = self
        window.title = "CursorLingo 设置"
        window.contentView = NSHostingView(rootView: view)
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        settingsWindow = window
    }

    func windowWillClose(_ notification: Notification) {
        guard let window = notification.object as? NSWindow, window === settingsWindow else { return }
        settingsWindow = nil
        appBeforeSettings?.activate(options: [])
        appBeforeSettings = nil
    }

    private func capture() {
        requestID += 1
        let id = requestID
        popup?.orderOut(nil)
        popupModel.reset()
        capturedText = nil
        swipeDetector.reset()
        captureLog.notice("capture started, preflight=\(CGPreflightScreenCaptureAccess(), privacy: .public)")
        let pointer = CGEvent(source: nil)?.location ?? .zero
        let rect = captureRect(around: pointer)
        SCScreenshotManager.captureImage(in: rect) { [weak self] image, error in
            guard let self else { return }
            guard let image else {
                let nsError = error as NSError?
                self.captureLog.error("capture failed, domain=\(nsError?.domain ?? "unknown", privacy: .public), code=\(nsError?.code ?? -1, privacy: .public)")
                DispatchQueue.main.async {
                    guard id == self.requestID else { return }
                    self.showPopup(near: NSEvent.mouseLocation)
                    let details = error.map { "\(($0 as NSError).domain) / \(($0 as NSError).code)：\($0.localizedDescription)" }
                        ?? "未知错误"
                    self.showError("截图失败：\(details)")
                }
                return
            }
            self.captureLog.notice("capture succeeded, width=\(image.width, privacy: .public), height=\(image.height, privacy: .public)")
            DispatchQueue.global(qos: .userInitiated).async {
                let result = Result { try OCR.extract(from: image, captureRect: rect, pointer: pointer) }
                DispatchQueue.main.async {
                    guard id == self.requestID else { return }
                    switch result {
                    case .failure(let error):
                        self.showPopup(near: NSEvent.mouseLocation)
                        self.showError(error.localizedDescription)
                    case .success(let captured):
                        self.capturedText = captured
                        self.popupModel.prepare(word: captured.target, sentence: captured.sentence)
                        self.showPopup(near: self.appKitRect(from: captured.targetRect))
                        self.translate(captured, scope: .word, requestID: id)
                    }
                }
            }
        }
    }

    private func captureRect(around pointer: CGPoint) -> CGRect {
        var displays = [CGDirectDisplayID](repeating: 0, count: 16)
        var count: UInt32 = 0
        let status = CGGetActiveDisplayList(UInt32(displays.count), &displays, &count)
        let bounds = status == .success
            ? displays.prefix(Int(count)).map(CGDisplayBounds).first(where: { $0.contains(pointer) })
            : nil
        let screen = bounds ?? CGDisplayBounds(CGMainDisplayID())
        let width = min(1080, screen.width)
        let height = min(520, screen.height)
        return CGRect(x: min(max(pointer.x - width / 2, screen.minX), screen.maxX - width),
                      y: min(max(pointer.y - height / 2, screen.minY), screen.maxY - height),
                      width: width, height: height)
    }

    private func showError(_ message: String) {
        popupModel.fail(.word, message: message)
    }

    private func translate(_ captured: CapturedText, scope: TranslationScope, requestID id: Int) {
        TranslationAPI.translate(captured.focused(on: scope)) { [weak self] response in
            DispatchQueue.main.async {
                guard let self, id == self.requestID else { return }
                switch response {
                case .success(let result): self.popupModel.finish(scope, with: result)
                case .failure(let error): self.popupModel.fail(scope, message: error.localizedDescription)
                }
            }
        }
    }

    private func selectScope(_ scope: TranslationScope) {
        guard popup?.isVisible == true else { return }
        if scope == .sentence {
            guard !popupModel.sentence.target.isEmpty else { return }
            popupModel.activeScope = .sentence
            if !popupModel.sentence.hasRequested, let capturedText {
                popupModel.startSentence()
                translate(capturedText, scope: .sentence, requestID: requestID)
            }
        } else {
            popupModel.activeScope = .word
        }
    }

    private func handlePopupSwipe(_ event: NSEvent) {
        guard let popup, popup.isVisible, event.windowNumber == popup.windowNumber else {
            swipeDetector.reset()
            return
        }
        if let scope = swipeDetector.scope(for: event) { selectScope(scope) }
    }

    private func appKitRect(from cgRect: CGRect) -> CGRect {
        let primaryTop = NSScreen.screens.first?.frame.maxY ?? 0
        return CGRect(x: cgRect.minX, y: primaryTop - cgRect.maxY,
                      width: cgRect.width, height: cgRect.height)
    }

    private func showPopup(near anchor: CGPoint) {
        showPopup(near: CGRect(x: anchor.x, y: anchor.y, width: 0, height: 0))
    }

    private func showPopup(near target: CGRect) {
        let size = CGSize(width: 420, height: 290)
        let screen = NSScreen.screens.first(where: { $0.frame.contains(CGPoint(x: target.midX, y: target.midY)) })
            ?? NSScreen.main ?? NSScreen.screens.first
        let bounds = screen?.visibleFrame ?? CGRect(x: 0, y: 0, width: 1440, height: 900)
        let x = min(max(target.minX - 16, bounds.minX + 8), bounds.maxX - size.width - 8)
        let below = target.minY - size.height - 10
        let above = target.maxY + 10
        let y = below >= bounds.minY + 8 ? below : min(above, bounds.maxY - size.height - 8)
        if popup == nil {
            let panel = NonActivatingPopupPanel(contentRect: CGRect(origin: .zero, size: size),
                                styleMask: [.borderless, .nonactivatingPanel],
                                backing: .buffered, defer: false)
            panel.isOpaque = false
            panel.backgroundColor = .clear
            panel.hasShadow = true
            panel.level = .floating
            panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
            panel.contentView = NSHostingView(rootView: PopupView(
                model: popupModel,
                close: { [weak self] in self?.popup?.orderOut(nil) },
                selectScope: { [weak self] scope in self?.selectScope(scope) }
            ))
            popup = panel
        }
        popup?.setFrameOrigin(CGPoint(x: x, y: y))
        popup?.orderFrontRegardless()
    }
}

@main
struct CursorLingoMain {
    static func main() {
        if CommandLine.arguments.contains("--connection-test") {
            let done = DispatchSemaphore(value: 0)
            let captured = CapturedText(target: "book", sentence: "I am reading a book.",
                context: "I am reading a book.", targetRect: .zero, scope: .word)
            let start = Date()
            TranslationAPI.translate(captured) { result in
                switch result {
                case .success(let translated):
                    print(String(format: "connection=ok %.1fs", Date().timeIntervalSince(start)))
                    print("translation=\(translated.translation)")
                case .failure(let error): print("connection=failed \(error.localizedDescription)")
                }
                done.signal()
            }
            if done.wait(timeout: .now() + 185) == .timedOut { print("connection=timed-out") }
            return
        }
        if CommandLine.arguments.contains("--permission-status") {
            print("bundle=\(Bundle.main.bundleIdentifier ?? "unknown")")
            print("accessibility=\(AXIsProcessTrusted())")
            print("screenCapture=\(CGPreflightScreenCaptureAccess())")
            return
        }
        if CommandLine.arguments.contains("--capture-test") || CommandLine.arguments.contains("--capture-test-edge") {
            print("screenCapture=\(CGPreflightScreenCaptureAccess())")
            let done = DispatchSemaphore(value: 0)
            let origin: CGFloat = CommandLine.arguments.contains("--capture-test-edge") ? 0 : 100
            SCScreenshotManager.captureImage(in: CGRect(x: origin, y: origin, width: 300, height: 200)) { image, error in
                if let image { print("capture=ok \(image.width)x\(image.height)") }
                else if let error {
                    let nsError = error as NSError
                    print("capture=failed \(nsError.domain) \(nsError.code) \(error.localizedDescription)")
                } else { print("capture=failed unknown") }
                done.signal()
            }
            if done.wait(timeout: .now() + 10) == .timedOut { print("capture=timed-out") }
            return
        }
        let application = NSApplication.shared
        let delegate = AppDelegate()
        application.delegate = delegate
        application.setActivationPolicy(.accessory)
        application.run()
    }
}
