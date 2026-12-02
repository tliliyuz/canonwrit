"""退役残留检查：`[[retire]]` 登记的同源旧脚本不得残留（ADR-0021）。

`sync` 负责删除登记路径的文件并移除 `.pre-commit-config.yaml` 中引用它的钩子
条目；未执行 `sync` 的消费仓在本检查失败，提示运行 `governance sync` 清理。
"""

from __future__ import annotations

from .. import pack
from ..context import CheckContext

HOOK_FILE = pack.RETIRE_HOOK_FILE


def run(ctx: CheckContext, failures: list[str]) -> None:
    for spec in pack.retirements():
        if (ctx.repo.root / spec.path).exists():
            failures.append(
                f"{spec.path} 已退役（同源：{spec.superseded_by}）；"
                "运行 governance sync 清理"
            )
    hook_path = ctx.repo.root / HOOK_FILE
    if not hook_path.exists():
        return
    try:
        text = hook_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        failures.append(f"{HOOK_FILE} 无法读取")
        return
    for spec in pack.retirements():
        if spec.path in text:
            failures.append(
                f"{HOOK_FILE} 仍引用已退役脚本 {spec.path}；运行 governance sync 清理"
            )
