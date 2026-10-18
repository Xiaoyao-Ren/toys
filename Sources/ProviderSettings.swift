import Foundation
import Security

enum APIProtocol: String, Codable, CaseIterable, Identifiable {
    case responses, chatCompletions, claudeMessages, geminiGenerateContent
    var id: String { rawValue }
    var title: String {
        switch self {
        case .responses: return "OpenAI Responses"
        case .chatCompletions: return "OpenAI 兼容 · Chat Completions"
        case .claudeMessages: return "Anthropic · Messages"
        case .geminiGenerateContent: return "Gemini · 原生接口"
        }
    }
    var operation: String {
        switch self {
        case .responses: return "/responses"
        case .chatCompletions: return "/chat/completions"
        case .claudeMessages: return "/messages"
        case .geminiGenerateContent: return "/models"
        }
    }
}

enum APIAuthentication: String, Codable, CaseIterable, Identifiable {
    case automatic, bearer, apiKey, googleKey, none
    var id: String { rawValue }
    var title: String {
        switch self {
        case .automatic: return "跟随接口（推荐）"
        case .bearer: return "Authorization: Bearer"
        case .apiKey: return "x-api-key"
        case .googleKey: return "x-goog-api-key"
        case .none: return "无需密钥（例如本地服务）"
        }
    }
}

enum ChatTokenParameter: String, Codable, CaseIterable, Identifiable {
    case automatic, completion = "max_completion_tokens", legacy = "max_tokens", omit
    var id: String { rawValue }
    var title: String {
        if self == .automatic { return "自动选择（可按服务商文档覆盖）" }
        return self == .omit ? "不发送限制（服务默认）" : rawValue
    }
}

struct APIConnection: Codable, Identifiable, Equatable {
    var id = UUID().uuidString
    var name = "自定义连接"
    var apiProtocol: APIProtocol = .chatCompletions
    var address = ""
    var model = ""
    var authentication: APIAuthentication = .automatic
    var exactEndpoint = false
    var timeout: Double = 60
    var outputTokens = 4096
    var chatTokenParameter: ChatTokenParameter = .automatic
    var reasoningEffort = ""
    var workspaceID = ""
    var keyAccount = UUID().uuidString
    var fallbackKeyAccount: String? = nil

    var auth: APIAuthentication {
        guard authentication == .automatic else { return authentication }
        switch apiProtocol {
        case .claudeMessages: return .apiKey
        case .geminiGenerateContent: return .googleKey
        default: return .bearer
        }
    }

    func resolvedURL() -> URL? {
        let address = address.trimmingCharacters(in: .whitespacesAndNewlines)
        let model = model.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !model.isEmpty, !model.contains(where: { $0.isNewline }),
              var c = URLComponents(string: address), let host = c.host, !host.isEmpty,
              c.user == nil, c.password == nil, c.fragment == nil else { return nil }
        let local = ["localhost", "127.0.0.1", "::1", "[::1]"].contains(host.lowercased())
        guard c.scheme?.lowercased() == "https" || (local && c.scheme?.lowercased() == "http") else { return nil }
        let secretNames = ["key", "api_key", "apikey", "access_token"]
        guard !(c.queryItems ?? []).contains(where: { secretNames.contains($0.name.lowercased()) }) else { return nil }
        if exactEndpoint { return c.url }
        var path = c.path
        while path.hasSuffix("/") { path.removeLast() }
        if apiProtocol == .geminiGenerateContent {
            let modelID = model.hasPrefix("models/") ? String(model.dropFirst(7)) : model
            let allowed = CharacterSet.alphanumerics.union(CharacterSet(charactersIn: "-._~"))
            guard let encoded = modelID.addingPercentEncoding(withAllowedCharacters: allowed) else { return nil }
            if let range = path.range(of: "/models/", options: .backwards), path.hasSuffix(":generateContent") {
                path = String(path[..<range.lowerBound])
            }
            if path.isEmpty { path = "/v1beta" }
            if path.hasSuffix("/models") { path = String(path.dropLast(7)) }
            c.path = path
            c.percentEncodedPath += "/models/\(encoded):generateContent"
        } else {
            let operations = ["/chat/completions", "/responses", "/messages"]
            if operations.contains(where: { path.hasSuffix($0) }) {
                guard path.hasSuffix(apiProtocol.operation) else { return nil }
            } else {
                if path.isEmpty { path = "/v1" }
                path += apiProtocol.operation
            }
            c.path = path
        }
        return c.url
    }
}

enum ConnectionTemplate: String, CaseIterable, Identifiable {
    case custom, openAI, anthropic, gemini, deepSeek, glm, kimi, qwen, openRouter, local
    var id: String { rawValue }
    var title: String {
        switch self {
        case .custom: return "自定义 / 中转站"
        case .openAI: return "OpenAI 官方"
        case .anthropic: return "Anthropic / Claude 官方"
        case .gemini: return "Google Gemini 官方"
        case .deepSeek: return "DeepSeek 官方"
        case .glm: return "智谱 GLM 官方"
        case .kimi: return "月之暗面 Kimi 官方"
        case .qwen: return "通义千问 Qwen 官方"
        case .openRouter: return "OpenRouter"
        case .local: return "本地 OpenAI 兼容服务"
        }
    }
    func makeConnection() -> APIConnection {
        var c = APIConnection(); c.name = title
        switch self {
        case .custom: break
        case .openAI:
            c.apiProtocol = .responses; c.address = "https://api.openai.com/v1"
            c.chatTokenParameter = .completion
        case .anthropic:
            c.apiProtocol = .claudeMessages; c.address = "https://api.anthropic.com/v1"
        case .gemini:
            c.apiProtocol = .geminiGenerateContent; c.address = "https://generativelanguage.googleapis.com/v1beta"
        case .deepSeek: c.address = "https://api.deepseek.com/chat/completions"
        case .glm: c.address = "https://open.bigmodel.cn/api/paas/v4"
        case .kimi: c.address = "https://api.moonshot.cn/v1"
        case .qwen: c.address = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        case .openRouter: c.address = "https://openrouter.ai/api/v1"
        case .local: c.address = "http://localhost:1234/v1"; c.authentication = .none
        }
        return c
    }
}

struct APIConfiguration {
    let connection: APIConnection
    let url: URL
    let key: String
    var model: String { connection.model.trimmingCharacters(in: .whitespacesAndNewlines) }
}

enum ConnectionStore {
    private static let storageKey = "apiConnections.v2"
    private static let selectionKey = "activeAPIConnection.v2"
    private static let service = "CursorLingo.API"
    static let didChange = Notification.Name("CursorLingoSettingsChanged")
    static func load(defaults: UserDefaults = .standard) -> [APIConnection] {
        if let data = defaults.data(forKey: storageKey),
           let connections = try? JSONDecoder().decode([APIConnection].self, from: data) { return connections }
        let connections = migrateLegacy(defaults: defaults)
        if !connections.isEmpty {
            defaults.set(try? JSONEncoder().encode(connections), forKey: storageKey)
            let old = defaults.string(forKey: "selectedAPIProfile") ?? legacyProfile(defaults)
            defaults.set("legacy-" + old, forKey: selectionKey)
        }
        return connections
    }
    static var activeID: String? { UserDefaults.standard.string(forKey: selectionKey) }
    static func activeConnection() -> APIConnection? {
        let all = load()
        return all.first { $0.id == activeID } ?? all.first
    }
    static func configuration(for connection: APIConnection? = nil, typedKey: String = "") throws -> APIConfiguration {
        guard let c = connection ?? activeConnection() else { throw AppError.badResponse("请先在设置中添加 API 连接。") }
        guard let url = c.resolvedURL() else {
            throw AppError.badResponse("请填写模型 ID 和有效的 API 地址。远程使用 HTTPS，本机可使用 HTTP；密钥请填入 API Key 栏。")
        }
        guard (5...180).contains(c.timeout), (256...65536).contains(c.outputTokens) else {
            throw AppError.badResponse("超时应为 5–180 秒，输出上限应为 256–65536。")
        }
        let supplied = typedKey.trimmingCharacters(in: .whitespacesAndNewlines)
        let key = c.auth == .none ? "" : (supplied.isEmpty ? readKey(for: c) : supplied)
        guard c.auth == .none || !key.isEmpty else { throw AppError.missingKey }
        guard !key.contains("\n"), !key.contains("\r"), !c.workspaceID.contains("\n"), !c.workspaceID.contains("\r") else {
            throw AppError.badResponse("密钥或 Workspace ID 中不能含有换行。")
        }
        return APIConfiguration(connection: c, url: url, key: key)
    }
    static func save(_ connection: APIConnection, typedKey: String, activate: Bool) throws {
        _ = try configuration(for: connection, typedKey: typedKey)
        if !typedKey.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
            try saveKey(typedKey.trimmingCharacters(in: .whitespacesAndNewlines), account: connection.keyAccount)
        }
        var all = load()
        if let index = all.firstIndex(where: { $0.id == connection.id }) { all[index] = connection }
        else { all.append(connection) }
        UserDefaults.standard.set(try JSONEncoder().encode(all), forKey: storageKey)
        if activate || activeID == nil { UserDefaults.standard.set(connection.id, forKey: selectionKey) }
        NotificationCenter.default.post(name: didChange, object: nil)
    }
    static func hasKey(for c: APIConnection) -> Bool { !readKey(for: c).isEmpty }
    private static func readKey(for c: APIConnection) -> String {
        readKey(account: c.keyAccount) ?? c.fallbackKeyAccount.flatMap { readKey(account: $0) } ?? ""
    }
    private static func readKey(account: String) -> String? {
        let query: [String: Any] = [kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service, kSecAttrAccount as String: account,
            kSecReturnData as String: true, kSecMatchLimit as String: kSecMatchLimitOne]
        var value: CFTypeRef?
        guard SecItemCopyMatching(query as CFDictionary, &value) == errSecSuccess,
              let data = value as? Data else { return nil }
        return String(data: data, encoding: .utf8)
    }
    private static func saveKey(_ key: String, account: String) throws {
        let query: [String: Any] = [kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service, kSecAttrAccount as String: account]
        let status = SecItemUpdate(query as CFDictionary, [kSecValueData as String: Data(key.utf8)] as CFDictionary)
        if status == errSecSuccess { return }
        guard status == errSecItemNotFound else { throw AppError.badResponse("钥匙串更新失败（\(status)）。") }
        var item = query; item[kSecValueData as String] = Data(key.utf8)
        let added = SecItemAdd(item as CFDictionary, nil)
        guard added == errSecSuccess else { throw AppError.badResponse("钥匙串保存失败（\(added)）。") }
    }
    private static func legacyProfile(_ d: UserDefaults) -> String {
        let address = d.string(forKey: "apiEndpoint") ?? ""
        if address.contains("/gemini") { return "rightCodeGemini" }
        if address.contains("/claude-aws") { return "rightCodeAWSQ" }
        if address.contains("/claude-sale") { return "rightCodeSale" }
        if address.contains("rightapi.ai/claude") { return "rightCodeClaude" }
        if address.hasSuffix("/messages") { return "customClaude" }
        if address.hasSuffix("/responses") { return "customResponses" }
        if address.hasSuffix("/chat/completions") { return "customChat" }
        return "rightCodeLuna"
    }
    // Migrate metadata only; preserve each existing Keychain account without reading keys.
    static func migrateLegacy(defaults d: UserDefaults) -> [APIConnection] {
        let profiles: [(String, String, APIProtocol, String, String)] = [
            ("rightCodeLuna", "Right Code · Luna", .responses, "https://www.rightapi.ai/luna", "gpt-6-luna"),
            ("rightCodeGemini", "Right Code · Gemini", .geminiGenerateContent, "https://www.rightapi.ai/gemini", "gemini-3-flash-preview"),
            ("openAISol", "OpenAI · 原有配置", .responses, "https://api.openai.com/v1/responses", "gpt-6-sol"),
            ("rightCodeClaude", "Right Code · Claude", .claudeMessages, "https://www.rightapi.ai/claude", "claude-haiku-4-5-20251001"),
            ("rightCodeSale", "Right Code · Sale", .claudeMessages, "https://www.rightapi.ai/claude-sale", ""),
            ("rightCodeAWSQ", "Right Code · AWSQ", .claudeMessages, "https://www.rightapi.ai/claude-aws", "claude-haiku-4-5-20251001"),
            ("customResponses", "原有 Responses", .responses, "https://api.openai.com/v1/responses", ""),
            ("customChat", "原有 Chat Completions", .chatCompletions, "https://api.openai.com/v1/chat/completions", ""),
            ("customClaude", "原有 Messages", .claudeMessages, "https://api.anthropic.com/v1/messages", "")]
        let inferred = legacyProfile(d)
        return profiles.compactMap { id, name, proto, base, model in
            let isLegacy = id == inferred && d.string(forKey: "apiEndpoint") != nil
            guard d.string(forKey: "apiEndpoint.\(id)") != nil || isLegacy
                    || d.string(forKey: "selectedAPIProfile") == id else { return nil }
            var c = APIConnection()
            c.id = "legacy-" + id; c.name = name; c.apiProtocol = proto; c.keyAccount = id
            c.address = d.string(forKey: "apiEndpoint.\(id)") ?? (isLegacy ? d.string(forKey: "apiEndpoint") : nil) ?? base
            c.model = d.string(forKey: "apiModel.\(id)") ?? (isLegacy ? d.string(forKey: "apiModel") : nil) ?? model
            c.workspaceID = d.string(forKey: "anthropicWorkspaceID") ?? ""
            if isLegacy { c.fallbackKeyAccount = "default" }
            if id == "openAISol" { c.reasoningEffort = "none" }
            if var url = URLComponents(string: c.address) {
                var path = url.path.trimmingCharacters(in: CharacterSet(charactersIn: "/"))
                if !path.hasSuffix(proto.operation.trimmingCharacters(in: CharacterSet(charactersIn: "/"))) && !path.hasSuffix(":generateContent") {
                    if proto == .geminiGenerateContent {
                        if !path.hasSuffix("v1beta") && !path.hasSuffix("v1beta/models") { path += "/v1beta" }
                    } else if !path.hasSuffix("v1") { path += "/v1" }
                    url.path = "/" + path.trimmingCharacters(in: CharacterSet(charactersIn: "/"))
                    c.address = url.string ?? c.address
                }
            }
            return c
        }
    }
}
