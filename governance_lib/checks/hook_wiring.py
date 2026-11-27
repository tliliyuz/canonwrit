"""钩子接线检查：治理钩子的存在、入口统一与跨 shell 覆盖。

- `.pre-commit-config.yaml`：三层治理钩子存在且入口统一为 `python -m governance_lib`。
- `.claude/settings.json`：注册了 guard 钩子时，matcher 必须同时覆盖 Bash 与 PowerShell，
  否则 Windows 上用另一种 shell 跑 git 可绕过门禁（规格：2026-11-27 治理完备性规格）。
"""

from __future__ import annotations

import json
import re

from ..context import CheckContext
from ..hooks import MODULE_ENTRY

PRE_COMMIT_FILE = ".pre-commit-config.yaml"
SETTINGS_FILE = ".claude/settings.json"
GUARD_MARKER = "guard-git-write"

# 三个治理钩子的关键片段：id 与其 stages。
EXPECTED_HOOKS = (
    ("governance-commit-msg", "commit-msg"),
    ("governance-staged-fast", "pre-commit"),
    ("governance-verify", "pre-push"),
)

# 允许的入口形式：`python -m governance_lib ...`（ADR-0004）。
MODULE_ENTRY_RE = re.compile(r"entry:\s*python -m governance_lib\b")


def run(ctx: CheckContext, failures: list[str]) -> None:
    _check_pre_commit(ctx, failures)
    _check_settings(ctx, failures)


def _check_pre_commit(ctx: CheckContext, failures: list[str]) -> None:
    path = ctx.repo.root / PRE_COMMIT_FILE
    if not path.exists():
        return  # 尚未接线：由 entrypoints/骨架提示，不在此报错
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        failures.append(f"{PRE_COMMIT_FILE} 无法读取")
        return

    for hook_id, stage in EXPECTED_HOOKS:
        pattern = re.compile(
            rf"- id:\s*{re.escape(hook_id)}\n(?:(?!      - id:).)*?stages:\s*\[{re.escape(stage)}\]",
            re.DOTALL,
        )
        match = pattern.search(text)
        if not match:
            failures.append(
                f"{PRE_COMMIT_FILE} 缺少治理钩子 {hook_id}（stages: [{stage}]）；"
                f"运行 governance hooks 查看标准片段"
            )
            continue
        block = match.group(0)
        if not MODULE_ENTRY_RE.search(block):
            failures.append(
                f"{PRE_COMMIT_FILE} 的 {hook_id} 入口不是「{MODULE_ENTRY}」形式；"
                f"ADR-0004 要求统一模块入口，运行 governance hooks 查看标准片段"
            )


def _check_settings(ctx: CheckContext, failures: list[str]) -> None:
    path = ctx.repo.root / SETTINGS_FILE
    if not path.exists():
        return  # 未配置 Claude 钩子：跳过
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        failures.append(f"{SETTINGS_FILE} 无法解析为 JSON")
        return
    matchers: list[str] = []
    entries = data.get("hooks", {}).get("PreToolUse", [])
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict):
            continue
        hooks = entry.get("hooks", [])
        commands = " ".join(
            str(hook.get("command", "")) for hook in hooks if isinstance(hook, dict)
        )
        if GUARD_MARKER in commands:
            matchers.append(str(entry.get("matcher", "")).lower())
    if not matchers:
        return  # 未注册 guard 钩子：由模板与文档提示
    joined = " ".join(matchers)
    shells = (("bash", "Bash"), ("powershell", "PowerShell"))
    for needle, label in shells:
        if needle not in joined:
            failures.append(
                f"{SETTINGS_FILE} 的 guard 钩子 matcher 未覆盖 {label}；"
                f"Windows 上用未覆盖的 shell 运行 git 会绕过门禁，"
                f"请为新 shell 增加同一条 guard 钩子"
            )
