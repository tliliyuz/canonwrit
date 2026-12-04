"""三层钩子配置生成。

钩子入口统一为 `python -m governance_lib`（ADR-0004），依赖平台可编辑安装，
不写平台绝对路径，换机器、换检出位置都可用。钩子名称随仓声明语言（ADR-0028）：
英文仓使用英文名称，中文仓保持中文，便于 pre-commit 输出与文档语言一致。
"""

from __future__ import annotations

MODULE_ENTRY = "python -m governance_lib"

PRE_COMMIT_TEMPLATE_ZH = """\
# 治理三层钩子（canonwrit）。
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

PRE_COMMIT_TEMPLATE_EN = """\
# Three-tier governance hooks (canonwrit).
# tier 1 commit-msg: checks the commit message from the file path pre-commit passes;
# tier 2 pre-commit: fast file-level checks on the staged set; tier 3 pre-push: full verification.
# Governance hooks read the index and worktree themselves and take no filenames
# (pass_filenames: false); heavy toolchains (eslint/prettier/mypy/vitest) may add
# their own file-scoped hooks.
# Interpreter contract: local hooks use language: system and rely on the Python on
# PATH plus packages in the active environment; governance hooks always call
# `python -m governance_lib` and do not depend on venv activation order.
fail_fast: true

repos:
  - repo: local
    hooks:
      - id: governance-commit-msg
        name: Governance commit message (tier 1)
        entry: {entry} commit-msg
        language: system
        stages: [commit-msg]

      - id: governance-staged-fast
        name: Governance staged fast checks (tier 2)
        entry: {entry} check --staged --fast
        language: system
        pass_filenames: false
        stages: [pre-commit]

      - id: governance-verify
        name: Governance full verification (tier 3)
        entry: {entry} verify
        language: system
        pass_filenames: false
        stages: [pre-push]
"""

TEMPLATES = {"zh": PRE_COMMIT_TEMPLATE_ZH, "en": PRE_COMMIT_TEMPLATE_EN}


def emit_pre_commit(governance_entry: str = MODULE_ENTRY, language: str = "zh") -> str:
    template = TEMPLATES.get(language, PRE_COMMIT_TEMPLATE_ZH)
    return template.format(entry=governance_entry)
