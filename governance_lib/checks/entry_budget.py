"""入口预算检查：AGENTS.md/CLAUDE.md 行数受限，块外不得随意新增章节。

入口文件与 ADR 一样是受治理对象：总行数有上限，受管块之外的二级标题只允许
「## 本仓专属」，且该块自身也有行数上限。通用标准属于 `docs/` 下的权威文档，
不能堆进入口；需要改入口时走平台 `sync`，不要手改。
"""

from __future__ import annotations

from ..context import CheckContext

ENTRYPOINTS = ("AGENTS.md", "CLAUDE.md")
# 块外唯一允许的二级标题随仓声明语言（ADR-0028）。
OWNER_HEADING = {"zh": "## 本仓专属", "en": "## Repository-specific"}
BLOCK_PREFIXES = ("<!-- canonwrit:", "<!-- governance:")


def run(ctx: CheckContext, failures: list[str]) -> None:
    root = ctx.repo.root
    max_lines = ctx.config.entry_max_lines
    max_owner_lines = ctx.config.entry_max_owner_lines
    owner_heading = OWNER_HEADING.get(ctx.config.language, OWNER_HEADING["zh"])
    owner_label = owner_heading.removeprefix("## ")

    for name in ENTRYPOINTS:
        path = root / name
        if not path.exists():
            # 入口缺失由 entrypoints 检查报告。
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            failures.append(f"{name} 无法读取")
            continue

        lines = text.split("\n")
        if lines and lines[-1] == "":
            lines = lines[:-1]
        total = len(lines)
        if total > max_lines:
            failures.append(
                f"{name} 共 {total} 行，超过上限 {max_lines}；"
                "通用标准应放在 docs/ 下的权威文档，入口只保留硬约束与索引"
            )

        owner_start: int | None = None
        in_block = False
        for index, raw_line in enumerate(lines):
            line = raw_line.rstrip("\r")
            if _is_marker(line, "begin"):
                in_block = True
                continue
            if _is_marker(line, "end"):
                in_block = False
                continue
            if in_block or not line.startswith("## "):
                continue
            if line.strip() == owner_heading:
                owner_start = index
            else:
                failures.append(
                    f"{name}:{index + 1} 受管块外出现二级标题「{line.strip()}」；"
                    f"本仓内容只放入「{owner_label}」，通用内容由 canonwrit sync 维护"
                )

        if owner_start is not None:
            owner_lines = total - owner_start
            if owner_lines > max_owner_lines:
                failures.append(
                    f"{name} 的「{owner_label}」共 {owner_lines} 行，超过上限 "
                    f"{max_owner_lines}；详细说明应移到 docs/ 下的权威文档"
                )


def _is_marker(line: str, kind: str) -> bool:
    return (
        line.startswith(BLOCK_PREFIXES)
        and line.endswith(" -->")
        and f" {kind} " in line
    )