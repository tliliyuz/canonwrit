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


def pre_commit_config() -> str:
    """三层钩子配置；入口统一 `python -m governance_lib`（ADR-0004）。"""
    return emit_pre_commit()


def scaffold_docs() -> tuple[tuple[str, str], ...]:
    """全部骨架文档（相对路径, 文本）；调用方只写缺失的文件。"""
    return SCAFFOLD_DOCS
