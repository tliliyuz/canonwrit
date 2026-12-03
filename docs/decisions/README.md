# 决策索引

| 适用范围 | 治理平台的重要架构决策与其状态 |
| 不负责 | 消费仓的决策记录；各仓在自己的 docs/decisions/ 维护 |

## 创建门禁

新功能、Bug 修复、行为变更与架构调整先执行 ADR 检查；命中项在解除门禁前不进入
规格、验收测试与实现。命中检查项不等于必须新增编号：先判断归档动作是修订原 ADR
还是新建 ADR，只有「替代」才分配新编号；澄清与实现纠偏不得新建 ADR。归档动作和
负责人裁决明确前，暂停后续规格、验收测试与实现。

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

## 决策变更类型

- **修订（amendment）**：同一主题内的局部范围、参数或职责收敛，核心边界不变。
  直接更新原 ADR 并保留带日期的修订记录，不分配新编号；原文中的过时条款必须
  同步改为当前语义，不能只在末尾添加相反说明。
- **替代（supersede）**：推翻核心前提，或改变系统边界、安全模型、不可逆迁移或
  长期兼容承诺。新建 ADR 完整定义目标态，旧 ADR 标记为 `superseded`。
- **澄清与实现纠偏（clarification/fix）**：不改变已接受决策，只让实现或文档
  重新符合既有规范。不得新建 ADR，在规范或变更记录记录即可。

修订和替代都必须在原 ADR、新 ADR（如有）和索引中形成可追溯关系。

## 不触发范围

以下情况默认不创建 ADR：已有规范唯一确定实现方式；局部、可替换、低成本回滚的
实现细节；不改变外部行为的重构或性能优化；不形成长期约束的向后兼容字段扩展；
让实现重新符合既有规范的 Bug 修复；文案、注释、链接和格式修复；未形成兼容承诺的
短期实验。同一工作同时符合排除项与触发项时，以触发项为准并交由负责人裁决。

## 记录结构

每条 ADR 必须写全四栏：**选了什么**、**放弃了什么**、**为什么**、**代价是什么**
（代价栏最易漏，且往往是真实成本所在）。结构性、不可逆或跨批次的改动，还必须在
「验证方式」写明样本、指标与成本口径；其余写「不适用」并给理由，不得空着。依据见
[ADR-0010](ADR-0010-decision-record-cost-and-evaluability.md)。

## 裁决流程

1. 起草 `ADR 候选`：候选标题、命中的检查项、待决问题、至少两个方案、长期影响、
   是否涉及既有 ADR。
2. 负责人裁决为 accepted、proposed、superseded 或 deprecated 之一；修订路径用
   `修订 ADR-NNNN：<方案与理由>`，豁免路径用 `豁免 ADR：<理由>`，未命中路径用
   `未命中 ADR：<理由>`。回复含糊时保持暂停，不得自行推断。
3. 裁决后同步索引与关联文档；未裁决前不进入规格与实现。

## 未命中与豁免的记录

- 未命中时，相关变更条目必须记录 `ADR 检查 1–8：否`；只写「无需 ADR」不满足
  审查要求。记录位置二选一：直接写在相关规范，或集中写入 `docs/CHANGELOG.md`
  的当次变更条目；采用后者时相关规范保留
  `ADR 检查 1–8：否（记录见 CHANGELOG，YYYY-MM-DD）` 指针。命中项、负责人、
  裁决理由和日期必须完整记录，不得只留「否」而无记录。
- `豁免 ADR：<理由>` 只有在按上述位置记录命中项、裁决人、理由和日期后才解除
  门禁。同一裁决只在一个位置定义，其他文档使用链接引用。

## 审查要求

- 规格评审没有 ADR 检查结果时，阻止进入验收测试设计。
- 代码审查发现明显命中项却没有 ADR 或豁免记录时，作为阻断问题。
- 负责人回复含糊，或 `创建 ADR` 路径的 ADR 尚未 accepted 时，保持暂停。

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

## 状态词

只允许 `proposed`、`accepted`、`superseded`、`deprecated`。每份 ADR 有且仅有一个
状态行；编号在 `docs/decisions/` 内唯一。