# governance-platform

统一开发治理体系的 L0 基线、L1 技术包与 L2 仓库配置，以及唯一的治理检查入口。
消费仓不再各自复制检查脚本，只保留 `governance.toml` 声明差异。

## 快速开始

1. 在目标仓执行 `python <本仓路径>/governance.py init --repo <目标仓>`：生成
   `governance.toml` 初稿，打包 `docs/contracts/governance-toml.md`，并在
   `AGENTS.md`、`CLAUDE.md` 末尾注入受管块。按本仓调整排除前缀、文档清单等差异。
2. 把 `python <本仓路径>/governance.py hooks` 的输出加入目标仓
   `.pre-commit-config.yaml`，启用三层钩子。
3. 平台更新契约或规则后，在目标仓执行
   `python <本仓路径>/governance.py sync --repo <目标仓>` 刷新受管内容。
4. 每个特性批次合入 `dev` 前执行一次 `python <本仓路径>/governance.py verify`。

## 组成

- `policy/CORE_RULES.md`：L0 文本约束。
- `packs/*.toml`：L1 技术包，提供工具链与原子层默认值。
- `governance.toml`：本仓的 L2 配置；消费仓在各自根目录维护同类文件。
- `docs/contracts/governance-toml.md`：配置契约，随 `init` 打包到消费仓。
- `governance_lib/pack.py`：初始化与同步，写入受管内容。
- `governance_lib/checks/`：八项可机械裁决的检查。
- `docs/decisions/`：本平台的 ADR 与索引。
- `tests/`：验收测试；`python -m unittest discover -s tests -t .` 运行。

## 设计边界

只自动化可机械裁决的边界，不尝试用正则替代负责人对产品语义的裁决。规格与验收
条件见 `docs/plans/P1-skeleton-spec.md`、`docs/plans/P2-time-conventions-spec.md`
与 `docs/plans/P3-init-packaging-spec.md`。