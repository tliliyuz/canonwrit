# P6 — 入口预算与通用标准文档化规格

| 适用范围 | `entry_budget` 检查、入口主题块收敛、通用标准文档下发 |
| 不负责 | 消费仓迁移排期；迁移仍按负责人指示暂不执行 |

本规格把 [ADR-0006](../../decisions/adr-0006-entry-budget-and-standard-docs.md) 转为可
执行验收条件。实现只覆盖平台与其 `init` 产物，不改动消费仓。

## 1. 交付物

- `policy/CORE_RULES.md` 重写为四章：核心规范、硬约束、权威文档矩阵、代码审查。
- `governance_lib/pack.py`：`ENTRY_TOPICS` 收敛为四个主题；新增 `MANAGED_DOCS`
  与 `managed_doc_text`；`install_managed` 下发三份通用标准文档。
- `governance_lib/checks/entry_budget.py`：入口行数与块外结构检查，注册到
  `CHECK_REGISTRY`。
- `governance_lib/config.py`：`entry_max_lines`、`entry_max_owner_lines` 及
  `[entrypoints]` 段解析。
- `docs/guides/document-governance.md`、`docs/guides/document-format.md`、
  `docs/tech/time-conventions.md`：平台管理的通用标准文档。
- `governance_lib/scaffold.py`：新增 `docs/tech/OPERATION_TIME.md` 骨架；入口前言与
  本仓专属占位改为精简口径。

## 2. 非目标

- 不迁移 memhub、eval-platform-for-ai、DynamicFocusGroup、smb-leads。
- 不改变 `[time]`、`[atomic]`、`[checks]` 既有语义。
- 不自动删除消费仓入口里既有的旧主题块；迁移动作单独执行。

## 3. 行为契约

### 3.1 入口主题块

`ENTRY_TOPICS = ("contract", "core", "hard-constraints", "doc-matrix")`；
`REVIEW_TOPICS = ("review",)`。`HOSTS` 中入口文件承载 `ENTRY_TOPICS`，审查命令承载
`REVIEW_TOPICS`。`core`、`hard-constraints`、`doc-matrix`、`review` 的正文分别取自
L0 §1、§2、§3、§4。

### 3.2 通用标准文档

`MANAGED_DOCS` 列出三份文档。`install_managed` 在缺失或内容不一致时写入平台版本；
`contract_pack` 对缺失报「缺失」、对内容不一致报「与平台版本不一致」，均提示运行
`governance sync`。三份文档逐字一致，不允许消费仓本地改写。

### 3.3 入口预算

对每个存在的 `AGENTS.md`、`CLAUDE.md`：

- 末尾换行不计行；总行数超过 `entry_max_lines`（默认 120）即失败。
- 受管块（`<!-- governance:<主题> begin -->` 到 `end`）之外的二级标题只允许
  「## 本仓专属」；出现其他二级标题即失败。
- 存在「## 本仓专属」时，从该标题到文件末尾的行数超过 `entry_max_owner_lines`
  （默认 40）即失败。
- 文件缺失不报告；由 `entrypoints` 检查负责。

### 3.4 配置

`governance.toml` 可用 `[entrypoints] max_lines`、`max_owner_lines` 覆盖默认值；
未声明时取默认值。`[checks] entry_budget = false` 可关闭检查。

## 4. 验收条件

- AC-1：空仓执行 `init` 后，`AGENTS.md` 总行数不超过 120，`verify` 通过。
- AC-2：入口超过行数上限时 `entry_budget` 报错。
- AC-3：受管块外出现「## 额外章节」时 `entry_budget` 报错。
- AC-4：「本仓专属」超过 `max_owner_lines` 时 `entry_budget` 报错。
- AC-5：`init` 写出三份通用标准文档，内容与平台一致。
- AC-6：修改通用标准文档后 `contract_pack` 报错，`sync` 修复。
- AC-7：入口只含 `ENTRY_TOPICS`，`review` 块只出现在审查命令中。
- AC-8：`AGENTS.md` 与 `CLAUDE.md` 逐字节一致。