---
name: claude-review
description: Run a bounded, repeatable Claude or Qwen cross-model review of a plan or scoped Git working-tree diff. Use for the ai-anti review relay; do not use for implementation or deployment.
---

# Claude review

For an authorized task requiring the whole plan-review-implementation-acceptance
relay, use the sibling [codex-relay](../codex-relay/SKILL.md) Skill when
available. This Skill remains a single plan or scoped-diff review and does not
implement or orchestrate the relay.

Read the shared [review principles](../../../../core/REVIEW_PRINCIPLES.md) and
[CLI discipline](../../../../core/CLI_DISCIPLINE.md) from the resolved source
checkout before preparing materials. For `task.md`, supply its sibling
`task.request.md` containing the verbatim request per R2; never reconstruct it
from inference. The script injects the required core sections at runtime.

Use the repository source entry directly; it is not an installed global command.
Resolve the source path before changing to the business repository, for example:

```bash
REVIEW_SOURCE=/absolute/path/to/ai-anti/adapters/codex/skills/claude-review/scripts/review.py
python3 "$REVIEW_SOURCE" plan \
  --repo /path/to/repo --plan /path/to/task.md --files src/a.py \
  --scale 'project deployment scale' --out /private/tmp/review-output
```

For a working-tree review, substitute `diff` and omit `--plan`. The Git repository
must already have a HEAD commit. `--repo` is the actual Git root, not a subdirectory.

For `plan`, `--files` selects current review materials, not the complete implementation
scope: it requires at least one existing, relevant UTF-8 regular file. Record the
complete scope (existing, planned new, and planned deleted paths) in the plan. For
new files, specify their paths, purposes, interfaces, expected behavior and acceptance.
Keep `task.request.md` verbatim; do not add inferred requirements to it. Exclude
not-yet-created files only from material selection, never from the plan's scope or
authorization. A missing file that should exist is a gap, not silently a planned addition.
Select real relevant README, configuration or code files. If none are suitable, report
this CLI limitation; do not create placeholder/empty files, omit required `--files`,
or copy the plan into the business repository to bypass validation.

For example, in a repository containing only `README.md`, a plan to add `average.py`
and `test_average.py` keeps both additions in the plan and uses `plan --files README.md`,
not `--files average.py test_average.py`. `--plan` and its request sibling are loaded
separately; do not select them again through `--files` or `--context`. `--context`
adds existing read-only relative files inside the repository, never external absolute
paths or `..`; it must not overlap `--files`. These existence restrictions on planned
additions apply to `plan`: `diff` still accepts actual new untracked files and actual
deletions, and must retain the complete diff scope. Report failures under the user's
stop-on-failure instruction; this guidance grants no external call beyond the authorized entry; read same-source `core/MODEL_RETRY.md` for bounded transient retries.

`--out` must
be a new directory outside the reviewed repository, with an existing parent.
Use real paths (no symlink components or `..`). Inputs are UTF-8 text only, at
most 2 MiB per file and per stage, and 2000 characters per LF-delimited line.
All materials, including single blocks, are frozen at short relative paths such as
`chunks/001/001.txt`; source ids increase in sorted source order and appended
inventory uses the next unused id. Materials are frozen losslessly into blocks of at most 12 KiB and 120
LF-delimited physical lines. The manifest records source hashes, byte sizes, line
ranges and block hashes; every block must be fully delivered and verified, including inventory
generated between plan stages. Grep/Glob do not satisfy this requirement.
Oversized or long-line materials are rejected rather than summarized. Use `--prepare-only` to
freeze and inspect materials and the first-stage prompt without reading credentials or calling the CLI.
The plan review prompt is generated only after its independent inventory exists. The default Claude-channel model is Opus;
choose Fable only with `--model fable`.
On the Claude channel, actual model IDs must fully match the requested family with numeric version segments only
(`scripts/review_runner.py`); cross-family IDs and non-numeric suffixes fail closed.
`claude_review.model_families` in `~/.config/ai-anti/config.json` may override or add
aliases (`--model` choices come from the merged table). Each key must be a value the
Claude CLI itself accepts for `--model`; this entry does not map custom aliases to models.
Each pattern is used verbatim with `fullmatch` and ASCII matching, so it must accept only
that family with ASCII digit version segments. A missing file or key uses the built-in
table; an unparseable config or wrong type fails before any call.
The manifest records `cli_version`; a version outside `compat.json` adds a warning to
`status.json`, the manifest and the report but does not block (see `docs/COMPATIBILITY.md`).
For the Claude executor, the init capability gate admits only four logical built-in plugins:
`agents-md`, `telemetry`, `privacy`, `plugin-authoring`, each with its exact old name or exact
`cc-plugin-` prefixed name (eight strings). Path must be `builtin`; source must match the full
reported `<name>@builtin`. Duplicate logical plugins, including mixed old/new aliases, fail closed.
Claude Code 2.1.322's four prefixed entries have offline validator coverage; this is not full-chain certification.

The project governance document supplies `--scale`. A plan review performs two
serial calls per round: an inventory call without the plan, then a fresh review
call with the frozen plan and original inventory. Each call has its own timeout
and bounded output (default 1800 seconds total, 900 seconds without output,
2 MiB log per Claude call or 8 MiB per Qwen call; configure with `--timeout`, `--idle-timeout`,
`--max-output-bytes`). The entry retries only validated transient stage failures under same-source `core/MODEL_RETRY.md` (30/90 seconds, at most two retries, shared stage budget); it does not silently fall back
to another model. New material or a material change requires a new review round;
the shared two-round limit still applies.

The entry validates the request sibling for plans, material paths and size,
authority text, the CLI's advertised capabilities, and structured results. It
writes `status.json`, `manifest.json`, stream logs, frozen material, and, only
after a verified call, `report.md`. `completed` proves only a verified review
call. Under R1/R6/R7, the main model adjudicates every finding and retains all
implementation authority.

The allowed Claude tools limit review tools, not the operating-system process or
all user configuration. Input filtering is bounded and conservative, not a
universal secret scanner. The entry uses only Python 3.9+ standard library;
independent checks live in `adapters/codex/tests/`.

Read `status.json` first. On failure, inspect the complete logs; a quota failure
must not trigger same-session retries. On completion, read the full report and
present every finding and its disposition under R7. Unselected paths appear only
in the inventory/status: missing content remains unverified, not assumed safe.
See [compatibility](../../../../docs/COMPATIBILITY.md) for the CLI versions verified
live; offline fixtures do not establish live success.

## Channel selection

The Skill name remains `claude-review`. Select `--channel claude|qwen|qoder|agy|qwen_token_plan|official_api`. Explicit CLI
selection wins over `codex_relay.review_channel`, whose missing/null default is `claude`.
`review.channels` only routes the Claude-led workflow. Invalid types or values fail closed.
Qwen reuses `plugins.qwen.model`, `base_url`, and `credential_paths`; it requires a valid
HTTP(S) URL and non-empty single-line model. Qwen rejects explicit `--model`: its model
comes from configuration, while the retained Claude CLI receives `--model sonnet` and
three default-model mappings. Init must report the configured model exactly.
Credential paths expand `~`; relative paths resolve against `--repo`, regardless of cwd.
The first non-empty string at `tokenplan.value` is used only in a child environment;
prepare-only validates public configuration without reading these files. Missing Qwen
configuration or credentials fails without trying Claude. Network proxy/certificate
environment is preserved; conflicting Anthropic keys and Bedrock/Vertex/Foundry switches
are removed from the child copy. The Qwen child receives the token only as
`ANTHROPIC_API_KEY`; inherited `ANTHROPIC_AUTH_TOKEN` is removed for bare-mode authentication.

Qwen uses `--bare --restricted --tools ''` with a strict single local MCP server,
`materials`, exposing only `mcp__materials__read_material`. Its only argument is
`{"id":"001"}` with an enum of the stage's frozen mandatory blocks. Source paths
are review location labels, never tool arguments. Claude retains safe-mode and
Read/Glob/Grep. Registry and MCP configuration live under logs, outside materials;
prepare-only generates them without reading credentials. The MCP child explicitly
clears Anthropic credentials, service URLs and provider switches in its environment.
The standard-library server checks registry structure, regular files, paths, byte
limits and SHA-256 on every read, returning one text block containing the original
UTF-8 text, including actual newlines and Chinese (no second JSON envelope).

Init must report exactly that tool and one connected dynamic `materials` server,
`dontAsk`, empty skills/slash commands and only the existing builtin-plugin whitelist.
Each result must bind to a unique call ID and material ID, match both the message
content and top-level `tool_use_result`, and equal the current frozen bytes/hash.
For verified empty material only, CLI 2.1.280 may replace message content with
`(mcp__materials__read_material completed with no output)`; the top-level result
must still be exactly one empty text block. Non-empty materials never admit this wrapper.
MCP tools/call accepts optional object `_meta` transport metadata, ignored by the
server; tool arguments remain exactly `{id}`.
Duplicate call IDs/results, extra parameters, errors and missing blocks fail closed.
Re-reading a material with a new call ID is allowed. Plan stages generate independent
registries; the review registry includes the newly frozen inventory. Qwen records
empty `read_recoveries` and count zero. Delivery evidence does not prove understanding.

Only Qwen admits complete standalone `[claude-code:unrecognized_model]` lines with
exact payload `{"model": <configured model>, "query_source": "sdk"}`. Repeated valid lines
are transport warnings recorded per stage; raw logs remain unchanged. Unknown noise,
wrong model, malformed payload and permission denials still fail closed.
On the Claude channel, the sole tool-error exception is at most three cumulative Read missing-file errors
per stage (never reset by successful Reads). The CLI 2.1.280 evidence uses exactly
`File does not exist.` with an optional ` Note: your current working directory is <stage cwd>.`
suffix and matching `tool_use_result` string prefixed by `Error: `. Other wording,
unknown ids, duplicate results, existing paths, `..`, outside paths and symlinks
fail closed. Each error must precede a successful full Read of a declared mandatory
block, bound to its unique tool id and actual snapshot content; all mandatory blocks
must still be fully read and the snapshot unchanged. Direct validation without a
mandatory set remains strict. Corrections are recorded per stage in `read_recoveries`
and counted in manifest/status/report separately from transport warnings. Raw logs
remain unchanged; there are no aliases, automatic CLI restarts or extra model calls.
Manifest/status record selected channel and configured/requested/CLI model; manifest
records actual init model and effective limits. These fields do not prove endpoint-internal
routing. All channels use `review.timeout` / `review.idle_timeout` from the user config, default 1800/900 seconds. Invalid persisted values fail before overrides. Explicit resource overrides win; upper bounds remain 3600 seconds total,
900 seconds idle, and 8 MiB output per call. Missing/null budget fields use defaults. Explicit `--idle-timeout` values take precedence within that cap. Idle may exceed total; whichever expires first terminates.


## Codex official Responses routes

The macOS Codex settings save `codex_relay.review_channel=official_api` and the
`codex_relay.official_review` service/model pair. The formal plan and diff entry
loads that selection by default. Pass `--channel qwen` explicitly to run the
older Qwen profile. To select the standalone subscription, set
`codex_relay.review_channel=qwen_token_plan` and
`codex_relay.qwen_token_plan_review={"model":"qwen4-max"}`. Each official tier
reads its own selection and requires Codex and a fixed Responses endpoint.
Claude-led plan and diff use `--relay claude --channel qwen_token_plan|official_api`
with the matching fields under `claude_relay`. Distinct selections let Claude
fall back from a spent subscription to a metered API.

The official review models are Token Plan `qwen4-max`, `qwen3.8-max`,
`deepseek-v4-pro`, `glm-5.3`; metered Qwen `qwen4-max`; Kimi `kimi-k3.1-pro`,
`kimi-k3`; and DeepSeek `deepseek-v4-pro`. Token Plan uses the existing account
profile and backup. Each metered vendor reads only its own `qwen.value`, `kimi.value`
or `deepseek.value` from the user's `~/.config/ai-anti/secrets.json`. Prepare-only checks
the route before any credential read. Responses evidence includes the selected service,
requested model and `route_channel`. The old `official_api` selection with
`service: token_plan` stays on Token Plan and reports `legacy_selection: true`.
Model status remains `requested_only`.


## Qwen Responses executor (explicit opt-in)

`codex_relay.qwen_executor` selects `claude|codex` (default `claude`);
`--qwen-executor` overrides it for this invocation. Codex requires a separate
`plugins.qwen.responses_base_url`; `--responses-base-url` overrides it for this
invocation only. Use `--channel qwen --qwen-executor codex --responses-base-url
https://token-plan.maas.qianwenaiapi.com/compatible-mode/v1`. Reuse the configured
Qwen model and credential paths. An Anthropic URL is never rewritten. URL overrides
apply only to the legacy Qwen Codex channel. URLs forbid credentials, whitespace, query and fragment. Token Plan slots require the corresponding official HTTPS address.
For Claude-led Qwen reviews through Anthropic, set `claude_relay.qwen_executor = "claude"` manually because the macOS app writes it back to `"codex"` on every save. Codex hosts use Codex CLI for API review, and Claude-to-Codex review uses Codex CLI. Legacy Codex API executor changes require an explicit save; Anthropic and Responses URLs remain independent. The CLI executor override remains available.

Codex configuration semantics are pinned to `codex-cli 0.160.0` or `codex-cli 0.163.0`; unknown versions
stop at preflight. Compatibility warnings use `tested.codex`, independently of
Claude versions. Codex runs ephemeral, no-daemon, ignore-user-config/ignore-rules,
read-only, approval never, stdin DEVNULL, bounded direct logs and process-group
cleanup. It disables shell/snapshot, apps/hooks, browser/computer use, image viewing,
goals, multi-agent, JS REPL and host skill discovery. Global AGENTS and system skill
catalog may remain visible; request_user_input and generic MCP resource tools
(list_mcp_resources, list_mcp_resource_templates, read_mcp_resource) may remain available. Every executed
non-material tool is rejected by the protocol gate; this is not empty context or
proof that only one tool is visible. The reviewer instructions prohibit recursive relay. No `user_instructions` override
is used: that key is unrecognized by this CLI. The known unstable-feature notice
is suppressed through its dedicated setting; all other error items still fail closed.

Only explicitly approved `materials.read_material` with exact `{id}` is accepted.
Independent `*.codex-config.json` records configuration, never a Claude mcp.json.
A dedicated child token is erased in the MCP environment; HOME/CODEX_HOME are
preserved; inherited session/model credential environment variables are removed.
Same-user credential files under CODEX_HOME may remain readable; this is not
filesystem credential isolation. Official Model Studio
qwen3.8-max catalog metadata is narrowed to text review; unknown models use the
CLI fallback with its exact warning. Global and per-tool output limits are explicit.
Only the shared stage wrapper retries trusted transient failures; no automatic fallback occurs. Plan still has independent inventory and review.

Codex exec JSONL supplies no actual model identity: `actual_model=null` and
`model_evidence=requested_only` are mandatory, and the report warns that server routing
identity is unproven. `cli_model` records the actual requested CLI model, not sonnet.
This is an explicit acceptance exception to actual-model evidence in this Skill and
codex-relay; never describe it as equivalent to Claude init or proven cross-model
identity. A final report must follow complete exact frozen-material reads and a
single successful turn termination. Ordinary reasoning/progress is not final evidence.
Raw JSONL hashes and stage durations are recorded; idle timeout defaults to
900 seconds, so longer Responses silence may still fail. Do not invent maximum-silence data.

The Codex executor explicitly sets `model_reasoning_effort=medium`, matching the
existing Claude review effort. It preserves the official catalog's default xhigh
metadata. Initially omitting the explicit setting caused observed requests to use
xhigh, an unintended budget increase; local wire capture confirms the explicit
medium override and complete 12KiB material transport. This does not establish
that reasoning effort caused observed live silence, or that live latency is fixed.

### Codex 版本预检告警边界（2026-10-21）

`--version` 只接受唯一完整版本行；支持集合仍为 0.160.0 / 0.163.0。允许前后
至多一条精确 `WARNING: proceeding, even though we could not create PATH aliases: Operation not permitted (os error 1)`。
告警进入 capabilities 与既有 warnings 输出，原始日志及哈希保留；其他噪声、重复或
非零退出仍拒绝。此例外不用于正式 JSONL，也不证明受限环境的 exec 可运行。

## AGY reviewer under a Codex host

Select `--relay codex --channel agy` or save `codex_relay.review_channel=agy`.
Explicit `--model` takes precedence over `codex_relay.agy_review_model`. Model IDs are
1–128 ASCII letters, numbers, or `._:/-`, beginning with a letter or number.
`codex_relay.agy_review_effort` accepts `low`, `medium`, `high`, `xhigh`, or `max`.
Missing/null values use AGY CLI defaults. The local `agy` CLI uses its existing login
and requires a profile with no configured MCP servers or installed plugins.

AGY receives each stage's authorized frozen material in a fresh private directory
with `--mode plan --sandbox`. The runner verifies complete built-in `read_file`
coverage and rejects extra tools, denied actions and material changes. These controls
do not provide operating-system file or network isolation. Confirm authorization for
the selected material, including the tracked-path and status inventory, before
sending it. Host approval for external CLI execution still applies. AGY 1.5.31
disables plan command expansion when passed `--disable-slash-commands`; the runner
uses a fixed prompt prefix and requires the plan-mode init evidence.

An omitted CLI model identity is recorded as `actual_model=null` and
`model_evidence=requested_only`, with a warning about the requested or CLI default
model. Explicitly reported conflicts fail the run. No alternate reviewer is selected.
To roll back, select the previous review channel before reverting the code.

## Qoder subscription reviewer (explicit opt-in)

Select Qoder with `--channel qoder` or the saved `codex_relay.review_channel=qoder`
for `review.py plan|diff` and `bug_review.py`. On this channel, explicit `--model`
takes precedence over `codex_relay.qoder_review_model`; an omitted or null
setting defaults to `kmodel_latest`. Invalid selections stop preparation.

- `glm-5.4` (alias `glm5.4`) sends CLI model `GLM-5.4` and requires that same
  identity. Only qodercli 1.1.77 is admitted for this selection.
- `kimi-k3.1-pro`, `kimi-k3` and `kmodel_latest` all send CLI model
  `kmodel_latest` and require `Kimi-K3.1-Pro`. Versions 1.1.74 and 1.1.77
  remain admitted.

Every stage validates the init and each non-synthetic assistant identity. The
evidence establishes CLI identity; internal provider routing remains unobserved.
On 1.1.77, Kimi retains its verified `kmodel_latest` queue notifications.
For GLM-5.4, any queue notification ends the attempt immediately, with its
raw log retained, because the queue key remains unverified. Qoder uses the
existing login. Bounded stage retry follows same-source `core/MODEL_RETRY.md`.

Set the optional effort in the ai-anti JSON configuration.

```json
{"codex_relay": {"qoder_review_effort": "high"}}
```

Use exact values `high` or `max`. Omit the key or set it to `null` to use Qoder's default.
All Qoder stages and retries pass the configured value as `--reasoning-effort`.
The review manifest records the request as `requested_reasoning_effort`.

Before formal Qoder calls with known restricted host networking, follow same-source
`core/CLI_DISCIPLINE.md` → “Qoder 宿主联网权限”. CLI `dont_ask` governs material tools,
not host networking. Validated generic CLI 500 stops after one attempt with bounded
diagnostic evidence; it does not prove upstream failure or authorize a restart.

The 1.1.74 hidden isolation flags were previously verified. Version 1.1.77 passed
formal Kimi-K3.1-Pro Bug review and GLM-5.4 synthetic diff. See the compatibility
record for model- and stage-specific evidence. The runtime init must still show empty skills/plugins, `dontAsk`, and exactly one
connected materials server and `mcp__materials__read_material` tool. Hook events,
unknown execution tools, permission denials and mismatched models fail closed.
Native slash-command and agent names can remain visible; stage evidence records
them. This is neither empty context nor operating-system filesystem isolation.
Settings disable hooks, skills, skill shell execution and automatic memory; builtin
skills and setting sources are disabled, with an explicit read-only system prompt.

Both plan phases and frozen diff use ID-only materials. Qoder's original string
tool response and top-level text blocks must independently match frozen bytes
before normalization into the shared material audit. The existing empty-material
no-output wrapper remains accepted. Only 1.1.77 may also use that exact wrapper
for nonempty LF-only material; the top-level text blocks must still equal the
original frozen text, and size/hash checks remain unchanged. Spaces, tabs, CR and
Unicode whitespace receive no exception. This transport case has offline regression
and original-log replay coverage only. Every required block must
be fully read before a unique successful final result; post-final events fail.
Raw logs/hashes, timing, byte counts and credits are retained. Defaults are 1800
seconds total, 900 seconds idle and 2 MiB output per stage; whichever timeout expires first wins.
Cleanup targets only the new process group: poll before TERM and after its grace,
then KILL remaining descendants even if the leader exited. An EPERM race is
retried only if polling newly reaps the leader; real permission failures remain
failures. Independent formal plan/diff acceptance passed on 1.1.74 with Kimi-K3;
see `docs/COMPATIBILITY.md` for the measured evidence and its boundaries.

### Qwen4-Max selection

Token Plan review may select formal `qwen4-max` independently of implementation.
Codex Responses and the bounded Claude executor request high effort for that model;
Qwen3.8 and other existing routes retain medium. Codex writes known Qwen metadata into
the run output, text-only with no parallel tools/images/reasoning summaries; the review
65536-byte truncation and 32768-token tool output limits remain. Qwen4 fallback metadata
warnings fail closed. Other model behavior and CLI version pins remain unchanged.
Responses records requested effort and requested-only model evidence, never server identity.
Selecting an option does not prove account/region availability; perform authorized real
material/tool round trips separately. No default selection changes.


Token Plan 双订阅例外（用户明确授权，2026-11-16）：配置双槽且启用自动切换时，仅对尚未向 CLI 发送响应的真实 HTTP429 明确额度耗尽，在同模型、同通道、同请求内切换一次凭证。本逻辑运行后续阶段/attempt 持续使用备用；下一任务重新主优先。普通限流、认证失败、SSE 内错误、断流、账户绑定响应引用均不切换。包装器最终失败才判定本档失败；本会话已耗尽槽不得因进程重跑再次尝试。此例外不改变模型/通道降级顺序，不授权写任务进程重试；已经完成的工具与文件操作不得重复执行。
