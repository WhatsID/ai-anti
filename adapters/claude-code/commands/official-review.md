---
description: 让已配置的官方模型交叉评审方案或增量，支持 --channel qwen_token_plan 或 official_api
---

参数 `$ARGUMENTS`，用法如下。

- `/official-review plan <方案路径> [--channel qwen_token_plan|official_api]`
- `/official-review diff [--channel qwen_token_plan|official_api]`

省略 `--channel` 时选 `official_api`。令 `channel` 为所选档，将它作为预检脚本的唯一参数，
并传给下文两种调用。订阅档读 `claude_relay.qwen_token_plan_review`，官方 API 档读
`claude_relay.official_review`。预检和执行使用同一档位，防止订阅档回退时再次送到同一订阅。
按 [外部 CLI 调用纪律](../../../core/CLI_DISCIPLINE.md) 执行，由主模型按
[共用评审原则](../../../core/REVIEW_PRINCIPLES.md) R3 预检。入口自行注入各模式所需的原则原文。

送审编排者用同一段 Python 解析已安装命令链接并校验评审配置。机制根路径可能含空格。

```python
import os
from pathlib import Path
import sys

config_dir = Path(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude").expanduser()
command_source = (config_dir / "commands" / "official-review.md").resolve()
ai_anti_root = command_source.parents[3]
core = ai_anti_root / "core" / "REVIEW_PRINCIPLES.md"
if not core.is_file() or not os.access(core, os.R_OK):
    raise SystemExit(f"停止送审：无法读取 {core}")
sys.path.insert(0, str(ai_anti_root / "adapters/codex/skills/claude-review/scripts"))
from ai_anti_config import ConfigError, claude_review_tier, load

channel = sys.argv[1]
try:
    selected = claude_review_tier(load(), channel)
except ConfigError as exc:
    raise SystemExit(f"停止送审：配置错误：{exc}") from None
if selected is None:
    raise SystemExit(f"{channel} 档不可用：配置缺失")
print(selected["service"], selected["model"], selected["legacy_selection"])
```

调用前按选定的接收方核对外发授权。送审材料包括需求和方案（plan 模式）、选定的文件及其增量
（diff 模式），以及全仓 `tracked-paths.txt` 和 `git-status.txt`（含未跟踪文件名）。
两份全仓清单合计超过 2 MiB 时，入口会在调用模型前拒绝，按本档不可用报告。
按 R3 选定材料与部署规模。plan 先确认同名 `.request.md` 可用。diff 先核对任务改动清单，
包括已暂存、未暂存和未跟踪文件。隔离实施的 diff 必须将实际承载改动的候选工作树根作为 `--repo`。

每次调用都为 `--out` 选一个仓库外、此前从未存在的目录。遇到冲突追加 `-2`、`-3` 等后缀，
只核验本次目录。日志也写到未占用的同级文件，按外部 CLI 调用纪律监控执行。

```bash
python3 "<机制根>/adapters/codex/skills/claude-review/scripts/review.py" plan --repo "<仓库根>" \
  --plan "<方案路径>" --files <选定源码…> --scale "<部署规模>" \
  --out "<scratchpad>/official-review-<本次唯一后缀>" --relay claude --channel "$channel" \
  > "<scratchpad>/official-review-<本次唯一后缀>.log" 2>&1 < /dev/null
python3 "<机制根>/adapters/codex/skills/claude-review/scripts/review.py" diff --repo "<被评审工作树根>" \
  --files <改动文件…> --scale "<部署规模>" \
  --out "<scratchpad>/official-review-<本次唯一后缀>" --relay claude --channel "$channel" \
  > "<scratchpad>/official-review-<本次唯一后缀>.log" 2>&1 < /dev/null
```

配置缺失或入口因凭证缺失而退出 2，报告本档不可用。配置损坏时停止并报告错误。
缺少有效产物或证据的调用按失败报告。本档只报告本档成败，降档由主模型按配置顺序决定。

成功须核对以下证据。

1. 本次退出码为 0。
2. `status.json` 的 `status == "completed"`、`completed == true`、`relay == "claude"`。
   `route_channel` 等于所选档，`legacy_selection` 与预检一致。
   `service` 与 `requested_model` 符合送审配置，`actual_model == null`，
   `model_evidence == "requested_only"`。
3. `manifest.json` 的 `status == "completed"`，`relay`、`service`、`requested_model`、
   `route_channel`、`legacy_selection` 与
   status 一致。核对 `repo`、`head` 和文件清单与本次送审范围一致，diff 以候选基线为准。
4. plan 的 `manifest.stages` 包含 `inventory` 和 `review`。按材料注册表核对两阶段日志中的
   完整读取证据。独立清单须读完 request，方案评审须读完 request 和方案。缺少任一必读材料时整轮作废。
   diff 的 `manifest.stages` 只有 `review`。按 `manifest.sources.review` 重组冻结的
   `scope-changes.jsonl`，核对覆盖所列文件。

完整读取 `report.md`，按 R6 逐条裁决。汇报写明 `route_channel`。
当 `service=token_plan` 时标注「官方评审 · 订阅（千问 Token Plan）· `<model>`（requested_only）」。
当 `service` 为 `qwen`、`kimi` 或 `deepseek` 时标注「官方评审 · 官方 API（`<厂商>`）· `<model>`（requested_only）」，
厂商分别填千问按量、Kimi、DeepSeek。`legacy_selection == true` 时追加「（旧写法）」。
执行器按型号设置思考深度，例如 `qwen4-max` 为 `high`、`kimi-k3` 为 `medium`。
R3 风险档不改变此值，汇报以各阶段记录中的 `requested_effort` 为准。
