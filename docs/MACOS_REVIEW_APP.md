# macOS 菜单栏配置与检测

应用采用菜单栏与小设置窗口，业务评审从 Claude Code、Codex 或 AGY 发起。
它围绕 ai-anti 的评审需求，不是通用模型代理或订阅管理器。主导工具与模型 ID 是两个字段。

## 首期功能

- 三个主模型均支持订阅与官方 API。Claude 和 AGY 也可选 Codex 评审，Claude 和 Codex 另支持自定义 API 评审，Qoder 供 Codex 主模型使用。已有 Codex→Claude 配置仍可读取。
- 主模型默认值、独立 Codex 评审模型、独立实施服务与模型、评审通道、协作默认模式和 Qwen 模型、地址及凭证状态。
- 菜单栏下拉显示当前配置（主模型、评审服务、实施服务、协作模式各一行）、设置与退出，读取或保存出错时另显示一行错误；设置草稿保存/放弃、免费检查、手动真实合成检测、刷新与恢复上次保存。
- 首次启动只读，应用常驻期间每 5 秒在后台检查配置指纹和凭证 stat，签名变化时使旧检测失效。CLI 版本探测由设置窗口触发。配置读取只检查凭证文件状态。
- 检测最多一个，后台运行、有界超时/输出、耗时与取消，退出清理模型进程；原始错误与日志不交给界面。

所有默认配置影响后续启动或调用，当前会话不会切换；项目、命令行、会话设置可能覆盖。
菜单表示“当前选中配置”，不表示识别出正在运行的客户端。主导工具只选择编辑组。
Claude 保留已有回退列表；Codex 主导仍按现有正式流程失败停止。
设置内允许未保存时来回切换主模型，各自保留官方评审和实施选择。Claude 和 Codex 共享原有自定义 API 配置，三个主模型共享订阅双槽、厂商凭证与协作模式。一次保存提交实际修改，失败保留草稿。取消、刷新、恢复和保存成功后重建全部草稿。主模型、评审服务与协作模式只在设置窗口中修改。

没有手工草稿时，后台发现指纹或签名变化会静默重新读取，打开设置也会先读取最新快照，再开放表单编辑。已有手工草稿时，应用会保留草稿并在后台检查。若检测到保存时校验的文件发生变化，操作区会用红字列出对应文件标签。磁盘配置无法读取时也会显示红字提示。重新读取前可先记下草稿修改。

## 配置契约

| 权威文件 | 最小写入 |
|---|---|
| `~/.config/ai-anti/config.json` | `relay.default_mode`、`review.codex_model`、`desktop.primary_host`、已有 review/codex_relay/plugins.qwen 配置 |
| `claude_relay.dual_plan`（同一 `config.json`） | Claude 主模型的下拉选项只修改 `enabled`（缺失时为关闭），首次选择 `enable` 时补齐默认配置。选择 `enable` 时下方显示协作方、模型、深度和综合方摘要；失败处置在配置文件中查看和编辑。 |
| Claude、Codex 评审（同一 `config.json`） | 订阅存 `claude_relay.qwen_token_plan_review` 或 `codex_relay.qwen_token_plan_review`，形状为 `{model}`，通道为 `qwen_token_plan`。API 直连存对应的 `official_review = {service, model}`，通道为 `official_api`。Claude 将所选通道置于 `review.channels` 首位，Codex 写入 `codex_relay.review_channel`。两个选择分别保留。 |
| `claude_relay.implementation`（同一 `config.json`） | 订阅存 `{provider: "qwen_token_plan", model}`，API 直连存 `{provider: "official_api", service, model}`。切回 Claude Code 实施代理只移除实施节。 |
| `agy_relay.dual_plan`（同一 `config.json`） | AGY 主模型下拉只修改 `enabled`，首次启用补齐默认配置并显示只读摘要。默认关闭，协作方固定为 Claude，`model`、`effort` 为 null 时由 CLI 选择，`synthesizer` 默认 `agy`，`on_failure` 默认 `stop`。其余字段在配置文件中编辑。 |
| `agy_relay`（同一 `config.json`） | Codex 评审和实施的模型 ID 分别写入 `review.model` 和 `implementation.model`，保存保留已有的 `provider` 和 `effort`。空评审模型移除 `review.model`，使用 CLI 默认；移除已保存的实施配置须手工编辑配置。 |
| Claude `settings.json` | 只改顶层 `model`，保留 permissions、MCP 等 |
| Codex `config.toml` | 只替换简单顶层单行 model 或在文件开头插入，前后 tomllib 验证其他语义一致 |
| ai-anti `secrets.json` | 旧 API 使用 `model_services.<服务>.value`。官方厂商使用 `qwen.value`、`kimi.value`、`deepseek.value`。保留未知键，文件权限为 0600 |
| ai-anti `desktop/` | 进程间锁、上次保存私有备份；0700目录/0600文件 |

双方案配置无效时，该下拉选项停用并提示对应字段。普通保存保留原配置，恢复按原始字节还原。

旧版 `official_api + service: token_plan` 在设置中提示迁移，直接点击「保存」即可更新。保存前可照常读取和检测旧路由，轮询保持只读。「恢复上次保存」还原迁移前的原始字节。Claude 的旧插件 `qwen` 订阅首选仍显示「已有配置：旧 qwen 通道（订阅）」，手动选择订阅才会切换。独立订阅评审缺少型号时显示「未配置」，可直接补选。官方首档缺少选择时可先选择厂商。

从 `["codex","qwen","same-family"]` 切到官方评审时，顺序变为 `["official_api","codex","qwen","same-family"]`。再切回 Codex 会得到 `["codex","official_api","qwen","same-family"]`，Codex 失败后会先回退到上次的官方服务。首次切换仍是最近一次保存时可用「恢复上次保存」回到原链。后续保存替换备份后，完整恢复原链需手工调整 `review.channels`。

选择 AGY 保存 `desktop.primary_host = "agy"`。主模型 ID 由 AGY 设置管理。
`agy_relay.review` 和 `agy_relay.implementation` 分别保存以下路由。

| 配置 | 评审 | 实施 |
|---|---|---|
| `provider: "codex"` | `model` 可省略，沿用 CLI 默认。可选 `effort` 与 `high_risk_effort`。 | 必须指定 `model`，可选 `effort`。|
| `provider: "qwen_token_plan"` | `model` 取订阅评审目录的 4 个型号，使用 Codex CLI Responses。 | `model` 取订阅实施目录的 5 个型号，与评审共用 Responses 地址和双槽。 |
| `provider: "official_api"` | `service` 和 `model` 取千问、Kimi、DeepSeek 的直连评审目录。 | 厂商实施使用固定 Chat Completions 端点，共 6 个型号。 |

AGY 路由使用 CLI 和桌面共用的校验。AGY 评审、实施及 Claude 实施各保存一个路由，草稿内来回切换时保留两侧选择。配置损坏时显示出错字段，阻止切入 AGY 或写入其接力路由。
其他宿主仍可保存和检测，也可恢复备份原字节。有效 Token Plan 路由保存和恢复时均校验官方
HTTPS Responses 地址。切离 Codex 时将手工思考深度暂存到 `agy_relay.codex_defaults`，切回时
恢复并移除已恢复的字段。界面只读显示原生常规深度，保留手工设置的高风险档。
保存 Claude 的评审模型时也会保留手工设置的 `review.codex_high_risk_effort`。

仅 `agy_relay.dual_plan` 损坏时，应用停用 AGY 双方案下拉并显示出错字段，仍可切入 AGY、保存其他设置或执行 Claude/Codex 宿主的检测。回滚到尚未支持 AGY 双方案的旧版源码前，须从 `~/.config/ai-anti/config.json` 手工删除 `agy_relay.dual_plan` 并保留同级的 `review` 和 `implementation`。切换到 `disable` 后该键仍存在，`last-save.json` 仅保存最近一次修改前的配置。

正常运行遵循 `CODEX_HOME` 与 `CLAUDE_CONFIG_DIR`。`--config-root` 测试根优先覆盖这些路径，
可解析凭证必须在该根内，不允许父目录跳转或意外 symlink。已有普通项目相对项保留，
桌面无项目上下文时跳过并提示未检查，业务项目可能优先使用；不按应用 cwd 解析或读取。已安装 skill symlink 仅用于只读来源发现。
损坏、空 JSON、错误类型、并发冲突或复杂 TOML 不覆盖。空主模型输入保留既有值；空独立评审模型表示CLI默认。
查看设置不读取凭据；“检查配置”才解析已有文件。凭证是已有执行器兼容的受限明文存储，不声称钥匙串。

模式优先级：当次明确用户指令 > 项目根 `.claude/relay-mode.local` > 全局 `relay.default_mode` > `rules`。
坏配置停止；`solo` 独立完成且同时停用交叉评审与独立实施。`auto` 自动判断但保留强制高风险，`rules` 按规模与高风险，
`force` 所有实质任务走流程。Codex 用户级共享入口读取模式并负责分流，需要接力时才加载 codex-relay。
模式权威见 [共享入口](../core/WORKFLOW_ENTRY.md)；入口加载不等于模型完整遵循或接力已验收。

仅接受 `solo`、`auto`、`rules`、`force`；旧值 `required` 无效，不作兼容。

保存先验证全部内容，再在进程间锁内比对四个文件的指纹。保存前初检冲突会列出变化的文件标签（ai-anti 配置、Claude 设置、Codex 配置、凭证文件）并要求重新读取。保存失败以红色图标和可复制的红字显示。初检通过后写入私有备份，再原子写入各目标并回读。
外部编辑器不共享本应用锁，因此不是强跨文件事务；失败回滚仅覆盖仍等于本次输出的文件，
外部有变化则保留并报告部分状态。恢复也验证当前指纹。备份可能含凭证，不自动清理，手工卸载路径见应用 README。

## 检测与证据

设置窗口在「主模型」下方显示当前草稿所需 CLI 的状态。探测包含主模型、评审、实施与启用且有效的双方案规划，`solo` 只探测主模型。旧配置仍由 Claude 执行 Qwen 评审时，保存前也会列出 Claude 并说明保存后改用 Codex。四个 CLI 均可在标准路径、`PATH` 或 `~/.local/bin` 找到。

打开设置、草稿引入未缓存的 CLI 或点击「重新检测」时会按需运行 `--version`，单项限时 3 秒，终止宽限 1 秒。已安装时显示版本号，找到 CLI 但版本读取失败时提供「重新检测」。配置读取失败时，「重新检测」会先重试读取。

CLI 缺失时，「安装…」先展示官方命令和来源，确认后才在系统「终端」执行。Codex 在检测到 Homebrew 时使用 Homebrew，否则使用官方独立安装器。Qoder CLI 提供官方安装说明链接。安装完成后在同一终端按回车启动登录，或输入 `s` 跳过，然后回到设置点击「重新检测」。安装方式与官方链接见 [AIAnti 菜单栏应用](../apps/macos/README.md#设置中的-cli-安装)。

本地检查格式、组合、CLI存在/有界version、已安装入口、凭证是否可解析。它不验证登录、额度、
当前模型可调用或所有CLI版本兼容。真实检测需用户手动确认额度消耗，不读取业务仓库。
AGY 的「检查配置」校验插件链接与七个必需入口文件，包括共享的 `relay_routes.py`。
未指定 `--source-root` 时优先使用 AGY 插件对应的检出。非 `solo` 时按所选路由校验实施配置、
Codex CLI 版本、Token Plan 的官方地址与凭证、直连厂商凭证。启用双方案时额外检查 Claude CLI。
AGY 和 Claude 的清单外版本只提示。`solo` 仅探测 AGY CLI 并检查插件。

「测试评审模型」在隔离合成仓库运行。原生 Codex 支持「CLI 默认」或显式模型，并校验随机读取标记。
Claude 和 AGY 的官方评审走 `review.py diff --relay <claude|agy> --channel official_api`，同时核对两份产物的宿主、服务、请求模型与 `requested_only` 证据。结果展示已核验的服务。合成探针清除继承的 `GIT_*` 环境变量。

Claude「检查配置」按路由验证订阅的官方 HTTPS 端点和主备凭证、官方 API 厂商凭证和所需 CLI 版本。首档为官方评审或实施为官方路由时，`solo` 只探测 Claude CLI，跳过凭证读取。实施的覆盖范围是本地检查。

Qwen 复用正式 `review.py diff --channel qwen`，临时仓库有 HEAD 和小改动，输出在仓库外，
检查 completed、通道/执行器/协议/请求模型；Claude 分支精确匹配实际模型，Codex 分支保留 requested_only，并保留原完整读取和权限门禁。耗时可能最多30分钟，无快速探针或自动降级。
Codex 使用隔离临时合成仓库、提示词文件、DEVNULL、文件日志和输出上限，要求最终turn完成、
无error且返回文件里的随机值。实际模型只有结构化字段才显示，否则未知；请求ID或exit=0不是实际模型证明。
评审可选「订阅（千问 Token Plan）」的 `qwen4-max`、`qwen3.8-max`、`deepseek-v4-pro`、`glm-5.3`，或在「官方 API」下选择千问按量、Kimi、DeepSeek 和相应模型。Kimi `kimi-k3.1-pro` 在 2026-11-27 官方评审验收中遇到协议阻塞，可改用 `kimi-k3`。Claude 和 Codex 将「自定义 API」作为顶层评审项，地址与模型 ID 手填。Codex 评审目录支持 CLI 默认与自定义 ID，目录外配置保留。Codex 主模型的 Qoder 评审可选 Kimi-K3.1-Pro（默认，CLI 1.1.74 / 1.1.77）或 GLM-5.4（CLI 1.1.77）。保存后，正式评审与检测使用该选择。

API 服务显示服务地址和“认证 / API 密钥”，CLI 服务使用现有 CLI 登录，仅 Qoder 显示“登录状态未检测”。AIAnti 设置窗口对两种主模型的 Qwen 评审统一使用 Codex CLI · Responses。Qwen 为首选或回退时，窗口显示「评审服务地址（Responses）」，Claude 主模型选 Codex 评审服务时隐藏该字段。任一主模型的通道含 Qwen 时，保存需要填写 Responses 地址，保存保留通道顺序。两侧生效的执行器均为 `codex` 时，执行器配置不会阻断检测。任一侧生效值为 `claude` 时，保存后才能检测。需要在 CLI 中使用 Anthropic 时，Claude 主模型手动设置 `claude_relay.qwen_executor = "claude"` 并移除旧键，Codex 主模型手动设置 `codex_relay.qwen_executor = "claude"`。新版 AIAnti 保存会将两项都写回 `codex` 并移除旧键。Responses 路径不支持评审已提交的 commit。 所有真实合成检测统一读取用户配置 `review.timeout` / `review.idle_timeout`（默认1800/900秒，上限3600/900秒，先到者终止）。Qwen/Qoder正式入口外围为总时间+60秒，界面3700秒覆盖最大3600+60并支持取消；极慢本地准备仍可能触发外围预算。Qoder保留2MiB输出上限，保留正式 runner 全部门禁和所选模型的实际身份校验。GLM-5.4 收到排队通知时停止检测并保留原始日志，因为队列键尚未验证。

旧键 `plugins.qwen.claude_executor` 仍可读取，新旧键取值冲突时会报配置错误。迁移前先在仓库根目录用新源码运行 `bash apps/macos/build-app.sh <输出目录>`，并替换已安装的 AIAnti。旧版 App 保存时仍会写旧键为 `codex`，如果此时新键为 `claude` 就会冲突。

回滚前先手工把 `claude_relay.qwen_executor` 的值写回 `plugins.qwen.claude_executor` 并删除新键。确知上次 App 保存就是迁移时，也可用「恢复上次保存」。两种方式都须确认磁盘上的旧键等于期望值，再回退代码。若已替换新版 App，用回退后的源码重建并替换。

Claude 主模型选 Codex 评审服务且回退含 Qwen 时，如 Responses 地址为空，可先切到 API 评审服务补填，再切回 Codex 保存。

两个主导工具共享当前 API 服务及其模型、凭证；两种协议地址独立。每个服务独立保留模型、地址、未保存输入及认证动作，切回恢复；同服务换模型不会改密钥。千问新草稿预填官方两种协议地址，自定义留空。取消放弃全部服务与主导工具草稿，保存失败保留草稿，保存仅影响下次调用。菜单显示服务与模型，未完成配置时引导设置，不保存空地址。

认证动作默认为保留；更换后输入非空新密钥，空输入仍保留；清除须显式选择并保存。密钥按服务写入 secrets.json 的 model_services.token_plan.value / model_services.custom_api.value，0600受限明文。清除删除该服务应用管理槽的值、清空其凭证路径并切换为独立键，防止外部旧密钥复活；不删除外部文件，也不删除 legacy tokenplan.value。首次加载只查文件 stat，不读取密钥正文，因此“发现凭证文件”不表示已配置或已登录。动作通过独立 secret_actions 请求传递，不写入公共 values、argv 或日志。

model_services（version=1、active_api、固定 token_plan/custom_api profiles）是 API 配置真源。保存时，plugins.qwen 的五个公开字段 model/base_url/responses_base_url/credential_paths/credential_key 与活动 profile 同步，其他用户字段保留。入口仍为 channel=qwen，profile 不存明文 token。credential_key 仅允许 tokenplan.value、model_services.token_plan.value、model_services.custom_api.value；指定键缺失不回退，只有旧配置缺字段时使用 legacy。旧客户端不懂新槽，请使用配套源码；不承诺新配置兼容旧 runner，新密钥不复制到 legacy。

旧配置首次加载只在内存迁移：所有非空端点必须精确等于已知千问默认地址才归千问，否则（包括空端点、混合地址、尾斜杠）归自定义 API 并保留模型/地址/路径顺序。只有迁移到的一个 profile 继承旧凭证键及路径；另一个没有 legacy 凭证。首次保存才持久化。未知版本、字段错误或 profile/投影冲突拒绝写入。冲突错误只列字段名；修复时备份配置，然后按 model_services.active_api 对应 profile 将 model、base_url、responses_base_url、credential_paths、credential_key 同步到 plugins.qwen，保留其他配置和密钥，再重新读取；不要删除配置或密钥来绕过错误。


检测结果仅内存，记录时间/配置签名与凭证文件stat，变化后作废，重启归未检测。

| 模型 | 历史证据 |
|---|---|
| qwen3.8-max / gpt-6-astra | 已有方案/diff完整流程记录 |
| qwen3.7-max / deepseek-v4-pro | 仅端点实测 |
| Qoder 评审 | Kimi 历史方案/diff 与 Bug 评审证据及 GLM-5.4 合成验收见兼容记录。桌面检测通过合成夹具验证两种路由和证据 |
| 其他新 ID / GLM / Kimi 服务 | 未证实本项目完整流程 |

历史证据不是当前账号可用性或服务端实际路由保证；本应用的合成检测不是业务评审全量验证。

## 构建与边界

[构建及使用](../apps/macos/README.md)：原生 SwiftUI/AppKit，Python3.11标准库，无第三方依赖。
产物为本地 ad-hoc 签名 `.app`，Finder可启动，后台Python/CLI发现不依赖交互shell配置。
不会安装到用户目录、登录自启或自动更新。检测依赖有效 ai-anti 源码及已装CLI。
第三方 ModelPeer、CodexBar、CC Switch 只作模块调查参考，首期不复制其源码，不为复用改变需求。
不做业务评审启动、任务历史、余额订阅看板、通用网关、全面厂商接入；钥匙串迁移及版本兼容清单增强另评估。
离线fake CLI与prepare-only用例覆盖边界，不冒充真实模型实测；GUI与实际账号合成检测由独立验收记录。

设置上方保留主模型、主模型 ID、协作模式及通用说明；下方分别用无背景、无边框的折叠分组呈现评审和实施设置，仅通过箭头提示展开/收起，两组默认展开、独立展开/收起并支持键盘操作。评审组包含评审服务/模型/地址/密钥、执行器、评审模型ID及迁移、回退、凭证说明；实施组包含实施服务、模型、Token Plan 双槽及厂商直连凭证设置。分组标题行与上方共用标签列和输入列，箭头为独立按钮；展开时同一行显示实际服务选择框，不重复显示摘要，收起时右列显示当前草稿的服务与模型摘要，不包含地址或密钥，Claude 主导实施显示自身代理或 Codex 和所选模型 ID，solo 显示停用提示但仍可展开。折叠不保存配置、不重置草稿，标题行保持固定高度，箭头旋转、选择框与摘要交叉淡入淡出、内容高度及透明度统一使用约 0.2 秒 easeInOut 动画并尊重系统减少动态效果设置。外层纵向布局固定全宽，顶部和两组字段共用固定标签宽度与列间距，说明文字对齐输入列；分组内容无额外缩进，展开/收起不影响全局列宽。底部检测、保存等操作在分组外。`values.host_updates` 保留原两组主导工具独立草稿语义和并发保护，服务 profile 与密钥动作同次事务保存。

空主模型保留已有默认值；空 Codex 评审模型使用 CLI 默认（真实检测需明确 ID）。两组主导工具的模型 ID/通道草稿独立。模式合法值 solo、auto、rules、force，旧 required 拒绝；用户当次指令、项目 .claude/relay-mode.local、全局默认、rules 按此顺序优先，solo 停用交叉评审及独立实施。

## 独立实施设置

Claude 主模型默认使用 Claude Code 实施代理，也可选择 Codex（指定模型）。评审 ID 写入 `review.codex_model`，实施 ID 写入 `claude_relay.implementation`，两个选择器均支持自定义 ID。切回 Claude Code 实施代理时删除 `claude_relay.implementation`。本地检查按正式入口的版本钉（当前 Codex CLI 0.169.1）验证关联工作树实施所需的 CLI。
App 暂无思考深度设置，保存时保留手工设置的 `review.codex_effort`，在维持 Codex 实施服务时保存或更换模型也会保留 `claude_relay.implementation.effort`，切离后再换回 Codex 需重设实施深度，本地检查不校验这两个键，App 的真实评审检测也不传思考深度参数。

Codex 主模型的实施服务缺省为 `codex`。`secondary_model` 保留原生模型历史值；
`implementation_provider=token_plan` 使用独立的 `token_plan_implementation_model`，默认 `glm-5.3`。solo 停用独立实施控件。
Token Plan 实施使用固定官方 Responses 地址和订阅评审的双槽密钥。评审和实施模型独立。旧自定义 API
凭证不默认为 Token Plan 凭证。允许保存未填密钥草稿，本地检查对当前启用的实施路径
明确报缺地址/凭证；Claude/solo 不要求 GLM 配置可用。损坏 provider 始终失败。
“测试评审模型”只验证评审，不证明实施可用。实施调用须按 skill 取得材料外发授权、
提供隔离树和冻结材料，调用完成也需主模型独立验收。本轮只离线 fake 验证与构建，
不自动安装、替换或启动 App，不额外调用真实 GLM。

Qoder 实施选择保存为 `implementation_provider=qoder`，固定显示逻辑 glm-5.3（CLI
GLM-5.3），不显示地址/密钥输入，使用已有 Qoder 订阅登录，要求 qodercli 1.1.77。
保留原生 secondary_model，独立于评审服务及 Kimi 模型；不要求 Token Plan URL/密钥。
检查配置只验证 CLI 存在及版本，不发付费模型请求、不验证登录或实施。solo 停用独立
实施。CLI 身份不证明后端路由；工具限制不提供文件/网络硬隔离。

Token Plan 独立实施字段为 `codex_relay.token_plan_implementation_model`，仅允许
`glm-5.3`、`qwen4-max`、`qwen3.8-max`、`deepseek-v4-pro` 和 `deepseek-v4.1-flash`。缺失或 null 默认 GLM，空串、大小写变体、preview 和未知值拒绝，
非当前服务也校验。桌面保存/刷新/恢复保留该选择，旧客户端省略字段时保留既有值。
它不改变评审模型或 native `secondary_model`，仍共享 Token Plan profile 的地址与凭证。
Qwen4 评审和实施请求 high effort；GLM 与既有模型维持 medium。Responses 只记录请求模型，
不证明服务端身份；目录选项和评审测试都不证明实施可用。回滚前先选择 GLM；旧版本固定 GLM。
本次不自动启用新模型，不安装、不改真实用户配置。账号/地域与真实模型工具往返需单独验收。


## Token Plan 双订阅槽位

Token Plan 评审和实施共享主账号、备用账号及“主账号额度用尽时自动切换”开关；自定义 API、原生 Codex、Qoder 不参与。主账号仍使用 `model_services.profiles.token_plan` 的凭证接口（旧配置可继续使用 `tokenplan.value`）；备用独立保存到 `secrets.json` 的 `model_services.token_plan_backup.value`，文件权限 0600，不回传密钥到 UI。公开配置为：

```json
{"token_plan_accounts":{"version":1,"auto_failover":false,"backup":{"credential_paths":[],"credential_key":"model_services.token_plan_backup.value"}}}
```

启用前两个槽必须配置有效且不同的密钥。每次新任务主账号优先；真实 HTTP429 的明确额度耗尽 JSON 才允许同一模型、同一 URL、同一请求字节换备用认证重发一次，当次任务的后续阶段与有限暂态重试持续使用备用。CLI 会话及已完成工具操作不重启，备用耗尽不循环。普通429限流、401/403、500、超时、断流、已开始的 SSE、账户绑定的 `previous_response_id` / `conversation` 均不跨账号重放。SSE 内错误暂不切换。

启用时只在本次运行内启动有本地认证的 loopback 转发器，真实密钥只保留于父进程内存；上游要求 HTTPS 并验证证书，保留代理及证书环境。CLI 到 localhost 绕过代理。请求及成功响应各上限8MiB，错误 JSON 上限64KiB，最多4个连接；不支持压缩请求与未知传输编码。超限明确失败，不扩大上下文或另起进程。关闭开关保留备用密钥；回滚旧版前先关闭开关，旧版不提供自动切换。manifest/status 的账号槽与切换原因只是此次运行证据，不是实时余额。prepare-only仅验证公开配置，不读取密钥或联网。


## Codex 官方服务

Codex 使用 AGY 评审时，保存 `codex_relay.review_channel=agy`，模型和强度独立保存在
`codex_relay.agy_review_model` 与 `codex_relay.agy_review_effort`。留空恢复 CLI 默认，切换
通道保留偏好。检测经正式入口使用合成材料，并验证阶段、路由、请求参数与模型证据。
CLI 没有报告模型时，实际身份未知。该通道沿用 AGY CLI 登录，要求没有配置 MCP 服务器
或安装插件。它与 AGY 主模型设置互相独立。回滚前先切回原评审通道。

官方评审选择使用 `codex_relay.review_channel=official_api` 和 `official_review={service,model}`。
订阅与三个官方厂商的 Responses 选项使用固定端点。旧 `qwen` 通道仍读取原有公开配置。
选用厂商直连实施时，`implementation_provider=custom_api` 与 `direct_implementation={service,model}` 搭配生效。
两组设置可独立选择服务和模型，并分别编辑各自所选厂商的密钥。每家厂商的官方评审和 Chat Completions 实施共用一个厂商槽。
正式实施前为该次任务提供明确授权的文件清单。模型清单与历史验证见 [模型路由验证](MODEL_ROUTE_VALIDATION.zh-CN.md)。
