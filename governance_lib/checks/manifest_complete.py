"""清单完备性检查：清单声明的搬运单元必须与安装结果一一对应。

门禁此前只验证「已登记内容是否漂移」，无法发现清单缺项与入口里的未登记块。
本检查补上这层：源文件存在且非空；每个宿主的主题集合与清单一致；受管章节
标记集合与清单一致；骨架模板存在；退役迁移台账的源、路径型承接目标和活动文档/配置
引用必须有效（ADR-0007、ADR-0011）。内容是否漂移由 `contract_pack` 负责。
"""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from .. import pack, scaffold
from ..context import CheckContext

# 受管标记只识别新命名空间（ADR-0026 阶段三）：旧名视为普通正文，不算已登记。
BLOCK_RE = re.compile(r"<!-- canonwrit:([a-z0-9:-]+) begin -->")
SECTION_RE = re.compile(r"<!-- canonwrit:section:([a-z0-9-]+) begin -->")


def run(ctx: CheckContext, failures: list[str]) -> None:
    try:
        manifest = pack.load_manifest(
            pack.active_platform_root() / "policy" / "manifest.toml"
        )
    except (OSError, ValueError, KeyError) as exc:
        failures.append(f"policy/manifest.toml 无法解析：{exc}")
        return

    # 平台仓自身要求双语齐备；消费仓只要求仓声明语言的变体存在（ADR-0028）。
    declared = ctx.config.language
    bilingual = _is_platform_repo(ctx)
    languages = tuple(pack.LANGUAGES) if bilingual else (declared,)

    _check_sources(manifest, languages, failures)
    _check_host_locales(manifest, languages, failures)
    if not bilingual:
        _check_residue(manifest, declared, ctx.repo.root, failures)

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
        for language in languages:
            if (
                scaffold.template_for(
                    relative, language, platform_root=pack.active_platform_root()
                )
                is None
            ):
                failures.append(
                    f"骨架 {relative} 缺少 {language} 模板；init 无法写出该语言的骨架"
                )

    _check_retires(manifest, root, failures)
    if not bilingual:
        _check_migration_references(manifest, ctx.repo, failures)


def _check_retires(manifest, root: Path, failures: list[str]) -> None:
    """退役迁移台账：登记路径与引用它的钩子都不得残留（ADR-0007）。

    钩子残留按「sync 是否还会改动它」判定：非 exclude 字段的引用会让整条钩子被
    删除，exclude 里的引用会让对应分支被剪除；两者都算未清理的残留。
    """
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
        markers = pack.retire_markers(spec.path)
        _, removed = pack.remove_hook_entries(text, markers)
        _, pruned, _ = pack.prune_retired_hook_excludes(text, (spec.path,))
        if removed or pruned:
            failures.append(
                f"{pack.RETIRE_HOOK_FILE} 仍引用已退役内容 {spec.path}；"
                "运行 canonwrit sync 清理"
            )


def _check_migration_references(manifest, repo, failures: list[str]) -> None:
    """核对迁移目标存在，并阻止活动文档或配置继续引用退役路径。"""
    for spec in manifest.retires:
        target = spec.superseded_by.strip()
        if _looks_like_repo_path(target):
            posix = PurePosixPath(target.replace("\\", "/"))
            target_path = repo.root / Path(*posix.parts)
            if (
                posix.is_absolute()
                or ".." in posix.parts
                or not target_path.exists()
            ):
                failures.append(
                    f"退役映射 {spec.path} 的承接路径 {target} 不存在或越出仓库；"
                    "请修正 policy/manifest.toml"
                )

    history_prefixes = ("docs/changelog.md", "docs/decisions/", "docs/plans/")
    checked_suffixes = {".md", ".toml", ".yaml", ".yml", ".json", ".ini", ".cfg"}
    for relative in repo.files():
        if relative == pack.RETIRE_HOOK_FILE:
            continue  # 钩子中的残留由 _check_retires 按清理语义报告
        if relative == history_prefixes[0] or relative.startswith(
            history_prefixes[1:]
        ):
            continue  # 历史、决策与迁移规格允许记录旧路径
        if Path(relative).suffix.lower() not in checked_suffixes:
            continue
        text = repo.read(relative)
        if text is None:
            continue
        for spec in manifest.retires:
            if any(marker in text for marker in pack.retire_markers(spec.path)):
                failures.append(
                    f"{relative} 仍引用已退役路径 {spec.path}；"
                    "请人工更新有效文档或配置中的迁移引用"
                )


def _looks_like_repo_path(value: str) -> bool:
    """只把明确的相对路径当作承接路径，普通检查器名称不在此列。"""
    return bool(value) and not any(char.isspace() for char in value) and (
        "/" in value or "\\" in value
    )


def _is_platform_repo(ctx: CheckContext) -> bool:
    """被检查的仓是否就是平台检出（双语齐备的对象）。"""
    try:
        return Path(ctx.repo.root).resolve() == pack.active_platform_root().resolve()
    except OSError:
        return False


def _check_sources(
    manifest, languages: tuple[str, ...], failures: list[str]
) -> None:
    for spec in manifest.entries:
        _check_spec_sources(
            spec.sources, f"入口主题 {spec.topic}", languages, failures
        )
    for spec in manifest.docs:
        _check_spec_sources(
            spec.sources, f"受管文档 {spec.path}", languages, failures
        )
    for spec in manifest.sections:
        _check_spec_sources(
            spec.sources, f"受管章节 {spec.doc}#{spec.topic}", languages, failures
        )


def _check_spec_sources(
    sources, label: str, languages: tuple[str, ...], failures: list[str]
) -> None:
    for language in languages:
        try:
            path = sources.for_language(language)
        except ValueError:
            failures.append(f"{label} 缺少 {language} 变体；检查 policy/manifest.toml 的 sources")
            continue
        _check_source(path, f"{label}（{language}）", failures)


def _check_host_locales(
    manifest, languages: tuple[str, ...], failures: list[str]
) -> None:
    """命令宿主的标题与职责说明必须覆盖要求的语言，不能回退成中文。"""
    for host in manifest.hosts:
        if not host.path.startswith(pack.COMMAND_DIR):
            continue
        for language in languages:
            if language not in host.titles:
                failures.append(
                    f"命令宿主 {host.path} 缺少 {language} 标题；检查 policy/manifest.toml 的 titles"
                )
            if language not in host.intros:
                failures.append(
                    f"命令宿主 {host.path} 缺少 {language} 职责说明；检查 policy/manifest.toml 的 intros"
                )


def _check_residue(
    manifest, declared: str, root: Path, failures: list[str]
) -> None:
    """仓声明语言之外的变体不得残留在受管内容里（ADR-0028）。

    同路径不同内容，残留只能通过逐字比对另一语言平台源发现；发现即说明该文件
    仍是旧语言版本，`sync` 会按声明语言刷新。
    """
    others = [language for language in pack.LANGUAGES if language != declared]
    if not others:
        return
    from ..config import Config

    for spec in manifest.docs:
        text = _read_installed(root / spec.path)
        if text is None:
            continue
        for other in others:
            try:
                other_text = pack.managed_doc_text(spec.path, other)
            except (KeyError, ValueError, OSError):
                continue
            if text == other_text:
                failures.append(
                    f"{spec.path} 内容是 {other} 变体，与仓声明 language={declared} 不符（语言残留）"
                )
                break

    for host in manifest.hosts:
        text = _read_installed(root / host.path)
        if text is None:
            continue
        for topic in host.topics:
            try:
                span = pack.find_block(text, topic)
            except ValueError:
                continue
            if span is None:
                continue
            installed = text[span[0] : span[1]]
            for other in others:
                try:
                    other_block = pack.render_block(topic, Config(language=other))
                except (KeyError, ValueError, OSError):
                    continue
                if installed == other_block:
                    failures.append(
                        f"{host.path} 的主题块 {topic} 是 {other} 变体，"
                        f"与仓声明 language={declared} 不符（语言残留）"
                    )
                    break

    for spec in manifest.sections:
        text = _read_installed(root / spec.doc)
        if text is None:
            continue
        key = f"section:{spec.topic}"
        try:
            span = pack.find_block(text, key)
        except ValueError:
            continue
        if span is None:
            continue
        installed = text[span[0] : span[1]]
        for other in others:
            try:
                _, expected = pack.render_section(spec, other)
            except (KeyError, ValueError, OSError):
                continue
            if installed == expected:
                failures.append(
                    f"{spec.doc} 的受管章节 {spec.topic} 是 {other} 变体，"
                    f"与仓声明 language={declared} 不符（语言残留）"
                )
                break


def _read_installed(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def _check_source(path: Path, label: str, failures: list[str]) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        failures.append(f"{label} 的源文件不可读：{exc}")
        return
    if not text.strip():
        failures.append(f"{label} 的源文件为空")
