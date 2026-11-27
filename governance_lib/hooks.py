"""三层钩子配置生成。

钩子入口统一为 `python -m governance_lib`（ADR-0004），依赖平台可编辑安装，
不写平台绝对路径，换机器、换检出位置都可用。
"""

from __future__ import annotations

MODULE_ENTRY = "python -m governance_lib"

PRE_COMMIT_TEMPLATE = """\
# 治理三层钩子（governance-platform）。
# tier 1 commit-msg：只查提交信息；tier 2 pre-commit：暂存区文件级快速检查；
# tier 3 pre-push：全量终验。重工具链（eslint/prettier/mypy/vitest）在 tier 2
# 只接收暂存文件名，在 tier 3 全量执行。
fail_fast: true

repos:
  - repo: local
    hooks:
      - id: governance-commit-msg
        name: 治理提交信息（tier 1）
        entry: {entry} commit-msg
        language: system
        stages: [commit-msg]

      - id: governance-staged-fast
        name: 治理暂存区快速检查（tier 2）
        entry: {entry} check --staged --fast
        language: system
        stages: [pre-commit]

      - id: governance-verify
        name: 治理批量终验（tier 3）
        entry: {entry} verify
        language: system
        stages: [pre-push]
"""


def emit_pre_commit(governance_entry: str = MODULE_ENTRY) -> str:
    return PRE_COMMIT_TEMPLATE.format(entry=governance_entry)
