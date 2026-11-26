"""Markdown 结构格式检查（排除前缀与编号文档取自配置）。"""

from __future__ import annotations

import re
from pathlib import Path

from ..context import CheckContext, is_excluded

LINK_RE = re.compile(r"\]\(([^)#\s]+)(#[^)]*)?\)")
ADR_NUMBERED_RE = re.compile(r"^#{2,3} [0-9]+(?:\.[0-9]+)?\. ")
ROADMAP_DECIMAL_RE = re.compile(r"^## M[0-9]+\.[0-9]+")
LEGACY_ADR_HEADING_RE = re.compile(
    r"^## (ADR 候选|建议决策|负责人裁决|当前裁决状态|可行方案|被否决方案)$"
)
ABSOLUTE_PATH_RE = re.compile(r"\]\((<?)(?:[A-Za-z]:[\\/]|/home/|/Users/)")


def run(ctx: CheckContext, failures: list[str]) -> None:
    root = ctx.repo.root
    excluded = ctx.config.excluded_prefixes
    if ctx.staged is not None:
        md_files = [
            path
            for path in ctx.staged
            if (path.endswith(".md") or path.startswith("docs/"))
            and not is_excluded(path, excluded)
        ]
        if not md_files:
            return
    else:
        md_files = ctx.repo.markdown_files(excluded)

    def report(message: str) -> None:
        failures.append(message)

    for relative in md_files:
        if (root / relative).exists():
            _check_structure(root, relative, report)

    numbered = [
        path
        for path in ctx.config.numbered_docs
        if ctx.staged is None or path in md_files
    ]
    for relative in numbered:
        _check_numbered_headings(root, relative, report)

    _check_links(root, md_files, report)
    _check_global_rules(root, md_files, ctx.config, report)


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


def _check_numbered_headings(root: Path, relative: str, report) -> None:
    lines = _read(root, relative)
    if lines is None:
        return
    fence = False
    expected = 1
    for line_number, raw_line in enumerate(lines, 1):
        line = raw_line.rstrip("\r")
        if line.startswith("```"):
            fence = not fence
            continue
        if fence or not line.startswith("## "):
            continue
        match = re.match(r"^## ([0-9]+)\. ", line)
        if not match:
            report(f"{relative}:{line_number} H2 必须使用连续整数编号")
            continue
        current = int(match.group(1))
        if current != expected:
            report(f"{relative}:{line_number} H2 期望编号 {expected}，实际 {current}")
        expected = current + 1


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
    adr_prefix = f"{config.decisions_dir}/ADR-"
    for relative in md_files:
        if not (relative.startswith(adr_prefix) and relative.endswith(".md")):
            continue
        lines = _read(root, relative)
        if lines and any(ADR_NUMBERED_RE.match(line) for line in lines):
            report(f"{relative} 的 ADR 章节使用了手工数字编号")
        if lines and any(LEGACY_ADR_HEADING_RE.match(line) for line in lines):
            report(f"{relative} 使用了未统一的历史章节名")

    roadmap = "docs/plans/ROADMAP.md"
    if roadmap in md_files:
        lines = _read(root, roadmap)
        if lines and any(ROADMAP_DECIMAL_RE.match(line) for line in lines):
            report("ROADMAP 使用了小数里程碑")

    agents = root / "AGENTS.md"
    claude = root / "CLAUDE.md"
    if agents.exists() and claude.exists() and agents.read_bytes() != claude.read_bytes():
        report("AGENTS.md 与 CLAUDE.md 不一致")