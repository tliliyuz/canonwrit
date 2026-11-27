# 决策索引

| 适用范围 | 治理平台的重要架构决策与其状态 |
| 不负责 | 消费仓的决策记录；各仓在自己的 docs/decisions/ 维护 |

## 触发清单

新功能、Bug 修复、行为变更与架构调整先核对以下各项，任一项命中即先出 ADR 候选：

| 项 | 判定 |
|---|---|
| 1 | 是否改变既有决策 |
| 2 | 是否改变系统边界 |
| 3 | 是否改变公共契约 |
| 4 | 是否影响数据与安全 |
| 5 | 是否改变核心机制 |
| 6 | 是否引入不可逆性 |
| 7 | 是否跨规范影响 |
| 8 | 是否形成长期例外 |

## 裁决流程

1. 起草 `ADR 候选`：候选标题、命中项、待决问题、至少两个方案、长期影响。
2. 负责人裁决为 accepted、proposed、superseded 或 deprecated 之一。
3. 裁决后同步索引与关联文档；未裁决前不进入规格与实现。

## 当前索引

| 编号 | 标题 | 状态 |
|---|---|---|
| [ADR-0001](ADR-0001-governance-baseline.md) | 三层钩子与批量终验的提交治理模型 | accepted |
| [ADR-0002](ADR-0002-time-conventions.md) | 时间与时区规范以可配置检查落地 | accepted |
| [ADR-0003](ADR-0003-contract-packaging.md) | 治理契约随初始化打包并以检查防漂移 | accepted |
| [ADR-0004](ADR-0004-init-scaffold-managed-blocks.md) | 初始化搭建完整治理骨架并按主题拆分受管块 | accepted |
| [ADR-0005](ADR-0005-full-generic-rules-in-entry.md) | 入口文件承载完整通用规范并把审查命令纳入受管块 | accepted |
| [ADR-0006](ADR-0006-entry-budget-and-standard-docs.md) | 入口瘦身、通用标准文档化与入口预算门禁 | accepted |
| [ADR-0007](ADR-0007-transport-manifest.md) | 以搬运清单作为治理分发的一等对象 | accepted |
| [ADR-0008](ADR-0008-architecture-under-tech.md) | 架构文档统一归入 docs/tech/ | accepted |
| [ADR-0009](ADR-0009-platform-self-holding-and-tiering.md) | 平台自持原则与交付物分档 | accepted |

## 状态词

只允许 `proposed`、`accepted`、`superseded`、`deprecated`。每份 ADR 有且仅有一个
状态行；编号在 `docs/decisions/` 内唯一。