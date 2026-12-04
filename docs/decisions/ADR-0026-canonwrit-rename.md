# ADR-0026 — 项目定名 canonwrit 并分阶段迁移公开标识符

## 元数据

| 状态 | accepted |
|---|---|
| 日期 | 2026-12-03 |
| 决策人 | 负责人 |
| 相关决策 | ADR-0007 |

## 背景

平台长期以 `governance-platform` 作为仓库名、分发名与文档自称。该名称描述功能类别，
不是可识别的项目身份，也不利于域名、仓库与命令的长期识别。平台需要一个语义贴合
「单方裁决、机械守门、单向下发」且在各注册表与域名可长期占用的名称。

平台当前的公开标识符不止名称本身：

| 标识符 | 消费方 | 迁移约束 |
|---|---|---|
| `governance` 命令 | 消费仓文档与人工操作 | 可直接新增别名，退役需等消费仓切换 |
| `python -m governance_lib` | 消费仓三层 git 钩子 | 模块改名会破坏既有钩子，需独立迁移 |
| `governance.toml` | 消费仓 L2 配置 | owner 维护，平台不能静默改名 |
| `governance:section:*` | AGENTS.md 等受管块标记 | 标记与块内容一起下发，需双识别迁移 |
| `governance-platform` 分发名 | pip 安装与外部引用 | 改名影响安装方式，放在最后 |

2026-12-03 对候选名做注册表与域名粗扫：`canonwrit` 在 PyPI 与 npm 无同名包，
GitHub 无精确同名用户或仓库；`canonwrit.com`、`canonwrit.dev`、`canonwrit.io`
经 RDAP 查询均未注册。商标检索属专业外部检索，不在本次自动扫描范围。

## 决策问题

选择项目品牌名，并确定一种既能完成标识符迁移、又不让消费仓在迁移窗口内失去钩子与
配置的落地方式。

## 备选方案

### 命名候选

- `canonwrit`（采纳）：`canon`（正典）加 `writ`（令状），表达「以正典约束、以令状
  下发」；注册表与域名可用性最好。
- `canonwright`（放弃）：语义相近，但 `canonwright.com` 已是真实创意科技公司，GitHub
  另有两个同名活跃仓库，冲突不可控。
- `sigilroot`、`keepwrit`（备选）：注册表与域名同样干净，但与治理语义的贴合度低于
  `canonwrit`，保留为后续产品线备选。

### 方案 A：分阶段迁移（采纳）

先定品牌、命令别名与仓库名，配置文件与受管标记在下一个 `sync` 周期做双读兼容，最后
在消费仓全部迁移后退役旧名。

### 方案 B：只定展示名

只改 README 与文档，命令、包名、配置名与标记永久保留。零迁移成本，但品牌与标识符
长期不一致，每份文档都要解释两套名称；放弃。

### 方案 C：一次性全量改名

包名、命令、配置名与受管标记立即全部替换。迁移窗口内消费仓的钩子与配置会失效，
且 `.pre-commit-config.yaml` 属消费仓自有骨架，平台无法通过 `sync` 统一刷新；回滚需
同时恢复多处；风险高于收益，放弃。

## 决策

采用方案 A。

- 选了什么：品牌名 `canonwrit`；仓库远端与本地目录同步改名；公开标识符按三阶段迁移。
- 放弃了什么：只定展示名；一次性全量改名；`canonwright`、`sigilroot`、`keepwrit`
  三个候选名。
- 为什么：分阶段让每个阶段都有可验证的退出条件，消费仓在任一时刻都保留可用入口；
  名称与机制语义一致，域名与注册表已具备可用性。
- 代价是什么：一个 `sync` 周期以上的双名并存，文档、测试与沟通需同时覆盖两套名称；
  阶段二需要双读与双标记识别；本地目录改名会使旧会话路径失效，外部工具投影需重新配置。

迁移阶段与退出条件：

| 阶段 | 范围 | 退出条件 |
|---|---|---|
| 阶段一（本次） | 展示名、`canonwrit` 命令别名、生成文本品牌、仓库远端与本地目录改名；模块名、配置名与受管标记不动 | 两个命令入口均可用；全量测试与 `verify` 通过 |
| 阶段二（下次 `sync` 周期） | 配置优先读 `canonwrit.toml`、回退 `governance.toml`；`init`/`adopt` 只生成新名；受管标记双识别并就地迁移；ADR 引用前缀接受 `canonwrit`；钩子与文档主命令切换为新名 | 全部消费仓完成一次 `sync` 与 `verify`；旧名回退测试通过 |
| 阶段三（本次，退役） | 移除旧配置名回退、旧标记识别与 `governance` 命令别名；契约文档改名为 `docs/contracts/canonwrit-toml.md`，示例配置改名为 `canonwrit.toml.example`；旧契约文档路径登记 `[[retire]]` 退役台账，`sync` 删除消费仓残留 | 消费仓无旧名引用；拒绝旧写法的测试通过 |

阶段一不改变 `python -m governance_lib`，因为 `hook_wiring` 与消费仓既有钩子都依赖该
模块入口。模块名与分发名是否改为 `canonwrit`，在阶段二结束后以独立 ADR 裁决，避免把
钩子契约变更混入品牌迁移。

## 边界

- 只迁移品牌、仓库名与上表列出的标识符；不改变规则内容与检查判据，阶段二新增的引用
  前缀与双读兼容除外。
- 域名注册与商标检索属负责人外部动作，不在仓库实现范围。
- `.agent` 等外部工具的项目投影不随仓库改名自动迁移，需在改名后重新配置。
- 消费仓在阶段二迁移配置文件名时，由各仓 owner 执行改名；平台只提供读取兼容与提示，
  不静默改写 owner 维护的 `governance.toml`。

## 后果

- 阶段一后仓库与远端名为 `canonwrit`，而命令、模块、配置与标记仍用旧名；README 与
  ADR 必须明确指向本迁移计划，避免新使用者误以为安装失败。
- 阶段二会给所有消费仓带来一次受管内容更新：配置双读提示、标记迁移与新命令说明。
- 阶段三完成后旧名不再出现在仓库、文档与钩子中；若模块名或分发名另立 ADR，则还有
  一次独立迁移。
- 本地目录改名会破坏旧会话的绝对路径；Git worktree 登记需在改名后重新检查。

## 验证方式

- 命名可用性：2026-12-03 以 PyPI、npm、GitHub 用户与仓库搜索、`.com`/`.dev`/`.io`
  RDAP 查询为样本；判定标准为无精确同名包、用户或仓库，三个域名 RDAP 返回未注册。
  商标检索不适用：需专业机构按尼斯分类检索，自动化结果不能作为法律结论。
- 阶段一：`python -m unittest discover -s tests -t .` 与 `python governance.py verify`
  全通过；`pyproject.toml` 的 `governance` 与 `canonwrit` 均映射到
  `governance_lib.cli:main`；`git diff --check` 无输出；`AGENTS.md` 与 `CLAUDE.md`
  逐字节一致。
- 阶段二：在干净夹具仓与至少一个消费仓执行 `sync`，验证配置双读、旧名提示与标记
  迁移；回滚测试确认移除新配置后仍能用旧名启动。
- 阶段三：搜索仓库与消费仓无旧名引用；检查器对旧写法的拒绝测试通过；消费仓执行
  `sync` 后旧契约文档路径被退役台账删除，钩子 `exclude` 中与旧路径相等的分支被剪除，
  残留时报 `manifest_complete` 失败。
- 成本口径：每个阶段一次全量 unittest 与一次 `verify`；阶段二每个消费仓一次 `sync`
  与一次 `verify`；无新增运行时依赖与服务。

## 验收条件

- 阶段一：ADR 登记；README、入口与架构文档使用 `canonwrit` 展示名；`pyproject.toml`
  同时暴露 `governance` 与 `canonwrit`；`governance_lib`、`governance.toml` 与
  `governance:section:*` 保持可用；远端仓库与本地目录改名为 `canonwrit`，`origin`
  指向新地址；全量测试、`verify` 与 `git diff --check` 通过。
- 阶段二：`canonwrit.toml` 优先与 `governance.toml` 回退均有测试；`init`/`adopt` 只
  生成新名；受管标记双识别与就地迁移有测试；`sync` 在仅见旧名时输出迁移提示且不改
  owner 配置；引用前缀接受 `canonwrit ADR-NNNN`。
- 阶段三：旧配置名、旧标记与 `governance` 别名无引用；拒绝旧写法的测试通过；全部
  消费仓完成一次迁移后的 `sync` 与 `verify`；消费仓旧契约文档
  `docs/contracts/governance-toml.md` 不残留。

## 修订记录

- 2026-12-03 创建。负责人选定 `canonwrit`，并裁决分阶段改名、仓库远端与本地目录同步
  改名。
- 2026-12-04 阶段三执行。负责人裁决阶段三范围一并包含契约文档改名：`governance-toml.md`
  → `canonwrit-toml.md`（zh 原件与 `policy/docs/en` 译本同步），示例配置
  `governance.toml.example` → `canonwrit.toml.example`。旧配置名回退、旧标记识别与
  `governance` 命令别名退役；`init`/`sync` 在受管宿主或章节文档仍含旧命名空间标记时
  直接报错，不自动追加重复块。模块名 `governance_lib`、分发名 `governance-platform`、
  根脚本 `governance.py` 与 `.governance-syncstate.json` 仍留待独立 ADR 裁决。
- 2026-12-04 阶段三收尾（实现纠偏，核心决策不变）：为落实「消费仓无旧名引用」，将旧契约
  文档路径 `docs/contracts/governance-toml.md` 登记入 `[[retire]]` 一次性迁移台账，`sync`
  删除消费仓残留，`manifest_complete` 对残留报错；台账登记对象由「同源旧脚本」澄清为
  「同源旧内容」。平台文档中「阶段二迁移窗口内 `governance` 别名仍可用」的陈述同步收敛
  为已退役，`DOCUMENT_FORMAT` 中「兼容旧 `governance:section:*`」的表述按旧标记已退役
  的事实删除。依据既有阶段三退出条件修订本 ADR，并同步修订
  [ADR-0007](ADR-0007-transport-manifest.md)，不新增编号。
- 2026-12-04 阶段三收尾（残留清理补全，核心决策不变）：退役台账删除旧契约文档后，
  消费仓钩子 `exclude` 正则中仍保留旧路径分支（正则转义写法），而
  `manifest_complete` 只按字面路径检查、识别不到该残留；产生机制是退役清理只覆盖
  文件删除与整条钩子，未处理 `exclude` 分支。修复方式是在退役通道内剪除与旧路径
  完全相等的分支（字面或转义写法），并把残留判定改为「`sync` 是否仍会改动该引用」，
  与清理语义一致；owner 自有分支不变。依据阶段三退出条件「消费仓无旧名引用」修订，
  不新建编号；同步修订 [ADR-0007](ADR-0007-transport-manifest.md) 的清理语义与
  [ADR-0011](ADR-0011-adopt-existing-repos.md) 的「只增不减」适用边界。