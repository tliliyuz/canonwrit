# canonwrit

Canonwrit（canon + writ，正典令）是统一开发治理体系：平台以三层结构承载规则——
L0 基线（`policy/`）定义所有仓共同遵守的文本规则与分发清单，L1 技术包
（`packs/`）提供工具链与原子层默认值，L2 仓库配置（`canonwrit.toml`）只声明
各仓差异。消费仓不再各自复制检查脚本，通过唯一的治理入口 `canonwrit`
（`governance` 在迁移窗口内仍可用）完成检查。

品牌与公开标识符正按 [ADR-0026](docs/decisions/ADR-0026-canonwrit-rename.md)
分三阶段迁移：命令与配置名已切换为 `canonwrit`（旧名兼容回退），模块名
`governance_lib` 保持不变，将在后续阶段按独立 ADR 裁决。

## 快速开始

1. 平台以可编辑安装就位（`pip install -e <本仓路径>`）。
2. 在目标仓执行 `canonwrit init --repo <目标仓>`：按 `policy/manifest.toml`
   生成治理骨架（`docs/` 分层索引、
   [ADR-0001](docs/decisions/ADR-0001-governance-baseline.md)、架构说明、开发指南、
   CHANGELOG、`.pre-commit-config.yaml`、guard 钩子、审查命令），写入通用标准文档
   （SDD、架构基线、架构分层、前端交互、沟通规范、分支与 worktree、文档格式、
   文档治理、时间口径、环境约定）与开发指南受管章节，在 `AGENTS.md`、
   `CLAUDE.md` 注入 `intro`、`core`、`hard-constraints`、`doc-matrix`
   四个主题块，并生成 `canonwrit.toml` 初稿。
3. 骨架文档按本仓自由改写，`canonwrit.toml` 按需调整差异；最后安装 git 钩子：
   `pre-commit install` 与 `pre-commit install --hook-type commit-msg --hook-type pre-push`。
4. 平台更新契约、规则或钩子后，在目标仓执行 `canonwrit sync --repo <目标仓>`
   刷新受管内容：不动骨架与块外正文，先把旧命名空间的受管标记就地迁移为
   `canonwrit:`，再按迁移台账清理被承接的旧脚本，写回基线并输出差异行；
   仓内只有旧配置名 `governance.toml` 时输出迁移提示，不改写 owner 配置。
5. 每个特性批次合入 `dev` 前执行一次 `canonwrit verify`（全量终验）；
   日常提交由三层钩子自动把关（tier 1 提交信息、tier 2 暂存区快检、
   tier 3 推送前全量终验）。

## 命令

| 命令 | 用途 |
|---|---|
| `canonwrit init` | 初始化目标仓：治理骨架 + 配置初稿 + 受管内容 |
| `canonwrit sync` | 同步平台契约文档与入口受管块 |
| `canonwrit adopt` | 存量仓一次性接入：init + 钩子合并 + 入口重建 |
| `canonwrit check --staged --fast` | 暂存区快速检查（tier 2） |
| `canonwrit verify` | 全量终验（tier 3） |
| `canonwrit commit-msg <file>` | 提交信息检查（tier 1） |
| `canonwrit hooks` | 输出三层 pre-commit 配置 |

## 组成

- `policy/manifest.toml`：搬运清单，分发内容的唯一来源
  （[ADR-0007](docs/decisions/ADR-0007-transport-manifest.md)）。
- `policy/entry/`、`policy/sections/`：入口短文本与受管章节的渲染源。
- `packs/*.toml`：L1 技术包，提供工具链与原子层默认值。
- `canonwrit.toml`：本仓的 L2 配置；消费仓在各自根目录维护同类文件，
  键清单见 [配置契约](docs/contracts/governance-toml.md)。
- `governance_lib/pack.py`：按清单初始化与同步，写入受管内容。
- `governance_lib/checks/`：十二项可机械裁决的检查，`check` 与 `verify`
  共用同一注册表。
- `hooks/guard-git-write.py`：guard 钩子权威副本，随 `init`/`sync` 下发。
- `docs/decisions/`：本平台的 ADR 与索引。
- `tests/`：验收测试；`python -m unittest discover -s tests -t .` 运行。

## 设计边界

只自动化可机械裁决的边界，不尝试用正则替代负责人对产品语义的裁决。规格与验收
条件见 `docs/plans/spec/`（搬运清单、骨架、时间口径、入口预算等单批规格与
跨批次计划）。系统分层与组件职责见
[架构说明](docs/tech/architecture.md)；文档入口见
[文档中心](docs/README.md)。
