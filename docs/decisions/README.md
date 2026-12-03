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

## 记录结构

每条 ADR 必须写全四栏：**选了什么**、**放弃了什么**、**为什么**、**代价是什么**
（代价栏最易漏，且往往是真实成本所在）。结构性、不可逆或跨批次的改动，还必须在
「验证方式」写明样本、指标与成本口径；其余写「不适用」并给理由，不得空着。依据见
[ADR-0010](ADR-0010-decision-record-cost-and-evaluability.md)。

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
| [ADR-0010](ADR-0010-decision-record-cost-and-evaluability.md) | 决策记录补「代价与可评估性」 | accepted |
| [ADR-0011](ADR-0011-adopt-existing-repos.md) | 存量仓接入用 adopt 自动化 | accepted |
| [ADR-0012](ADR-0012-architecture-baseline.md) | 架构基线与最小实现边界作为受管规范 | accepted |
| [ADR-0013](ADR-0013-communication-baseline.md) | 沟通规范作为受管输出约束 | accepted |
| [ADR-0014](ADR-0014-owner-doc-matrix.md) | 入口权威文档矩阵按 L2 配置渲染 | accepted |
| [ADR-0015](ADR-0015-worktree-loop-as-managed-rule.md) | 分支与 worktree 闭环作为受管规范 | accepted |
| [ADR-0016](ADR-0016-review-command-split.md) | 审查命令分层与反直觉审查 | accepted |
| [ADR-0017](ADR-0017-fact-level-ownership.md) | 文档权威判定从变更级升级为事实级并闭环派生 | accepted |
| [ADR-0018](ADR-0018-sync-eof-excludes.md) | sync 校正 end-of-file-fixer 受管排除清单 | accepted |
| [ADR-0019](ADR-0019-frontend-interaction-baseline.md) | 前端交互基线作为受管规范 | accepted |
| [ADR-0020](ADR-0020-governance-scope-correction.md) | 治理范围校正：环境骨架、业务周期边界与入口矩阵完整性 | accepted |
| [ADR-0021](ADR-0021-sync-retires-same-origin-legacy.md) | sync 一次性退役同源存量脚本 | accepted |
| [ADR-0022](ADR-0022-managed-section-unnumbered-headings.md) | 受管章节去编号化与宿主编号强制检查 | accepted |
| [ADR-0023](ADR-0023-check-loop-hardening.md) | 检查闭环补强：遍历语义、权威类型、目录索引、引用域与环境键反向校验 | accepted |
| [ADR-0024](ADR-0024-architecture-layering-guide.md) | 架构分层模式作为受管规范，只定义选项不替消费仓选型 | accepted |
| [ADR-0025](ADR-0025-sync-content-baseline.md) | sync 内容基线：逐仓差异由机器对比而非会话记忆 | accepted |
| [ADR-0026](ADR-0026-canonwrit-rename.md) | 项目定名 canonwrit 并分阶段迁移公开标识符 | accepted |
| [ADR-0027](ADR-0027-root-readme-managed-rule.md) | 根 README 写法作为受管规范 | accepted |

## 状态词

只允许 `proposed`、`accepted`、`superseded`、`deprecated`。每份 ADR 有且仅有一个
状态行；编号在 `docs/decisions/` 内唯一。