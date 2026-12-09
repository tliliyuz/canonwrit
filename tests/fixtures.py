"""临时 fixture 仓构建器：clean 全绿，violating 命中各类门禁。

夹具不依赖真实 Git 仓库：需要暂存区信息的检查通过显式传入文件列表驱动，
保证测试快速、无外部依赖。
"""

from __future__ import annotations

from pathlib import Path

from governance_lib import scaffold
from governance_lib.pack import install_managed

ENTRY = """# 治理仓根入口

本文件由 governance-platform 管理，与 CLAUDE.md 逐字节一致。
"""

ADR_0001 = """# ADR-0001：治理基线

## 元数据

| 状态 | accepted |

## 背景

统一开发治理体系。
"""

DECISIONS_INDEX = """# 决策索引

| 适用范围 | 本仓决策记录 |
| 不负责 | 其他文档 |

## 当前索引

| 编号 | 标题 | 状态 |
|---|---|---|
| [ADR-0001](adr-0001-governance-baseline.md) | 治理基线 | accepted |
"""

ENVIRONMENT_DOC = """# 环境变量

| 适用范围 | 本仓环境变量的键名、读取方与失败语义 |
| 不负责 | 密钥值本身及其本机落盘；见 docs/tech/environment-conventions.md |

## 1. 读取方式与失败语义

按本仓实现补充。

## 2. 键清单

| 键 | 读取方 | 必需 | 失败语义 |
|---|---|---|---|
| `MEMHUB_KB_DB_URL` | worker | 是 | 启动失败 |
"""

ENV_EXAMPLE = """MEMHUB_KB_DB_URL=
"""

ARCHITECTURE_DOC = """# 架构说明

| 适用范围 | 本仓的系统拓扑与关键机制 |
| 不负责 | 通用治理规范 |

## 1. 系统边界

夹具。
"""

PLANS_INDEX = """# 实施计划（plans/）

本目录记录跨批次实施计划与变更规格。

## 阅读顺序

判断当前行为以权威文档为准。
"""

DOCS_INDEX = """\
# 文档中心

| 适用范围 | 本仓文档索引 |
| 不负责 | 各文档正文 |
"""

GUIDES_INDEX = """\
# 指南索引

| 适用范围 | 本仓指南索引 |
| 不负责 | 各指南正文 |
"""

TECH_INDEX = """\
# 技术索引

| 适用范围 | 本仓技术文档索引 |
| 不负责 | 各技术文档正文 |
"""

CONTRACTS_INDEX = """\
# 契约索引

| 适用范围 | 本仓对外契约索引 |
| 不负责 | 契约正文 |
"""

CHANGELOG_DOC = """# 变更记录

按日期追加。
"""

DEVELOPMENT_DOC = """# 开发指南

| 适用范围 | 本仓的开发流程 |
| 不负责 | 其他主题 |

## 1. 入门

内容。

## 2. 验证

内容。
"""

SERVICE_PY = """import os

from datetime import UTC, datetime

DB_URL = os.environ["MEMHUB_KB_DB_URL"]


def now() -> datetime:
    return datetime.now(UTC)
"""

TIME_TS = """const shanghai = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai',
  dateStyle: 'short',
  timeStyle: 'short',
})

export function format(value: Date): string {
  return shanghai.format(value)
}

export function isoNow(): string {
  return new Date().toISOString()
}
"""


def build_clean(root: Path) -> Path:
    """构建一个全部门禁可通过的最小仓。"""
    (root / "AGENTS.md").write_text(ENTRY, encoding="utf-8")
    (root / "CLAUDE.md").write_text(ENTRY, encoding="utf-8")
    decisions = root / "docs" / "decisions"
    decisions.mkdir(parents=True, exist_ok=True)
    (decisions / "adr-0001-governance-baseline.md").write_text(ADR_0001, encoding="utf-8")
    (decisions / "README.md").write_text(DECISIONS_INDEX, encoding="utf-8")
    env = root / "docs" / "tech"
    env.mkdir(parents=True, exist_ok=True)
    (env / "environment.md").write_text(ENVIRONMENT_DOC, encoding="utf-8")
    (env / "architecture.md").write_text(ARCHITECTURE_DOC, encoding="utf-8")
    plans = root / "docs" / "plans"
    plans.mkdir(parents=True, exist_ok=True)
    (plans / "README.md").write_text(PLANS_INDEX, encoding="utf-8")
    (root / "docs" / "changelog.md").write_text(CHANGELOG_DOC, encoding="utf-8")
    (root / ".env.example").write_text(ENV_EXAMPLE, encoding="utf-8")
    guides = root / "docs" / "guides"
    guides.mkdir(parents=True, exist_ok=True)
    (guides / "README.md").write_text(GUIDES_INDEX, encoding="utf-8")
    (guides / "development.md").write_text(DEVELOPMENT_DOC, encoding="utf-8")
    (env / "README.md").write_text(TECH_INDEX, encoding="utf-8")
    (root / "docs" / "README.md").write_text(DOCS_INDEX, encoding="utf-8")
    contracts = root / "docs" / "contracts"
    contracts.mkdir(parents=True, exist_ok=True)
    (contracts / "README.md").write_text(CONTRACTS_INDEX, encoding="utf-8")
    src = root / "src"
    src.mkdir(parents=True, exist_ok=True)
    (src / "service.py").write_text(SERVICE_PY, encoding="utf-8")
    web = root / "web" / "src"
    web.mkdir(parents=True, exist_ok=True)
    (web / "time.ts").write_text(TIME_TS, encoding="utf-8")
    # 防呆验收场景登记：直接用平台骨架，保证夹具与下发内容同源。
    acceptance = root / "tests" / "acceptance"
    acceptance.mkdir(parents=True, exist_ok=True)
    (acceptance / "robustness.md").write_text(
        scaffold.template_for("tests/acceptance/robustness.md", "zh"), encoding="utf-8"
    )
    # 契约文档与入口受管块：模拟已接入治理平台的仓。
    install_managed(root)
    return root


def build_violating(root: Path) -> Path:
    """在 clean 基础上故意制造各门禁违规。"""
    build_clean(root)
    # 1. 根入口镜像不一致
    (root / "CLAUDE.md").write_text(ENTRY + "\n额外行\n", encoding="utf-8")
    # 2. 环境键集不一致
    (root / ".env.example").write_text("MEMHUB_KB_DB_URL=\nEXTRA_KEY=\n", encoding="utf-8")
    # 3. ADR 索引缺项
    (root / "docs" / "decisions" / "README.md").write_text(
        "# 决策索引\n\n## 当前索引\n\n无。\n", encoding="utf-8"
    )
    # 4. 文档格式违规：控制字符
    (root / "docs" / "guides" / "development.md").write_text(
        "# 开发指南\n\n## 1. 入门\n\n含\x07控制字符。\n", encoding="utf-8"
    )
    return root
