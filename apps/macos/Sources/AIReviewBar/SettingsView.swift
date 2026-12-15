import SwiftUI

private struct FullWidthFormControls: ViewModifier {
    @ViewBuilder
    func body(content: Content) -> some View {
        // SDK 26 makes menu pickers fit their text by default.
        #if compiler(>=6.2)
        if #available(macOS 26.0, *) {
            content.buttonSizing(.flexible)
        } else {
            content
        }
        #else
        content
        #endif
    }
}

struct CheckStatusText: View {
    let status: String
    var body: some View {
        if status.hasPrefix("本地检查通过；") || status.hasPrefix("合成评审检测通过；") {
            (Text(Image(systemName: "checkmark")).foregroundColor(.green) + Text(" " + status))
        } else if status.hasPrefix("本地检查失败：") || status.hasPrefix("真实合成检测失败：") {
            (Text(Image(systemName: "xmark")).foregroundColor(.red) + Text(" " + status))
        } else {
            Text(status)
        }
    }
}

// Summaries describe the current draft without exposing addresses or credentials.
enum SettingsSummary {
    static func review(_ draft: Draft) -> String {
        if draft.host == "agy" {
            return "评审服务：" + draft.agyReviewDescription(separator: " / ") + (draft.mode == "solo" ? "（solo 已停用）" : "")
        }
        if draft.missingOfficialReview {
            return "评审服务：" + ReviewService.title(draft.reviewFamily) + (draft.mode == "solo" ? "（solo 已停用）" : "")
        }
        let model: String
        switch draft.channel {
        case "qoder": model = draft.qoderReviewLabel
        case "agy": model = draft.codexAGYReviewLabel
        case "codex": model = draft.reviewerModel.isEmpty ? "CLI 默认" : draft.reviewerModel
        case Draft.qwenTokenPlanChannel: model = draft.missingQwenTokenPlanReview ? "未配置" : draft.reviewModel
        default: model = draft.reviewModel.isEmpty ? "未指定" : draft.reviewModel
        }
        let protocolDetail = draft.channel == "qwen" || draft.activeOfficialReview != nil ? " · Responses" : ""
        return "评审服务：" + ReviewService.title(draft.reviewFamily) + protocolDetail + " / " + model + (draft.mode == "solo" ? "（solo 已停用）" : "")
    }
    static func implementation(_ draft: Draft) -> String {
        let detail: String
        if draft.host == "agy" {
            detail = draft.agyImplementationDescription(separator: " / ")
        } else if draft.host == "claude" { detail = draft.claudeImplementationDescription(separator: " / ") }
        else if draft.implementationProvider == "qoder" { detail = "Qoder 订阅 / GLM-5.3" }
        else if draft.implementationProvider == "token_plan" { detail = ReviewService.title("token_plan") + " / " + draft.tokenPlanImplementationModel }
        else if draft.implementationProvider == "custom_api" { detail = ReviewService.title(draft.implementationService) + " / " + draft.implementationModel }
        else { detail = "Codex / " + (draft.secondaryModel.isEmpty ? "未指定" : draft.secondaryModel) }
        return "实施服务：" + detail + (draft.mode == "solo" ? "（solo 已停用）" : "")
    }
}

enum SettingsColumns {
    static let labelWidth: CGFloat = 132
    static let spacing: CGFloat = 12
}

private struct ServiceSettingsGroup<Selection: View, Content: View>: View {
    let title: String
    let summary: String
    @Binding var isExpanded: Bool
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    let selection: Selection
    let content: Content
    init(_ title: String, summary: String, isExpanded: Binding<Bool>, @ViewBuilder selection: () -> Selection, @ViewBuilder content: () -> Content) {
        self.title = title; self.summary = summary; self._isExpanded = isExpanded
        self.selection = selection(); self.content = content()
    }
    private var detail: String {
        summary.hasPrefix(title + "：") ? String(summary.dropFirst(title.count + 1)) : summary
    }
    var body: some View {
        VStack(alignment: .leading, spacing: isExpanded ? 10 : 0) {
            HStack(spacing: SettingsColumns.spacing) {
                HStack(spacing: 6) {
                    Spacer(minLength: 0)
                    Button {
                        withAnimation(reduceMotion ? nil : .easeInOut(duration: 0.2)) { isExpanded.toggle() }
                    } label: {
                        Image(systemName: "chevron.right")
                            .font(.caption.weight(.semibold))
                            .rotationEffect(.degrees(isExpanded ? 90 : 0))
                            .frame(width: 24, height: 26).contentShape(Rectangle())
                    }.buttonStyle(.plain)
                        .accessibilityLabel(title)
                        .accessibilityValue(isExpanded ? "展开" : "收起")
                    Text(title).accessibilityHidden(true)
                }.frame(width: SettingsColumns.labelWidth)
                ZStack(alignment: .leading) {
                    selection.labelsHidden().opacity(isExpanded ? 1 : 0)
                        .allowsHitTesting(isExpanded).accessibilityHidden(!isExpanded)
                    Text("：" + detail).lineLimit(1).truncationMode(.tail)
                        .opacity(isExpanded ? 0 : 1).accessibilityHidden(isExpanded)
                }.frame(maxWidth: .infinity, alignment: .leading)
            }.frame(height: 26)
            if isExpanded {
                VStack(alignment: .leading, spacing: 10) { content }
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .transition(.opacity)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .clipped()
        .animation(reduceMotion ? nil : .easeInOut(duration: 0.2), value: isExpanded)
        .transaction { if reduceMotion { $0.disablesAnimations = true } }
    }
}

struct SettingsView: View {
    @ObservedObject var model: AppModel
    @State private var reviewExpanded = true
    @State private var implementationExpanded = true
    @State private var confirmReal = false
    @State private var confirmRestore = false
    @State private var confirmRefresh = false
    @State private var installTarget: RequiredCLI?
    @State private var customReview = false
    @State private var customClaudeImplementation = false
    @State private var customCodexImplementation = false
    @State private var customAgyReview = false
    @State private var customAgyImplementation = false
    private var isSolo: Bool { model.draft.mode == "solo" }
    private var invalidCustomModel: Bool {
        (model.draft.host == "codex" && model.draft.channel == "agy" && !isSolo &&
         (!ModelCatalog.validAGYReviewModel(model.draft.codexAGYReviewModel) ||
          !ModelCatalog.agyReviewEfforts.contains(model.draft.codexAGYReviewEffort))) ||
        (customReview && !Draft.validModelID(model.draft.reviewerModel)) ||
        (customClaudeImplementation && model.draft.claudeImplementationProvider == "codex" && !Draft.validModelID(model.draft.claudeImplementationModel)) ||
        (customCodexImplementation && model.draft.implementationProvider == "codex" && !Draft.validModelID(model.draft.secondaryModel)) ||
        (customAgyReview && model.draft.agyReviewProvider == "codex" && !Draft.validModelID(model.draft.agyReviewModel)) ||
        (customAgyImplementation && model.draft.agyImplementationProvider == "codex" && !Draft.validModelID(model.draft.agyImplementationModel))
    }
    private func closeCustomEditors() {
        customReview = false
        customClaudeImplementation = false
        customCodexImplementation = false
        customAgyReview = false
        customAgyImplementation = false
    }
    private var versionLabel: String {
        guard let version = Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String,
              !version.isEmpty else { return "当前版本：开发版" }
        return "当前版本：v\(version)"
    }
    private var reviewModelID: String {
        if model.draft.host == "agy" { return model.draft.agyReviewSelectedModel }
        if model.draft.missingOfficialReview { return "未配置" }
        return model.draft.channel == "codex" ? (model.draft.reviewerModel.isEmpty ? "CLI 默认" : model.draft.reviewerModel) : model.draft.reviewModel
    }
    private var implementationVendor: Binding<String> {
        $model.draft.selectedImplementationService
    }

    private var implementationService: Binding<String> {
        let preferred: String?
        switch model.draft.host {
        case "agy": preferred = model.draft.agyOfficialImplementation?.service
        case "claude": preferred = model.draft.claudeOfficialImplementation?.service
        default: preferred = model.draft.directImplementation?.service
        }
        return ReviewService.serviceGroup(implementationVendor, preferred: preferred)
    }

    private var selectedImplementationService: String { model.draft.selectedImplementationService }

    private func vendorPicker(_ selection: Binding<String>) -> some View {
        field("服务提供方") {
            Picker("服务提供方", selection: selection) {
                ForEach(ReviewService.vendors, id: \.self) { id in
                    Text(ReviewService.directTitle(id)).tag(id)
                }
            }
        }
    }

    @ViewBuilder private func vendorAuthentication(_ service: String) -> some View {
        let credential = model.vendorCredential(for: service)
        field("厂商 API 密钥") {
            Picker("厂商 API 密钥", selection: Binding(get: { credential.wrappedValue.action }, set: { action in
                credential.wrappedValue = VendorCredential(action: action)
            })) {
                Text("保留已存密钥").tag("retain")
                Text("更换密钥").tag("replace")
                Text("清除密钥").tag("clear")
            }.labelsHidden().disabled(isSolo)
        }
        if credential.wrappedValue.action == "replace" {
            field("新密钥") {
                SecureField("新密钥", text: credential.secret).disabled(isSolo)
            }
        }
    }
    private func field<Content: View>(_ title: String, @ViewBuilder content: () -> Content) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: SettingsColumns.spacing) {
            Text(title).frame(width: SettingsColumns.labelWidth, alignment: .trailing).accessibilityHidden(true)
            content().labelsHidden().frame(maxWidth: .infinity, alignment: .leading)
        }.frame(maxWidth: .infinity, alignment: .leading)
    }
    private func note(_ text: String) -> some View {
        Text(text).font(.caption).foregroundStyle(.secondary)
            .padding(.leading, SettingsColumns.labelWidth + SettingsColumns.spacing)
    }
    private func modelPicker(_ title: String, selection: Binding<String>, options: [ModelOption]) -> some View {
        field(title) {
            Picker(title, selection: selection) {
                ForEach(options) { option in Text(option.label).tag(option.id) }
            }.pickerStyle(.menu)
        }
    }
    private func codexModelPicker(_ title: String, selection: Binding<String>, options: [ModelOption],
                                  custom: Binding<Bool>) -> some View {
        let choice = Binding<String?>(get: { custom.wrappedValue ? nil : selection.wrappedValue }, set: { value in
            custom.wrappedValue = value == nil
            if let value { selection.wrappedValue = value }
        })
        return VStack(alignment: .leading) {
            field(title) {
                Picker(title, selection: choice) {
                    ForEach(options) { option in Text(option.label).tag(Optional(option.id)) }
                    Text("自定义…").tag(nil as String?)
                }.pickerStyle(.menu)
            }
            if custom.wrappedValue {
                field("自定义模型 ID") { TextField("自定义模型 ID", text: selection) }
                if !Draft.validModelID(selection.wrappedValue) {
                    note("模型 ID 必须为非空且不含空白的字符串。")
                }
            }
        }
    }
    private func errorNotice(_ message: String, icon: String) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: 6) {
            Image(systemName: icon).accessibilityHidden(true)
            Text(message).textSelection(.enabled).fixedSize(horizontal: false, vertical: true)
        }.font(.caption).foregroundStyle(.red)
    }
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("配置与检测").font(.title2.bold())
            Text("默认配置用于后续启动或调用；当前会话不会被切换。项目、命令行或会话设置可能覆盖。主模型选项决定编辑哪组默认配置，不切换当前会话。").font(.callout).foregroundStyle(.secondary)
            GeometryReader { geometry in
              ScrollView {
                VStack(alignment: .leading, spacing: 12) {
                    VStack(alignment: .leading, spacing: 10) {
                        field("主模型") {
                            Picker("主模型", selection: Binding(get: { model.draft.host }, set: { model.switchHost($0) })) {
                                Text("Claude Code").tag("claude"); Text("Codex").tag("codex")
                                Text("AGY").tag("agy")
                            }
                        }
                        CLIStatusSection(model: model) { installTarget = $0 }
                        modelPicker("主模型 ID", selection: $model.draft.primaryModel, options: model.primaryOptions)
                            .disabled(model.draft.host == "agy")
                        field("协作模式") {
                            Picker("协作模式", selection: $model.draft.mode) {
                                ForEach(model.modes, id: \.0) { item in Text(item.0).tag(item.0) }
                            }
                        }
                        note("solo 同时停用交叉评审和独立实施。用户当次明确指令 > 项目 .claude/relay-mode.local > 全局默认 > rules。Codex 模式仅对已加载 codex-relay 的工作流生效。")
                    }.frame(maxWidth: .infinity, alignment: .leading)
                    if model.draft.host == "claude" {
                        field("双方案规划") {
                            Picker("双方案规划", selection: $model.draft.dualPlanEnabled) {
                                Text("enable").tag(true)
                                Text("disable").tag(false)
                            }.disabled(!model.draft.dualPlanError.isEmpty)
                        }
                        if !model.draft.dualPlanError.isEmpty {
                            Text("配置无效：" + model.draft.dualPlanError).font(.caption).foregroundStyle(.red)
                                .padding(.leading, SettingsColumns.labelWidth + SettingsColumns.spacing)
                        } else if model.draft.dualPlanEnabled {
                            Text(model.draft.dualPlanDetail).fixedSize(horizontal: false, vertical: true)
                                .padding(.leading, SettingsColumns.labelWidth + SettingsColumns.spacing)
                        }
                    }
                    if model.draft.host == "agy" {
                        field("双方案规划") {
                            Picker("双方案规划", selection: $model.draft.agyDualPlanEnabled) {
                                Text("enable").tag(true)
                                Text("disable").tag(false)
                            }.disabled(!model.draft.agyDualPlanError.isEmpty)
                        }
                        if !model.draft.agyDualPlanError.isEmpty {
                            Text("配置无效：" + model.draft.agyDualPlanError).font(.caption).foregroundStyle(.red)
                                .padding(.leading, SettingsColumns.labelWidth + SettingsColumns.spacing)
                        } else if model.draft.agyDualPlanEnabled {
                            Text(model.draft.agyDualPlanDetail).fixedSize(horizontal: false, vertical: true)
                                .padding(.leading, SettingsColumns.labelWidth + SettingsColumns.spacing)
                        }
                    }
                    if model.draft.host == "agy" && !model.draft.agyRelayError.isEmpty {
                        Text("AGY 接力配置无效：" + model.draft.agyRelayError).font(.caption).foregroundStyle(.red)
                            .padding(.leading, SettingsColumns.labelWidth + SettingsColumns.spacing)
                    }
                    ServiceSettingsGroup("评审服务", summary: SettingsSummary.review(model.draft), isExpanded: $reviewExpanded) {
                        Picker("评审服务", selection: model.reviewServiceSelection) {
                            if model.draft.host == "claude" || model.draft.host == "agy" { Text("Codex").tag("codex") }
                            Text("千问 Token Plan").tag("token_plan")
                            if model.draft.host == "codex" {
                                Text(ReviewService.title("qoder")).tag("qoder")
                                Text(ReviewService.title("agy")).tag("agy")
                            }
                            Text("API 直连").tag(ReviewService.directGroup)
                            if model.draft.host != "agy" { Text(ReviewService.title("custom_api")).tag("custom_api") }
                            if model.reviewFamily == ReviewService.legacyQwenTokenPlan {
                                Text(ReviewService.title(ReviewService.legacyQwenTokenPlan)).tag(ReviewService.legacyQwenTokenPlan)
                            }
                            if model.draft.missingOfficialReview {
                                Text(ReviewService.title(ReviewService.officialChannel)).tag(ReviewService.officialChannel)
                            }
                            if model.draft.channel == "qoder" && model.draft.host == "claude" { Text("已有 Qoder 配置（Claude 主模型暂不支持）").tag("qoder") }
                            if model.draft.channel == "codex" && model.draft.host == "codex" { Text("已有 Codex 配置（此主模型暂不支持）").tag("codex") }
                            if !["codex", "qwen", "qoder", "agy", ReviewService.officialChannel, Draft.qwenTokenPlanChannel].contains(model.draft.channel) {
                                Text(ReviewService.title(model.draft.channel)).tag(model.draft.channel)
                            }
                        }.disabled(isSolo || (model.draft.host == "agy" && !model.draft.agyRelayError.isEmpty))
                    } content: {
                        if ReviewService.vendors.contains(model.reviewFamily) {
                            vendorPicker(model.reviewService).disabled(isSolo)
                        }
                        if model.draft.host == "agy" && model.draft.agyReviewProvider == "codex" {
                            codexModelPicker("评审模型", selection: $model.draft.agyReviewModel,
                                             options: model.reviewerOptions, custom: $customAgyReview)
                                .disabled(isSolo || !model.draft.agyRelayError.isEmpty)
                            note("思考深度（只读）：\(model.draft.agyReviewEffort.isEmpty ? "CLI 默认" : model.draft.agyReviewEffort)")
                        } else if model.draft.host == "codex" && model.draft.channel == "agy" {
                            field("评审模型 ID") {
                                TextField("留空使用 CLI 默认", text: $model.draft.codexAGYReviewModel).disabled(isSolo)
                            }
                            field("思考深度") {
                                Picker("思考深度", selection: $model.draft.codexAGYReviewEffort) {
                                    ForEach(ModelCatalog.agyReviewEfforts, id: \.self) { effort in
                                        Text(effort.isEmpty ? "CLI 默认" : effort).tag(effort)
                                    }
                                    if !ModelCatalog.agyReviewEfforts.contains(model.draft.codexAGYReviewEffort) {
                                        Text("无效配置：" + model.draft.codexAGYReviewEffort).tag(model.draft.codexAGYReviewEffort)
                                    }
                                }.disabled(isSolo)
                            }
                            if !model.draft.codexAGYReviewError.isEmpty {
                                note(model.draft.codexAGYReviewError)
                            }
                            note("使用现有 AGY CLI 登录。评审要求该 CLI 配置无 MCP 服务器和插件。")
                        } else if model.draft.channel == "codex" {
                            codexModelPicker("评审模型", selection: $model.draft.reviewerModel,
                                             options: model.reviewerOptions, custom: $customReview).disabled(isSolo)
                        } else if model.draft.channel == "qwen" && model.draft.activeAPI == "custom_api" {
                            field("评审模型 ID") {
                                TextField("评审模型 ID", text: $model.draft.qwenModel).disabled(isSolo)
                            }
                        } else {
                            modelPicker("评审模型", selection: $model.draft.reviewModel, options: model.reviewerOptions)
                                .disabled(isSolo || model.draft.missingOfficialReview)
                        }
                        if let official = model.draft.activeOfficialReview {
                            field("评审服务地址（Responses）") {
                                if let baseURL = ReviewService.officialURLs[official.service] {
                                    Text(verbatim: baseURL + "/responses")
                                        .lineLimit(nil)
                                        .fixedSize(horizontal: false, vertical: true)
                                        .textSelection(.enabled)
                                }
                            }
                            if ReviewService.vendors.contains(official.service) {
                                vendorAuthentication(official.service)
                                note("同一厂商的官方评审与实施共用此密钥。")
                            }
                            if official.service == "kimi" {
                                if official.model == "kimi-k3.1-pro" {
                                    note("kimi-k3.1-pro 的官方评审在 2026-11-27 验收中遇到协议阻塞，可改用 kimi-k3。")
                                } else if official.model == "kimi-k3" {
                                    note("Kimi K3 的 Responses 合成方案评审首次失败，复测通过。")
                                }
                            }
                        } else if model.showsReviewAddress {
                            field("评审服务地址（Responses）") {
                                TextField("评审服务地址（Responses）", text: $model.draft.responsesBaseURL, axis: .vertical)
                                    .lineLimit(1...)
                                    .disabled(isSolo)
                            }
                        }
                        if model.reviewUsesQwen && !model.showsReviewAddress && model.draft.responsesBaseURL.isEmpty {
                            note("回退列表含 Qwen，保存需要 Responses 地址。可切换到对应评审服务填写，再切回首选。")
                        }
                        if model.draft.channel == "qwen" || model.draft.activeOfficialReview?.service == "token_plan" {
                            let tokenPlan = model.draft.service == "token_plan"
                            let keyInput = model.draft.activeOfficialReview == nil ? $model.draft.apiKeyInput : $model.draft.implementationKeyInput
                            field(tokenPlan ? "主账号API密钥" : "评审服务API密钥") {
                                SecureField("API密钥", text: keyInput).disabled(isSolo)
                            }
                            if tokenPlan {
                                field("备用账号API密钥") { SecureField("备用账号API密钥", text: $model.draft.backupKeyInput).disabled(isSolo) }
                                Toggle("主账号额度用尽时自动切换", isOn: $model.draft.autoFailover).disabled(isSolo)
                                note("每次新任务优先主账号；明确额度耗尽后当次任务持续使用备用。两个槽与实施共享，关闭开关保留备用密钥；不显示实时余额。")
                            }
                            if model.draft.activeOfficialReview == nil {
                                note("此配置沿用共享 API 服务与凭证。两个协议地址独立保存。")
                            }
                        } else if model.draft.channel == "qoder" {
                            note("使用现有 Qoder CLI 登录；登录状态未检测。仅支持 Codex 主模型。GLM-5.4 需要 qodercli 1.1.77。")
                        }
                        field("评审执行器") {
                            Picker("评审执行器", selection: .constant(model.draft.channel)) {
                                Text(model.reviewExecutorLabel).tag(model.draft.channel)
                            }.disabled(true)
                        }
                        if !(model.draft.host == "codex" && model.draft.channel == "agy") {
                            field("评审模型ID") {
                                Picker("评审模型ID", selection: .constant(reviewModelID)) {
                                    Text(reviewModelID).tag(reviewModelID)
                                }.disabled(true)
                            }
                        }
                        if model.executorMigrationPending { note("保存后 Qwen 评审改用 Responses 地址") }
                        if model.draft.host == "claude" {
                            if model.draft.channel == "codex" && model.claudeFallbacks.contains("qwen") {
                                note("Qwen 评审经 Codex CLI · Responses 执行")
                            }
                        } else {
                            note("Codex 评审失败即停止，不自动回退。")
                        }
                        if model.draft.channel == "qwen" {
                            note(model.selectedCredentialMessage)
                            if model.relativeCredentials && model.draft.activeAPI == model.saved.activeAPI { note("项目相对凭证未检查；业务项目可能优先使用。桌面仅检查 ~/ 或绝对路径凭证。") }
                            note("密钥按服务独立存入 ~/.config/ai-anti/secrets.json 的受限明文文件（0600）。")
                        }
                    }
                    ServiceSettingsGroup("实施服务", summary: SettingsSummary.implementation(model.draft), isExpanded: $implementationExpanded) {
                        Picker("实施服务", selection: implementationService) {
                            if model.draft.host == "agy" {
                                Text("Codex（指定模型）").tag("codex")
                            } else if model.draft.host == "claude" {
                                Text("Claude Code 实施代理").tag("claude-agent")
                                Text("Codex（指定模型）").tag("codex")
                            } else {
                                Text("Codex 原生代理").tag("codex")
                            }
                            Text("千问 Token Plan").tag("token_plan")
                            if model.draft.host == "codex" { Text(ReviewService.title("qoder")).tag("qoder") }
                            Text("API 直连").tag(ReviewService.directGroup)
                            if selectedImplementationService == ReviewService.officialChannel {
                                Text(ReviewService.title(selectedImplementationService)).tag(selectedImplementationService)
                            }
                        }.disabled(!model.draft.implementationEnabled || (model.draft.host == "agy" && !model.draft.agyRelayError.isEmpty))
                    } content: {
                        if ReviewService.vendors.contains(selectedImplementationService) {
                            vendorPicker(implementationVendor).disabled(!model.draft.implementationModelEnabled)
                        }
                        if model.draft.host == "agy" && model.draft.agyImplementationProvider == "codex" {
                            codexModelPicker("实施模型 ID", selection: $model.draft.agyImplementationModel,
                                             options: model.secondaryOptions, custom: $customAgyImplementation)
                                .disabled(!model.draft.implementationModelEnabled)
                                .disabled(!model.draft.agyRelayError.isEmpty)
                            note("思考深度（只读）：\(model.draft.agyImplementationEffort.isEmpty ? "CLI 默认" : model.draft.agyImplementationEffort)")
                        } else if model.draft.host == "agy" {
                            modelPicker("实施模型 ID", selection: $model.draft.agyImplementationSelectedModel, options: model.secondaryOptions)
                                .disabled(!model.draft.implementationModelEnabled)
                        } else if model.draft.host == "claude" && model.draft.claudeImplementationProvider == "codex" {
                            codexModelPicker("实施模型 ID", selection: $model.draft.claudeImplementationModel,
                                             options: model.secondaryOptions, custom: $customClaudeImplementation)
                                .disabled(!model.draft.implementationModelEnabled)
                        } else if model.draft.host == "claude" && (model.draft.claudeImplementationProvider == Draft.qwenTokenPlanChannel
                                    || (model.draft.claudeImplementationProvider == ReviewService.officialChannel && model.draft.claudeOfficialImplementation != nil)) {
                            modelPicker("实施模型 ID", selection: $model.draft.claudeImplementationSelectedModel, options: model.secondaryOptions)
                                .disabled(!model.draft.implementationModelEnabled)
                        } else if model.draft.host == "claude" && model.draft.claudeImplementationProvider == ReviewService.officialChannel {
                            field("实施模型 ID") { Text("未配置") }
                        } else if model.draft.host == "codex" && model.draft.implementationProvider == "codex" {
                            codexModelPicker("实施模型 ID", selection: $model.draft.secondaryModel,
                                             options: model.secondaryOptions, custom: $customCodexImplementation)
                                .disabled(!model.draft.implementationModelEnabled)
                        } else {
                            modelPicker("实施模型 ID",
                                        selection: model.draft.host == "claude" ? .constant("claude-agent") : $model.draft.implementationModel,
                                        options: model.draft.host == "claude" ? [ModelOption(id: "claude-agent", label: "由 Claude Code 实施代理配置")] : model.secondaryOptions)
                                .disabled(!model.draft.implementationModelEnabled)
                        }
                        if selectedImplementationService == "token_plan" {
                            field("实施服务地址") {
                                Text(ReviewService.officialURLs["token_plan"] ?? "").textSelection(.enabled)
                            }
                            field("主账号API密钥") {
                                SecureField("主账号API密钥", text: $model.draft.implementationKeyInput).disabled(isSolo)
                            }
                            field("备用账号API密钥") { SecureField("备用账号API密钥", text: $model.draft.backupKeyInput).disabled(isSolo) }
                            Toggle("主账号额度用尽时自动切换", isOn: $model.draft.autoFailover).disabled(isSolo)
                            note("与" + ReviewService.title("token_plan") + "评审共享双槽。每次新任务主账号优先；明确额度耗尽后当次任务持续使用备用，不显示实时余额。")
                            note("仅确认请求模型。评审检测不验证实施，业务材料外发需当次授权。")
                            if (model.draft.host == "agy" && model.draft.agyImplementationSelectedModel == "deepseek-v4-pro")
                                || (model.draft.host == "claude" && model.draft.claudeImplementationSelectedModel == "deepseek-v4-pro") {
                                note(ReviewService.title("token_plan") + "的 DeepSeek-V4-Pro 在 Codex CLI 正式实施复测中未通过协议校验。实施失败时需保留工作树和日志。")
                            } else if model.draft.host == "codex" && model.draft.tokenPlanImplementationModel == "deepseek-v4-pro" {
                                note("订阅 DeepSeek-V4-Pro 的正式实施复测未通过。此处保留已有配置。")
                            }
                        }
                        if ReviewService.vendors.contains(selectedImplementationService) {
                            let service = selectedImplementationService
                            field("实施服务地址") {
                                Text((ReviewService.officialURLs[service] ?? "") + "/chat/completions").textSelection(.enabled)
                            }
                            vendorAuthentication(service)
                            note("使用 Chat Completions。当次实施需逐项授权外发和写入的文件。")
                        }
                        if model.draft.host == "codex" && model.draft.implementationProvider == "qoder" {
                            note("固定 GLM-5.3；使用已有 Qoder 订阅登录，要求 qodercli 1.1.77。检查配置仅检查版本，不验证登录或实施；评审检测仍走所选评审服务。CLI 报告模型，后端路由未知。工具限制不提供文件或网络硬隔离。")
                        }
                        note("Codex 保留已有实施模型 ID；目录选项不代表每个模型均通过实施验证。")
                    }
                }.modifier(FullWidthFormControls())
                    .frame(width: geometry.size.width - 8, alignment: .leading).padding(4)
              }
            }
            Divider()
            CheckStatusText(status: model.dirty ? "未检测（设置草稿尚未保存）" : model.status).font(.callout).textSelection(.enabled)
            if model.legacySelectionMigrationPending {
                Text("检测到旧版千问订阅写法，保存后迁移为独立的千问 Token Plan 通道")
                    .font(.caption).foregroundStyle(.secondary)
            }
            if model.checking { HStack { ProgressView().controlSize(.small); Text("已用时 \(model.elapsed) 秒"); Button("取消检测", action: model.cancel) } }
            if model.dirty && !model.externalChanges.isEmpty {
                errorNotice("外部程序已修改：\(model.externalChanges.joined(separator: "、"))。当前草稿保存会被拒绝，请先记下改动后点击「重新读取配置」。",
                            icon: "exclamationmark.triangle.fill")
            } else if model.dirty && model.externalReadUnreadable {
                errorNotice("无法读取当前磁盘配置，草稿已保留；请检查配置文件后点击「重新读取配置」。",
                            icon: "exclamationmark.triangle.fill")
            }
            if model.messageIsError {
                errorNotice(model.message, icon: "xmark.octagon.fill")
            } else {
                Text(model.message).font(.caption).foregroundStyle(.secondary).textSelection(.enabled)
            }
            HStack(alignment: .center, spacing: 8) {
                Button("检查配置") { model.check() }.disabled(model.busy || model.dirty || !model.loaded)
                Button("重新读取配置") { if model.dirty { confirmRefresh = true } else { model.refresh() } }.disabled(model.busy)
                    .help("重新从磁盘读取 Claude、Codex 和机制默认配置，不调用模型")
                Button("测试评审模型") { confirmReal = true }
                    .disabled(isSolo || model.busy || model.dirty || !model.loaded || (model.draft.host == "agy" && !model.draft.agyRelayError.isEmpty))
                Button("恢复上次保存") { confirmRestore = true }.disabled(model.busy || !model.canRestore || model.dirty)
                Spacer(minLength: 8)
                Button("取消") { model.discard(); closeCustomEditors() }.disabled(model.busy || !model.dirty)
                Button("保存", action: model.save).buttonStyle(.borderedProminent).tint(.blue)
                    .disabled(model.busy || !model.loaded || !model.canSave || invalidCustomModel)
            }.controlSize(.regular).fixedSize(horizontal: false, vertical: true)
            Text(versionLabel).font(.caption).foregroundStyle(.secondary)
                .frame(maxWidth: .infinity, alignment: .leading)
        }.padding(20).frame(width: 740, height: 760)
        .onChange(of: model.saved) { _ in closeCustomEditors() }
        .onChange(of: model.requiredCLINames) { _ in model.ensureCLIStatus() }
        .disabled(model.busy && !model.checking)
        .sheet(item: $installTarget) { item in
            if let method = CLICatalog.tool(item.id).installMethod(homebrewAvailable: model.homebrewAvailable) {
                CLIInstallSheet(model: model, item: item, method: method)
            }
        }
        .alert("测试会消耗模型额度", isPresented: $confirmReal) {
            Button("开始合成检测") { model.check(real: true) }; Button("取消", role: .cancel) {}
        } message: { Text("仅使用临时合成仓库；不读取业务材料。统一使用评审预算配置（默认总时长 30 分钟、空闲 15 分钟），无自动重试或降级。") }
        .alert("恢复上次保存？", isPresented: $confirmRestore) {
            Button("恢复") { model.restore() }; Button("取消", role: .cancel) {}
        } message: { Text("只在保存后没有外部修改时恢复，备份可能包含敏感配置。") }
        .alert("重新读取配置会放弃未保存草稿", isPresented: $confirmRefresh) {
            Button("放弃并重新读取配置") { model.refresh() }; Button("取消", role: .cancel) {}
        }
    }
}
