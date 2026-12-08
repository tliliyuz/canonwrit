## 3. 权威文档矩阵

开始任务前按变更范围读取对应文档：变更范围覆盖某主题时，对矩阵中相关行逐一行判定读或不读并说明理由，平台通用行与本仓登记行同等权威，不得因措辞跨仓通用而降权；目标文档尚未建立时先补规范，不得在无规范情况下推断设计。下表是平台保证存在的权威来源；矩阵同时是权威来源的导航索引与举例，不是归属的穷举清单，缺行不得推断该类事实无承接——归属按 `docs/guides/document-governance.md` §2 的文档类型与各文档的「适用范围」「不负责」判定。本仓独有的权威来源在 `canonwrit.toml` 的 `[[doc_matrix]]` 登记，由 `canonwrit sync` 渲染在「本仓登记」表中。同主题的本仓行会替换对应平台行。

| 主题 | 唯一权威来源 |
|---|---|
| 系统拓扑、组件职责与关键机制 | `docs/tech/architecture.md` |
| 对外契约 | `docs/contracts/`（`readme.md` 为索引） |
| 规范驱动开发：ADR 检查、规格、验收测试与最小实现 | `docs/guides/sdd.md` |
| 架构基线与最小实现的最小边界 | `docs/guides/architecture-baseline.md` |
| 架构分层模式：可选模式、选型判据与声明方式 | `docs/guides/architecture-layering.md` |
| 前端交互基线：反馈、确认、数据容量、表单承载与状态覆盖 | `docs/guides/frontend-interaction.md` |
| 产品健壮性与防呆：输入校验、错误语义、幂等、事务与配置快速失败 | `docs/guides/product-robustness.md` |
| 汇报与沟通：消息意图判定、抽象层级、术语与标识符 | `docs/guides/communication.md` |
| 环境变量：键名、读取方与失败语义 | `docs/tech/environment.md` |
| 密钥等敏感值的键登记、本机落盘与按名引用 | `docs/tech/environment-conventions.md` |
| 开发环境、命令、验证矩阵与提交粒度 | `docs/guides/development.md` |
| 分支与 worktree 闭环：分支来源、落点、合并与清理 | `docs/guides/worktree.md` |
| 文档标题、编号、模板与冗余边界 | `docs/guides/document-format.md` |
| 文档归属、冲突裁决、事实状态与入口镜像 | `docs/guides/document-governance.md` |
| 时间与时区：存储、解析、展示与业务时区 | `docs/tech/time-conventions.md` |
| 跨批次实施计划与变更规格（非长期真源，只引用真源） | `docs/plans/readme.md`（索引；具体规格 `spec/`） |
| 重要架构决策 | `docs/decisions/readme.md`（治理规则与索引；具体决策 `adr-NNNN-*.md`） |
| 行为变更记录（按日期追加） | `docs/changelog.md` |

<!-- canonwrit:doc-matrix:owner -->

文档冲突或实现领先于规范时，不自行选择方便实现的一方：先输出裁决候选并取得负责人有效裁决。