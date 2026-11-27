# governance-platform

统一开发治理体系的 L0 基线、L1 技术包与 L2 仓库配置，以及唯一的治理检查入口。
消费仓不再各自复制检查脚本，只保留 `governance.toml` 声明差异。

## 快速开始

1. 平台以可编辑安装就位后（`pip install -e <本仓路径>`），在目标仓执行
   `governance init --repo <目标仓>`：搭建治理骨架（决策索引、开发指南、架构
   说明、CHANGELOG、`.pre-commit-config.yaml`、guard 钩子、审查命令），生成
   `governance.toml` 初稿，打包契约文档并在 `AGENTS.md`、`CLAUDE.md` 注入全部
   主题受管块，在 `.claude/commands/review.md` 注入审查口径块。骨架文档按本仓
   自由改写；按需调整 `governance.toml` 差异。最后安装 git 钩子：
   `pre-commit install` 与
   `pre-commit install --hook-type commit-msg --hook-type pre-push`。
2. 平台更新契约、规则或钩子后，在目标仓执行
   `governance sync --repo <目标仓>` 刷新受管内容（不动骨架与块外正文）。
3. 每个特性批次合入 `dev` 前执行一次 `governance verify`。

## 组成

- `policy/CORE_RULES.md`：L0 文本约束。
- `packs/*.toml`：L1 技术包，提供工具链与原子层默认值。
- `governance.toml`：本仓的 L2 配置；消费仓在各自根目录维护同类文件。
- `docs/contracts/governance-toml.md`：配置契约，随 `init` 打包到消费仓。
- `governance_lib/pack.py`：初始化与同步，写入受管内容。
- `governance_lib/checks/`：九项可机械裁决的检查。
- `hooks/guard-git-write.py`：guard 钩子权威副本，随 `init`/`sync` 下发。
- `docs/decisions/`：本平台的 ADR 与索引。
- `tests/`：验收测试；`python -m unittest discover -s tests -t .` 运行。

## 设计边界

只自动化可机械裁决的边界，不尝试用正则替代负责人对产品语义的裁决。规格与验收
条件见 `docs/plans/P1-skeleton-spec.md`、`docs/plans/P2-time-conventions-spec.md`、
`docs/plans/P4-init-scaffold-spec.md` 与
`docs/plans/P5-full-generic-rules-spec.md`。