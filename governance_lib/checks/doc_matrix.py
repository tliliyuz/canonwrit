"""本仓权威文档矩阵登记检查：路径存在且文件已登记为权威文档。"""

from __future__ import annotations

from ..config import (
    doc_matrix_errors,
    doc_matrix_path_unsafe,
    normalize_doc_matrix_path,
)
from ..context import CheckContext


def run(ctx: CheckContext, failures: list[str]) -> None:
    rows = ctx.config.doc_matrix
    failures.extend(doc_matrix_errors(rows))

    for index, row in enumerate(rows, 1):
        path_text = normalize_doc_matrix_path(row.doc)
        if not path_text or not row.topic.strip() or doc_matrix_path_unsafe(path_text):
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