"""三层钩子配置生成。"""

from __future__ import annotations

PRE_COMMIT_TEMPLATE = """\
# 由 governance-platform 生成，请勿手改。
# tier 1 commit-msg：只查提交信息；tier 2 pre-commit：暂存区文件级快速检查；
# tier 3 pre-push：全量终验。重工具链（eslint/prettier/mypy/vitest）在 tier 2
# 只接收暂存文件名，在 tier 3 全量执行。
fail_fast: true

repos:
  - repo: local
    hooks:
      - id: governance-commit-msg
        name: 治理提交信息（tier 1）
        entry: python {entry} commit-msg
        language: system
        stages: [commit-msg]

      - id: governance-staged-fast
        name: 治理暂存区快速检查（tier 2）
        entry: python {entry} check --staged --fast
        language: system
        stages: [pre-commit]

      - id: governance-verify
        name: 治理批量终验（tier 3）
        entry: python {entry} verify
        language: system
        stages: [pre-push]
"""


def emit_pre_commit(governance_entry: str) -> str:
    return PRE_COMMIT_TEMPLATE.format(entry=governance_entry)