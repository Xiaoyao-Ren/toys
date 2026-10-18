import AppKit
import Foundation

final class MockAPI: URLProtocol {
    static var status = 200
    static var payload: [String: Any] = [:]
    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
    override func startLoading() {
        let response = HTTPURLResponse(url: request.url!, statusCode: Self.status,
            httpVersion: nil, headerFields: ["Content-Type": "application/json"])!
        client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
        client?.urlProtocol(self, didLoad: try! JSONSerialization.data(withJSONObject: Self.payload))
        client?.urlProtocolDidFinishLoading(self)
    }
    override func stopLoading() {}
}

@main struct ConfigurationProbe {
    static func main() throws {
        var c = APIConnection()
        c.address = "https://example.test/proxy/v1/"; c.model = "vendor/model:free"
        precondition(c.resolvedURL()!.absoluteString == "https://example.test/proxy/v1/chat/completions")
        c.address = "https://example.test/api/paas/v4"
        precondition(c.resolvedURL()!.path == "/api/paas/v4/chat/completions")
        c.address = "https://example.test/v1/chat/completions?region=cn"
        precondition(c.resolvedURL()!.query == "region=cn")
        c.address = "https://example.test/v1/messages"
        precondition(c.resolvedURL() == nil)
        c.address = "https://example.test/custom-invoke?api-version=1"; c.exactEndpoint = true
        precondition(c.resolvedURL()!.path == "/custom-invoke")
        c.address = "http://example.test/v1"; precondition(c.resolvedURL() == nil)
        c.address = "http://localhost:1234/v1"; c.exactEndpoint = false
        precondition(c.resolvedURL()!.path == "/v1/chat/completions")
        c.address = "https://example.test/v1?key=secret"; precondition(c.resolvedURL() == nil)
        c.address = "https://user:password@example.test/v1"; precondition(c.resolvedURL() == nil)
        c.address = "https://example.test/v1beta"; c.apiProtocol = .geminiGenerateContent
        c.model = "models/gemini-example"
        precondition(c.resolvedURL()!.path == "/v1beta/models/gemini-example:generateContent")
        c.address += "/models/old-model:generateContent"
        precondition(c.resolvedURL()!.path == "/v1beta/models/gemini-example:generateContent")
        c.model = "vendor/model:free"
        precondition(c.resolvedURL()!.absoluteString.contains("vendor%2Fmodel%3Afree"))
        for template in ConnectionTemplate.allCases where template != .custom {
            var preset = template.makeConnection(); preset.model = "test-model"
            precondition(preset.resolvedURL() != nil, template.title)
        }
        var glm = ConnectionTemplate.glm.makeConnection(); glm.model = "glm-example"
        precondition(glm.resolvedURL()!.absoluteString == "https://open.bigmodel.cn/api/paas/v4/chat/completions")
        var deepseek = ConnectionTemplate.deepSeek.makeConnection(); deepseek.model = "deepseek-example"
        precondition(deepseek.resolvedURL()!.absoluteString == "https://api.deepseek.com/chat/completions")

        let suite = "CursorLingo.Probe." + UUID().uuidString
        let defaults = UserDefaults(suiteName: suite)!
        defer { defaults.removePersistentDomain(forName: suite) }
        defaults.set("rightCodeAWSQ", forKey: "selectedAPIProfile")
        defaults.set("https://www.rightapi.ai/claude-aws", forKey: "apiEndpoint")
        defaults.set("old-model", forKey: "apiModel")
        defaults.set("https://www.rightapi.ai/luna", forKey: "apiEndpoint.rightCodeLuna")
        defaults.set("luna-model", forKey: "apiModel.rightCodeLuna")
        let migrated = ConnectionStore.load(defaults: defaults)
        precondition(migrated.count == 2)
        let aws = migrated.first { $0.id == "legacy-rightCodeAWSQ" }!
        precondition(aws.keyAccount == "rightCodeAWSQ" && aws.fallbackKeyAccount == "default")
        precondition(aws.model == "old-model")
        precondition(aws.resolvedURL()!.absoluteString == "https://www.rightapi.ai/claude-aws/v1/messages")
        precondition(defaults.string(forKey: "activeAPIConnection.v2") == aws.id)
        precondition(ConnectionStore.load(defaults: defaults) == migrated)
        precondition(!String(data: defaults.data(forKey: "apiConnections.v2")!, encoding: .utf8)!.contains("apiKeyValue"))

        let captured = CapturedText(target: "book", sentence: "I am reading a book.",
            context: "I am reading a book.", targetRect: .zero, scope: .word)
        let config = URLSessionConfiguration.ephemeral; config.protocolClasses = [MockAPI.self]
        let session = URLSession(configuration: config)
        defer { session.invalidateAndCancel() }
        let translated = "{\"part_of_speech\":\"n.\",\"translation\":\"书\",\"explanation\":\"此处指书籍。\"}"
        for proto in APIProtocol.allCases {
            var connection = APIConnection(); connection.address = "https://example.test/v1"
            connection.model = "vendor/new-model:latest"; connection.apiProtocol = proto
            let configuration = try ConnectionStore.configuration(for: connection, typedKey: "test-key-only")
            let request = try TranslationAPI.makeRequest(for: captured, configuration: configuration)
            let body = try JSONSerialization.jsonObject(with: request.httpBody!) as! [String: Any]
            if proto == .chatCompletions {
                precondition(body["model"] as? String == connection.model)
                precondition(body["max_tokens"] as? Int == 4096)
            }
            switch proto {
            case .responses:
                MockAPI.payload = ["output": [["type": "message", "content": [["type": "output_text", "text": translated]]]]]
                precondition(request.value(forHTTPHeaderField: "Authorization") == "Bearer test-key-only")
            case .chatCompletions:
                MockAPI.payload = ["choices": [["message": ["content": translated]]]]
            case .claudeMessages:
                MockAPI.payload = ["content": [["type": "text", "text": translated]]]
                precondition(request.value(forHTTPHeaderField: "x-api-key") == "test-key-only")
            case .geminiGenerateContent:
                MockAPI.payload = ["candidates": [["content": ["parts": [["thought": true, "text": "private reasoning"], ["text": translated]]]]]]
                precondition(request.value(forHTTPHeaderField: "x-goog-api-key") == "test-key-only")
            }
            MockAPI.status = 200
            let result = run(captured, configuration, session)
            let translation = try result.get().translation
            precondition(translation == "书")
        }
        var openAI = ConnectionTemplate.openAI.makeConnection()
        openAI.apiProtocol = .chatCompletions; openAI.model = "new-model"
        let openConfig = try ConnectionStore.configuration(for: openAI, typedKey: "test-key-only")
        let body = try JSONSerialization.jsonObject(with: TranslationAPI.makeRequest(for: captured,
            configuration: openConfig).httpBody!) as! [String: Any]
        precondition(body["max_completion_tokens"] as? Int == 4096 && body["max_tokens"] == nil)
        var gateway = APIConnection(); gateway.address = "https://gateway.test/v1"
        gateway.model = "openai/gpt-6-new-model"
        let gatewayConfig = try ConnectionStore.configuration(for: gateway, typedKey: "test-key-only")
        let gatewayBody = try JSONSerialization.jsonObject(with: TranslationAPI.makeRequest(for: captured,
            configuration: gatewayConfig).httpBody!) as! [String: Any]
        precondition(gatewayBody["max_completion_tokens"] as? Int == 4096)
        var local = ConnectionTemplate.local.makeConnection(); local.model = "local-model"
        let localConfig = try ConnectionStore.configuration(for: local)
        let localRequest = try TranslationAPI.makeRequest(for: captured, configuration: localConfig)
        precondition(localRequest.value(forHTTPHeaderField: "Authorization") == nil)
        for status in [401, 403, 404, 405, 429, 503] {
            MockAPI.status = status; MockAPI.payload = ["error": ["message": "echo test-key-only denied"]]
            if case .failure(let error) = run(captured, openConfig, session) {
                precondition(error.localizedDescription.contains("HTTP \(status)"))
                precondition(!error.localizedDescription.contains("test-key-only"))
            } else { preconditionFailure("Expected HTTP failure") }
        }
        MockAPI.status = 200; MockAPI.payload = ["choices": [["message": ["content": ""]]]]
        if case .success = run(captured, openConfig, session) { preconditionFailure("Empty response must fail") }

        for modifier in TapModifier.allCases {
            var detector = OptionTapDetector(modifier: modifier)
            let code = modifier.keyCodes[0]
            precondition(!detector.flagsChanged(keyCode: code, flags: modifier.mask, timestamp: 1))
            precondition(!detector.flagsChanged(keyCode: code, flags: [], timestamp: 1.1))
            precondition(!detector.flagsChanged(keyCode: code, flags: modifier.mask, timestamp: 1.2))
            precondition(detector.flagsChanged(keyCode: code, flags: [], timestamp: 1.3))
            detector = OptionTapDetector(modifier: modifier)
            _ = detector.flagsChanged(keyCode: code, flags: modifier.mask, timestamp: 2)
            detector.keyDown()
            precondition(!detector.flagsChanged(keyCode: code, flags: [], timestamp: 2.1))
            _ = detector.flagsChanged(keyCode: code, flags: modifier.mask, timestamp: 2.2)
            precondition(!detector.flagsChanged(keyCode: code, flags: [], timestamp: 2.3))
        }
        var shortcut = ShortcutConfiguration(); shortcut.mode = .combination
        precondition(shortcut.matches(keyCode: 17, flags: [.option, .control], isRepeat: false))
        precondition(!shortcut.matches(keyCode: 17, flags: [.option, .control], isRepeat: true))
        precondition(!shortcut.matches(keyCode: 8, flags: [.command], isRepeat: false))
        shortcut.mode = .disabled
        precondition(!shortcut.matches(keyCode: 17, flags: [.option, .control], isRepeat: false))
        print("PASS: URL paths/model IDs, presets, legacy migration, four HTTP adapters, errors/redaction, passive shortcuts")
    }
    static func run(_ captured: CapturedText, _ configuration: APIConfiguration,
                    _ session: URLSession) -> Result<TranslationResult, Error> {
        let done = DispatchSemaphore(value: 0)
        var result: Result<TranslationResult, Error> = .failure(AppError.badResponse("Test timed out"))
        TranslationAPI.translate(captured, configuration: configuration, session: session) {
            result = $0; done.signal()
        }
        precondition(done.wait(timeout: .now() + 5) == .success)
        return result
    }
}
