# 决策索引

| 适用范围 | 治理平台的重要架构决策与其状态 |
| 不负责 | 消费仓的决策记录；各仓在自己的 docs/decisions/ 维护 |

## 触发清单

| 项 | 判定 |
|---|---|
| 1 | 是否改变、推翻或绕过任何 `accepted` 状态的既有决策 |
| 2 | 是否改变系统边界：组件职责、数据所有权、调用方向、部署拓扑或信任边界 |
| 3 | 是否引入或改变难以兼容的公共契约或持久化格式；向后兼容的字段扩展只有形成新的长期约束时才命中 |
| 4 | 是否影响数据与安全：权限模型、敏感信息处理、保留与删除、备份恢复或审计策略 |
| 5 | 是否在两个以上可行方案中，为核心机制或关键依赖选择一个长期方案 |
| 6 | 是否产生高迁移成本、破坏性数据变更、外部兼容承诺，或上线后难以安全回滚 |
| 7 | 是否需要同时修改两个或更多权威规范，且这些修改共同依赖一个需要解释的设计取舍；普通功能同步多处文档不自动命中 |
| 8 | 是否偏离现有架构原则、开发门禁或安全基线，并让该例外长期存在，而非短期处置 |

同一核心设计取舍命中多个检查项时，只归入一个决策族并列出全部命中编号；优先修订
能够承载该主题的原 ADR，只有判定为「替代」时才分配新编号。

## ADR 变更类型

「修订 / 替代 / 澄清」的判定与归档动作统一见 [DOCUMENT_FORMAT §3.2](../guides/document-format.md)；命中触发项不等于必须新建编号。本节不再重复定义，以该指南为唯一权威。

## 不触发范围

以下情况默认不创建 ADR：已有规范唯一确定实现方式；局部、可替换、低成本回滚的
实现细节；不改变外部行为的重构或性能优化；不形成长期约束的向后兼容字段扩展；
让实现重新符合既有规范的 Bug 修复；文案、注释、链接和格式修复；未形成兼容承诺的
短期实验。同一工作同时符合排除项与触发项时，以触发项为准并交由负责人裁决。

## 记录结构

每条 ADR 必须写全四栏：**选了什么**、**放弃了什么**、**为什么**、**代价是什么**
（代价栏最易漏，且往往是真实成本所在）。结构性、不可逆或跨批次的改动，还必须在
「验证方式」写明样本、指标与成本口径；其余写「不适用」并给理由，不得空着。依据见
[ADR-0010](adr-0010-decision-record-cost-and-evaluability.md)。

## 裁决流程

1. 起草 `ADR 候选`：候选标题、命中的检查项、待决问题、至少两个方案、长期影响、
   是否涉及既有 ADR。
2. 负责人裁决为 accepted、proposed、superseded 或 deprecated 之一；修订、豁免或未命中
   只需点明走哪条路径与所涉 ADR，措辞不限、言简即可，不要求套用固定话术。回复含糊时
   保持暂停，不得自行推断。
3. 裁决后同步索引与关联文档；未裁决前不进入规格与实现。

## 未命中与豁免的记录

- 未命中时，相关变更条目必须记录 `ADR 检查 1–8：否`；只写「无需 ADR」不满足
  审查要求。记录位置二选一：直接写在相关规范，或集中写入 `docs/changelog.md`
  的当次变更条目；采用后者时相关规范保留
  `ADR 检查 1–8：否（记录见 CHANGELOG，YYYY-MM-DD）` 指针。命中项、负责人、
  裁决理由和日期必须完整记录，不得只留「否」而无记录。
- 走豁免路径的裁决只有在按上述位置记录命中项、裁决人、理由和日期后才解除
  门禁。同一裁决只在一个位置定义，其他文档使用链接引用。

## 审查要求

- 规格评审没有 ADR 检查结果时，阻止进入验收测试设计。
- 代码审查发现明显命中项却没有 ADR 或豁免记录时，作为阻断问题。
- 负责人回复含糊，或 `创建 ADR` 路径的 ADR 尚未 accepted 时，保持暂停。

## 当前索引

| 编号 | 标题 | 状态 |
|---|---|---|
| [ADR-0001](adr-0001-governance-baseline.md) | 三层钩子与批量终验的提交治理模型 | accepted |
| [ADR-0002](adr-0002-time-conventions.md) | 时间与时区规范以可配置检查落地 | accepted |
| [ADR-0003](adr-0003-contract-packaging.md) | 治理契约随初始化打包并以检查防漂移 | accepted |
| [ADR-0004](adr-0004-init-scaffold-managed-blocks.md) | 初始化搭建完整治理骨架并按主题拆分受管块 | accepted |
| [ADR-0005](adr-0005-full-generic-rules-in-entry.md) | 入口文件承载完整通用规范并把审查命令纳入受管块 | superseded |
| [ADR-0006](adr-0006-entry-budget-and-standard-docs.md) | 入口瘦身、通用标准文档化与入口预算门禁 | accepted |
| [ADR-0007](adr-0007-transport-manifest.md) | 以搬运清单作为治理分发的一等对象 | accepted |
| [ADR-0009](adr-0009-platform-self-holding-and-tiering.md) | 平台自持原则与交付物分档 | accepted |
| [ADR-0010](adr-0010-decision-record-cost-and-evaluability.md) | 决策记录补「代价与可评估性」 | accepted |
| [ADR-0011](adr-0011-adopt-existing-repos.md) | 存量仓接入用 adopt 自动化 | accepted |
| [ADR-0012](adr-0012-architecture-baseline.md) | 架构基线与最小实现边界作为受管规范 | accepted |
| [ADR-0013](adr-0013-communication-baseline.md) | 沟通规范作为受管输出约束 | accepted |
| [ADR-0014](adr-0014-owner-doc-matrix.md) | 入口权威文档矩阵按 L2 配置渲染 | accepted |
| [ADR-0015](adr-0015-worktree-loop-as-managed-rule.md) | 分支与 worktree 闭环作为受管规范 | accepted |
| [ADR-0016](adr-0016-review-command-split.md) | 审查命令分层与反直觉审查 | accepted |
| [ADR-0017](adr-0017-fact-level-ownership.md) | 文档权威判定从变更级升级为事实级并闭环派生 | accepted |
| [ADR-0019](adr-0019-frontend-interaction-baseline.md) | 前端交互基线作为受管规范 | accepted |
| [ADR-0024](adr-0024-architecture-layering-guide.md) | 架构分层模式作为受管规范，只定义选项不替消费仓选型 | accepted |
| [ADR-0025](adr-0025-sync-content-baseline.md) | sync 内容基线：逐仓差异由机器对比而非会话记忆 | accepted |
| [ADR-0026](adr-0026-canonwrit-rename.md) | 项目定名 canonwrit 并分阶段迁移公开标识符 | accepted |
| [ADR-0028](adr-0028-language-variants.md) | 治理内容按语言分发，消费仓自选文档语言 | accepted |
| [ADR-0029](adr-0029-adr-semantics-single-source.md) | ADR 变更语义单源：收进受管 DOCUMENT_FORMAT 并由各仓引用 | accepted |
| [ADR-0030](adr-0030-product-robustness-baseline.md) | 产品健壮性与防呆基线：跨仓统一防线并分解为可测与可机械裁决部分 | accepted |
| [ADR-0031](adr-0031-lowercase-document-names.md) | 统一 Markdown 文件名与路径迁移边界 | accepted |
| [ADR-0032](adr-0032-value-presence-and-display-fallback.md) | 空值与缺失值的传递与显示约定 | accepted |

## 状态词

只允许 `proposed`、`accepted`、`superseded`、`deprecated`。每份 ADR 有且仅有一个
状态行；编号在 `docs/decisions/` 内唯一。