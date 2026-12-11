"""Markdown 文档权威归属、敏感值与历史行检查。"""

from __future__ import annotations

import re
from pathlib import Path

from ..context import CheckContext, is_excluded

HISTORY_RE = re.compile(
    r"(?:\b20\d{2}-\d{2}-\d{2}\b.*(?:RED|GREEN|passed|failed|通过|失败)|"
    r"(?:commit|提交|hash|哈希)\s*[:：]?\s*[0-9a-f]{7,})"
)
SECRET_LINE_RE = re.compile(
    r"(?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key)\s*[:=]\s*[^\s`'\"<>)]{6,}",
    re.IGNORECASE,
)


def run(ctx: CheckContext, failures: list[str]) -> None:
    config = ctx.config
    excluded = config.excluded_prefixes
    decisions_prefix = f"{config.decisions_dir}/"
    is_history_path = lambda path: path in config.history_docs or (
        path.startswith(decisions_prefix)
        and path.lower().endswith(".md")
        and Path(path).name.lower() != "readme.md"
    )

    if ctx.staged is not None:
        if not ctx.staged:
            return
        additions = {
            path: lines
            for path, lines in ctx.repo.added_lines(markdown_only=True).items()
            if not is_excluded(path, excluded)
        }
        new_files = (
            {path for path in ctx.staged if path.lower().endswith(".md")}
            if not ctx.repo.is_git()
            else set(ctx.repo.staged_files())
        )
        if not additions:
            return
        for path, lines in additions.items():
            _check_lines(
                ctx,
                path,
                lines,
                failures,
                strict=path in config.authority_docs or path in new_files,
                is_history_path=is_history_path,
            )
        return

    for path in ctx.repo.markdown_files(excluded):
        text = ctx.repo.read(path)
        if text is None:
            failures.append(f"{path} 无法读取")
            continue
        _check_lines(
            ctx,
            path,
            list(enumerate(text.split("\n"), 1)),
            failures,
            strict=path in config.authority_docs,
            is_history_path=is_history_path,
        )


def _check_lines(
    ctx: CheckContext,
    path: str,
    lines: list[tuple[int, str]],
    failures: list[str],
    *,
    strict: bool,
    is_history_path,
) -> None:
    config = ctx.config
    for line_number, line in lines:
        if path in config.deprecated_docs:
            failures.append(f"{path}:{line_number} 弃用文档不得新增内容")
        if not is_history_path(path) and HISTORY_RE.search(line):
            failures.append(
                f"{path}:{line_number} 当前文档新增了实施历史或提交证据；历史应进入 ADR/CHANGELOG"
            )
        if SECRET_LINE_RE.search(line):
            failures.append(
                f"{path}:{line_number} 疑似写入密钥值；文档只能写键名与读取方，值只进 .env"
            )
    if strict and path in config.authority_docs:
        content = ctx.repo.read(path)
        if content is None:
            return
        head = "\n".join(content.split("\n")[:40])
        scope_label, non_goal_label = BOUNDARY_LABELS.get(
            config.language, BOUNDARY_LABELS["zh"]
        )
        if not _has_field(head, scope_label):
            failures.append(f"{path} 缺少权威文档元数据「{scope_label}」")
        if not _has_field(head, non_goal_label):
            failures.append(f"{path} 缺少权威文档元数据「{non_goal_label}」")


# 权威文档的边界元数据标签随语言（ADR-0028）。
BOUNDARY_LABELS = {
    "zh": ("适用范围", "不负责"),
    "en": ("Scope", "Out of scope"),
}


def _has_field(head: str, label: str) -> bool:
    return any(
        f"| {label} |" in line or line.startswith((f"> {label}：", f"> {label}:"))
        for line in head.split("\n")
    )
