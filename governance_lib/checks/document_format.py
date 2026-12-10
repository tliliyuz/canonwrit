"""Markdown 结构格式检查（排除前缀与编号文档取自配置）。"""

from __future__ import annotations

import re
from pathlib import Path

from .. import pack
from ..context import CheckContext, is_excluded

LINK_RE = re.compile(r"\]\(([^)#\s]+)(#[^)]*)?\)")
LINK_FULL_RE = re.compile(r"\[[^\]]*\]\([^)]*\)")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
ADR_NUMBERED_RE = re.compile(r"^#{2,3} [0-9]+(?:\.[0-9]+)?\. ")
ROADMAP_DECIMAL_RE = re.compile(r"^## M[0-9]+\.[0-9]+")
LEGACY_ADR_HEADING_RE = re.compile(
    r"^## (ADR 候选|建议决策|负责人裁决|当前裁决状态|可行方案|被否决方案)$"
)
ABSOLUTE_PATH_RE = re.compile(r"\]\((<?)(?:[A-Za-z]:[\\/]|/home/|/Users/)")
SECTION_BEGIN_RE = re.compile(
    r"^<!--\s*canonwrit:section:[\w.-]+\s+begin\s*-->\s*$"
)
SECTION_END_RE = re.compile(
    r"^<!--\s*canonwrit:section:[\w.-]+\s+end\s*-->\s*$"
)
DOC_NAME_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*(?:\.[a-z0-9]+)*\.md")
README_NAME_RE = re.compile(r"README(?:\.[a-z0-9]+)*\.md")
ADR_TOKEN_RE = re.compile(r"ADR-[0-9]{4}")
PLATFORM_ADR_PREFIX_RE = re.compile(r"(?:平台|platform|governance-platform|canonwrit)\s*$")
STANDARD_DOC_DIRS = (
    "docs",
    "docs/contracts",
    "docs/guides",
    "docs/plans",
    "docs/tech",
    "docs/decisions",
)


def run(ctx: CheckContext, failures: list[str]) -> None:
    root = ctx.repo.root
    excluded = ctx.config.excluded_prefixes
    paths = ctx.staged if ctx.staged is not None else ctx.repo.files()
    for path in paths:
        if not path.lower().endswith(".md"):
            continue
        name = Path(path).name
        if path in pack.ENTRYPOINTS or README_NAME_RE.fullmatch(name):
            continue
        if name.lower().startswith("readme."):
            failures.append(f"目录索引文件名必须为大写 README.md：{path}")
        elif not DOC_NAME_RE.fullmatch(name):
            failures.append(f"文档文件名须用小写字母、数字和连字符：{path}")
    if ctx.staged is not None:
        md_files = [
            path
            for path in ctx.staged
            if (path.endswith(".md") or path.startswith("docs/"))
            and not is_excluded(path, excluded)
        ]
    else:
        md_files = ctx.repo.markdown_files(excluded)

    def report(message: str) -> None:
        failures.append(message)

    # 目录索引是全仓事实，只在全量终验时检查。
    if ctx.staged is None:
        _check_directory_readmes(ctx, report)

    if ctx.staged is not None and not md_files:
        return

    for relative in md_files:
        if (root / relative).exists():
            _check_structure(root, relative, report)

    hosts = set(pack.section_docs())
    numbered: list[str] = []
    for path in ctx.config.numbered_docs:
        if path not in numbered:
            numbered.append(path)
    for path in pack.section_docs():
        # 目录索引保持语义标题；只有显式登记 numbered_docs 时才要求编号。
        if Path(path).name == "README.md":
            continue
        if path not in numbered:
            numbered.append(path)
    for relative in numbered:
        if ctx.staged is not None and relative not in md_files:
            continue
        _check_numbered_headings(root, relative, report, transparent=relative in hosts)

    _check_links(root, md_files, report)
    _check_global_rules(root, md_files, ctx.config, report)
    _check_adr_references(root, md_files, ctx.config, report)


def _read(root: Path, relative: str) -> list[str] | None:
    try:
        data = (root / relative).read_bytes()
    except FileNotFoundError:
        return None
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return text.split("\n")


def _check_structure(root: Path, relative: str, report) -> None:
    lines = _read(root, relative)
    if lines is None:
        report(f"{relative} 不存在或不是有效 UTF-8")
        return

    for line_number, raw_line in enumerate(lines, 1):
        line = raw_line.rstrip("\r")
        if any((ord(char) < 32 and char not in "\r\n") or ord(char) == 127 for char in line):
            report(f"{relative}:{line_number} 含控制字符")
        if "\t" in line:
            report(f"{relative}:{line_number} 含制表符；Markdown 使用空格缩进")

    fence = False
    h1_count = 0
    previous_level = 0
    for line_number, raw_line in enumerate(lines, 1):
        line = raw_line.rstrip("\r")
        if line.startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        heading = re.match(r"^(#+) ", line)
        if heading:
            level = len(heading.group(1))
            if level == 1:
                h1_count += 1
            if previous_level > 0 and level > previous_level + 1:
                report(f"{relative}:{line_number} 标题层级从 H{previous_level} 跳到 H{level}")
            previous_level = level
        if re.fullmatch(r"\*\*[^*]+\*\*[:：]?", line):
            report(f"{relative}:{line_number} 不得用加粗段首模拟标题")

    if h1_count != 1:
        report(f"{relative} 应有且仅有一个 H1，实际 {h1_count} 个")


def _check_numbered_headings(
    root: Path, relative: str, report, *, transparent: bool = False
) -> None:
    """H2 连续整数编号。

    `transparent=True` 用于受管章节宿主：`canonwrit:section:*` 标记界定的块内
    标题不占编号槽位，也不推进期望计数器；块外无编号 H2 仍报错。
    """
    lines = _read(root, relative)
    if lines is None:
        return
    fence = False
    in_section = False
    expected = 1
    for line_number, raw_line in enumerate(lines, 1):
        line = raw_line.rstrip("\r")
        if line.startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        if transparent and SECTION_BEGIN_RE.match(line):
            in_section = True
            continue
        if transparent and SECTION_END_RE.match(line):
            in_section = False
            continue
        if in_section:
            continue
        if not line.startswith("## "):
            continue
        match = re.match(r"^## ([0-9]+)\. ", line)
        if not match:
            report(f"{relative}:{line_number} H2 必须使用连续整数编号")
            continue
        current = int(match.group(1))
        if current != expected:
            report(f"{relative}:{line_number} H2 期望编号 {expected}，实际 {current}")
        expected = current + 1


def _check_directory_readmes(ctx: CheckContext, report) -> None:
    """标准文档目录含 Markdown 时必须提供 README.md 目录索引（DOCUMENT_FORMAT §3.3）。"""
    md_files = ctx.repo.markdown_files(ctx.config.excluded_prefixes)
    present = set(md_files)
    for directory in STANDARD_DOC_DIRS:
        readme = f"{directory}/README.md"
        prefix = f"{directory}/"
        members = [
            path for path in md_files if path.startswith(prefix) and path != readme
        ]
        if members and readme not in present:
            report(
                f"{directory}/ 含 {len(members)} 个 Markdown 文件但缺少 README.md 目录索引；"
                "按 DOCUMENT_FORMAT §3.3 补「本目录职责、文件索引、阅读顺序」"
            )


def _check_adr_references(root: Path, md_files: list[str], config, report) -> None:
    """现行文档正文中的 ADR 编号必须是相对链接或标注平台来源。"""
    adr_prefix = f"{config.decisions_dir}/"
    for relative in md_files:
        if relative.startswith(adr_prefix) or relative.startswith("docs/plans/"):
            continue
        if relative in config.history_docs:
            continue
        lines = _read(root, relative)
        if lines is None:
            continue
        fence = False
        for line_number, raw_line in enumerate(lines, 1):
            line = raw_line.rstrip("\r")
            if line.startswith("```"):
                fence = not fence
                continue
            if fence:
                continue
            scan = LINK_FULL_RE.sub("", INLINE_CODE_RE.sub("", line))
            for match in ADR_TOKEN_RE.finditer(scan):
                if PLATFORM_ADR_PREFIX_RE.search(scan[: match.start()]):
                    continue
                report(
                    f"{relative}:{line_number} 裸写 {match.group(0)} 编号；"
                    "请改为相对链接，或标注「平台 ADR-NNNN」表明来源"
                )


def _check_links(root: Path, md_files: list[str], report) -> None:
    for relative in md_files:
        lines = _read(root, relative)
        if lines is None:
            continue
        for line_number, line in enumerate(lines, 1):
            if ABSOLUTE_PATH_RE.search(line):
                report(f"{relative}:{line_number} 引用了绝对路径；仓库内链接必须用相对路径")
            for match in LINK_RE.finditer(line):
                target = match.group(1)
                if target.startswith(("http://", "https://", "mailto:", "/", "#")):
                    continue
                resolved = (root / Path(relative).parent / target.split("#", 1)[0]).resolve()
                try:
                    resolved.relative_to(root)
                except ValueError:
                    report(f"{relative} 引用了仓库外相对路径 {target}")
                    continue
                if not resolved.exists():
                    report(f"{relative} 引用了不存在的相对路径 {target}")


def _check_global_rules(root: Path, md_files: list[str], config, report) -> None:
    adr_prefix = f"{config.decisions_dir}/adr-"
    for relative in md_files:
        if not (relative.startswith(adr_prefix) and relative.endswith(".md")):
            continue
        lines = _read(root, relative)
        if lines and any(ADR_NUMBERED_RE.match(line) for line in lines):
            report(f"{relative} 的 ADR 章节使用了手工数字编号")
        if lines and any(LEGACY_ADR_HEADING_RE.match(line) for line in lines):
            report(f"{relative} 使用了未统一的历史章节名")

    roadmap = "docs/plans/roadmap.md"
    if roadmap in md_files:
        lines = _read(root, roadmap)
        if lines and any(ROADMAP_DECIMAL_RE.match(line) for line in lines):
            report("ROADMAP 使用了小数里程碑")

    agents = root / "AGENTS.md"
    claude = root / "CLAUDE.md"
    if agents.exists() and claude.exists() and agents.read_bytes() != claude.read_bytes():
        report("AGENTS.md 与 CLAUDE.md 不一致")