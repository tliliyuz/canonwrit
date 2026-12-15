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

<!-- canonwrit:section:decision-families begin -->
## 决策族与承载关系

决策族是同一核心设计取舍的长期决策集合，不是标题相似主题的集合。新增、修订或替代
ADR 前先在下表定位决策族与当前承载 ADR；一项工作命中多个触发项仍只归一个决策族。
表登记现有关系，不要求改号、合并或重写历史；新增决策族须经负责人批准后登记。表行
是本仓事实，由本仓维护；`canonwrit sync` 只维护本段规则，不覆盖表行。
<!-- canonwrit:section:decision-families end -->

| 决策族 | 当前承载与关联 ADR | 当前有效范围 |
|---|---|---|
| 提交门禁与批量终验 | [ADR-0001](adr-0001-governance-baseline.md) | 三层钩子、提交分层与终验模型；后续修订均回该 ADR |
| 时间与时区 | [ADR-0002](adr-0002-time-conventions.md) | 时间格式、时区来源与可配置检查 |
| 治理内容包装 | [ADR-0007](adr-0007-transport-manifest.md)；关联 [ADR-0003](adr-0003-contract-packaging.md) | 搬运清单与分发机制由 ADR-0007 承载，ADR-0003 保留历史背景 |
| 初始化、入口与标准文档 | [ADR-0006](adr-0006-entry-budget-and-standard-docs.md)；关联 [ADR-0004](adr-0004-init-scaffold-managed-blocks.md)、[ADR-0005](adr-0005-full-generic-rules-in-entry.md)（superseded） | 入口预算、标准文档化与初始化骨架；旧入口全文模型不再有效 |
| 平台自持与交付分档 | [ADR-0009](adr-0009-platform-self-holding-and-tiering.md) | 平台自身遵守规则与交付物分档 |
| 决策记录与变更语义 | [ADR-0029](adr-0029-adr-semantics-single-source.md)；关联 [ADR-0010](adr-0010-decision-record-cost-and-evaluability.md) | 修订/替代/澄清、归档动作与记录四栏；触发清单和索引仍归各仓 |
| 存量仓接入 | [ADR-0011](adr-0011-adopt-existing-repos.md) | adopt 接入与既有内容收敛 |
| 架构基线与分层 | [ADR-0012](adr-0012-architecture-baseline.md)、[ADR-0024](adr-0024-architecture-layering-guide.md) | 基线与分层模式分属两份承载 ADR，按所改事实选择，不混写 |
| 沟通与意图判定 | [ADR-0013](adr-0013-communication-baseline.md) | 消息意图、回应时机与有效裁决 |
| 文档权威与归属 | [ADR-0017](adr-0017-fact-level-ownership.md)；关联 [ADR-0014](adr-0014-owner-doc-matrix.md) | 事实级归属由 ADR-0017 承载；入口矩阵渲染由 ADR-0014 承载 |
| 分支与 worktree | [ADR-0015](adr-0015-worktree-loop-as-managed-rule.md) | 分支、隔离工作区、合并与清理闭环 |
| 审查命令与反直觉审查 | [ADR-0016](adr-0016-review-command-split.md) | 分层审查、公共审查原则与规范缺陷报告 |
| 前端交互基线 | [ADR-0019](adr-0019-frontend-interaction-baseline.md) | 交互不变式与最小浏览器验收 |
| sync 内容基线 | [ADR-0025](adr-0025-sync-content-baseline.md) | 内容指纹与逐仓差异报告 |
| 公开标识符迁移 | [ADR-0026](adr-0026-canonwrit-rename.md) | 定名与分阶段迁移边界 |
| 治理内容语言分发 | [ADR-0028](adr-0028-language-variants.md) | 语言声明、双语源与消费仓语言边界 |
| 产品健壮性、防呆与空值 | [ADR-0030](adr-0030-product-robustness-baseline.md)、[ADR-0032](adr-0032-value-presence-and-display-fallback.md) | 全栈防呆由 ADR-0030 承载；契约与显示空值由 ADR-0032 承载 |
| 文档命名与路径 | [ADR-0031](adr-0031-lowercase-document-names.md) | 文件命名建议、固定路径与迁移边界 |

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

## ADR 检查

每次涉及架构取舍的规格、文档或代码变更都必须留下检查结果。未命中须记录
`ADR 检查 1–8：否`；命中时以下三项均为必填，不得用「已建 ADR」代替：

1. **归属决策族**：对应上表中的决策族；不能归入既有决策族时，明确写「新决策族」并
   说明它与既有决策的边界。
2. **承载 ADR**：该决策族当前由哪份 ADR 承载；尚未建 ADR 时写「无」，不得指向已
   superseded 的 ADR 作为当前承载。
3. **修订为何不足**：按 `DOCUMENT_FORMAT §3.2` 判定归档动作，并说明为什么必须修订、
   替代或澄清。实施计划、迁移批次、状态推进与临时折中本身不构成新建理由；若只是
   把既有决策落实到规格或代码，应直接修订承载 ADR 或记录澄清。

新建 ADR 必须在候选中明确声明以下二者之一：

- **替代既有 ADR**：写明替代哪份 ADR、推翻其哪条核心前提；裁决后旧 ADR 标
  `superseded`，新 ADR 写目标态并互链。
- **建立新决策族**：写明为什么这是现有 ADR 均不承载的新核心设计取舍，并经负责人
  批准后登记到决策族表。

「现有 ADR 未覆盖实现细节」不是新决策族；这类内容归规格、计划或 CHANGELOG。

## 裁决流程

1. 起草 `ADR 候选`：候选标题、命中的检查项、待决问题、至少两个方案、长期影响，
   以及上述决策族、承载 ADR、修订为何不足三项检查结果。候选必须声明新建 ADR 属于
   「替代既有 ADR」还是「建立新决策族」，不得两者含糊。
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

- 规格评审没有 ADR 检查结果时，阻止进入验收测试设计；代码与文档审查不仅检查
  「有没有 ADR」，还要核对命中决策族、承载 ADR 和归档动作是否成立。
- **修订**：原承载 ADR 是否已更新并保留带日期的修订记录，而不是另建同族编号。
- **替代**：新 ADR 是否写明被替代 ADR 的核心前提与目标态，旧 ADR 是否标
  `superseded`，双方与索引的关联是否完整；否则作为阻断问题。
- **澄清**：是否只补规范、修实现或记 CHANGELOG，没有把澄清错误升级为新 ADR。
- 审查发现明显命中项却没有 ADR 或豁免记录，或归档动作不成立时，作为阻断问题。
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
| [ADR-0031](adr-0031-lowercase-document-names.md) | Markdown 文件命名建议与固定路径边界 | accepted |
| [ADR-0032](adr-0032-value-presence-and-display-fallback.md) | 空值与缺失值的传递与显示约定 | accepted |

## 状态词

只允许 `proposed`、`accepted`、`superseded`、`deprecated`。每份 ADR 有且仅有一个
状态行；编号在 `docs/decisions/` 内唯一。
