# ADR-0006 — 入口瘦身、通用标准文档化与入口预算门禁

## 元数据

| 状态 | accepted |
|---|---|
| 日期 | 2026-11-27 |
| 决策人 | 负责人 |
| 相关决策 | ADR-0004、ADR-0005 |

## 背景

ADR-0005 把 L0 的十五个章节全量渲染进 `AGENTS.md`。实际接入发现入口膨胀到约 184
行，既难以快速阅读，也把本应属于独立文档的通用标准堆进入口。负责人指出：入口应
像 ADR 一样受治理，行数受限、不得随意改动；`DOCUMENT_GOVERNANCE`、
`DOCUMENT_FORMAT` 与时间时区这类通用标准应由 `init` 一并产出，而不是只存在于个别
仓的手写文档中。

根因是「通用规则的承载位置」设计错误：入口被当成规范全文的唯一容器，而不是索引
加硬约束。修正方向是让入口回到索引职责，把长文沉淀为平台管理的标准文档。

## 决策问题

如何在不丢失通用规范的前提下，让入口保持精简、可机械治理，并让 `init` 产出完整的
通用标准文档集。

## 备选方案

### 方案 A：继续把全文渲染进入口

保持 ADR-0005 的现状。简单，但入口持续膨胀，无法设行数上限，与负责人要求冲突。

### 方案 B：入口只留指针，标准全部外置（采纳）

L0 重写为四章：核心规范、门禁兜不住的硬约束、权威文档矩阵、代码审查。入口只渲染
前三章的主题块；代码审查只进入 `.claude/commands/review.md`。`DOCUMENT_GOVERNANCE`、
`DOCUMENT_FORMAT`、`TIME_CONVENTIONS` 作为平台管理的通用标准文档随 `init`/`sync`
下发。新增 `entry_budget` 检查约束入口行数与块外结构。

### 方案 C：入口只留指纹，标准完全靠外部文档

入口仅保留一行链接。过度精简，丢失「门禁兜不住的硬约束」这一需要在编辑前直接可见
的信息。

## 决策

采用方案 B，具体如下：

1. **L0 重写为四章**：§1 核心规范（SDD、文档变更门禁、归因、意图），§2 门禁兜不住
   的硬约束（合并原 §4–§13 的条目），§3 权威文档矩阵，§4 代码审查。章节号保持
   1–4，审查章节只渲染进审查命令。
2. **入口主题块收敛**：入口只承载 `intro`、`core`、`hard-constraints`、
   `doc-matrix` 四个主题；`review` 块只挂 `.claude/commands/review.md`。原
   `contract` 块按 ADR-0007 取消，SDD 全文外移到 `docs/guides/SDD.md`。
3. **通用标准文档化**：`docs/guides/SDD.md`、`docs/guides/DOCUMENT_GOVERNANCE.md`、
   `docs/guides/DOCUMENT_FORMAT.md`、`docs/tech/TIME_CONVENTIONS.md` 由平台持有唯一
   版本，`init`/`sync` 逐字下发，`contract_pack` 逐字校验；消费仓不手改。
4. **新增 `entry_budget` 检查**：入口总行数不超过 `[entrypoints] max_lines`（默认
   120），块外的二级标题只允许「## 本仓专属」，「本仓专属」行数不超过
   `max_owner_lines`（默认 40）。入口改动因此与 ADR 一样受门禁约束。
5. **`OPERATION_TIME` 骨架**：新增 owner 拥有的 `docs/tech/OPERATION_TIME.md` 模板，
   固定「业务时区」声明位置，业务周期与幂等键留给本仓补充。
6. **迁移延后**：消费仓迁移仍按负责人指示暂不执行；迁移时运行 `sync` 并删除入口里
   与新块重复的手写通用正文。

## 边界

- 本决策部分取代 ADR-0005 的「入口承载完整通用规范」；ADR-0005 中「受管块、审查
  命令、guard 钩子收归平台」的部分继续有效。
- `entry_budget` 只自动化可机械裁决的边界：行数、块外二级标题、本仓专属行数。它
  不判断内容质量。
- 通用标准文档由平台维护，消费仓的仓内差异写进 `governance.toml` 或块外正文，不
  复制标准全文。

## 后果

- 入口从约 184 行降到约 64 行，且行数有硬上限。
- `init` 产物新增通用标准文档与 `OPERATION_TIME` 骨架；具体清单由
  `policy/manifest.toml` 列举（ADR-0007）。
- 消费仓升级时旧主题块不会被 `sync` 自动删除；迁移需一次性重建入口，见规格。

## 验收条件

- `init` 后入口总行数不超过 120，且 `verify` 通过。
- `entry_budget` 对超行数、块外二级标题、超长本仓专属分别报错。
- 三份通用标准文档随 `init` 写出，漂移时 `contract_pack` 报错，`sync` 修复。
- `AGENTS.md` 与 `CLAUDE.md` 逐字节一致。

## 修订记录

- 2026-11-27：初稿并裁决为 accepted。
- 2026-11-27：按 [ADR-0007](ADR-0007-transport-manifest.md) 修订——取消
  `contract` 块，SDD 全文外移，受管内容改由清单驱动。
- 2026-12-02：决策第 5 条（`OPERATION_TIME` 骨架）部分被
  [ADR-0020](ADR-0020-governance-scope-correction.md) 取代——业务运行周期属于
  产品语义，移出平台分发。