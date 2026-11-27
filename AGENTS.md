# governance-platform Agent 指南

本文件是治理平台的 Agent 入口索引：只保留核心规范、门禁兜不住的硬约束和权威
文档矩阵。工程细节见 [开发指南](docs/guides/DEVELOPMENT.md)，产品与架构口径
以本文件矩阵指定的来源为准。本文件与 `CLAUDE.md` 必须逐字节一致。

## 1. 核心规范

### 1.1 规范驱动开发

任何业务行为先由可审查的规范定义，再由测试转成可执行验收条件，最后写生产实现：

```text
ADR 检查与裁决
  → 规格确认
  → 验收条件与测试场景
  → RED：先写测试并确认因目标行为缺失而失败
  → GREEN：编写使测试通过的最小实现
  → REFACTOR：在持续绿灯下整理设计
  → 受影响模块完整验证
  → 权威文档与变更记录同步
```

没有规格不写测试；没有从规格导出的验收测试不写生产代码；没亲眼看到正确的 RED
不进入 GREEN。完成声明必须附本次实际执行的命令与结果。

### 1.2 归因与信息沉淀

问题先按第一性原理归因：先问为什么会出现，再判断方案能否解决根因、泛化性是否
足够。长期信息必须在同一次变更里落进项目对应位置，不留会话内静默缺口。

### 1.3 意图判断与响应边界

现象描述、原因追问与现状核对默认只给诊断结论；只有明确要求变更或意图清楚指向
实现时才动手，不把诊断自动升级成修复。

## 2. 硬约束

- 密钥、token、口令只经 `.env` 注入，禁止进入仓库、文档与提交信息；文档只写
  键名与读取方。
- 本地写操作（提交、合并、变基、切换、worktree、分支与标签管理、清理）直接执行；
  仅远端操作（推送、拉取、抓取、修改 remote、推送标签、创建或更新 PR/release）
  需要负责人针对当前操作明确授权。
- 提交信息用中文，只描述实际改动，不加 `Co-Authored-By` 等工具署名行。
- 原子提交按层纯度执行：单次至多一个实现层；tests/docs 可同提交。
- 会话正文、用户内容与原始观测只进各仓真源，禁止硬编码进源码、测试或文档。
- 检查器只自动化可机械裁决的边界，不用正则替代负责人对产品语义的裁决。

## 3. 权威文档矩阵

| 主题 | 唯一权威来源 |
|---|---|
| L0 基线规则 | [policy/CORE_RULES.md](policy/CORE_RULES.md) |
| 平台架构与三层钩子 | [docs/architecture.md](docs/architecture.md) |
| 开发环境、命令、验证矩阵、提交与分支 | [docs/guides/DEVELOPMENT.md](docs/guides/DEVELOPMENT.md) |
| 重要架构决策与索引 | [docs/decisions/README.md](docs/decisions/README.md) |
| 行为变更记录 | [docs/CHANGELOG.md](docs/CHANGELOG.md) |
| 消费仓接入 | [README.md](README.md) |

当文档冲突或实现领先于规范时，先输出文档裁决候选并取得负责人有效裁决，
不自行选择方便实现的一方。

## 4. 消费仓接入

消费仓只维护自己的 `governance.toml`，用生成的钩子配置接入三层门禁；检查脚本
不再复制进消费仓。接入后 tier 2 只检查暂存文件，tier 3 在每批次末尾全量终验。

<!-- governance:contract begin -->
> 本仓的通用治理规范由 governance-platform 统一维护，配置键集、初始化与
> 升级流程见 [治理配置契约](docs/contracts/governance-toml.md)。以下受管块由 `governance sync`
> 生成，请勿手改；通用规范不要在本仓自行定义，需要变更时先在平台更新后同步。
<!-- governance:contract end -->

<!-- governance:sdd begin -->
## 1. 规范驱动开发

任何业务行为先由可审查的规范定义，再由测试转成可执行验收条件，最后写生产实现。
没有规格不写测试，没有从规格导出的验收测试不写生产代码。
<!-- governance:sdd end -->

<!-- governance:attribution begin -->
## 2. 归因与信息沉淀

问题先按第一性原理归因：先问为什么会出现，再判断方案是否解决根因、是否可泛化。
长期信息必须在同一次变更里落进项目对应位置，不留会话内静默缺口。
<!-- governance:attribution end -->

<!-- governance:intent begin -->
## 3. 意图判断

现象描述与原因追问默认只给诊断结论，不自动升级为修复；只有明确要求变更或
意图清楚指向实现时才动手。
<!-- governance:intent end -->
