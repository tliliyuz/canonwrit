# CANONWRIT — 治理平台架构

| 适用范围 | 治理平台自身的分层、组件职责与三层钩子模型 |
| 不负责 | 消费仓的业务架构；各仓技术栈细节由 packs/ 承载 |

## 1. 分层

治理平台把规则分成三层，消费仓只声明自己的差异：

| 层 | 载体 | 内容 |
|---|---|---|
| L0 基线 | 平台 `policy/`（`manifest.toml` 与规则文本） | 所有仓共同遵守的文本规则与分发清单，不可按仓裁剪 |
| L1 技术包 | `packs/<pack>.toml` | 工具链命令与原子层默认值，按技术栈选择 |
| L2 仓库事实 | `canonwrit.toml` | 排除前缀、编号文档、权威文档、层覆盖等差异 |

## 2. 组件

- `governance.py`：命令行入口，提供 `check`、`verify`、`commit-msg`、`hooks`、
  `init`、`sync`；安装后主命令为 `canonwrit`，旧别名 `governance` 已退役。
- `governance_lib/config.py`：读取 L1/L2 配置并合并为不可变 `Config`。
- `governance_lib/repo.py`：文件遍历、暂存区与新增行读取；Git 仓按 ignore 语义取
  参与检查的文件，非 Git 目录回落全量遍历并跳过硬编码的构建产物目录。
- `governance_lib/pack.py`：按 `policy/manifest.toml` 初始化与同步，写入受管文档、
  主题块、受管章节与受管钩子。
- `governance_lib/checks/`：十五项可机械裁决的检查，互不依赖，全部返回失败消息列表。
- `governance_lib/runner.py`：单进程串行执行检查，供两种模式复用。

## 3. 三层钩子

| 层级 | 时点 | 内容 | 成本 |
|---|---|---|---|
| tier 1 | commit-msg | 提交信息（无工具署名行） | 常数 |
| tier 2 | pre-commit | 暂存区文件级治理检查；平台受管漂移仅告警 | 与变更规模成正比 |
| tier 3 | pre-push / CI | 全量终验 | 与仓库规模成正比，每批次一次 |

原子提交门禁只保留层纯度：单次提交至多一个实现层；tests/docs 收尾层可同提交。
旧门禁「实现层不得与收尾层混合」已取消，避免为满足门禁制造无意义提交。
纯机械格式化不适用层纯度与 ≤20 文件判据：允许临时清空钩子注册后单次全仓提交，
提交后恢复钩子并执行全量 `verify`（[ADR-0001](../decisions/adr-0001-governance-baseline.md) 修订）。

## 4. 运行方式

在消费仓根目录执行：

```text
python <治理平台路径>/governance.py check --staged --fast
python <治理平台路径>/governance.py verify
```

`check` 读取暂存区文件列表；`verify` 全量扫描。两者共用同一检查注册表，
不存在「快检通过、全量却漏项」的双实现漂移。tier 2 对平台受管内容相对平台版本的
漂移（`contract_pack`、`manifest_complete`）只输出警告、不阻塞提交：漂移属于待
`canonwrit sync` 收敛的存量，与本次变更无关；阻断与全量保证由 tier 3 承担
（[ADR-0001](../decisions/adr-0001-governance-baseline.md) 修订）。

## 5. 时间与时区

时间口径分两条轴：存储与接口使用 UTC 绝对时刻；业务与展示按仓库声明的
`business_timezone` 统一格式化。`time_conventions` 检查在仓库声明
`[time] business_timezone` 后才启用，内置禁止无时区构造、按进程时区解析裸时间
字符串与截取 ISO 时钟位的规则；未声明的仓库不受影响。规则与验收条件见
[P2 时间与时区规范封装规格](../plans/spec/p2-time-conventions-spec.md)，决策见
[ADR-0002](../decisions/adr-0002-time-conventions.md)。

## 6. 契约打包

`policy/manifest.toml` 是分发内容的唯一清单（[ADR-0007](../decisions/adr-0007-transport-manifest.md)）。`init` 与 `sync` 按清单把
四类内容写进消费仓：

- A 类，整份逐字：[治理配置契约](../contracts/canonwrit-toml.md)、`docs/guides/sdd.md`、
  `docs/guides/architecture-baseline.md`、`docs/guides/communication.md`、
  `docs/guides/worktree.md`、`docs/guides/document-governance.md`、
  `docs/guides/document-format.md`、`docs/tech/time-conventions.md`、
  `docs/tech/environment-conventions.md`；
- B 类，受管章节：`docs/guides/development.md` 内的 `verification` 与 `resources`
  两节，标题不带编号，块对宿主的 H2 编号序列透明；块外内容归 owner；
- C 类，一次性骨架：决策索引与 [ADR-0001](../decisions/adr-0001-governance-baseline.md)、开发指南、架构说明、运行周期、CHANGELOG；
- 入口与分层审查命令：`AGENTS.md`/`CLAUDE.md` 承载 `intro`、`core`、
  `hard-constraints`、`doc-matrix` 四个主题块；`.claude/commands/backend-review.md`、
  `frontend-review.md`、`doc-review.md` 各承载一份 `review-common`，并分别承载
  `backend-review`、`frontend-review`、`doc-review` 主题块；
  `doc-matrix` 块由平台表与本仓 `[[doc_matrix]]` 登记表组成（[ADR-0014](../decisions/adr-0014-owner-doc-matrix.md)）；
  `.claude/hooks/guard-git-write.py` 为平台权威副本。

`manifest_complete` 校验清单与安装结果一一对应（源存在、主题集合一致、无未登记
块），`contract_pack` 校验已登记内容是否逐字漂移（`doc-matrix` 按各仓配置渲染期望
块）。入口短文本住在 `policy/entry/`，
受管章节住在 `policy/sections/`，平台不持有第二份规则文本；入口总行数与块外结构
由 `entry_budget` 约束。受管内容归平台所有，消费仓只维护 `canonwrit.toml` 差异
与块外正文。规格见 [P0 搬运清单规格](../plans/spec/p0-transport-manifest-spec.md) 与
[P6 入口预算规格](../plans/spec/p6-entry-budget-spec.md)，决策见
[ADR-0006](../decisions/adr-0006-entry-budget-and-standard-docs.md)、
[ADR-0007](../decisions/adr-0007-transport-manifest.md)、
[ADR-0014](../decisions/adr-0014-owner-doc-matrix.md)、
[ADR-0015](../decisions/adr-0015-worktree-loop-as-managed-rule.md) 与
[ADR-0016](../decisions/adr-0016-review-command-split.md)。

清单另设 `[[retire]]` 迁移台账
（[ADR-0007](../decisions/adr-0007-transport-manifest.md)）：登记消费仓中已被平台承接的同源
旧内容——平台检查器承接的旧脚本、阶段改名后遗留的旧文档路径——`path` 为仓内相对路径，
`superseded_by` 说明承接方。`sync` 先删除登记文件，再按引用位置清理
`.pre-commit-config.yaml`：非 `exclude` 字段引用旧路径时删除整条钩子，`exclude`
正则中与旧路径完全相等的分支（字面或正则转义写法）就地剪除、其余分支保留，
整行只剩旧路径时删除该行；分支无法安全判定时保留原文并提示人工处理。清理在受管
排除清单的只增不减合并之前执行，再刷新受管内容；
`manifest_complete` 按「`sync` 是否仍会改动该引用」判定残留并失败，提示运行 `sync`。
该台账用于一次性迁移，不是分发
单元，`init` 不写入，且不得与 A/B/C 类路径或宿主重叠。

`init`/`sync` 收尾把各分发单元的内容指纹写入仓库根 `.governance-syncstate.json`
（随仓提交，`atomic_layers` 豁免、不计实现层）。下次 `sync` 读取旧基线、写回新基线，
并输出「新增 / 移除 / 内容更新 <unit>」差异行，作为逐仓汇报的底稿；语义说明仍由执行
会话按对应 ADR 补述。首次接入（基线缺失或损坏）只报登记事实，状态文件读写失败不阻断
同步。决策见 [ADR-0025](../decisions/adr-0025-sync-content-baseline.md)。

## 7. 平台自持

平台层治理遵循一条自持（dogfooding）等式：

```text
平台层治理 = 平台仓自身实践 = init 下发的治理能力
```

任何新增的通用规则必须同时满足三处一致，缺一即视为缺陷：

- **规则文本**：写进 `policy/entry/`、`policy/sections/` 或受管标准文档；
- **平台仓自身**：平台自己的仓库同样遵守该规则（例如目录 README、架构文档归入
  `docs/tech/`，平台仓自己先做到）；
- **分发能力**：`init` 能把它带到新仓（manifest 的 scaffold / managed_doc / section）。

可机械比对的部分由 `manifest_complete` 与 `contract_pack` 覆盖；其余靠评审时按此等式
逐条核对。范例：`DOCUMENT_FORMAT §3.3` 要求目录 README，平台仓补了自身 README，同时
`init` 为新仓生成同结构 README，三处一致才算落地。
