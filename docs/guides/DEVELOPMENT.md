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

## 7. 契约打包

`init` 把配置初稿、[治理配置契约](../contracts/governance-toml.md) 与入口受管块
打包进消费仓；平台更新后由 `sync` 刷新受管内容。`contract_pack` 检查逐字比对，
不一致即失败。受管内容归平台所有，消费仓只维护 `governance.toml` 与块外正文，
流程见 [P3 规格](../plans/P3-init-packaging-spec.md)。