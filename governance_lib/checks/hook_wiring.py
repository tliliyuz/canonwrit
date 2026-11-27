"""钩子接线检查：`.pre-commit-config.yaml` 的治理钩子存在且入口统一。"""

from __future__ import annotations

import re

from ..context import CheckContext
from ..hooks import MODULE_ENTRY

PRE_COMMIT_FILE = ".pre-commit-config.yaml"

# 三个治理钩子的关键片段：id 与其 stages。
EXPECTED_HOOKS = (
    ("governance-commit-msg", "commit-msg"),
    ("governance-staged-fast", "pre-commit"),
    ("governance-verify", "pre-push"),
)

# 允许的入口形式：`python -m governance_lib ...`（ADR-0004）。
MODULE_ENTRY_RE = re.compile(r"entry:\s*python -m governance_lib\b")


def run(ctx: CheckContext, failures: list[str]) -> None:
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
