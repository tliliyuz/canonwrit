"""清单完备性检查：清单声明的搬运单元必须与安装结果一一对应。

门禁此前只验证「已登记内容是否漂移」，无法发现清单缺项与入口里的未登记块。
本检查补上这层：源文件存在且非空；每个宿主的主题集合与清单一致；受管章节
标记集合与清单一致；骨架模板存在；退役迁移台账登记的路径与引用钩子不得残留
（ADR-0021）。内容是否漂移由 `contract_pack` 负责。
"""

from __future__ import annotations

import re
from pathlib import Path

from .. import pack, scaffold
from ..context import CheckContext

# 受管标记双识别（ADR-0026 阶段二）：新名与旧名都算已登记，迁移窗口内不误报。
BLOCK_RE = re.compile(r"<!-- (?:canonwrit|governance):([a-z0-9:-]+) begin -->")
SECTION_RE = re.compile(
    r"<!-- (?:canonwrit|governance):section:([a-z0-9-]+) begin -->"
)


def run(ctx: CheckContext, failures: list[str]) -> None:
    try:
        manifest = pack.load_manifest(
            pack.active_platform_root() / "policy" / "manifest.toml"
        )
    except (OSError, ValueError, KeyError) as exc:
        failures.append(f"policy/manifest.toml 无法解析：{exc}")
        return

    _check_sources(manifest, failures)

    registered_entries = {spec.topic for spec in manifest.entries}
    for host in manifest.hosts:
        for topic in host.topics:
            if topic not in registered_entries:
                failures.append(
                    f"宿主 {host.path} 登记的主题 {topic} 没有对应的入口条目；检查 policy/manifest.toml"
                )

    used = {topic for host in manifest.hosts for topic in host.topics}
    for spec in manifest.entries:
        if spec.topic not in used:
            failures.append(
                f"入口条目 {spec.topic} 未被任何宿主引用；删除条目或补上宿主"
            )

    root = ctx.repo.root
    for host in manifest.hosts:
        path = root / host.path
        if not path.exists():
            if host.path in pack.ENTRYPOINTS:
                continue  # 入口缺失由 entrypoints 检查报告
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            failures.append(f"{host.path} 无法读取")
            continue
        found = {match.group(1) for match in BLOCK_RE.finditer(text)}
        for topic in sorted(found - set(host.topics)):
            failures.append(
                f"{host.path} 含未登记主题块 {topic}；通用规范只能由清单声明，"
                "迁移旧块后运行 canonwrit sync"
            )
        for topic in host.topics:
            if topic not in found:
                failures.append(
                    f"{host.path} 缺少登记主题块 {topic}；运行 canonwrit sync"
                )

    for doc in pack.section_docs():
        path = root / doc
        if not path.exists():
            failures.append(f"受管章节宿主文档 {doc} 缺失；运行 init/sync 重建")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            failures.append(f"{doc} 无法读取")
            continue
        expected = {spec.topic for spec in pack.sections_for(doc)}
        found = set(SECTION_RE.findall(text))
        for topic in sorted(found - expected):
            failures.append(
                f"{doc} 含未登记受管章节 {topic}；检查 policy/manifest.toml"
            )
        for topic in sorted(expected - found):
            failures.append(f"{doc} 缺少受管章节 {topic}；运行 canonwrit sync")

    for relative in manifest.scaffolds:
        if scaffold.template_for(relative) is None:
            failures.append(
                f"骨架 {relative} 没有对应模板；init 无法写出，检查 scaffold.TEMPLATES"
            )

    _check_retires(manifest, root, failures)


def _check_retires(manifest, root: Path, failures: list[str]) -> None:
    """退役迁移台账：登记路径与引用它的钩子都不得残留（ADR-0021）。"""
    if not manifest.retires:
        return
    for spec in manifest.retires:
        if (root / spec.path).exists():
            failures.append(
                f"{spec.path} 已退役（同源：{spec.superseded_by}）；"
                "运行 canonwrit sync 清理"
            )
    hook_path = root / pack.RETIRE_HOOK_FILE
    if not hook_path.exists():
        return
    try:
        text = hook_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        failures.append(f"{pack.RETIRE_HOOK_FILE} 无法读取")
        return
    for spec in manifest.retires:
        if spec.path in text:
            failures.append(
                f"{pack.RETIRE_HOOK_FILE} 仍引用已退役脚本 {spec.path}；"
                "运行 canonwrit sync 清理"
            )


def _check_sources(manifest, failures: list[str]) -> None:
    for spec in manifest.entries:
        _check_source(spec.source, f"入口主题 {spec.topic}", failures)
    for spec in manifest.docs:
        _check_source(spec.source, f"受管文档 {spec.path}", failures)
    for spec in manifest.sections:
        _check_source(spec.source, f"受管章节 {spec.doc}#{spec.topic}", failures)


def _check_source(path: Path, label: str, failures: list[str]) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        failures.append(f"{label} 的源文件不可读：{exc}")
        return
    if not text.strip():
        failures.append(f"{label} 的源文件为空")