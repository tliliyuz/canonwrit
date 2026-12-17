# 治理配置契约

| 适用范围 | 消费仓的 `canonwrit.toml`、受管入口块、契约文档与初始化/同步流程 |
| 不负责 | 各仓业务规范与目录结构；检查器实现与 L0 规则文本见治理平台仓库 |

本文件由治理平台打包到消费仓，与平台版本逐字一致。仓内编辑会在 `verify` 时
被判为漂移；需要更新时运行 `canonwrit sync`，不要手改。

## 1. 文件归属

| 文件 | 归属 | 维护方式 |
|---|---|---|
| `canonwrit.toml` | 消费仓 | owner 手工维护，只写本仓差异；平台不静默改写 |
| `docs/contracts/canonwrit-toml.md` | 平台 | `init` / `sync` 写入，勿手改 |
| `docs/guides/sdd.md`、`docs/guides/architecture-baseline.md`、`docs/guides/communication.md`、`docs/guides/worktree.md`、`docs/guides/document-governance.md`、`docs/guides/document-format.md`、`docs/tech/time-conventions.md`、`docs/tech/environment-conventions.md` | 平台 | `init` / `sync` 逐字写入，勿手改 |
| `AGENTS.md`、`CLAUDE.md` 的主题受管块 | 平台 | `init` / `sync` 写入，块外内容归 owner |
| `docs/guides/development.md` 的 `verification`、`resources` 受管章节 | 平台 | `sync` 只替换章节块内，块外归 owner |
| `.claude/commands/backend-review.md`、`frontend-review.md`、`doc-review.md` 的 `review-common` 与各层主题块 | 平台 | `init` / `sync` 写入，块外内容归 owner |
| `.claude/hooks/guard-git-write.py` | 平台 | `init` / `sync` 写入，勿手改 |
| 其余文档与代码 | 消费仓 | owner 手工维护 |

## 2. 配置分层与合并

治理规则分三层，消费仓只声明自己的差异：

| 层 | 载体 | 内容 |
|---|---|---|
| L0 基线 | 平台 `policy/` | 所有仓共同遵守的文本规则，不可按仓裁剪 |
| L1 技术包 | 平台 `packs/<pack>.toml` | 工具链命令与原子层默认值 |
| L2 仓库事实 | 消费仓 `canonwrit.toml` | 排除前缀、文档清单、层覆盖、时区等差异 |

合并规则：同名键以 L2 覆盖 L1；`[atomic]` 与 `[time]` 按段合并；未声明的键回落到
默认值。顶层键必须写在任何 `[段]` 之前（TOML 规则）；误写进 `[checks]` 的顶层键
会被兼容读取，但不作为新配置的写法。旧配置名 `governance.toml` 已退役，平台只读
`canonwrit.toml`。

平台侧的 `policy/manifest.toml` 是分发内容的唯一清单（入口短文本、整份受管文档、
受管章节、宿主与一次性骨架）。清单不随 `init` 下发，消费仓只维护自己的
`canonwrit.toml` 差异。

## 3. 键清单

| 键 | 类型 | 默认 | 含义 |
|---|---|---|---|
| `branches_integration` | 字符串 | `dev` | 集成分支名：worktree 从此分支创建、验收后合回；须为非空且不含空白的 Git 分支名。`main` 为固定保护分支名 |
| `language` | 字符串 | `zh` | 分发内容语言，可选 `zh` \| `en`；`init`/`adopt` 按 `--lang` 写入，owner 维护，`sync` 只按此声明刷新、不改写本键 |
| `[repo] name` | 字符串 | 仓库目录名 | 仓库标识 |
| `[repo] pack` | 字符串 | `python-service` | 选择 L1 技术包 |
| `excluded_prefixes` | 字符串数组 | `[]` | 不参与文档结构检查的目录前缀 |
| `numbered_docs` | 字符串数组 | `[]` | H2 必须连续整数编号的文档；受管章节宿主文档自动纳入，无需登记 |
| `authority_docs` | 字符串数组 | `[]` | 需在正文前声明「适用范围」「不负责」的文档；不得指向 `docs/plans/`（计划不是长期真源）。新增文档带「适用范围」元数据却未登记时由 `new_authority_doc` 报错，登记本键即负责人批准新建的机械落点。`init`/`adopt` 的 `--approve-doc` 只批准创建，不替代本键；新建配置写入实际创建的批准文档，已有配置由 owner 补登记 |
| `[[doc_matrix]]` | 表数组 | `[]` | 本仓权威文档矩阵行（`topic` + `doc`）；文件型 `doc` 位于 `docs/` 下时须同时登记 `authority_docs`，且 `doc` 不得指向 `docs/plans/` |
| `history_docs` | 字符串数组 | `["docs/changelog.md"]` | 允许出现实施日期与提交证据的文档 |
| `deprecated_docs` | 字符串数组 | `[]` | 不允许新增内容的文档 |
| `decisions_dir` | 字符串 | `docs/decisions` | ADR 目录 |
| `env_example` | 字符串 | `.env.example` | 环境键清单文件 |
| `environment_doc` | 字符串 | `docs/tech/environment.md` | 环境变量权威文档 |
| `env_local` | 字符串 | `.env` | 本机密钥文件；存在时须覆盖 `env_example` 全部键（Git 忽略） |
| `env_scan_exclude` | 字符串数组 | `[]` | 代码侧环境键扫描的额外豁免前缀；`tests/` 始终豁免 |
| `[checks] <name>` | 布尔 | 启用 | 显式写 `false` 才关闭对应检查 |
| `[entrypoints] max_lines` | 整数 | `120` | 入口文件总行数上限（`entry_budget`） |
| `[entrypoints] max_owner_lines` | 整数 | `40` | 「## 本仓专属」行数上限 |
| `[atomic] max_implementation_layers` | 整数 | `1` | 单次提交允许的实现层数 |
| `[atomic] closing_layers` | 字符串数组 | `["tests", "docs"]` | 可与实现层同提交的收尾层 |
| `[[atomic.layer]]` | 表数组 | 技术包默认值 | 文件到实现层的映射（`name` + `patterns`） |
| `[toolchain]` | 字符串表 | 技术包默认值 | 工具链命令，供 CI 与文档引用 |
| `[time] business_timezone` | 字符串 | 空 | 本仓唯一业务时区；声明后启用 `time_conventions` |
| `[time] allow_paths` | 字符串数组 | `[]` | 时区检查的追加豁免 |
| `[[time.forbid]]` | 表数组 | `[]` | 追加的时区禁用规则（`pattern` / `globs` / `message`） |

`[[doc_matrix]]` 登记本仓独有的权威来源：`topic` 与平台矩阵同主题时覆盖平台行，否则
追加为「本仓登记」行。表数组开始后不能再写顶层键，追加在文件末尾最稳妥。

`[time]` 段的键必须写在 `[[time.forbid]]` 之前（TOML 规则）。时区检查未声明
`business_timezone` 时整体跳过，便于未迁移仓库渐进接入；其余检查默认启用。

## 4. 初始化与同步

```text
python <平台路径>/governance.py init --repo <目标仓> --plan
python <平台路径>/governance.py adopt --repo <目标仓> --plan
python <平台路径>/governance.py adopt --repo <目标仓> --approve-doc <已批准路径>
python <平台路径>/governance.py init --repo <目标仓>
python <平台路径>/governance.py sync --repo <目标仓>
```

上面两行按模块入口写法保留（`governance.py` 是平台脚本入口）；安装后用主命令
`canonwrit init --repo <目标仓>`、`canonwrit sync --repo <目标仓>`。旧别名
`governance` 已退役（`canonwrit verify`、`canonwrit hooks` 等）。

- `init`/`adopt --plan`：只列出将要新建的权威文档候选，不写入任何文件。A 类受管
  文档与带「适用范围」元数据的骨架属于候选；ADR、目录索引与入口文件不在其内。
- `init`/`adopt --approve-doc <path>`：按负责人批准创建指定文档，可重复传入；未批准项
  不创建，命令返回 1，部分批准时只创建已批准项。批准只针对创建，不替代
  `authority_docs` 登记；新建配置写入实际创建的批准文档，已有配置不静默改写，
  由 owner 补登记后再验证。
- `init`：按 `policy/manifest.toml` 生成 `canonwrit.toml` 初稿（`[repo] name` 取
  目标目录名）、写入本契约文档与全部通用标准文档、搭建
  骨架文档集（含 `docs/tech/environment.md`）、填充 `DEVELOPMENT` 的受管章节、写入
  `.pre-commit-config.yaml`，并注入入口与分层审查命令的受管块。重复执行不产生改动。
- `sync`：按清单把受管内容更新到平台当前版本，不改 `canonwrit.toml`、骨架文档
  与受管块之外的正文。缺失受管文档只在已登记 `authority_docs` 或存在于 HEAD 时
  重建，不借升级静默新建权威文档。未初始化时报错，先运行 `init`。受管宿主或章节文档仍含旧
  `governance:` 标记时报错，不自动追加重复块。旧版
  `.claude/commands/review.md` 首次同步时迁移为 `backend-review.md`：保留旧受管块之外的
  本仓专属正文，写入新主题块后删除旧文件；目标文件已存在或旧块不完整时不删除旧文件，
  只在执行结果中提示人工处理。
- `.pre-commit-config.yaml` 缺失时由 `init` 写入；已存在时不改写。安装 git 钩子
  需执行 `pre-commit install` 与
  `pre-commit install --hook-type commit-msg --hook-type pre-push`。

## 5. 漂移门禁

- `manifest_complete`：清单声明的入口条目、受管文档与受管章节的源文件必须存在且
  非空；每个宿主的主题集合、每个章节宿主的主题集合与清单完全一致，未登记块与
  缺失块都报错；骨架必须有对应模板。退役台账登记的旧路径不得残留，路径型承接目标
  必须存在，活动 Markdown 与 TOML/YAML/JSON/INI/CFG 配置不得继续引用旧路径；
  变更记录、决策与计划中的历史引用豁免，pre-commit 钩子引用按退役清理语义检查。
- `hook_wiring`：校验已配置的治理钩子与 Claude guard matcher；非 CI 环境发现本机
  已安装任一治理 Git 钩子时，要求 `pre-commit`、`commit-msg`、`pre-push` 三个入口
  齐备，POSIX 系统上均有执行权限。CI 与没有本机钩子的克隆跳过本机安装检查；本项
  只读，不安装钩子或改写 Git 配置。
- `contract_pack`：本文件、全部通用标准文档、guard 钩子副本与平台版本逐字一致；
  两个入口文件的主题块、`DEVELOPMENT` 的受管章节与平台模板一致（`doc-matrix` 块
  按该仓 `[[doc_matrix]]` 渲染）；三个分层审查命令文件存在时，分别校验
  `review-common` 与 `backend-review` / `frontend-review` / `doc-review` 主题块（文件
  缺失不报错）。不一致时提示运行 `canonwrit sync`。
- `doc_matrix`：`[[doc_matrix]]` 的 `topic` 非空且不重复，`doc` 为仓内相对路径且
  目标存在；位于 `docs/` 下的文件型 `doc` 必须同时写入 `authority_docs`。目录型
  `doc` 豁免权威元数据要求。`authority_docs` 与 `[[doc_matrix]]` 均不得指向
  `docs/plans/`：计划不是长期真源。目录索引、编号与 ADR 引用规则见
  `docs/guides/document-format.md`。
- `entrypoints`：`AGENTS.md` 与 `CLAUDE.md` 必须逐字节一致。
- `entry_budget`：入口总行数不超过 `[entrypoints] max_lines`；受管块外的二级标题
  只允许「## 本仓专属」，且该块不超过 `max_owner_lines`。通用标准放 `docs/`，入口
  只保留硬约束与索引。
- 主题块由 `<!-- canonwrit:<主题> begin -->` 与 `end` 界定（旧 `governance:` 标记
  已退役，不再被识别）；入口承载 `intro`、
  `core`、`hard-constraints`、`doc-matrix` 四个主题；三个分层审查命令各承载一份
  `review-common`，并分别承载 `backend-review`、`frontend-review`、`doc-review`。
  受管章节使用 `<!-- canonwrit:section:<主题> begin -->`，章节标题不带编号，
  块内标题不占宿主的 H2 编号序列。`doc-matrix` 块由平台表
  与本仓 `[[doc_matrix]]` 表组成；同主题的本仓行覆盖平台行。

## 6. 升级流程

1. 平台更新规则、检查或本契约文本。
2. 各消费仓运行 `canonwrit sync`，刷新受管内容。
3. 按 `verify` 的失败清单修本仓代码；修复动作归 owner。
4. 全量 `verify` 通过后提交。

## 7. 手改边界

通用规范只在平台定义，消费仓不复制、不本地改写。入口短文本住在平台的
`policy/entry/`，受管章节住在 `policy/sections/`，新增或修改时必须同时更新
`policy/manifest.toml`，再由各仓 `sync`。本仓确实需要的差异写成配置键（如 `[[doc_matrix]]`、`[time] allow_paths`、
`excluded_prefixes`）或块外正文；需要新的通用规则时，先在
平台登记条目并增加检查，再由各仓同步，避免各仓各自定义造成不一致。本仓补充权威
文档矩阵时，登记 `[[doc_matrix]]` 后运行 `canonwrit sync`，不要手改入口块。
