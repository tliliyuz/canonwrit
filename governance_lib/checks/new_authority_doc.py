"""新增权威文档审批检查：新建的 Markdown 权威文档必须同变更登记 `authority_docs`。

规则来源：DOCUMENT_GOVERNANCE §7.1「未经负责人批准不新增权威文档」与 §7.2 派生
闭环。登记 `authority_docs` 是负责人审批的机械落点（`canonwrit.toml` 归 owner
所有，写入即视为过问）；正文元数据与四件套其余部分由 `document_ownership` 与
文档评审人工兜底。

「新增」按 Git 基线判定，而非索引状态：pre-commit 时新文件已经 `git add` 进索引，
用 `ls-files` 判断会把它们当成已跟踪而漏报。暂存模式取相对 HEAD 的新增
（`diff --cached --diff-filter=A`），全量模式取工作区相对 HEAD 树不在其中的文件；
无 HEAD 提交的仓无法判定基线，跳过。

豁免（非权威文档的记录型文件）：`docs/changelog.md`、`docs/plans/`、
`docs/decisions/`（ADR 与索引）、各目录 `README.md` 索引。
"""

from __future__ import annotations

from ..context import CheckContext

BOUNDARY_LABELS = ("适用范围", "Scope")
EXEMPT_PREFIXES = ("docs/plans/", "docs/decisions/", "docs/changelog.md")
EXEMPT_NAMES = ("README.md", "AGENTS.md", "CLAUDE.md")


def run(ctx: CheckContext, failures: list[str]) -> None:
    config = ctx.config
    if not ctx.repo.is_git():
        return
    if ctx.staged is not None:
        added = set(ctx.repo.added_files())
        candidates = [p for p in ctx.staged if p in added]
    else:
        candidates = ctx.repo.files_not_in_head()
        if candidates is None:
            return  # 无 HEAD 基线，无法区分新增与存量。

    for relative in candidates:
        if not relative.lower().endswith(".md"):
            continue
        if relative.startswith(EXEMPT_PREFIXES):
            continue
        if relative.rsplit("/", 1)[-1] in EXEMPT_NAMES:
            continue
        if relative in config.authority_docs:
            continue
        if relative in config.history_docs or relative in config.deprecated_docs:
            continue
        text = ctx.repo.read(relative)
        if text is None:
            continue
        head = "\n".join(text.split("\n")[:40])
        if not any(f"| {label} |" in head for label in BOUNDARY_LABELS):
            continue
        failures.append(
            f"{relative} 带权威文档元数据但未登记 authority_docs；"
            "新建权威文档先按 DOCUMENT_GOVERNANCE §7 取得负责人批准并登记 canonwrit.toml"
        )
