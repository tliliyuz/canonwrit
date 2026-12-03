"""契约漂移检查：清单声明的受管内容必须与平台版本逐字一致。

完备性（清单与安装结果是否一一对应）由 `manifest_complete` 负责；本检查只比对
已登记内容是否漂移，避免两处重复报告同一缺项。
"""

from __future__ import annotations

from .. import pack
from ..context import CheckContext


def run(ctx: CheckContext, failures: list[str]) -> None:
    root = ctx.repo.root
    language = ctx.config.language

    for spec in pack.managed_docs():
        try:
            expected = pack.managed_doc_text(spec.path, language)
        except OSError as exc:
            failures.append(f"平台受管文档 {spec.path} 不可读：{exc}")
            continue
        path = root / spec.path
        if not path.exists():
            failures.append(f"{spec.path} 缺失；运行 canonwrit sync 写入平台版本")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            failures.append(f"{spec.path} 无法读取")
        else:
            if text != expected:
                failures.append(
                    f"{spec.path} 与平台版本不一致；运行 canonwrit sync"
                )

    for host in pack.hosts():
        path = root / host.path
        if not path.exists():
            # 入口缺失由 entrypoints 检查报告；审查命令缺失属于 owner 的选择。
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            failures.append(f"{host.path} 无法读取")
            continue
        for topic in host.topics:
            expected_block = pack.render_block(topic, ctx.config)
            state = pack.block_state(text, topic, expected_block)
            if state == "dangling":
                failures.append(
                    f"{host.path} 治理主题块 {topic} 缺少结束标记；需手动修复后运行 canonwrit sync"
                )
            elif state == "stale":
                failures.append(
                    f"{host.path} 治理主题块 {topic} 与平台版本不一致；运行 canonwrit sync"
                )

    for spec in pack.sections():
        path = root / spec.doc
        if not path.exists():
            # 宿主文档缺失由 manifest_complete 报告。
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            failures.append(f"{spec.doc} 无法读取")
            continue
        key, expected = pack.render_section(spec, language)
        state = pack.block_state(text, key, expected)
        if state == "dangling":
            failures.append(
                f"{spec.doc} 受管章节 {spec.topic} 缺少结束标记；需手动修复后运行 canonwrit sync"
            )
        elif state == "stale":
            failures.append(
                f"{spec.doc} 受管章节 {spec.topic} 与平台版本不一致；运行 canonwrit sync"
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
                    f"{pack.GUARD_HOOK_TARGET} 与平台权威副本不一致；运行 canonwrit sync"
                )