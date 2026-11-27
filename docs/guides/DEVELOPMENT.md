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
python governance.py init --repo <目标仓>    # 初始化：配置初稿 + 契约文档 + 入口块
python governance.py sync --repo <目标仓>    # 同步契约文档与入口受管块
```

## 3. 验证矩阵

| 变更类型 | 必跑 |
|---|---|
| 检查器逻辑 | `python -m unittest discover -s tests -t .` |
| 配置或技术包 | 测试 + 在 fixture 仓执行 `verify` |
| 文档 | `python governance.py verify` |

## 4. 提交与分支

- 本地写操作（提交、合并、切换、worktree、分支与标签管理）直接执行；
  仅远端操作（推送、拉取、PR、release）需要负责人针对当前操作授权。
- 提交信息用中文，只描述实际改动，不加 `Co-Authored-By` 等工具署名行。
- 原子提交按层纯度执行：单次至多一个实现层；每批次结束执行一次 `verify`。

## 5. 目录结构

```text
governance.py            命令行入口
governance_lib/          配置、仓库事实、检查器与执行器
governance_lib/checks/   八项可机械裁决的检查
packs/                   L1 技术包
policy/                  L0 基线文本
docs/                    架构、开发指南、决策与变更记录
tests/                   验收测试与夹具构建器
```

## 6. 时间与时区检查

消费仓在 `governance.toml` 声明 `[time] business_timezone` 后启用
`time_conventions`；未声明时跳过。可追加 `[[time.forbid]]` 规则与 `allow_paths`
豁免，内置规则与验收条件见 [P2 规格](../plans/P2-time-conventions-spec.md)。

## 7. 契约打包与骨架

`init` 在空仓一次搭建治理骨架（决策索引 + ADR-0001、开发指南、架构说明、
CHANGELOG、`.pre-commit-config.yaml`、guard 钩子、`.claude/settings.json` 与
审查命令），并打包配置初稿、[治理配置契约](../contracts/governance-toml.md) 与
入口主题受管块；执行后 `verify` 立即通过。骨架文档是一次性模板，归 owner 所有，
`sync` 不触碰；受管内容（契约文档、主题块、guard 钩子）归平台所有，由 `sync`
刷新，`contract_pack` 逐字比对。

主题块覆盖 L0 全部章节：入口文件承载全部主题，
`.claude/commands/review.md` 另承载 `review` 块。L0 是唯一规则文本来源，块正文
从 `policy/CORE_RULES.md` 对应章节渲染，平台不维护第二份规则副本；新增或修改
通用规则时只改 L0，再 `sync` 各仓。钩子入口统一 `python -m governance_lib`，
`hook_wiring` 检查校验接线。流程见
[P4 规格](../plans/P4-init-scaffold-spec.md)与
[P5 规格](../plans/P5-full-generic-rules-spec.md)。