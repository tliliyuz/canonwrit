# governance-platform Agent 指南

<!-- governance:intro begin -->
本文件是 Agent 入口：只保留核心规范、硬性约束与权威文档矩阵。通用规范由
governance-platform 维护：`AGENTS.md` 与 `CLAUDE.md` 必须逐字节一致，受管块由
`governance sync` 写入，块外「本仓专属」归本仓所有；入口行数与块外结构受门禁约束。
<!-- governance:intro end -->

<!-- governance:core begin -->
## 1. 核心规范

- 任何业务行为先有可审查的规范，再由测试转成可验收条件，最后才写实现；流程、RED/GREEN 规则与 ADR 检查见 [SDD 指南](docs/guides/SDD.md)。
- 新仓 `init` 后先写架构基线再写实现；「最小实现」是贯通真实存储、真实接口与真实接线的纵切，不得以静态页面、假数据或临时脚本替代；细则见 [ARCHITECTURE_BASELINE](docs/guides/ARCHITECTURE_BASELINE.md)。
- 修改任何 Markdown 前完整阅读 [DOCUMENT_FORMAT](docs/guides/DOCUMENT_FORMAT.md) 与 [DOCUMENT_GOVERNANCE](docs/guides/DOCUMENT_GOVERNANCE.md)，改后按 [DEVELOPMENT](docs/guides/DEVELOPMENT.md) 的验证矩阵执行检查。
- 任何问题先按第一性原理归因并消除产生机制；长期事实当次落盘；接消息先判断意图，诊断只给结论，明确要求变更才动手。
<!-- governance:core end -->

<!-- governance:hard-constraints begin -->
## 2. 硬性约束

以下约束依赖人工判断兜底，机械检查无法完全覆盖。

- 密钥、token、口令只经 `.env` 注入，禁止进入仓库、文档与提交信息；值的登记与本机落盘流程见 `docs/tech/ENVIRONMENT_CONVENTIONS.md`。
- Git 本地写操作（提交、合并、变基、切换、worktree、分支与标签管理）一律直接执行，不征求负责人确认；仅远端操作需要针对当前操作明确授权。
- 单次提交至多一个实现层，tests 与 docs 收尾层可同提交；提交信息用中文描述实际改动，不加工具署名行。
- 权威文档在正文前声明适用范围与不负责，实施历史只进 ADR/CHANGELOG，弃用文档不得新增内容；密钥值不进 Markdown。
- 会话正文、用户内容与原始观测只进本仓真源，禁止硬编码进源码、测试或文档；真源位置在本仓专属声明。
- 存储与接口使用 UTC ISO 8601 绝对时刻与带时区时间列；业务时区在 `governance.toml` 声明，展示必须显式转换。细则见 `docs/tech/TIME_CONVENTIONS.md`。
- `main` 只接受负责人授权的合入，`dev` 是集成分支；修改从 `dev` 拉独立分支与 `git worktree`，验收后立即 `--no-ff` 合回 `dev` 并删除分支与 worktree。
- 临时停用 Git 钩子只能清空注册，不改脚本本体（禁止用 `exit 0` 替换绕过）；停用态配置先恢复再暂存，不得提交。
- 只改当前任务与已确认规范覆盖的范围；背景与进入条件以权威文档状态为准；新增依赖先说明用途、维护状态、体积与替代方案。
- 未经批准不新增权威文档；临时规格与验收记录只放 Git 忽略目录；注释、文档与提交信息用中文，代码标识符用英文。
- 输出按接收方需要的抽象层级组织：结论先行，项目缩写与自造词首次出现给全称与解释，函数名、文件名、键名不作叙述主体；对负责人不要求裁决实现细节。细则见 `docs/guides/COMMUNICATION.md`。
- 开发期参照材料（示例、被测对象自带的数据与指标）只用于校准做法，禁止固化进生产系统的产物、接口、指标或功能形态；细则见 `docs/guides/SDD.md` §6。
- 浏览器验收与资源占用按 DEVELOPMENT 的受管章节执行：单 space、单标签、用完关闭；本次启动的进程、容器与 VM 一并关闭并清理端口/卷/网络，不占用负责人正在使用的会话。
- 代码审查用 `/review` 按需触发，口径见 `.claude/commands/review.md`；它不是合并前置门禁。
<!-- governance:hard-constraints end -->

<!-- governance:doc-matrix begin -->
## 3. 权威文档矩阵

开始任务前按变更范围读取对应文档；目标文档尚未建立时先补规范，不得在无规范情况下推断设计。下表是平台保证存在的权威来源；本仓独有的真源在入口文件块外补充。

| 主题 | 唯一权威来源 |
|---|---|
| 系统拓扑、组件职责与关键机制 | `docs/tech/architecture.md` |
| 对外契约 | `docs/contracts/`（`README.md` 为索引） |
| 规范驱动开发：ADR 检查、规格、验收测试与最小实现 | `docs/guides/SDD.md` |
| 架构基线与最小实现的最小边界 | `docs/guides/ARCHITECTURE_BASELINE.md` |
| 汇报与沟通：抽象层级、术语与标识符 | `docs/guides/COMMUNICATION.md` |
| 环境变量：键名、读取方与失败语义 | `docs/tech/ENVIRONMENT.md` |
| 密钥等敏感值的键登记、本机落盘与按名引用 | `docs/tech/ENVIRONMENT_CONVENTIONS.md` |
| 开发环境、命令、验证矩阵、提交粒度、分支闭环 | `docs/guides/DEVELOPMENT.md` |
| 文档标题、编号、模板与冗余边界 | `docs/guides/DOCUMENT_FORMAT.md` |
| 文档归属、冲突裁决、事实状态与入口镜像 | `docs/guides/DOCUMENT_GOVERNANCE.md` |
| 时间与时区：存储、解析、展示与业务时区 | `docs/tech/TIME_CONVENTIONS.md` |
| 业务运行周期、幂等键与业务日边界 | `docs/tech/OPERATION_TIME.md` |
| 重要架构决策 | `docs/decisions/README.md`（治理规则与索引；具体决策 `ADR-NNNN-*.md`） |
| 行为变更记录（按日期追加） | `docs/CHANGELOG.md` |

文档冲突或实现领先于规范时，不自行选择方便实现的一方：先输出裁决候选并取得负责人有效裁决。
<!-- governance:doc-matrix end -->

## 本仓专属

> 本节由 `governance sync` 跳过，只写本仓差异。

- 本仓是规则与检查器的唯一实现源；规则改动先改 `policy/manifest.toml` 与对应源文件，再 `sync` 入口。
- 检查器只自动化可机械裁决的边界，不用正则替代负责人对产品语义的裁决。
- 搬运清单：[`policy/manifest.toml`](policy/manifest.toml)；平台架构：[docs/tech/architecture.md](docs/tech/architecture.md)；接入方式：[README.md](README.md)。
