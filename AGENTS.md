# canonwrit Agent 指南

<!-- canonwrit:intro begin -->
本文件是 Agent 入口：只保留核心规范、硬性约束与权威文档矩阵。通用规范由
canonwrit 维护：`AGENTS.md` 与 `CLAUDE.md` 必须逐字节一致，受管块由
`canonwrit sync` 写入，块外「本仓专属」归本仓所有；入口行数与块外结构受门禁约束。
<!-- canonwrit:intro end -->

<!-- canonwrit:core begin -->
## 1. 核心规范

- 任何业务行为先有可审查的规范，再由测试转成可验收条件，最后才写实现；流程、RED/GREEN 规则与 ADR 检查见 [SDD 指南](docs/guides/sdd.md)。
- 新仓 `init` 后先写架构基线再写实现；「最小实现」是贯通真实存储、真实接口与真实接线的纵切，不得以静态页面、假数据或临时脚本替代；细则见 [ARCHITECTURE_BASELINE](docs/guides/architecture-baseline.md)。
- 修改任何 Markdown 前完整阅读 [DOCUMENT_FORMAT](docs/guides/document-format.md) 与 [DOCUMENT_GOVERNANCE](docs/guides/document-governance.md)，改后按 [DEVELOPMENT](docs/guides/development.md) 的验证矩阵执行检查。
- 任何问题先按第一性原理归因并消除产生机制；长期事实当次落盘；接消息先分类意图——提问只回答，陈述现象或缺陷先给归因与方案、不动手，只有明确的变更指令或对已给方案的确认才执行；细则见 [COMMUNICATION](docs/guides/communication.md) §2。
<!-- canonwrit:core end -->

<!-- canonwrit:hard-constraints begin -->
## 2. 硬性约束

以下约束依赖人工判断兜底，机械检查无法完全覆盖。

- 密钥、token、口令只经 `.env` 注入，禁止进入仓库、文档与提交信息；登记与落盘见 `docs/tech/environment-conventions.md`。
- `main` 只接受负责人授权的合入；集成分支由 `canonwrit.toml` 的 `branches_integration` 声明（默认 `dev`），所有修改（含文档与治理）从集成分支拉独立分支，在单数 `.claude/worktree/<主题>` 的 worktree 中完成，禁用复数 `.claude/worktrees/` 与 `EnterWorktree`；验收后 `--no-ff` 合回并清理，细则见 `docs/guides/worktree.md`。
- Git 本地写操作直接执行，仅远端操作需按当前操作授权；单次提交至多一个实现层，tests 与 docs 收尾可同提交；纯机械格式化（工具自动产出、无人工逻辑改动，是否纯机械由人判断）不适用原子拆分，可临时清空钩子注册后单次全仓提交，提交后恢复钩子并执行全量 `verify`，提交信息用 `style`/`format` 标明纯机械性质。
- 临时停用 Git 钩子只能清空注册，不得改脚本本体或提交停用态；提交信息用中文描述实际改动、不加工具署名，注释与文档用中文、代码标识符用英文。
- 存储与接口使用 UTC ISO 8601 绝对时刻与带时区时间列，业务时区在 `canonwrit.toml` 声明并由展示显式转换；细则见 `docs/tech/time-conventions.md`。
- 输出按接收方需要的抽象层级组织：结论先行，项目缩写与自造词首次出现给全称与解释，标识符不作叙述主体；细则见 `docs/guides/communication.md`。
- 参照材料与会话内容只校准做法：会话正文与用户内容不得硬编码进源码、测试或文档，参照材料不得固化进产物、接口、指标或功能形态；细则见 `docs/guides/sdd.md` §6。
- 浏览器验收与资源占用按 `docs/guides/development.md` 受管章节执行，结束后清理本次启动的标签页、进程、容器与 VM；代码与文档审查用 `/backend-review`、`/frontend-review`、`/doc-review` 按需触发，不是合并前置门禁。
<!-- canonwrit:hard-constraints end -->

<!-- canonwrit:doc-matrix begin -->
## 3. 权威文档矩阵

开始任务前按变更范围读取对应文档：变更范围覆盖某主题时，对矩阵中相关行逐一行判定读或不读并说明理由，平台通用行与本仓登记行同等权威，不得因措辞跨仓通用而降权；目标文档尚未建立时先补规范，不得在无规范情况下推断设计。下表是平台保证存在的权威来源；矩阵同时是权威来源的导航索引与举例，不是归属的穷举清单，缺行不得推断该类事实无承接——归属按 `docs/guides/document-governance.md` §2 的文档类型与各文档的「适用范围」「不负责」判定。本仓独有的权威来源在 `canonwrit.toml` 的 `[[doc_matrix]]` 登记，由 `canonwrit sync` 渲染在「本仓登记」表中。同主题的本仓行会替换对应平台行。

| 主题 | 唯一权威来源 |
|---|---|
| 系统拓扑、组件职责与关键机制 | `docs/tech/architecture.md` |
| 对外契约 | `docs/contracts/`（`README.md` 为索引） |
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
| 跨批次实施计划与变更规格（非长期真源，只引用真源） | `docs/plans/README.md`（索引；具体规格 `spec/`） |
| 重要架构决策 | `docs/decisions/README.md`（治理规则与索引；具体决策文档由索引定位） |
| 行为变更记录（按日期追加） | `docs/changelog.md` |

文档冲突或实现领先于规范时，不自行选择方便实现的一方：先输出裁决候选并取得负责人有效裁决。
<!-- canonwrit:doc-matrix end -->

## 本仓专属

> 本节由 `canonwrit sync` 跳过，只写本仓差异。

- 本仓是规则与检查器的唯一实现源；规则改动先改 `policy/manifest.toml` 与对应源文件，再 `sync` 入口。
- 本仓双重角色不混淆：往本仓文档或受管内容增加条目时，先判定该条目是否适用于消费仓、是否要经搬运清单下发，不得因平台仓身份只改自己；仅平台仓自身需要的约定（如角色边界、汇报口径）只写本节或 `.claude` 记忆，不进受管内容。
- 汇报本仓改动固定两层：根治层（机制与规则变更、消除的产生机制）与消费层待做（存量仓落实项与触发时机，如「下次 sync」）；缺层显式写「无」。
- 每次对消费仓执行 `sync` 后，逐仓汇报相对该仓上一次 `sync` 的受管内容差异：以 `sync` 输出的「相对上次 sync」差异行为底稿（内容基线见 [ADR-0025](docs/decisions/adr-0025-sync-content-baseline.md)），语义说明（对应哪个 ADR、如何裁决）按差异行补述；不得以平台版本号代替逐仓差异，避免各仓起点不一致时漏报。
- 检查器只自动化可机械裁决的边界，不用正则替代负责人对产品语义的裁决。
- 搬运清单：[`policy/manifest.toml`](policy/manifest.toml)；平台架构：[docs/tech/architecture.md](docs/tech/architecture.md)；接入方式：[README.md](README.md)。
