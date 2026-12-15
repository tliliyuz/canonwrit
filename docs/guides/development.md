# 开发指南

| 适用范围 | 治理平台的开发环境、命令、验证矩阵、提交与分支闭环 |
| 不负责 | 消费仓的业务开发流程；消费仓接入方式见 README |

## 1. 环境

只依赖 Python 3.11+ 标准库（`tomllib` 需要 3.11+），无第三方运行时依赖。
测试使用 `unittest`，不引入 pytest，降低消费仓接入成本。

## 2. 命令

```text
python -m unittest discover -s tests -t .   # 全部验收测试
python governance.py verify                  # 对本仓执行全量终验
python governance.py hooks                   # 输出三层 pre-commit 配置
python governance.py init --repo <目标仓> --plan     # 零写入列出待建权威文档
python governance.py adopt --repo <目标仓> --plan   # 零写入列出待建权威文档
python governance.py adopt --repo <目标仓> --approve-doc <已批准路径>
python governance.py init --repo <目标仓>    # 初始化：配置初稿 + 清单产物
python governance.py sync --repo <目标仓>    # 按清单刷新受管内容
```

已安装平台包时主命令为 `canonwrit`：`canonwrit verify`、`canonwrit hooks`、
`canonwrit init --repo <目标仓>`、`canonwrit sync --repo <目标仓>`；
旧命令别名 `governance` 已退役（[ADR-0026](../decisions/adr-0026-canonwrit-rename.md)）。

<!-- canonwrit:section:verification begin -->
## 验证矩阵

| 变更类型 | 必跑 |
|---|---|
| 业务代码 | 受影响模块的测试命令 |
| 接口与数据契约 | 契约测试与受影响模块测试 |
| 文档 | `canonwrit verify` 与本仓格式检查 |
| 配置与依赖 | 启动 smoke 与受影响模块测试 |
| 纯注释、生成物与配置 | `canonwrit verify`；说明无法制造业务 RED 的理由 |

验证结果必须附在完成声明中，写明实际执行的命令与结果；未执行的项写明原因，不得写成通过。
<!-- canonwrit:section:verification end -->

<!-- canonwrit:section:resources begin -->
## 资源与浏览器验收

- 页面验收只使用一个 space：不为单个任务另开 space，不占用、接管或关闭负责人正在使用的 space 与标签页；分步验收在同一标签内导航。
- 验收前查看本仓当前占用的浏览器标签页、进程、容器与 VM，只启动本次所需的浏览器、服务、容器与 VM。
- 验收结束关闭本次打开的全部标签页与 space，结束本次启动的进程与容器（`docker compose down` 或等价方式），关闭本次启动的 VM；清理本次创建的端口映射、卷与网络，不让服务或容器常驻。
- 容器与 VM 启动前确认归属；无法确认是否本次启动时先问负责人，不得默认保留，也不得删除他人正在运行的实例；不关闭负责人常驻的 Docker daemon 或宿主机服务。
- 需要多开并发进程、容器或 VM，或并行验收时先取得负责人确认；归属无法确认时先问负责人。
<!-- canonwrit:section:resources end -->

## 3. 提交与分支

- 本地写操作（提交、合并、切换、worktree、分支与标签管理）直接执行；
  仅远端操作（推送、拉取、PR、release）需要负责人针对当前操作授权。
- 分支来源、worktree 落点、合并与清理按 [WORKTREE](worktree.md) 执行。
- 提交信息用中文，只描述实际改动，不加 `Co-Authored-By` 等工具署名行。
- 原子提交按层纯度执行：单次至多一个实现层；每批次结束执行一次 `verify`。
- 纯机械格式化（`ruff format`、`eslint`/`prettier --fix` 等工具自动产出、无人工逻辑改动）不适用原子拆分：允许单次全仓提交，执行时临时清空钩子注册，提交后恢复三层钩子并执行一次全量 `verify`；提交信息用 `style`/`format` 标明纯机械性质。是否纯机械由人判断，不得夹带人工逻辑改动；`atomic_layers` 按文件路径判层，无法识别 diff 性质（[ADR-0001](../decisions/adr-0001-governance-baseline.md) 修订）。

## 4. 目录结构

```text
governance.py            命令行入口
governance_lib/          配置、仓库事实、检查器与执行器
governance_lib/checks/   十五项可机械裁决的检查
packs/                   L1 技术包
policy/manifest.toml     搬运清单（ADR-0007，按语言登记 sources）
policy/entry/{zh,en}/    入口主题短文本源
policy/sections/{zh,en}/ 受管章节源
policy/scaffold/{zh,en}/ C 类骨架模板源
policy/docs/en/          A 类规范英文译本（中文原件为唯一权威）
docs/                    架构、开发指南、决策与变更记录
tests/                   验收测试与夹具构建器
```

## 5. 时间与时区检查

消费仓在 `canonwrit.toml` 声明 `[time] business_timezone` 后启用
`time_conventions`；未声明时跳过。可追加 `[[time.forbid]]` 规则与 `allow_paths`
豁免，内置规则与验收条件见 [P2 规格](../plans/spec/p2-time-conventions-spec.md)。

## 6. 搬运清单与分发

`policy/manifest.toml` 是分发内容的唯一来源：入口短文本、整份受管文档、受管章节、
宿主与一次性骨架都在清单中登记，代码不再枚举。`init` 按清单写出产物，`sync` 先按
`[[retire]]` 退役登记删除消费仓同源旧内容并清理引用钩子——非 `exclude` 字段引用
旧路径时删除整条钩子，`exclude` 正则中与旧路径完全相等的分支就地剪除，其余分支
保留（[ADR-0007](../decisions/adr-0007-transport-manifest.md)）——再刷新受管
内容，并只增不减地把受管文档与 guard 钩子补入 `end-of-file-fixer` 的 exclude
（[ADR-0011](../decisions/adr-0011-adopt-existing-repos.md)），其余配置不动；
`manifest_complete` 校验清单与安装结果一一对应（含退役登记：登记路径不得残留，
钩子引用按「`sync` 是否仍会改动」判定；路径型承接目标与活动文档/配置中的旧路径
引用也校验），`contract_pack` 校验已登记内容是否漂移。`hook_wiring` 对已出现的本机
治理钩子只读校验安装完整性；CI 与未安装本机钩子的克隆跳过该判据，不改写用户 Git 配置。

分发内容按语言维度选取：清单每个单元的源按仓声明的 `language`（`zh`/`en`）取值，
目标路径与权威文档矩阵不随语言变化。`init`/`adopt` 用 `--lang zh|en` 写入仓级声明，
`sync` 只按声明刷新、不接受语言切换，平台 `verify` 校验已声明语言下各单元齐备
（[ADR-0028](../decisions/adr-0028-language-variants.md)）。

分发分四类：A 类整份逐字（契约、SDD、文档格式、文档治理、时间口径）、B 类受管
章节（本指南的「验证矩阵」与「资源与浏览器验收」两节、决策索引的「决策族与承载关系」
规则）、C 类一次性骨架（决策索引、开发指南、架构、运行周期、CHANGELOG）、D 类检查器
由平台执行。`AGENTS.md` 与 `CLAUDE.md` 只承载 `intro`、
`core`、`hard-constraints`、`doc-matrix` 四个主题块；`review-common` 与
`backend-review`、`frontend-review`、`doc-review` 分别进入三个分层审查命令。
规格见 [P0 搬运清单规格](../plans/spec/p0-transport-manifest-spec.md)，决策见
[ADR-0007](../decisions/adr-0007-transport-manifest.md)。

`init`/`adopt` 的 `--approve-doc` 可重复传入，只批准创建指定权威文档；未批准项
不创建并返回 1，部分批准时只创建已批准项。批准不替代 `canonwrit.toml` 的
`authority_docs` 登记，新建配置写入实际创建的批准文档，已有配置由 owner 补登记。
`sync` 只重建已登记或 HEAD 中已有的受管文档，不静默新建权威文档。

## 7. 检查器开发约定

- 每个检查器必须带正例（clean 仓库不报）与反例（构造违规、命中报错）夹具；新增或修改
  检查器先写失败测试并观察到 RED，再实现。反例失败必须源于目标行为缺失，而非语法或环境。
- 钩子解释器契约：本地钩子用 `language: system` 时依赖 PATH 上的 Python 与已激活环境内的
  包；平台治理钩子统一 `python -m governance_lib`，不依赖 venv 激活顺序，禁止硬编码平台路径。
- 门禁只验执行不验完备，新增判据要同时回答「什么情况会漏」；见
  [治理完备性规格](../plans/spec/2026-11-27-governance-completeness-spec.md)。
