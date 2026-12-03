"""权威文档矩阵检查：配置行与入口渲染行的落点、文件型权威登记。"""

from __future__ import annotations

import re

from .. import pack
from ..config import (
    doc_matrix_errors,
    doc_matrix_path_unsafe,
    normalize_doc_matrix_path,
)
from ..context import CheckContext

ENTRY_FILE = "AGENTS.md"
INLINE_CODE_RE = re.compile(r"`([^`]+)`")
PLANS_PREFIX = "docs/plans/"


def run(ctx: CheckContext, failures: list[str]) -> None:
    _check_config_rows(ctx, failures)
    _check_rendered_rows(ctx, failures)


def _check_config_rows(ctx: CheckContext, failures: list[str]) -> None:
    for path in ctx.config.authority_docs:
        if normalize_doc_matrix_path(path).startswith(PLANS_PREFIX):
            failures.append(
                f"authority_docs 登记了 docs/plans/ 下的文件 {path}；"
                "计划不是长期真源，不得作为权威文档"
            )

    rows = ctx.config.doc_matrix
    failures.extend(doc_matrix_errors(rows))

    for index, row in enumerate(rows, 1):
        path_text = normalize_doc_matrix_path(row.doc)
        if not path_text or not row.topic.strip() or doc_matrix_path_unsafe(path_text):
            continue
        if path_text.startswith(PLANS_PREFIX):
            failures.append(
                f"[[doc_matrix]] 第 {index} 行登记了 docs/plans/ 下的文件 {path_text}；"
                "计划不是长期真源，不得作为权威文档"
            )
            continue
        path = ctx.repo.root / path_text
        if not path.exists():
            failures.append(
                f"[[doc_matrix]] 第 {index} 行登记的目标不存在：{path_text}"
            )
            continue
        if (
            path.is_file()
            and path_text.startswith("docs/")
            and path_text not in ctx.config.authority_docs
        ):
            failures.append(
                f"[[doc_matrix]] 第 {index} 行登记的 {path_text} 未写入 authority_docs；"
                "权威文档需声明「适用范围」「不负责」"
            )


def _check_rendered_rows(ctx: CheckContext, failures: list[str]) -> None:
    """入口矩阵的每一行都承诺一个落点；平台行与 L2 登记行共用同一判定。"""
    entry = ctx.repo.root / ENTRY_FILE
    if not entry.is_file():
        return
    try:
        text = entry.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        failures.append(f"{ENTRY_FILE} 无法读取：{exc}")
        return
    try:
        span = pack.find_block(text, pack.DOC_MATRIX_TOPIC)
    except ValueError as exc:
        failures.append(f"{ENTRY_FILE} 的入口文档矩阵不可校验：{exc}")
        return
    if span is None:
        return

    start, end = span
    for index, path_text in enumerate(_matrix_paths(text[start:end]), 1):
        if not path_text or doc_matrix_path_unsafe(path_text):
            failures.append(f"入口文档矩阵第 {index} 行的路径非法：{path_text}")
            continue
        if not (ctx.repo.root / path_text).exists():
            failures.append(
                f"入口文档矩阵第 {index} 行的目标不存在：{path_text}"
            )


def _matrix_paths(block: str) -> list[str]:
    """提取矩阵每行「唯一权威来源」单元格的首个行内代码路径。"""
    paths: list[str] = []
    for line in block.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) < 2:
            continue
        match = INLINE_CODE_RE.search(cells[1])
        if match:
            paths.append(normalize_doc_matrix_path(match.group(1)))
    return paths