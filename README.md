# canonwrit

Canonwrit（canon + writ，正典令）是统一开发治理体系：L0 基线、L1 技术包与 L2 仓库配置，
以及唯一的治理检查入口。消费仓不再各自复制检查脚本，只保留 `governance.toml` 声明差异。

品牌与公开标识符分阶段迁移中：命令同时提供 `governance` 与 `canonwrit`，配置名与受管
标记将在下个 `sync` 周期切换，计划见 [ADR-0026](docs/decisions/ADR-0026-canonwrit-rename.md)。

## 快速开始

1. 平台以可编辑安装就位后（`pip install -e <本仓路径>`），在目标仓执行
   `governance init --repo <目标仓>`：按 `policy/manifest.toml` 搭建治理骨架
   （决策索引、开发指南、架构说明、运行周期、CHANGELOG、
   `.pre-commit-config.yaml`、guard 钩子、审查命令），生成 `governance.toml`
   初稿，写入通用标准文档（SDD、架构基线、沟通规范、分支与 worktree、文档格式、
   文档治理、时间口径、环境约定）、开发指南的受管章节，并在 `AGENTS.md`、`CLAUDE.md`
   注入 `intro`、`core`、`hard-constraints`、`doc-matrix` 四个主题块。骨架文档
   按本仓自由改写；按需调整 `governance.toml` 差异。最后安装 git 钩子：
   `pre-commit install` 与
   `pre-commit install --hook-type commit-msg --hook-type pre-push`。
2. 平台更新契约、规则或钩子后，在目标仓执行
   `governance sync --repo <目标仓>` 刷新受管内容（不动骨架与块外正文）。
3. 每个特性批次合入 `dev` 前执行一次 `governance verify`。

## 组成

- `policy/manifest.toml`：搬运清单，分发内容的唯一来源（[ADR-0007](docs/decisions/ADR-0007-transport-manifest.md)）。
- `policy/entry/`、`policy/sections/`：入口短文本与受管章节的渲染源。
- `packs/*.toml`：L1 技术包，提供工具链与原子层默认值。
- `governance.toml`：本仓的 L2 配置；消费仓在各自根目录维护同类文件。
- `docs/contracts/governance-toml.md`：配置契约，随 `init` 打包到消费仓。
- `governance_lib/pack.py`：按清单初始化与同步，写入受管内容。
- `governance_lib/checks/`：十二项可机械裁决的检查。
- `hooks/guard-git-write.py`：guard 钩子权威副本，随 `init`/`sync` 下发。
- `docs/decisions/`：本平台的 ADR 与索引。
- `tests/`：验收测试；`python -m unittest discover -s tests -t .` 运行。

## 设计边界

只自动化可机械裁决的边界，不尝试用正则替代负责人对产品语义的裁决。规格与验收
条件见 `docs/plans/spec/P0-transport-manifest-spec.md`、
`docs/plans/spec/P1-skeleton-spec.md`、`docs/plans/spec/P2-time-conventions-spec.md` 与
`docs/plans/spec/P6-entry-budget-spec.md`。