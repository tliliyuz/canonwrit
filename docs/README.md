# Canonwrit 文档中心

本目录按「契约、决策、指南、计划、技术」分层。查约束先看契约与指南，查历史先看决策与
变更记录，查进度与实施口径看计划。根入口见 [AGENTS.md](../AGENTS.md)。

## 文档分层

| 目录或文件 | 职责 | 内容规则 |
|---|---|---|
| [`contracts/`](contracts/README.md) | 对外契约 | 节点 schema、配置契约、采集 API、MCP 工具；随 `init` 下发到消费仓 |
| [`decisions/`](decisions/README.md) | 架构决策记录 | 重要选择的替代方案与后果；不能代替当前规范 |
| [`guides/`](guides/README.md) | 操作指南与通用标准 | SDD、文档格式、文档治理、开发指南；定义「怎么做」 |
| [`plans/`](plans/README.md) | 变更规格与实施计划 | 单次变更的验收契约与跨批次实施计划；不代表长期真源 |
| [`tech/`](tech/README.md) | 技术架构 | 分层、组件职责、时间与时区口径 |
| [`CHANGELOG.md`](CHANGELOG.md) | 变更记录 | 只记录已发生的可审查行为变更与实际验证 |

## 阅读顺序

查系统约束先读 [`contracts/`](contracts/README.md) 与 [`tech/architecture.md`](tech/architecture.md)；
执行开发与文档变更按 [`guides/`](guides/README.md) 的 SDD 与文档格式走；需要了解某个选择的
由来读 [`decisions/`](decisions/README.md)；判断某项功能是否已实现以
[`CHANGELOG.md`](CHANGELOG.md) 为准，[`plans/`](plans/README.md) 只描述变更本身。
