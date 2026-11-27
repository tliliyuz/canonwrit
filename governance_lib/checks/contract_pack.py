"""契约漂移检查：契约文档、主题受管块与 guard 钩子副本必须与平台版本一致。"""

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

    blocks = dict(zip([item[0] for item in pack.TOPICS], pack.managed_blocks()))
    for name in pack.ENTRYPOINTS:
        path = root / name
        if not path.exists():
            continue  # 缺失由 entrypoints 检查报告，避免重复
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            failures.append(f"{name} 无法读取")
            continue
        for topic, expected_block in blocks.items():
            state = pack.block_state(text, topic, expected_block)
            if state == "missing":
                failures.append(f"{name} 缺少治理主题块 {topic}；运行 governance sync")
            elif state == "dangling":
                failures.append(
                    f"{name} 治理主题块 {topic} 缺少结束标记；需手动修复后运行 governance sync"
                )
            elif state == "stale":
                failures.append(
                    f"{name} 治理主题块 {topic} 与平台版本不一致；运行 governance sync"
                )

    hook_path = root / pack.GUARD_HOOK_TARGET
    if hook_path.exists():
        try:
            installed = hook_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            failures.append(f"{pack.GUARD_HOOK_TARGET} 无法读取")
        else:
            if installed != pack.guard_hook_text():
                failures.append(
                    f"{pack.GUARD_HOOK_TARGET} 与平台权威副本不一致；运行 governance sync"
                )
