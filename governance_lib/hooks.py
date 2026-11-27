"""三层钩子配置生成。

钩子入口统一为 `python -m governance_lib`（ADR-0004），依赖平台可编辑安装，
不写平台绝对路径，换机器、换检出位置都可用。
"""

from __future__ import annotations

MODULE_ENTRY = "python -m governance_lib"

PRE_COMMIT_TEMPLATE = """\
# 治理三层钩子（governance-platform）。
# tier 1 commit-msg：只查提交信息，接收 pre-commit 传入的消息文件路径；
# tier 2 pre-commit：暂存区文件级快速检查；tier 3 pre-push：全量终验。
# 治理钩子自行读取暂存区与工作树，不接收文件名（pass_filenames: false）；
# 重工具链（eslint/prettier/mypy/vitest）可另加 file-scoped 钩子。
# 解释器契约：本地钩子使用 language: system，依赖 PATH 上的 Python 与已激活环境
# 内的包；治理钩子统一 `python -m governance_lib`，不依赖 venv 激活顺序。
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
        pass_filenames: false
        stages: [pre-commit]

      - id: governance-verify
        name: 治理批量终验（tier 3）
        entry: {entry} verify
        language: system
        pass_filenames: false
        stages: [pre-push]
"""


def emit_pre_commit(governance_entry: str = MODULE_ENTRY) -> str:
    return PRE_COMMIT_TEMPLATE.format(entry=governance_entry)
