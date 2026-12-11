# CLI 版本兼容性

## 当前支持摘要

机器可读版本集合为根 `compat.json`（schema 1），路径级证据以本文为准。
`install.sh --status` 打印实际版本与清单归属；“在实测清单内”不证明全部路径或安装健康。
正式评审把 CLI 版本记入 manifest；清单外警告本身不阻断，但执行器另有能力与协议门禁，
未列版本并不保证可运行。Codex 主导的 Qwen Responses 只读评审与 Token Plan 独立实施均精确准入
Codex CLI 0.160.0 / 0.163.0 / 0.169.1 / 0.170.0 / 0.175.0。Claude 或 AGY 主导的原生 Codex
独立实施冷启动及续接精确准入 0.169.1 / 0.170.0 / 0.175.0。以上执行器在请求模型前拒绝未准入的版本。

| 组件 / 路径 | 版本或前提 | 已验程度与边界 |
|-------------|------------|----------------|
| 基础脚本 / 安装器 | Python 3.9+；macOS 已测 | 标准库脚本；其他操作系统未验证 |
| 可选 macOS 菜单栏 | macOS 13+、Swift 6.1、Python 3.11+ | 本地 ad-hoc 构建；不是公证分发 |
| Claude 主导 → Codex CLI 评审 | Codex 0.156.0 | 历史 `/codex-review` 方案评审证据；不外推新版本全路径 |
| Codex 主导 → Claude reviewer | Claude 2.1.258 / 2.1.280 | 2.1.258 plan 两阶段与 diff；2.1.280 diff，既有内置插件白名单门禁 |
| Qwen 经 Claude CLI | Claude 2.1.280 | 正式 plan / scoped diff，含编号 MCP 正式增量；只支持记录中的模型与材料范围 |
| Qwen Responses 经 Codex | Codex 0.160.0 | 正式 plan 与历史 scoped diff；`actual_model=null`、`model_evidence=requested_only` |
| Qwen Responses 经 Codex | Codex 0.163.0 | 2026-10-20 合成 plan 两阶段；未验证新版业务 diff 或用户级入口全流程，模型证据仍为 requested_only |
| Codex 主导 → Token Plan 独立实施 | Codex 0.169.1 | `glm-5.3`、`qwen4-max` 各完成隔离工作树写入，主模型各独立复跑 5 项断言；`model_evidence=requested_only` |
| Codex → Qoder | Kimi-K3.1-Pro（CLI 1.1.74 / 1.1.77）、GLM-5.4（CLI 1.1.77） | Kimi 完成 Bug 评审双阶段。GLM 完成 high 合成 diff，max 双阶段原始日志通过回放。GLM 队列尚未实测 |
| Claude 主导 → AGY 双方案规划 | AGY CLI 1.5.13 / 1.5.14 | 1.5.13：本机 `--mode plan --sandbox --output-format stream-json` 探针、生产 `agy_plan.py` 的真实 `draft`/`synthesize` 探针均已完成，并有离线全路径单测。1.5.14：经隔离规划工作树的真实 `draft`/`synthesize` 各一次（见下文「2026-11-21 隔离工作树规划」）。`model_evidence=requested_only` |
| AGY 主导 → Codex → AGY | AGY CLI 1.5.13（1.5.14 未验证），Codex CLI 0.169.1 | 插件静态校验、隔离 `HOME` 发现、合成只读 `codex_review.py plan` 与 `codex_implement.py --relay agy` 真实探针均通过；AGY 新交互会话端到端遵循闭环待用户授权安装后验证。`model_evidence=requested_only` |
| Codex 用户级入口 / 共享方法 | Codex 0.160.0 | 有限跨项目发现、隔离接力与方法样本；不是任意任务遵循保证 |
| Claude 普通登录主导完整链路 | 待补验 | 历史 Login expired；Qwen bare 鉴权不能代替普通登录验收 |
| DeepSeek | 历史端点 / 离线能力 | 不代表当前配置、桌面外部调用或完整接力通过 |
| Qwen Responses 经 Codex | Codex 0.175.0 | 手动选择 Token Plan 评审路由，四个请求模型各完成一次合成材料只读评审阶段 |
| Codex 主导 → Token Plan 独立实施 | Codex 0.175.0 | 手动选择实施通道及请求模型，五个请求模型的合成文件写入均经比对，既有实跑日志通过协议回放 |
| Claude / AGY 主导 → Codex | Codex 0.175.0 | Claude 原生实施冷启动及同版本续接、AGY 原生只读方案评审有合成实跑证据，AGY 原生实施冷启动及同版本续接有离线覆盖 |

安装健康、模型遵循与完整接力是三类证据。完整接力还依赖所选路径的独立实施能力、
所需模型配置及可观察的运行证据。
主模型和实施者的 runtime metadata 只支持该宿主运行身份；供应方内部模型路由是另一边界，
不能从 requested model 推断 actual model。历史模型 ID 不保证任意用户有权使用。

升级后先取得对应路径真实冒烟与失败门禁证据，再登记版本；失败时不要放松门禁。
Claude 也有 capability / 协议门禁，但并非 Responses 执行器的精确版本 pin。
历史 `claude -p` 非 Claude 模型直传曾受客户端注册表阻挡；插件使用档位别名及默认映射。
详细条件与失败记录见下文，维护待办见 [FEATURE_TODOS.md](FEATURE_TODOS.md)。

## 历史验收记录

以下为当时记录，旧清单、默认值与“本轮未扩大清单”等表述不是当前配置；
失败与补验边界原样保留，不因本次登记追溯改写。

## 实测过的评审模型

| 评审模型 | 接入方式 | 实测程度 |
|----------|----------|----------|
| `gpt-6-astra` | 内置 `codex` 通道（Codex CLI 默认模型） | 方案评审与增量评审完整跑通 |
| `claude-opus-5`、`claude-opus-5-5`、`claude-fable-5-1` | Codex → Claude 路径的 `$claude-review` | 方案（两阶段）与增量评审完整跑通 |
| `qwen3.8-max` | `qwen` 插件（anthropic 兼容端点） | 方案评审与增量评审完整跑通，单次通常要 10 分钟以上 |
| `qwen3.7-max`、`deepseek-v4-pro` | `qwen` 插件（同一端点） | 仅验证端点可调用，尚未做完整评审 |

模型更新后按「升级 CLI 之后」同样的做法：先跑真实冒烟，通过后再追加到本表并写明实测程度；
只做过端点连通性检查的，不能写成「完整跑通」。

## 已知不兼容

- **Claude Code 2.1.280 的内置插件**：`--safe-mode` 下 init 事件仍上报 `agents-md@builtin`、
  `telemetry@builtin`，旧门禁要求插件列表为空，于是在该版本上一律失败。当时补充了这两项
  名字、路径、来源的精确准入；当前四项逻辑插件及旧新别名范围见文末 2026-11-16 补充。
  此范围以外新增或改名的插件仍会 fail closed，需要人工判断后再放行。
- **`claude -p` 的模型直传**（2026-08-18 实测）：用 `ANTHROPIC_MODEL` 直传非 Claude 模型名会被
  CLI 客户端侧的模型注册表拦下，插件通道必须走「档位别名 + 档位默认模型映射」，见
  `plugins/qwen/commands/qwen-review.md`。

## Codex → Qwen 新入口验收

2026-10-10 临时探针与自举方案评审使用 Claude CLI 2.1.280、sonnet 别名及
三个默认模型映射调用 `qwen3.8-max`，两阶段只读材料门禁已验证；这不是正式
新入口验收。主模型随后独立验证正式 `review.py --channel qwen`：临时 Git 小仓库
的 plan 两阶段及 scoped diff 均 `completed`，CLI 2.1.280、init 上报 `qwen3.8-max`，
默认每阶段 timeout 1800 秒。完整材料读取、权限及指纹门禁通过，plan 命中预置
除零异常，diff 命中删除除零检查的回归。plan 调用后仅增补 completed status
的 actual_model/limits 两个留证字段，diff 与最终离线检查使用增补后的代码。
这不覆盖大材料全量评审、真实业务数据或端点内部路由。
离线 fixture 只证明协议与失败路径。实测每次调用有一行已知模型提示；新入口
允许重复但每行 payload 必须精确匹配，保留原始合流日志及 transport warning。

## 2026-10-12 Qwen 编号 MCP 合成探针边界

CLI 2.1.280 的真实合成单编号探针使用 `--bare --restricted --tools ''`、
`--allowedTools mcp__materials__read_material`、dontAsk 和严格单 MCP 配置。
init 精确上报唯一编号工具、materials connected/source dynamic、空 skills/slash
commands、既有两项 builtin plugins，实际模型 `qwen3.8-max`。工具返回单个
text，message.content 与顶层 tool_use_result 均为 text 数组；API_KEY 认证成功，
结果 OK，原始日志保留完整 unrecognized_model 提示。

该探针只验证合成 MCP 形态与认证，未证明本轮新服务器、正式 review.py 编号
入口或此前 20 文件真实增量已完成。新实现的离线 stdio/篡改测试亦不证明模型
调用成功；正式 live 结果由独立主模型验收后追加。旧入口的 2026-10-10 completed
记录属于此前路径协议，不转算本轮编号协议验收。

## 2026-10-12 Qwen 编号 MCP 正式增量验收

修正后的正式 `review.py` 重新评审此前未完成的 20 文件增量，CLI 2.1.280、
实际模型 `qwen3.8-max`，状态 `completed`。59/59 冻结块通过读取及内容校验，
工具错误为零，无路径纠错；使用缺省 8 MiB 日志上限，原始日志完整保留。
此结果不外推到任意规模或其他 CLI 版本，也不代表范围外执行器源码已获增量评审。

此前两个正式合成调用失败记录原样保留：第一轮暴露 tools/call 附加对象
`_meta`，服务器现仅忽略该传输元数据；第二轮暴露空文本在 message.content
中被 CLI 改成固定无输出提示。仅当冻结材料为空且顶层结果精确为空 text 数组
时接受该提示，非空材料仍逐字校验。诊断回放不改写旧失败状态；上述全新调用
才是修正后完成证据。独立适配器测试 73 项、桌面契约测试 8 项通过；stdio
探针覆盖编号、篡改、符号链接与进程 EOF。

## 用户级入口验证边界

安装器生命周期在隔离用户目录验证。2026-10-12 真实安装后，Codex CLI 0.160.0
在空目录中新建 `--ephemeral --sandbox read-only` 会话，退出码为 0。提示词未提供
源码路径；结构化 `command_execution` 记录证明会话主动读取实际主仓库的
`adapters/codex/AGENTS.global.md` 和 `core/WORKFLOW_ENTRY.md`，并选择性读取
`relay.default_mode=rules`，最终正确复述普通小任务与重大任务的分流。

该冒烟仅证明本次入口发现与读取，不证明规则完整遵循（本次未执行 Git 根定位命令），
也不证明跨项目完整接力。Claude Code 本轮只有安装状态与离线回归证据，未做新会话
行为冒烟。本记录不扩大 `compat.json` 既有兼容版本清单。原始证据由本次主模型验收
保存于本机 `ai-anti-entry-evidence-20261012` 的 `smoke.jsonl`、提示词、结果与状态记录。

## 共享方法有限行为验证

2026-10-12 独立原生代理直接读取候选共享方法，在两个互不依赖的本地合成示例中
完成前向验证，未提供标准答案。A 分组核对八条 CSV 记录（A 三次超时、一次成功，
B 四次成功），用同进程、同出口对照排除「持续全面断网」的强解释；保留瞬时故障、
目标相关路径及服务端等未定解释，明确未执行网络探针、根因未证实。

B 给公共运费接口新增 5000 边界测试：原实现该项以 `AssertionError: 500 != 0`
失败，其余两项通过；最小修复后相同三项全过。主模型在独立目录对原版与候选
运行同一份新测试，分别退出 1 和 0，确认原缺陷红灯与候选绿灯及一致的测试指纹。
证据由本次验收保存于本机 `ai-anti-methods-evidence-20261012` 的
`forward-results/REPORT.md` 与 `primary-forward/verified.json`、原版及候选日志。

这些是直接提供候选规则的原生代理样本，仅支持所测案例；未验证自动发现全过程、
Claude Code 新会话行为或跨项目完整接力。离线链接与技能结构检查不证明模型遵循，
本记录不扩大 `compat.json` 版本清单，也不代表所有候选检查已完成。

## 安装体检验证边界

主模型在候选导出树独立运行：73 项适配测试、8 项用户入口测试通过；
修复坏 settings JSON 的旧提示文案回归后，14 项旧安装用例与 8 项新体检测试通过。
既有 3 处 hygiene 命中保留，不将全量导出说成全部通过。

落回 main 后，真实 plain status 与临时空项目 `--project` 报告完成：用户级入口、
hook 与托管链接正常，Codex 0.160.0 仅有不在既有实测版本清单中的警告。
只读证据核对相关用户配置与链接指纹未变，空项目未写入；Git 不可用和超时
探针如实报告未验证，并通过 source、用户目录和项目三根无写检查。
原始证据由本次主模型验收保存于本机 `ai-anti-health-evidence-20261012` 的
最终安装/体检日志、真实状态记录及 `real-readonly.json`。

这是只读安装与临时项目诊断验收，不证明模型遵循、通道联网或第4步跨业务项目
完整接力已验证，不扩大 `compat.json` 版本清单。plain status 不解析用户默认参数，
插件仅查链接，不查凭证和通道可调用性。

## 跨项目 Codex 侧验收（2026-10-12）

成熟业务仓库、早期产品仓库和空目录各启动一次 Codex CLI 0.160.0 只读新会话，
提示词没有提供基础设施源路径。三次均退出 0，实际模型 metadata 为 gpt-6-astra；
工具返回证明实际读取用户入口、共享入口及 DEBUGGING/TESTING 全文。空目录没有
复制项目入口，正确报告尚无 Git 基线。部分失败命令的完整返回仅在底层会话记录中
可见，核对时合并 CLI 事件与底层工具返回，不能仅采信最终文字声明。

三个上下文另在隔离临时 Git 副本运行受主模型编排的完整接力样本：Qwen 正式 plan
两阶段均 completed，实际模型 qwen3.8-max；原生独立实施者显式选择 gpt-6.1-sol
并核对运行 metadata，实际读取共享方法后修复同一类合成计数缺陷。主模型分别用
相同测试验证原版 AssertionError 红灯与候选绿灯，并核对两文件范围后落入临时
main。真实项目不写入，既有未提交上下文按原字节保留；不涉及产品功能或业务 CI。

这证明本轮的入口发现与隔离接力样本，不保证任意任务均能无人引导遵循规则。
CLI 入口冒烟与原生宿主接力分别留证，不据此扩大 compat.json 的全路径兼容声明。
旧项目仍发现 required 默认值、机制权威和部署边界描述漂移，已登记维护待办。
本机完整证据位于 ai-anti-cross-project-20261012：REPORT.md、discovery-runtime.json、
各样本 review/report.md、adjudication.md、primary/verified.json 及实现与测试日志。

Claude 正常会话返回 Login expired，仅 hook 播报成功。用户明确裁决先完成 Codex
侧、Claude 留待补验；Qwen bare 鉴权成功不代表 Claude 正常登录或主导接力通过。
补验时机及关闭判据见 [维护待办](FEATURE_TODOS.md)。

## 2026-10-15 Qwen Responses / Codex 执行器边界

新增显式 `--channel qwen --qwen-executor codex --responses-base-url URL` 路径，
默认仍为 Claude CLI。Codex 配置语义固定在 0.160.0，未知版本预检停止；
版本警告查询 `tested.codex`，本轮不扩大 compat.json 清单。指定端点为
`https://token-plan.maas.qianwenaiapi.com/compatible-mode/v1`。

最小真实探针证明该端点能经 Responses 完成文本与编号材料调用；不等于
正式入口的 plan/diff 验收。离线 fixture 只验证协议与失败路径。正式 live
结果须由独立主模型追加，不在实施阶段宣称完成。Codex JSONL 无实际模型
身份，记录 `actual_model=null`、`model_evidence=requested_only`，不可借 requested
值证明服务端模型路由。官方 Model Studio Codex 文档提供 qwen3.8-max catalog
结构，执行器采用文本评审能力与显式输出预算；其他模型不伪造 catalog。

只读子进程不是父 Python 的 OS 隔离。关闭能力与宿主技能发现后仍可能有
全局 AGENTS、系统技能目录、request_user_input 和通用 MCP resource 工具；
协议拒绝所有非材料工具
执行，不能宣称空上下文或只可见一个工具。12KiB 中文传输边界需要本地真实
Responses 后续请求捕获；JSONL 内容匹配本身不能证明未被上下文截断。

本地真实请求发现 `user_instructions` 配置键在 0.160.0 被忽略并产生 error
事件，故不使用该键，也不宣称清除用户指令。仅通过专用设置关闭已知实验
功能提醒；未知配置/运行 error 仍失败，不将所有 error 降为普通日志。

初始候选沿用官方 catalog 的 default xhigh，实际本地请求也为 xhigh；旧
Claude runner 显式 medium，故这属于意外预算提升。现显式设置
`model_reasoning_effort=medium`，保留 catalog 默认元数据。独立本地捕获
已确认两次真实 HTTP 请求均为 medium、12288 字节中文材料完整。此证据
不证明线上静默由 xhigh 导致，也不证明线上时延已修复。

该轮用户明确允许更长等待后，显式 idle 上限从600秒扩大到900秒；当时默认仍为
300秒，单阶段 total 上限仍3600秒。本轮复验使用
`--idle-timeout 900 --timeout 1800`，这只是等待预算调整，不证明线上问题解决。

主模型独立验收结果：最终 medium 候选的正式两阶段 plan 完成，inventory
8块/38.99秒、review 10块/83.16秒，并识别故意放入的需求冲突；本次12文件
真实 diff 完成，33块/531.15秒，33次读取全部匹配、零恢复、单条最终报告。
两项均使用上述指定域名及900/1800秒预算。81项适配测试通过；此前同一
配置/回执改动的37项桌面后端与8项桌面契约测试通过。真实本地 Responses
捕获确认最终候选发送 medium，并完整传递12288字节中文材料。

此前 xhigh 候选的300秒及600秒实测均未完成，超时清理报宿主权限错误；
普通 Python 子进程也能复现该清理错误，检查未发现残留进程。成功样本
不消除这个宿主边界，也不能单独证明时延变化由 medium 引起。本轮真实
diff仍出现超过300秒无输出，当时默认300秒不保证适用大增量；显式900秒预算
仅证明本次完成，不是稳定性保证。原始失败、成功日志及逐项裁决保留在
本次外部运行记录中。仍不声称实际服务端模型身份或全局上下文完全隔离。

### 2026-10-16 空闲超时默认值调整

评审脚本所有通道和执行器的 idle 默认值统一为900秒，显式传参仍优先，上限仍为900秒。
Qwen 每阶段总时间默认1800秒，Claude 仍600秒；总时间上限仍3600秒。
这是基于上述长静默实测及用户要求的默认预算调整，不新增线上稳定性证据；历史实测预算保持原记录。

## 2026-10-16 支持与安全说明登记

本轮将 Codex 0.160.0 加入通用版本集合，保留 0.156.0 和 Claude 既有版本。
依据为上述用户级入口、跨项目有限样本及 Responses 正式验收记录，另已核对共享复盘
正式 plan 的 completed / CLI 0.160.0 / requested_only 留证；本轮没有新增付费模型探针。
通用评审清单外警告与安装 status 清单归属因此变化；严格 Responses 版本门禁保持不变。
安全数据流、凭证与本地证据保留边界见 [SECURITY.md](../SECURITY.md)。

## 2026-10-17 新用户隔离安装验收

从已提交源码复制到含空格路径，以空白用户目录隔离 HOME、CODEX_HOME、CLAUDE_CONFIG_DIR，
按 README 顺序运行默认安装、Codex 入口、Qwen 插件与 hook 安装、普通重装、status 和卸载。
托管入口与链接正确；重装仅刷新 manifest 时间戳，其他内容和所有权语义不变。
安装器未创建 ai-anti 用户配置；另将 config.example.json 复制到隔离用户目录后，
空项目诊断正确报告 rules、缺少 Git 基线和项目入口，未写项目或修改用户配置。
卸载移除本工具入口、链接、hook 和 manifest，保留用户配置；重复卸载成功。

CLI 版本与登录失败使用离线替身：未安装 CLI 时有提示；替身返回登录过期时正式评审
为 failed / completed=false，原始日志保留登录提示，但状态摘要为结构化输出格式错误。
此提示体验缺口已登记。Qwen 采用无效测试域名、测试模型名和不存在的凭证文件，
正式入口在启动 CLI 前明确报告 credential unavailable，未调用模型。
源码副本指纹保持不变。本轮不访问真实账号、密钥或网络，不证明真实登录失败格式、
模型可调用性或完整接力；安装“全部正常”仍不等于登录、凭证和通道可用。


## 2026-10-20 Codex 0.163.0 兼容登记

精确准入集合新增 0.163.0，保留 0.160.0；不按范围或仅凭参数存在放行未知版本。
现有历史 plan / scoped diff、用户级入口与共享方法的 0.160.0 证据保持原版本归属。
0.163.0 已有参数检查、本地请求形状检查和真实单份合成材料读取探针；离线测试覆盖
两版本准入及未知版本拒绝。这些有限证据不证明任意任务或用户级入口完整链路通过。
独立主模型使用候选执行器完成正式合成 plan 两阶段验收：status completed，CLI 0.163.0，
inventory/review 分别34.70秒/89.63秒，完整读取4/6份必读材料，零恢复。验收启动时
清单尚未登记新版，因此留有不在实测清单的非阻塞警告；精确准入与协议门禁已通过，
随后完成版本登记。未验证新版真实业务 scoped diff 或用户级入口全流程。
`actual_model=null` / `model_evidence=requested_only` 边界保持，不能证明端点内部实际模型。

### Codex 版本预检 PATH 警告（2026-10-21）

本机受限环境真实 `--version` 已复现：精确 PATH alias 权限警告伴随 0.163.0，
原预检因整段文本比较而误拒。现在仅版本预检允许该精确警告至多一次及唯一完整
版本行，支持集合不变；保留原日志、SHA-256 和结构化 warnings。离线完整入口覆盖
两种顺序、证据传播及未知噪声、重复、非零退出拒绝。另一个无模型 exec 启动探针
非零失败于 in-process app-server 权限；预检通过不代表该环境 exec 可用。远端原始
日志、其他 errno 及成功 exec 启动噪声尚待取证，正式 JSONL 校验未放宽。

主模型在同一受限环境独立复验候选 capability 已通过：识别为 0.163.0，保留一条
告警，原始版本日志与误拒基线字节完全相同且 SHA-256 一致；未调用模型。

## 2026-10-21 Qoder Kimi-K3 通道硬化

新增显式 `review.py --channel qoder --model kimi-k3`，仅准入本机验证的
qodercli 1.1.74；CLI 标识 `kmodel_latest`，init 与 assistant 必须报告
`Kimi-K3`。这是 CLI 报告证据，不证明服务端内部路由；不支持其他模型/档位、
桌面模型选择或自动回退，不修改用户默认配置。独立于 Claude/Codex 的兼容键为
`tested.qoder`，本次候选正式真实验收通过后登记 1.1.74。

此前临时 inventory/plan/diff 调用证明字符串 message 与顶层文本块可逐字
校验，但带有 skills/hook 的旧日志不满足候选初始化门禁。后续隔离探针已确认
`skills=[]`、`plugins=[]` 且无 hook；正式候选仍逐阶段验证唯一 connected
materials 工具、dontAsk 与模型身份。原生 slash_commands/agents 名称仍可见，
写入阶段元数据；不声称完全空上下文或操作系统隔离。空材料只接受实测固定
completed-with-no-output message 包装，顶层仍必须是空字符串文本块。

macOS 上独立对照确认 TERM 后尚未回收的退出 leader 会令 group KILL 返回
EPERM；首次 TERM 前及 grace 后 poll 回收可消除此误报。若 leader 恰在
poll 与信号之间退出，仅在新 poll 确实回收它后重试同一信号。修复仍对原进程组发送 KILL，避免
忽略 TERM 的子孙进程泄漏；真实 EPERM 仍失败。离线测试覆盖父进程退出而
grandchild 忽略 TERM，以及总超时、idle、输出上限的原失败原因保留。

主模型独立使用候选正式入口完成合成 plan 两阶段与 scoped diff，均为
completed：inventory / plan review / diff 分别完整读取 5 / 7 / 10 块，
55.09 / 88.05 / 101.07 秒，日志 22203 / 38551 / 57059 字节，
credits 2.715255756 / 4.346137296 / 5.057092842，合计 12.118485894。
三个阶段 skills/plugins 均为空、无 hook、仅材料工具，零恢复；原始日志、
哈希、命令/agent 可见项及报告保留在本次外部验收记录。运行时版本尚未登记，
因此保留一条预期的兼容清单不可用警告，登记后纯兼容检查已通过，无需再次付费调用。
该有限合成样本不证明所有真实业务、未来版本或完整用户级接力可用。

## Problem review entry (2026-10-23)

The explicit `problem_review.py` entry reuses existing channel capability and protocol
gates without changing their admitted CLI versions. Offline fixtures cover fresh
independent/review stages for Claude, Qwen through Claude, Qwen through Codex
Responses, and Qoder. These fixtures establish local orchestration and protocol
behavior only; they are not live channel acceptance. Python 3.11 candidate testing
is recorded in the implementation handoff; the 25 new behavior tests also passed
on Python 3.9.6. The main model independently verified a real synthetic website
problem-review run with Qoder CLI 1.1.74 / Kimi-K3: completed, zero warnings, and
complete reads of all 3 independent-stage blocks and 5 review-stage blocks.
The independent stage took 94.422 seconds (30,236 log bytes, 3.847712376 credits);
the review stage took 57.826 seconds (40,125 log bytes, 3.218680926 credits).
Both stages recorded zero read recoveries. Candidate fingerprints remained unchanged
during acceptance; output hashes and the status/manifest seal were checked.

The result was partially_supported with five findings: the proposed database cause
lacked support, serial upstream calls fit the visible evidence better, and one
sample was insufficient to establish root cause. This establishes a bounded real
protocol run, not production diagnosis or repair. CLI identity does not prove
backend routing. Live problem-review behavior on the other channels remains
unverified; existing plan/diff live evidence does not establish it.


### Public entry rename (2026-10-23)

The public `problem-review` name and `problem_review.py` entry above were renamed
to `bug-review` and `bug_review.py`; shared and user documentation now use
`core/BUG_REVIEW.md` and `docs/BUG_REVIEW.md`. The recorded live Qoder run happened
under the original name. This rename does not claim a second live model run.
Internal `problem_*` modules, `mode=problem`, schema and stage markers are unchanged,
so existing bundle and round-lineage protocols remain in place. Re-run the installer
to migrate owned old links; user replacements remain outside installer ownership.


## 2026-12-11 Qoder GLM-5.4 评审

Qoder 评审按显式 `--model`、`codex_relay.qoder_review_model`、原 Kimi 默认值依次选择。
`glm-5.4`（兼容 `glm5.4`）映射到 CLI 参数 `GLM-5.4`，仅准入 1.1.77。
每阶段初始化与非合成助手必须报告精确的 `GLM-5.4`。原 Kimi 请求和版本兼容范围沿用。

- 候选正式入口从保存的配置选择 GLM-5.4，qodercli 1.1.77 请求 high，合成 diff 完成 5/5 必读块，未出现排队通知。
- 同版 CLI 先前用显式 GLM-5.4 请求 max，合成方案的独立清单和评审阶段分别完成 6/6、8/8 必读块。候选协议解析器回放这两份原始日志通过。
- GLM 队列标识仍未验证。离线测试覆盖收到排队通知后终止运行并保留原日志。已有的 Kimi 队列证据见下文。

## 2026-10-26 Qoder 1.1.77 / Kimi-K3.1-Pro 兼容验收

启动预检与 init 共用显式准入集合 1.1.74 / 1.1.77，其他版本继续拒绝。
规范 alias 为 `kimi-k3.1-pro`；`kimi-k3`、`kmodel_latest` 保留输入兼容，
三者均请求服务端滚动路由 `kmodel_latest`，init 与每条 assistant 必须精确报告
`Kimi-K3.1-Pro`，旧 `Kimi-K3` 不再满足当前门禁。CLI 版本固定与服务端模型
漂移互相独立；这些身份是 CLI 报告，不证明供应方内部路由。此前旧模型实测记录
保留原始身份，不追溯改写。1.1.74 的新身份方案评审使用任务临时精确模型适配
工具副本完成，原始日志与工具边界独立留证。

主模型在冻结正式候选上完成 CLI 1.1.77 的真实 `bug_review.py` 双阶段验收：
`status=completed`，规范请求 alias、实际模型 `Kimi-K3.1-Pro`，independent / review
分别完整校验 9 / 11 块材料，耗时 142.508 / 213.535 秒。每阶段总预算 1200 秒、
idle 900 秒、输出上限 2 MiB；零读取恢复、零 transport warning，既有工具、
skills/plugins/hooks、原文副本与终止序列门禁均通过。运行器与输入 bundle 哈希
前后不变，status/manifest seal 已核对。原始证据保留于本机
`qoder-177-compat-20261026/live-bug-review` 和 `live-acceptance.json`。

调用时兼容表尚未登记新版，因此原 status 保留一条“不在 tested list”的预期警告；
本次真实成功后才追加 `tested.qoder=1.1.77`，不改写成功或此前失败日志。
主模型独立运行适配器 134、App backend 61、root 45、安装 shell 14 项及
最终 66 条相对链接检查、Swift AppModelChecks，均通过；实施自测另完成 release App
构建，产物只在临时目录，未安装或启动用户 App。
1.1.77 的 plan/diff 仅离线覆盖；本次不证明桌面真实合成检测、所有业务根因、
任意规模材料或未来版本可用。复核完成也不等于问题根因已确诊。


## 2026-10-26 Qoder 排队通知兼容边界

CLI 1.1.77 的 `system/model_queue_status` 在合法 init 后、终止结果前可重复出现，
仅接纳已观测的精确字段集合、`queued` / `ready`、`kmodel_latest`、`p0`、
`service_available: true`，以及非负整数计数/时间和绑定 init 的非空 session。
通知只提供传输信息，不计为材料读取或完成结果，也不改变超时、重试或降级行为。
1.1.74 带队列通知、未知字段/状态、错误模型/session、错误与权限载荷继续失败。

隔离回归覆盖 plan/diff 和 bug-review 两阶段的有通知及既有无通知路径；
原始失败流保留全部 5 条通知后可通过协议重放并完成 9 个材料块审计。
重放只验证传输校验，不把此前失败执行改成 completed，也不代表业务归因已确认。
精确字段与服务状态的未来兼容边界登记于 [FEATURE_TODOS.md](FEATURE_TODOS.md)。


主模型在冻结 runner 上用原 Bug bundle 的新输出目录完成一次真实 `bug_review.py`
双阶段验收：CLI 1.1.77，实际模型 Kimi-K3.1-Pro，`completed`，warnings 为空，
每阶段预算 1200 秒、无输出预算 900 秒。独立阶段完整读取 9 块，耗时 153.615 秒；
复核阶段读取 11 块，耗时 138.997 秒。两个阶段本次均未出现队列通知：此结果验证
真实完整入口，队列分支的证据来自原始 5 条通知完整回放及 34 个异常变异拒绝，
不能称本次真实调用触发了该分支。主模型独立核对两阶段 raw 协议、日志哈希、
manifest seal 与输出哈希；bundle、旧失败状态和冻结 runner 均保持不变。
本次不重写历史失败，不把协议完成当作业务根因确认。

## 2026-10-26 有限重试实现边界

当前策略见 [MODEL_RETRY.md](../core/MODEL_RETRY.md)。stage wrapper 对可信暂态模型错误最多两次
30/90 秒重试，所有 attempt 与等待共用原 timeout；成功阶段不重跑，quota/未知/协议失败不重试。
每次 raw 与最终成功正文分开保留。CLI 内部不可关闭的重试、原生代理进程 deadline/上下文恢复
不由本地 wrapper 保证；真实正常调用只能证明兼容，不能证明供应商容量故障恢复。


冻结生产脚本后，主模型完成一次真实合成 formal plan 双阶段检查：Qoder CLI 1.1.77、
实际模型 Kimi-K3.1-Pro；inventory 完整读取 7 块，耗时 64.984 秒；review 完整读取
9 块，耗时 77.032 秒；各 1 attempt、0 retry。主模型独立重放 raw 协议并核对
attempts 与日志哈希。此结果证明正常入口兼容；重试分支的证据来自原始 10500 回放、
7 个拒绝变体及虚拟时钟故障注入，不能称本次真实 CLI 调用触发了重试。
本次实施子代理另实际遇到 capacity 错误，主模型确认旧调用停止并核对现场后，按
30/90 秒策略恢复同一 agent、保持 gpt-6.1-sol；这证明本次原生恢复事实，不能推广为
所有宿主均能恢复上下文。主会话本身停止仍需要宿主/用户恢复。

## 2026-10-26 Qoder 通用 500 的来源与网络观察

原始合法 Qoder 1.1.77 失败流回放：旧版为 `retryable_upstream`，候选为
`ambiguous_model_error`；原始 raw hash 保持不变。通用 CLI 500 无可信上游来源时
不再等待30/90秒，也不因直接 DNS/TCP 连通成功而改判。可信10500仍有原有限重试。
主模型另沿候选 run_stage 和真实 retry wrapper 回放原始500，替换的只是模型进程；
实际受限环境诊断两主机 DNS 均 errno8，最终1 attempt/0 wait，保留原raw与sidecar/hash。
这不是一次新的真实模型故障，也不能证明 CLI 内部首先失败的操作。

离线新增测试覆盖：直接网络不可达/可达/未知、权限errno、诊断超时/拒绝/坏输出、
阶段预算不足、证据写入失败；合法500原 envelope/退出码保留、非法init不能借诊断，
formal plan/bug 第二阶段失败保留第一阶段成功与status/attempts/诊断哈希，失败无报告。
独立显式新运行重复全部阶段并可在可信10500后30秒恢复；可信10500耗尽仍为三次及30/90秒。
测试隔离helper输出和模型CLI，不将这些故障注入称为真实服务端恢复或宿主审批测试。
宿主联网批准与完整新运行要求见 [CLI_DISCIPLINE.md](../core/CLI_DISCIPLINE.md#qoder-宿主联网权限)。

候选离线完整检查：Python3.11 下适配器157项、根级45项、后端61项全部通过；
Skill窄修改通过quick_validate，git diff --check通过。真实完整新调用由主模型独立验收。


主模型在宿主执行工具明确批准联网后，以原 Bug bundle 和冻结候选脚本完成一次完整的
**新逻辑运行**，不是阶段续跑：Qoder CLI 1.1.77，两个阶段实际模型均为 Kimi-K3.1-Pro。
independent 完整读取8块，291.137秒；review 完整读取10块，166.598秒；均1 attempt、0 retry，
整体 completed。主模型独立重新校验两阶段 raw 协议、材料与日志哈希；原47份证据文件和
候选 Python 脚本哈希均不变。首次验收命令因 --bundle 误传 manifest文件在准备阶段失败，
改为 bundle目录后执行；此前未发出模型请求，没有额外模型 attempt。此次完整链路验收
没有用最小OK请求替代；可信暂态重试仍仅由故障注入证明，不声称真实调用触发上游恢复，
也不把协议完成视为业务根因已确认。主模型另完成156项完整适配器检查及最新6项聚焦检查
（合计157项不同测试），根级45项和后端61项通过；实施者最终完整适配器157项通过。

## 独立实施来源配置

仅 Codex 主导支持 `codex_relay.implementation_provider=codex/token_plan/qoder`（缺失/null 为
codex），native 仍走显式 spawn_agent 模型和 runtime 证据；Token Plan 默认请求 glm-5.3，可独立选择 qwen4-max，
使用 Codex CLI Responses 与共享 Token Plan profile，不依赖当前评审服务。新入口复用既有
精确 CLI 能力版本门禁；此配置支持不扩大 compat.json 已测路径或 actual model 证据。
Token Plan 引入时的验证仅离线 fake/配置/UI 状态测试及 App 构建，未再次执行业务 GLM 试跑。
Token Plan manifest 保留 actual_model=null、requested_only；completed 不是候选验收通过。
Claude Code 保持现有实施代理，solo 不派实施者；原生模型目录不代表全部完成验证。

### 2026-11-24 · Codex 0.169.1 Token Plan 独立实施

主模型从候选源码的正式 `implementation.py` 入口分别请求 `glm-5.3` 和 `qwen4-max`，在两个独立的合成
`first_even` 工作树中完成实施，耗时分别为 32.485 秒和 22.132 秒。两个请求均在主订阅返回月额度用尽后
切至备用订阅一次。主模型分别确认只改动 `numbers_sample.py`，独立复跑 5 项断言均通过。
两份 manifest 记录 `completed`、`actual_model=null` 和 `model_evidence=requested_only`。

实施使用 `workspace-write`、常规工具及非登录 shell。首轮实测中 macOS 登录 shell 重写了 PATH，隔离检查中止写入。
关闭登录 shell 后，两次正式实施均观察到 `/bin/zsh -c`、凭据环境变量缺失，且 PATH 仅由 Codex 软件包声明的
`codex-path` 目录（本机含 `rg`）和配置的固定 PATH 组成，软件包目录排在首位。沙箱命令访问受控环回监听器
均返回 `EPERM`，宿主侧对照可连接。凭据文件仍受现有同用户边界约束。

本轮证据覆盖上述两个模型和本机合成实施样本。两项实测的配置、事件日志和 stderr 见
`/private/tmp/ai-anti-token169.SfYAr1UA/live3-glm-5.3` 与
`/private/tmp/ai-anti-token169.SfYAr1UA/live3-qwen4-max`（本机临时目录）。

### Qoder GLM implementation compatibility

Qoder subscription implementation independently pins qodercli **1.1.77**, public
logical `glm-5.3` to exact CLI `GLM-5.3`. The existing 1.1.74/1.1.77 Kimi reviewer
compatibility list is unchanged and does not grant implementation support. Subscription
HOME is retained; no Token Plan profiles/credentials are consulted. Synthetic Write and
Bash scratch streams from 1.1.77 establish `accept_edits` / `acceptEdits` and per-run
six-tool permissions. Offline fixture/protocol tests do not establish real subscription
login or whole-project implementation. Desktop configuration check invokes only version,
while review model testing continues through the selected review channel.

The bounded entry records CLI-reported identity and backend `unknown`, disables external
extensions/config sources and request retries, retains partial work on failure, and
requires independent primary acceptance. It offers no filesystem/network hard sandbox;
host network permission is separate. Earlier clients that reject `qoder` require the
matching source update; the default stays `codex`, with no migration/reset needed.

Primary acceptance additionally ran the formal implementation entry with qodercli 1.1.77
against a separate synthetic calculator workspace: Read/Edit/Write/Bash completed,
two local tests passed, no permission denials, status `completed`, CLI-reported
`GLM-5.3`, duration 12.572 seconds. Raw log SHA-256:
`7e2761bdef11f2c495909656102cc54d532fad5a0ec0f9968534dbf3807326c3`.
Two earlier synthetic runs wrote correct candidates but were retained as failed because
the initial validator rejected legitimate segmented tool messages; both raw streams now
pass replay and regression tests cover their interleaved/parallel call ordering. This is
synthetic tool-chain evidence, not proof of whole-project GLM implementation or backend
identity. No user settings, login state, installation or reviewer compatibility changed.

## Qwen4-Max 接入边界

正式 `qwen4-max` 可用于 Token Plan 评审（Claude / Codex）和独立实施（Codex Responses）。
实施字段 `codex_relay.token_plan_implementation_model` 只准入 GLM / Qwen4，缺失/null
保持 GLM，坏值在读取、保存、恢复和 prepare-only 中拒绝。评审 profile、原生模型与
Qoder 路由独立。Qwen4 请求 high effort，per-run catalog 为 text-only，关闭并行工具、图片
和推理摘要，保持既有材料限制；其 metadata fallback warning 不获准。GLM 精确 warning
例外仅属于 GLM 请求。Qwen4 引入时实施 CLI 版本为 0.160.0 / 0.163.0。当前准入和 0.169.1 证据见「独立实施来源配置」。

本段描述实现契约，不宣称真实 Qwen4 链路、所有账号/地域或两版 CLI 已通过验收。
本地合成 wire 工具往返与隔离 GUI 已通过独立验收；更换有额度的订阅后，真实 Responses
两阶段评审和独立实施合成探针通过，Claude 评审仍有协议兼容缺口，边界见下文。
Responses 始终 actual_model=null / requested_only；catalog 不是服务端身份凭证。
回滚前选回 GLM，旧版不能继续 Qwen4；不重置用户其他模型或凭证。

2026-11-16 独立验收：Codex CLI 0.163.0 对本地合成 SSE 的 wire/tool 探针已通过，
实际请求为 qwen4-max / high，完整 12KiB 材料往返。真实服务 Responses 返回 429，
Anthropic 返回 Token Plan 月额度已用尽；真实 Qwen4 评审集成未通过，独立实施真实调用
因相同额度阻断未执行，不重试或降级。Claude Code 2.1.322 同时带来未准入的 builtin
privacy / plugin-authoring init 项，当时由既有协议拒绝（下述补充不追认该次全链路通过）。0.160.0 无真实二进制
实测；离线 fake 不证明该版本实际兼容。上述结果不证明供应商后端模型身份。

同日独立实施 wire 探针通过：真实 Codex CLI 0.163.0 对本地合成 SSE 请求
qwen4-max / high，完成临时 probe.txt 写入与算术断言并回传结果；限定变更仅该文件，
actual_model=null。这证明本地实施请求和工具链，不代表真实 Qwen4 模型实施成功。
候选 app 副本使用隔离 config-root，GUI 核验评审和实施两个下拉选项，分别保存后
重新读取均保持 qwen4-max，折叠摘要显示两处 qwen4-max。验收 app 已退出，真实用户
配置未改变；GUI 结果也不证明真实模型可调用。

2026-11-16 内置插件兼容补充：用户准入 privacy / plugin-authoring，连同 agents-md /
telemetry 仅接受四项精确旧名及对应 cc-plugin- 完整名，共八个字符串；path 必须为 builtin，
source 必须为完整上报名@builtin，同逻辑插件重复（含旧新别名混用）仍拒绝。
离线回放 2.1.322 实际 init 的四个插件条目及旧条目，材料验证与 thin review 合成测试通过；
未知名、前缀近似名、伪造来源/路径及重复项均拒绝。工具、MCP、技能和权限门禁不变。
此证据不涉及真实 API 或完整链路，也不更改兼容版本认证；上述额度失败历史仍有效。

同日更换有额度的订阅后复验：Codex CLI 0.163.0 请求 qwen4-max / high，正式 plan 的
inventory / review 分别约 42.54 / 138.53 秒完成，完整材料与工具协议校验通过，均无重试。
独立实施入口约 20.76 秒完成合成 calculator 的 subtract 实现及 unittest，主模型核对
限定两文件变更并独立复跑 3 项测试通过。这证明该账号下的真实请求与工具链可用，不证明
服务端内部模型身份、完整业务项目实施质量或其他账号/地域可用性。

Claude Code 2.1.322 / Anthropic 同次真实调用返回模型结果，但正式第一阶段仍失败：
新增 init 前的 `system/ui_invalidate`（`event=ui.render`）与 `system/thinking_tokens`
不在现有事件协议内，报 `unknown system event`；第二阶段未执行。实际 init 的四个内置
插件条目符合新允许列表。该缺口与额度无关，未删除事件或放宽协议来宣称成功。


## Token Plan 双订阅槽位

Token Plan 评审和实施共享主账号、备用账号及“主账号额度用尽时自动切换”开关；自定义 API、原生 Codex、Qoder 不参与。主账号仍使用 `model_services.profiles.token_plan` 的凭证接口（旧配置可继续使用 `tokenplan.value`）；备用独立保存到 `secrets.json` 的 `model_services.token_plan_backup.value`，文件权限 0600，不回传密钥到 UI。公开配置为：

```json
{"token_plan_accounts":{"version":1,"auto_failover":false,"backup":{"credential_paths":[],"credential_key":"model_services.token_plan_backup.value"}}}
```

启用前两个槽必须配置有效且不同的密钥。每次新任务主账号优先；真实 HTTP429 的明确额度耗尽 JSON 才允许同一模型、同一 URL、同一请求字节换备用认证重发一次，当次任务的后续阶段与有限暂态重试持续使用备用。CLI 会话及已完成工具操作不重启，备用耗尽不循环。普通429限流、401/403、500、超时、断流、已开始的 SSE、账户绑定的 `previous_response_id` / `conversation` 均不跨账号重放。SSE 内错误暂不切换。

启用时只在本次运行内启动有本地认证的 loopback 转发器，真实密钥只保留于父进程内存；上游要求 HTTPS 并验证证书，保留代理及证书环境。CLI 到 localhost 绕过代理。请求及成功响应各上限8MiB，错误 JSON 上限64KiB，最多4个连接；不支持压缩请求与未知传输编码。超限明确失败，不扩大上下文或另起进程。关闭开关保留备用密钥；回滚旧版前先关闭开关，旧版不提供自动切换。manifest/status 的账号槽与切换原因只是此次运行证据，不是实时余额。prepare-only仅验证公开配置，不读取密钥或联网。

### model_services 配置迁移

公开配置与本机密钥的新写入使用 `model_services`；`review_services` 仍可读取，旧 Python 模块保留兼容导入。新旧服务节并存时必须一致；已知主、备用、自定义密钥槽的新旧值冲突会拒绝保存。普通保存会在同一事务内迁移自有 secrets 的槽与所有相关引用，保留未知字段。含外部或项目相对凭证路径的 profile 保留原 key，避免改变凭证查找来源；替换凭证后使用新槽。

旧桌面安装包与旧独立导出 CLI 不支持新密钥名。使用迁移后的配置前应更新相应产物；回滚时必须先配对恢复 config 与 secrets，再运行旧版代码。只回滚源码不足以恢复旧版兼容性。


## 0.3.0 发布产物与本机替换验收（2026-11-16）

功能及版本首提交为 `cea68d6`，AIAnti 版本 0.3.0、构建号 8。release Swift 构建成功，
产物为 arm64；`codesign --verify --deep --strict` 通过，包内全部 backend 文件与源码逐字节
一致。首次构建受宿主 `sandbox-exec` 环境限制，取得正常执行权限后构建成功；该环境失败
不作为产品行为回归。

本机 `/Applications/AIAnti.app` 已替换为上述新版；旧版 0.2.8 保存在发布临时目录，
不留在 Applications 中，避免重复 bundle ID。已安装包内的后端成功 load 真实配置，
核对 config 与 secrets 字节未变；这证明安装包后端可读现有配置，不证明界面交互或
真实模型调用通过。

只读进程检查已确认 `/Applications/AIAnti.app/Contents/MacOS/AIAnti` 正在运行。
CUA 全路径启动与读取 AX 操作连续超时，安装后界面冒烟尚未完成。
此前隔离候选的 GUI 验收仍仅属于当时产物及隔离配置，不能转作本次已安装包的 UI 证据。
本记录写入时 GitHub 新版本发布尚待执行；发布说明已写入 0.3.0 CHANGELOG，
不据此宣称远端发布完成。Claude Code 2.1.322 的事件协议缺口仍按上述边界保留。

## Codex 0.175.0 · 手动选择通道与原生续接

本机用 Codex 0.175.0 和合成材料验证以下路径。

- 手动选择 Token Plan 的 Qwen Responses 评审路由，分别请求 `glm-5.3`、`qwen4-max`、
  `qwen3.8-max`、`deepseek-v4-pro`。每次调用通过材料工具完整读取一个条目，返回值包含预置标记。
- 手动选择 Token Plan 独立实施，使用上述四个请求模型及 `deepseek-v4.1-flash`。
  五次 CLI 进程均退出 0，各自在独立临时工作目录写入唯一的合成文件，文件内容与预期逐字节一致。
  两种 DeepSeek 路径的旧校验因精确的模型元数据回退诊断拒绝完成，登记新版本后原始事件流通过回放。
  诊断仍受既有模型、消息全文、事件位置和成功条件约束。
- AGY 主导的原生 Codex 只读方案评审、Claude 主导的原生 Codex 实施冷启动及同版本会话续接通过合成探针。
  Claude 和 AGY 主导的原生实施冷启动及同版本续接均有 0.175.0 离线回归覆盖。

订阅模型证据为 `requested_only`，服务端实际模型未知。自动失败切换与旧版本会话升级至
0.175.0 后续接均未实跑。本轮使用合成材料和样例仓库，覆盖范围以各条记录为准。

## 2026-11-18 Claude 2.1.326 / Codex 0.169.1

| 路径 | 实现契约与离线证据 | 真实探针 |
|------|-------------------|----------|
| Claude → Codex 只读评审 | 脱敏回放两份真实评审，分别核对最后正文。stderr 识别共享的精确模板，未知行拒绝。仅完整成功的 turn 可接纳已知 Reconnect。普通失败命令记录警告，权限/沙箱迹象仍拒绝。改动和未知 item 仍拒绝。 | P1 通过：合成仓库方案评审，gpt-6.2-astra 一次完成；stderr 10 行（stdin_notice 1、model_refresh 8、model_catalog 1）均命中模板并写入 warnings.json，报告正文正确提取 |
| Qwen Responses 只读 | 0.169.1 纳入只读钉，关闭 `code_mode_host`。离线检查版本、生效配置与材料工具契约，继续拒绝 shell 和文件改动。 | P2 通过：按 `/qwen-review` Responses 分支模板发起合成方案评审，inventory/review 两阶段 completed；两阶段生效配置均含 `features.code_mode_host=false`，请求模型 qwen4-max，actual_model=null |
| Qwen Anthropic / Token Plan 代理 | 404 原件与直连 429 原件均由原有失败 envelope 门禁拒绝。代理仅新增 messages 与 count_tokens 两个精确 `?beta=true` 路径，转发保留查询串。主模型在可监听端口的宿主补跑代理 HTTP 单测（含 `?beta=true` 用例）全部通过。 | P2b 通过：默认 Anthropic 分支经修复后的代理，主账号 HTTP429 额度耗尽 → 同请求切备用账号完成（`switch_count=1`，`token_plan_exhausted`），评审正文返回 |
| Claude stream-json | 四份 2.1.326 脱敏回放覆盖 allowed rate-limit、一次 init 前 `ui.render`、内置 `cc-plugin-easel` 和 `system/thinking_tokens`。未知变体拒绝。 | P3 通过（修复后复跑）：Codex 主导 `review.py diff --channel claude` 合成增量评审 completed，actual_model=claude-opus-5-5；流中含 `thinking_tokens` 3 次、allowed `rate_limit_event` 1 次 |
| Claude → Codex 配置实施 | 0.169.1 独立钉，隔离工作树、单次有界运行，模型证据为 `requested_only`。实施回放覆盖 file_change、已知 Reconnect 和远程 MCP stderr，fake CLI 检查证据与失败保留。 | P4 通过（修复后复跑）：合成仓库关联工作树内 gpt-6.2-sol 实现 `subtract` 并 completed，增量仅 calc.py；主树未提交改动按候选树本地基线带入并在落回时保留。首轮取得的 rmcp stderr 由离线回放覆盖，复跑未出现该行 |
| Token Plan Codex 实施 | 保留 0.160.0/0.163.0 实施钉。 | 0.169.1 待取证 |

2.1.326 的 `system/thinking_tokens` 可在 init 后、终态 result 前出现多次。键集合必须恰为 `type`、`subtype`、`estimated_tokens`、`estimated_tokens_delta`、`session_id`、`uuid`，两个估算值须为非负整数，布尔值拒绝。匹配事件记录为 `thinking_tokens` 警告并跳过。

Codex 0.169.1 实施探针在 workspace-write 中记录了配置的远程 MCP 请求失败。共享 stderr 校验要求 RFC3339 UTC 时间戳、` ERROR ` 分隔符以及下列逐字消息，命中后记为 `remote_mcp_unavailable` 警告。缺失时间戳、URL 改动和其他 rmcp 文案均拒绝。

```text
rmcp::transport::worker: worker quit with fatal: Transport channel closed, when Client(HttpRequest(HttpRequest("http/request failed: error sending request for url (https://chatgpt.com/backend-api/ps/mcp)")))
```

Codex 0.169.1 的三份后续样本由离线回放覆盖。前两条 stderr 消息要求有效的 UTC 时间戳和 ` ERROR ` 分隔符，仅实施校验接收。只读评审遇到这两条仍拒绝。

| 警告 | 精确消息或事件条件 |
|------|-------------------|
| `apply_patch_verification` | `codex_core::tools::router: error=apply_patch verification failed: Failed to find expected lines in <绝对路径>:`，其后至少一行非空白续行。 |
| `write_stdin_unknown_process` | `codex_core::tools::router: error=write_stdin failed: Unknown process id <PID>`，PID 为无前导零的十进制正整数。 |
| `reconnect` | 实施与评审共享 Reconnect 原因模板。在既有 `tls handshake eof` 之外，接收 `IO error: peer closed connection without sending TLS close_notify: https://docs.rs/rustls/latest/rustls/manual/_03_howto/index.html#unexpected-eof`。事件须在 turn 内，满足 `1 <= n < total`，且 turn 最终完成。 |

补丁续行在带 UTC 时间戳语法的 `TRACE`、`DEBUG`、`INFO`、`WARN` 或 `ERROR` 行、原样 stdin 提示或文件结束处终止。结束行交回顶层校验，未知日志和非法日期仍拒绝。续行中以 Rust panic 或诊断词开头的行也拒绝。`context_lines` 汇总各块的续行数量，含块内空行，续行原文留在 stderr 原件。

Token Plan 实施入口（准入 Codex 0.160.0/0.163.0）共用 `implementation_protocol`，也会识别上述形态。这两版尚无对应样本。

`compat.json` 据 P1–P4 加入 Claude 2.1.326、Codex 0.169.1；版本集合不代表全部路径，路径边界以本表为准（Token Plan Codex 实施 0.169.1 仍未取证）。

### 2026-11-24 Codex 0.169.1 评审搜索与实施补丁诊断

- 直接只读 Codex JSONL 评审接受无 `status` 的 `web_search` 配对。开始事件须为 `action.type=other`、空字符串 `query` 且无 `results`。完成事件须为 `search`、`open_page` 或 `find_in_page`，并带字符串 `query` 和数组 `results`。同一 ID 的开始与完成须同工具类型、同格式。显式 `null`、错误或权限拒绝仍拒绝。Qwen Responses 执行器仍禁用搜索。
- 实施 stderr 新增 `apply_patch_invalid_hunk`。要求有效 UTC 时间戳、` ERROR ` 和固定 router 来源，行号为无前导零的十进制正整数。支持 `Update hunk does not contain any lines`，以及 `Unexpected line found in update hunk` 后跟单引号包裹的补丁行和完整固定提示。每条独立计数，未知诊断及只读模式仍拒绝。
- 11 月 24 日原始事件流离线回放覆盖两处修复。评审正文与人工提取逐字一致（仅规范化末尾换行），保留 3 条 `failed_command` 警告。实施校验完成，`apply_patch_invalid_hunk` 的 `count=2`。脱敏夹具覆盖三种搜索完成动作及两条补丁诊断。

## 2026-11-23 Codex 0.169.1 实施会话续接

- 探针使用 `gpt-6.2-sol` 和 `low`。首轮与两次续接的 `thread.started` 都报告同一会话 ID。从另一目录续接并忽略用户配置时，进程使用该目录，写入被只读沙箱拒绝。在 `exec` 父命令显式指定 `--sandbox workspace-write -C <工作树>`，把模型与思考深度放在 `resume` 后，续接写入了预期工作树。
- 两种缺失会话探针的参数都能解析，包括 `resume -- <会话 ID> <提示词>`。虚构会话 ID 返回退出码 1、空 stdout 和单行 stderr，形如 `Error: thread/resume: thread/resume failed: no rollout found for thread id <会话 ID> (code -32600)`。
- Claude 与 AGY 的共用封装器在终审返工时接受 `--resume-from <上一轮的 --out 目录>` 和新的 `--out`。续接要求最近一次实施已完成，工作树身份、HEAD、工作树 token、relay、模型和记录的 CLI 版本通过预检。冷启动在 Git 私有目录无法创建状态文件时仍可运行，该轮无法续接。升级前缺少 `thread_id` 的日志需从冷启动建立新会话。
- 封装器在父命令固定工作树与 workspace-write，模型及思考深度放在 `resume` 后，`--` 后传会话 ID 和提示词。续接要求 JSONL 在 turn 开始前报告唯一且匹配的会话 ID。失败证据保留在本轮输出目录。只有非零退出、空 JSONL 和上述唯一非空行逐字匹配本次会话 ID 时才记为 `session_not_found`，随后保留候选树并交用户裁决。

真机验收（2026-11-23，主模型在临时仓库的 linked worktree 中用候选封装器执行，`gpt-6.2-sol`、`low`）：

| 场景 | 结果 |
|------|------|
| 冷启动 | completed，记录 UUID 形态的 `thread_id` 与 `worktree_token`，状态文件 `last_out` 指向本轮 |
| 主模型加一行机械注释后，从非 Git 目录续接，提示词以 `-` 开头 | completed，返回同一 `thread_id`，保留机械注释并写入工作树；会话记录中该轮 turn_context 为工作树路径、workspace-write、`low`；主树无改动 |
| 已续接后再引用更早的 `out1` | 退出 2：`previous implementation is not the last_out attempt`，未创建 `--out` |
| 上一轮证据中的会话 ID 改为虚构值后续接 | 退出 1，`error_kind=session_not_found`，JSONL 为空，工作树未变 |

## 2026-11-20 Claude 主导 AGY 双方案规划（一期）

- `compat.json` 新增 `tested.agy: ["1.5.13"]`，未登记版本在 `agy_plan.py` 中记录 `untested_cli_version` 警告、不阻断，但 `init`/`result`/写工具与完整性门禁仍独立 fail closed。`install.sh --status` 不因未安装可选 `agy` 报警告。
- **实测协议与 CLI 边界（`agy 1.5.13`）**：
  - 调用形态为 `--mode plan --sandbox --output-format stream-json --print-timeout <N>s [--model <m>] [--effort <e>] --print=<payload>`（不传 `--disable-slash-commands`，否则 `--mode plan` 展开失效）。
  - `init` 事件将 `permission_mode="request-review"` 与 `expanded_commands`（含 `{"name":"plan","type":"system"}`）嵌套于 `init` 对象下；`step_update` 嵌套于 `step_update` 与 `tool_info`。在非交互 `request-review` 模式下，调用 `run_command` 会被拒绝并导致空 `response` 与 `result.denied_actions`，因此封装器在提示词中明确禁止终端命令、仅使用只读文件/检索工具。
  - 若配置的 AGY 模型 ID 本身含深度后缀（如 `gemini-3.8-flash-medium`），再传冲突的 `effort` 会被 `agy` 拒绝退出码 1（已实测复现，封装器按普通失败留证并标记 `integrity_ok=true`）；可只填带后缀模型名且 `effort` 留 `null`。流内不证明供应方后端路由，固定记为 `model_evidence="requested_only"`。
  - 受限沙箱若禁止访问 AGY 本地安装状态目录会报权限错误，真实调用须在允许该目录的宿主环境执行。
- **生产脚本真实探针（2026-11-20，主模型终审独立执行）**：
  - 合成临时 Git 仓库（含已提交 `calc.py`、未提交追踪修改 `sub` 与 `.gitignore` 内 `.claude/plans/demo.request.md` 含 R2 附录标记），使用生产 `adapters/claude-code/scripts/agy_plan.py` 与 `agy 1.5.13`（请求模型 `gemini-3.8-flash-low`，`effort=null`）：
  - **探针 A（`--stage draft`）**：退出码 `0`、`completed=true`、`integrity_ok=true`、`warnings=[]`、`tool_warnings=[]`、stderr 为空（15.9s）；隔离只读暂存正确带入未提交追踪改动 `sub`、剥离 R2 附录、真实原件与被忽略 request 字节零变化。
  - **探针 B（`--stage synthesize`）**：退出码 `0`、`completed=true`、`integrity_ok=true`、`warnings=[]`、`tool_warnings=[]`、stderr 为空（19.8s）；两份短草稿分别放独有约束 `CONSTRAINT_CLAUDE_ALPHA` 与 `CONSTRAINT_AGY_BETA`，最终 `plan.md` 明确比对并处理了两项约束。
- **离线验证边界**：`tests/test_claude_agy_plan.py`（Python 3.9+）以离线替身 CLI 与真实临时 Git 仓库覆盖配置 fail-closed、`git archive` + 脏追踪叠加 + `128 MiB` 字节上限的隔离只读暂存、原件与被忽略 `.request.md` 零变化、R2 `## 附录：非需求` 剥离、`synthesize` 三材料校验与内联、前导 `-` 与前导 `/` 保护、四级退出码（`0`/`1`/`2`/`3`）与 `fallback_allowed` 门禁（含写工具尝试、原件/暂存变化、`stop_group` 清理失败）以及非阻塞版本/stderr/工具警告，并对三项核心守卫做了隔离受控变异红绿验证。
- **未覆盖边界**：不包含 Claude Code 真实交互会话内 `/disable-dual-plan` 的端到端模型遵循；一期不包含 macOS App UI 与长会话压缩后 `/disable-dual-plan` 状态持久化（已登记于 [FEATURE_TODOS.md](FEATURE_TODOS.md)）。

### 双方案一期修复后的触发与退出码

- 当次显式启用时传 `--trigger user-message`，仍校验配置和运行预算。每次调用使用全新的 `--out`，综合取实际成功的 draft 目录。
- 两阶段在建 `--out` 或探测 AGY 版本前按 UTF-8 字节预检，固定上限 120 KiB。超限返回 2，建议精简草稿或改由 Claude 综合。启动时的 `E2BIG` 也返回 2，终态 `error_kind=prompt_too_large`。证据记录 `prompt_bytes` 和 `limits.max_prompt_bytes`。
- `0` 表示完成。仅 `1` 且 `fallback_allowed=true`、`integrity_ok=true` 时可按 `on_failure` 处理。`2` 为配置、前置检查或启动参数超限，`3` 为完整性中止（含暂存清理失败或完整性核验未完成）。`130` 为 SIGINT 或无信号号的中断，`143` 为 SIGTERM。完整性问题优先于中断，其余非零码及无法核验的状态也须停止保留证据。
- 需求和草稿在提示词副本中按子串替换仓库物理与逻辑绝对路径，原件字节保持不变。兄弟目录如 `<repo>-other` 也会变成 `<REPO_ROOT>-other`；`--instructions` 中命中仓库路径则直接拒绝。`input_sha256.request_user` 在 draft 哈希剥离附录后的正文，在 synthesize 哈希整个原文件。`prompt_sha256` 哈希实际发送的提示词。

### 2026-11-21 规划快照排除与单文件上限

- 两个规划封装器读取项目根目录受跟踪的 `.ai-anti/plan-snapshot-exclude`。声明为 UTF-8，最多 64 KiB，支持空行、`#` 注释、字面路径及以 `/` 结尾的目录前缀。默认关闭单文件上限，可用 `max-file-bytes <正整数>` 启用，`--max-file-bytes` 可覆盖声明。声明文件与显式 `--extra-file` 材料保留在快照中，仍计入 128 MiB 总预算。提示词空间不足以容纳省略概述时，封装器准备阶段以退出码 2 停止。
- 两个规划封装器的离线测试使用真实临时 Git 仓库和替身 CLI，覆盖归档目录排除、追踪状态与声明校验、最终版本取舍、复制中的文件增长、120 KiB 提示词预算、`snapshot_omissions` 留证及默认快照回归。此验证覆盖快照准备与封装器的本地行为，真实模型对省略说明的遵循待验证。

### 2026-11-21 隔离工作树规划

- Claude 主导双方案将 `--repo` 指向冻结提交的规划工作树，draft 与 AGY synthesize 共用其镜像输入。
  `--source-repo` 可选，须为同一 Git 仓库的工作树根。若提供，其物理与逻辑绝对路径也纳入提示词脱敏及 `--instructions` 拒绝检查。
- 两个规划封装器都拒绝包含 `.git` 路径段的 `--extra-file`。快照和需求原件的完整性检查照常执行。
- 临时 Git 工作树与替身 AGY 的离线测试覆盖主树并发写入和提交、规划材料篡改及路径脱敏。真实 AGY 端到端验收单独取证。
- 真实 AGY CLI 1.5.14 端到端（一次性本地仓库，`--repo` 为规划工作树、`--source-repo` 为发起仓库）：
  - `draft`：运行期间在发起仓库把已脏的受跟踪文件改成另一版本并提交一次；结果 `completed`、`integrity_ok=true`，约 89 秒，`manifest.head` 为冻结提交，草稿读到镜像版本，发起仓库的并发改动保留；需求原文中的发起仓库绝对路径被脱敏（`repo_path_redacted` 1 次）。随后按文档回收：普通回收因镜像改动被拒，核对镜像指纹后强制回收成功。
  - `synthesize`（`--trigger user-message`，配置综合方为 `claude`）：`completed`、`integrity_ok=true`，约 99 秒，提示词中不含发起仓库与规划工作树路径；综合稿按仓库事实指出草稿与当前文件不符。
  - 该版本的 AGY 主导路径（AGY → Codex 评审／实施、AGY → Claude 规划）未验证。
- AGY 主导侧同步使用隔离规划工作树。两个封装器的离线测试覆盖 `--source-repo` 校验、
  `--out` 仓库边界及大小写别名。替身 Claude 覆盖两阶段输入脱敏、隔离主树并发写入和提交、
  快照复用与完整性检查。
- 真实 Claude CLI 2.1.326 封装器验收（一次性本地仓库，`claude_plan.py --stage draft --trigger user-message`，
  `--repo` 为规划工作树、`--source-repo` 为发起仓库，请求 `sonnet`／`low`，`actual_model=claude-sonnet-5-5`）：
  - 运行期间把发起仓库已脏的受跟踪文件改成另一版本：`completed`、`integrity_ok=true`，约 15 秒，草稿读到镜像版本。
  - 第二次运行期间同时改写该文件并在发起仓库提交一次：`completed`、`integrity_ok=true`，约 10 秒，`manifest.head` 为冻结提交。
  - 两次提示词均不含发起仓库与规划工作树路径（`repo_path_redacted` 2 次）；随后普通回收因镜像改动被拒，核对镜像指纹后强制回收成功。
  - 这只验证了封装器与 Claude CLI，AGY 1.5.14 的 AGY 主导路径（AGY 宿主遵循技能、建树与回收）仍未验证。

### AGY 暂存引用改写与历史耗时样本

- 发布 `plan.md` 前，将已知暂存根内的 Markdown 链接改成仓库相对路径的行内代码，裸路径改成相对路径，裸暂存根改成 `<REPO_ROOT>`。匹配范围为 `out.resolve() / '.staging'`、其 realpath 与两者的 URL 编码形式，调用方的逻辑路径别名不在匹配范围内。manifest 的 `staging_path_rewritten` 告警记录次数，`plan_sha256` 对应发布内容，`plan.jsonl` 保留原始流。
- 2026-11-20 第一次 AGY 起草的 manifest 记录请求模型和深度均为 `null`，耗时 570.983 秒。日志按 `step_index` 去重后有 49 次 `read_file`，其中 6 次报错，包含读目录错误。
- 第二次起草的 manifest 记录请求 `gemini-4-neon` / `xhigh`（`requested_only`），耗时 567.395 秒。日志按同一口径有 48 次 `read_file`，其中 3 次因文件不存在报错。
- 这两次的 init 工具清单都声明了 `list_dir`、`grep_search`、`find_by_name`。日志中这三项调用均为零，实际能否调用待验证。后续取证见 [FEATURE_TODOS.md](FEATURE_TODOS.md)。

## 2026-11-20 AGY-led relay

- AGY 1.5.13 的隔离用户目录探针确认默认插件路径
  `~/.gemini/config/plugins/ai-anti` 支持目录软链。候选原生插件通过
  `agy plugin validate --strict --json`，识别一份规则、两个技能，零错误与零警告。
- 离线验证使用替身 CLI 和隔离目录，覆盖单方案评审的 R3 预检、只读启动参数、后置门禁、
  安装生命周期与精确链接所有权。Codex 评审和实施只记录请求模型和思考深度。
- 主模型在隔离目录独立执行三项真实探针：
  1. 隔离 `HOME` 运行 `install.sh --with-agy`，真实 `agy plugin list --json` 识别 `ai-anti` 插件、`AGENTS.md` 与 `agy-relay`/`codex-review`，`--without-agy` 精确清理空目录；
  2. 临时 Git 仓库调用生产 `codex_review.py plan`（`codex 0.169.1`、`gpt-6.2-astra`、`low`）完成合成方案评审，退出码 `0`、`completed=true`、`failed_command_count=0`、零 MCP 事件（保留 `code_mode_host` 供只读命令读取材料，禁用外部连接器，提示词用 `cat -- <路径>` 完整读 request）；
  3. 临时关联工作树调用生产 `codex_implement.py --relay agy`（`codex 0.169.1`、`gpt-6.2-sol`、`low`）完成合成实施，退出码 `0`、`completed=true`、`relay="agy"`，主树未改动。
- AGY 新交互会话端到端模型遵循闭环待用户授权安装后验证。

## 2026-11-27 Claude 主导的官方评审与实施

- Claude Code 的 `/official-review` 按 `review.channels` 调用
  `review.py --relay claude --channel official_api`，只使用 `claude_relay.official_review` 的服务与型号。
  共享目录的 8 个评审组合使用 Codex CLI Responses，模型证据为 `requested_only`。
- `claude_relay.implementation.provider = "official_api"` 使用
  `implementation.py --relay claude`。5 个 Token Plan 型号走 Codex CLI Responses，6 个直连型号走
  Chat Completions 并在成功时记录 `api_reported`。既有 CLI 版本及协议门禁继续生效。
- macOS App 后端可读取并保留这些配置。Claude 官方路由的检测由后端拒绝，界面和检测支持留待二期。
  Claude 原生会话的核心 18 项与可选第 19 项仍待验收。[模型路由验证](MODEL_ROUTE_VALIDATION.zh-CN.md)

## 2026-11-27 千问订阅独立通道 B1

- Claude 和 Codex 的 `qwen_token_plan` 评审档分别读取 `claude_relay.qwen_token_plan_review`
  和 `codex_relay.qwen_token_plan_review`，选择对象只含 `model`。Claude 可在
  `review.channels` 同时配置 `qwen_token_plan` 与 `official_api`，按链顺序回退。
- AGY 评审和实施、Claude 实施支持 `{"provider":"qwen_token_plan","model":"qwen4-max"}`。
  CLI 延用既有 Token Plan Responses 传输、官方端点和双槽协议。
- `official_api + service: token_plan` 继续按订阅执行，评审证据标记
  `legacy_selection: true`。Claude 两档同列时禁止官方档再指向订阅，避免重复命中。
- App 读取并保留新配置，服务和型号只读回显。激活的新路由的 App 检测待 B2。
  B1 使用离线夹具和 `--prepare-only` 验证。回滚前可恢复配置副本。旧版若只有一个
  `official_api` 槽，先备份两档配置，再选定一档按旧写法设置并移除新档名。
