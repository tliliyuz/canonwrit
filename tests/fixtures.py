"""临时 fixture 仓构建器：clean 全绿，violating 命中各类门禁。

夹具不依赖真实 Git 仓库：需要暂存区信息的检查通过显式传入文件列表驱动，
保证测试快速、无外部依赖。
"""

from __future__ import annotations

from pathlib import Path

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
| [ADR-0001](ADR-0001-governance-baseline.md) | 治理基线 | accepted |
"""

ENVIRONMENT_DOC = """# 环境变量

## 2. 键清单

| 键 | 读取方 |
|---|---|
| `MEMHUB_KB_DB_URL` | worker |
"""

ENV_EXAMPLE = """MEMHUB_KB_DB_URL=
"""

DEVELOPMENT_DOC = """# 开发指南

| 适用范围 | 本仓的开发流程 |
| 不负责 | 其他主题 |

## 1. 入门

内容。

## 2. 验证

内容。
"""

SERVICE_PY = """from datetime import UTC, datetime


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
    (decisions / "ADR-0001-governance-baseline.md").write_text(ADR_0001, encoding="utf-8")
    (decisions / "README.md").write_text(DECISIONS_INDEX, encoding="utf-8")
    env = root / "docs" / "tech"
    env.mkdir(parents=True, exist_ok=True)
    (env / "ENVIRONMENT.md").write_text(ENVIRONMENT_DOC, encoding="utf-8")
    (root / ".env.example").write_text(ENV_EXAMPLE, encoding="utf-8")
    guides = root / "docs" / "guides"
    guides.mkdir(parents=True, exist_ok=True)
    (guides / "DEVELOPMENT.md").write_text(DEVELOPMENT_DOC, encoding="utf-8")
    src = root / "src"
    src.mkdir(parents=True, exist_ok=True)
    (src / "service.py").write_text(SERVICE_PY, encoding="utf-8")
    web = root / "web" / "src"
    web.mkdir(parents=True, exist_ok=True)
    (web / "time.ts").write_text(TIME_TS, encoding="utf-8")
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
    (root / "docs" / "guides" / "DEVELOPMENT.md").write_text(
        "# 开发指南\n\n## 1. 入门\n\n含\x07控制字符。\n", encoding="utf-8"
    )
    return root
