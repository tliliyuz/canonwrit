"""契约漂移检查：契约文档与入口受管块必须与平台版本一致。"""

from __future__ import annotations

from .. import pack
from ..context import CheckContext


def run(ctx: CheckContext, failures: list[str]) -> None:
    root = ctx.repo.root
    try:
        expected = pack.contract_doc_text()
    except OSError as exc:
        failures.append(f"平台契约文档不可读：{exc}")
        return
    doc = root / pack.CONTRACT_DOC
    if not doc.exists():
        failures.append(
            f"{pack.CONTRACT_DOC} 缺失；运行 governance sync 写入平台契约"
        )
    else:
        try:
            text = doc.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            failures.append(f"{pack.CONTRACT_DOC} 无法读取")
        else:
            if text != expected:
                failures.append(
                    f"{pack.CONTRACT_DOC} 与平台契约不一致；运行 governance sync"
                )

    for name in pack.ENTRYPOINTS:
        path = root / name
        if not path.exists():
            continue  # 缺失由 entrypoints 检查报告，避免重复
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            failures.append(f"{name} 无法读取")
            continue
        state = pack.block_state(text)
        if state == "missing":
            failures.append(f"{name} 缺少治理契约块；运行 governance sync")
        elif state == "dangling":
            failures.append(f"{name} 治理契约块缺少结束标记；需手动修复后运行 governance sync")
        elif state == "stale":
            failures.append(f"{name} 治理契约块与平台版本不一致；运行 governance sync")