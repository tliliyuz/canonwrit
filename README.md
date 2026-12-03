# canonwrit

**简体中文** · [English](README.en.md)

**canonwrit**（canon + writ）是一套面向多仓库团队的开发治理工具：把开发规范、文档标准与自动化检查集中在一个平台仓库维护，一条命令分发到每个业务仓库。所有仓库遵循同一套规则，各仓库只声明自己的差异。

## 它解决什么问题

仓库一多，规范就开始漂移：每个仓库各自复制一份检查脚本，文档格式各写各的，提交纪律靠自觉。canonwrit 把规则收拢到一处——

- 规范文档只有一份权威版本，住在平台仓库；业务仓库不维护复制品。
- 每个业务仓库只用一个 `canonwrit.toml` 配置声明本仓差异：排除目录、时区、文档清单等。
- 平台更新后一条 `canonwrit sync` 完成刷新，不动业务仓库自己写的内容。

## 核心功能

- **标准文档一键生成**：`canonwrit init` 在目标仓库生成开发规范、架构决策记录（ADR）目录、变更记录等标准文档模板，以及 AI Agent 入口（`AGENTS.md` / `CLAUDE.md`）。
- **规则更新一条命令同步**：`canonwrit sync` 把平台维护的文档与钩子刷新到最新版，逐项输出本次差异；你自己写的正文不受影响。
- **12 项自动化检查**：文档结构与编号、ADR 引用格式、环境变量键登记、提交拆分、时间与时区口径等可机械裁决的规则自动把关。
- **三层 Git 钩子门禁**：基于 [pre-commit](https://pre-commit.com/) 框架，提交与推送全程把关：

  ```text
  git commit ──► commit-msg（提交信息）──► pre-commit（暂存区快检）──► git push ──► pre-push（全量终验）
  ```

- **AI Agent 工作流**：为 Claude Code 等 Agent 提供入口规范、硬性约束与 `/backend-review`、`/frontend-review`、`/doc-review` 三个分层审查命令。
- **零第三方运行时依赖**：只用 Python 3.11+ 标准库；检查器只自动化可机械裁决的规则，不替代人对产品语义的判断。

## 工作原理

```mermaid
flowchart TB
    subgraph repo["你的每个业务仓库"]
        D["标准文档 + AI Agent 入口"]
        F["canonwrit.toml<br/>只写本仓差异"]
        H["git hooks<br/>commit-msg / pre-commit / pre-push"]
    end
    subgraph platform["canonwrit 平台仓库"]
        P["规范文本 + 分发清单<br/>policy/"]
        K["技术栈模板<br/>packs/"]
        C["12 项检查器<br/>governance_lib/"]
    end
    P -- "init / sync 写入" --> D
    K -- "init 生成配置初稿" --> F
    H -- "提交 / 推送时调用" --> C
```

规则只有一份，住在平台仓库；业务仓库不复制规则文本，只通过 `canonwrit.toml` 声明差异（如排除哪些目录、业务时区是什么）。工具链与目录默认值按技术栈选择，内置 `python-service`、`python-vue`、`ts-monorepo` 三种模板。

## 快速开始

依赖：Python 3.11+、git、[pre-commit](https://pre-commit.com/)。

```bash
# 1. 安装（本地检出路径）
pip install -e /path/to/canonwrit

# 2. 在目标仓库初始化
canonwrit init --repo /path/to/your-repo

# 3. 进入目标仓库，安装 git 钩子
cd /path/to/your-repo
pre-commit install
pre-commit install --hook-type commit-msg --hook-type pre-push

# 4. 手动跑一次全量检查
canonwrit verify
```

`init` 生成 `canonwrit.toml` 配置初稿、标准文档模板与 `.pre-commit-config.yaml`；文档模板按项目需要自由改写，配置按需调整。存量仓库一次接入用 `canonwrit adopt`（初始化 + 合并已有钩子 + 重建入口）。平台更新后，执行 `canonwrit sync --repo /path/to/your-repo` 刷新。

## 命令

| 命令 | 用途 |
|---|---|
| `canonwrit init --repo <仓库>` | 初始化：标准文档模板 + Agent 入口 + 配置初稿 |
| `canonwrit sync --repo <仓库>` | 同步平台最新规则，不改你写的内容 |
| `canonwrit adopt --repo <仓库>` | 存量仓库一次性接入：init + 合并已有钩子 + 重建入口 |
| `canonwrit check --staged --fast` | 暂存区快检（pre-commit 自动调用） |
| `canonwrit verify` | 全量检查（pre-push / CI 自动调用） |
| `canonwrit commit-msg <file>` | 提交信息检查（commit-msg 自动调用） |
| `canonwrit hooks` | 输出 pre-commit 钩子配置 |

## 仓库结构

```text
policy/           规范文本与分发清单——所有规则的正源
packs/            技术栈模板：python-service / python-vue / ts-monorepo
governance_lib/   命令行工具与 12 项检查器
hooks/            Git 写操作防呆钩子（随 init 下发）
docs/             平台自身的文档中心
tests/            验收测试
```

## 文档

- [架构说明](docs/tech/architecture.md)：分层、组件职责与钩子模型
- [配置契约](docs/contracts/governance-toml.md)：`canonwrit.toml` 全部键的语义与默认值
- [开发指南](docs/guides/DEVELOPMENT.md)：平台自身的开发环境与验证矩阵
- [决策记录](docs/decisions/README.md)：重要取舍的 ADR 索引
- [变更记录](docs/CHANGELOG.md)
- [文档中心](docs/README.md)：全部文档的索引与阅读顺序
