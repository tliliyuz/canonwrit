# ADR-0008 — 架构文档统一归入 docs/tech/

## 元数据

| 状态 | accepted |
|---|---|
| 日期 | 2026-11-27 |
| 决策人 | 负责人 |
| 相关决策 | ADR-0004、ADR-0007 |

## 背景

平台仓的架构文档一直放在 `docs/architecture.md`，而消费仓 smb-leads 的实践是
`docs/tech/ARCHITECTURE.md`：技术类文档（架构、时间口径、运行周期）统一收在
`docs/tech/` 下。两套布局并存导致「架构文档在哪」没有统一口径，`init` 产出的
新仓结构也与既有仓不一致。

## 决策问题

架构文档应放在哪个目录，`init` 默认产物是否随之统一。

## 备选方案

### 方案 A：平台仓与 init 默认一并对齐（采纳）

平台仓迁移 `docs/architecture.md` → `docs/tech/architecture.md`，manifest 骨架
路径与 scaffold 模板同步改到 `docs/tech/`，新仓 init 直接写新位置。

### 方案 B：仅平台仓迁移

只挪平台自己的文档，不改 manifest 与 scaffold。范围最小，但 init 产物与平台
布局继续分叉，没有消除不一致。

## 决策

采用方案 A：架构文档统一归入 `docs/tech/`，平台仓与 init 默认产物一致。

## 边界

- 只改位置与引用，不改架构文档的内容与职责。
- 消费仓迁移仍按负责人指示暂不执行；已接入仓在下次迁移时随 sync 对齐。

## 后果

- 平台与新仓的架构文档位置统一为 `docs/tech/architecture.md`。
- `docs/` 根目录只保留跨类目的目录（contracts、decisions、guides、plans、tech）。

## 验收条件

- 平台 `verify` 与全部测试通过；manifest、scaffold、入口矩阵、契约文档、
  `governance.toml` 引用一致指向新路径。

## 修订记录

- 2026-11-27：初稿并裁决为 accepted。
