"""治理骨架模板：init 在空仓一次性写入的最小文档与钩子接线。

骨架内的文档是「一次性模板，归 owner 所有」：只在本仓缺失该文件时写入，
`sync` 不触碰，owner 可自由改写。受管内容（契约文档、主题块、guard 钩子）
归 pack.py 管理。
"""

from __future__ import annotations

from .hooks import emit_pre_commit

DECISIONS_INDEX = """\
# 决策索引

| 适用范围 | 本仓的重要架构决策与其状态 |
| 不负责 | 业务实现的细节记录；实施历史进 CHANGELOG |

## 触发清单

新功能、Bug 修复、行为变更与架构调整先核对是否需要新的 ADR：改变既有决策、
系统边界、公共契约、数据与安全、核心机制、不可逆性、跨规范影响或形成长期
例外时，先出 ADR 候选并由负责人裁决。

## 当前索引

| 编号 | 标题 | 状态 |
|---|---|---|
| [ADR-0001](ADR-0001-governance-baseline.md) | 治理基线 | accepted |
"""

ADR_0001 = """\
# ADR-0001：治理基线

## 元数据

| 状态 | accepted |
|---|---|
| 日期 | 未定 |

## 背景

本仓接入 governance-platform，采用三层钩子与批量终验的提交治理模型。

## 决策

以 `governance.toml` 声明本仓事实；通用规范由平台统一下发，本仓不自行定义。
"""

DEVELOPMENT = """\
# 开发指南

| 适用范围 | 本仓的开发环境、命令、验证矩阵、提交与分支闭环 |
| 不负责 | 产品与架构口径；口径见 architecture 与各契约文档 |

## 1. 环境

按本仓技术栈补充：依赖安装、运行入口与本地服务说明。

## 2. 命令

```text
# 按本仓技术栈补充常用命令
```

## 3. 验证矩阵

| 变更类型 | 必跑 |
|---|---|
| 业务代码 | 本仓测试命令 |
| 文档 | governance verify |
"""

ARCHITECTURE = """\
# 架构说明

| 适用范围 | 本仓的系统拓扑、组件职责与关键机制 |
| 不负责 | 通用治理规范；规范见 AGENTS.md 的受管块 |

## 1. 概览

按本仓实际情况补充系统拓扑与组件职责。

## 2. 关键机制

按本仓实际情况补充。
"""

CHANGELOG = """\
# 变更记录

按日期追加本仓的行为变更；实施细节与验收证据进 ADR。
"""

SETTINGS_JSON = """\
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python \\"${CLAUDE_PROJECT_DIR}/.claude/hooks/guard-git-write.py\\""
          }
        ]
      },
      {
        "matcher": "PowerShell",
        "hooks": [
          {
            "type": "command",
            "command": "python \\"${CLAUDE_PROJECT_DIR}/.claude/hooks/guard-git-write.py\\""
          }
        ]
      }
    ]
  }
}
"""

SCAFFOLD_DOCS: tuple[tuple[str, str], ...] = (
    ("docs/decisions/README.md", DECISIONS_INDEX),
    ("docs/decisions/ADR-0001-governance-baseline.md", ADR_0001),
    ("docs/guides/DEVELOPMENT.md", DEVELOPMENT),
    ("docs/architecture.md", ARCHITECTURE),
    ("docs/CHANGELOG.md", CHANGELOG),
)

PRE_COMMIT_FILE = ".pre-commit-config.yaml"
GUARD_HOOK_FILE = ".claude/hooks/guard-git-write.py"
SETTINGS_FILE = ".claude/settings.json"

ENTRY_INTRO = """\
本文件是 Agent 的入口索引：只保留核心规范、门禁兜不住的硬约束和权威文档矩阵。
目录分层、命令、验证矩阵、提交粒度、分支闭环等工程约束归
[开发指南](docs/guides/DEVELOPMENT.md)；产品与架构口径以本文件矩阵指定的来源为准。
`AGENTS.md` 与 `CLAUDE.md` 必须逐字节一致；主题块由 `governance sync` 维护，
块之外的「本仓专属」内容归本仓所有。
"""

ENTRY_OWNER = """\
## 本仓专属

> 本节归本仓所有，`governance sync` 不触碰。

- 真源位置：按本仓补充（数据库表、外部系统、采集入口）。
- 模块与目录：按本仓补充。
- 额外硬约束：按本仓补充。
"""

REVIEW_INTRO = """\
按本文件审查当前分支或用户指定范围的改动，输出有证据的分级问题清单。`review`
主题块由 `governance sync` 维护，块之外的「本仓专属检查项」归本仓所有。
"""

REVIEW_OWNER = """\
## 本仓专属检查项

> 本节归本仓所有，`governance sync` 不触碰。

### 模块与权威文档

| 路径 | 模块 | 权威文档 |
|---|---|---|
| （按本仓补充） | | |

### 额外检查项

- （按本仓补充：数据口径、契约形状、分层边界等）
"""


def entry_document(repo_name: str, blocks: tuple[str, ...]) -> str:
    """入口文件初次生成：标题 + 通用前言 + 主题块 + 本仓专属占位。"""
    return (
        f"# {repo_name} Agent 指南\n\n"
        f"{ENTRY_INTRO}\n"
        + "\n\n".join(blocks)
        + f"\n\n{ENTRY_OWNER}"
    )


def review_command(blocks: tuple[str, ...]) -> str:
    """审查命令初次生成：标题 + 职责 + review 块 + 本仓专属占位。"""
    return (
        "# /review — 代码审查\n\n"
        f"{REVIEW_INTRO}\n"
        + "\n\n".join(blocks)
        + f"\n\n{REVIEW_OWNER}"
    )


def pre_commit_config() -> str:
    """三层钩子配置；入口统一 `python -m governance_lib`（ADR-0004）。"""
    return emit_pre_commit()


def scaffold_docs() -> tuple[tuple[str, str], ...]:
    """全部骨架文档（相对路径, 文本）；调用方只写缺失的文件。"""
    return SCAFFOLD_DOCS
