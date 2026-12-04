# 文档中心

本目录按「契约、决策、指南、计划、技术」分层。查约束先看契约与指南，查历史先看决策与
变更记录，查实施计划看 plans。根入口见 [AGENTS.md](../AGENTS.md)。

## 文档分层

| 目录或文件 | 职责 | 内容规则 |
|---|---|---|
| [`contracts/`](contracts/README.md) | 对外契约 | 本仓依赖的平台契约与接口口径 |
| [`decisions/`](decisions/README.md) | 架构决策记录 | 重要选择的替代方案与后果；不能代替当前规范 |
| [`guides/`](guides/README.md) | 操作指南与通用标准 | SDD、文档格式、文档治理、开发指南 |
| [`plans/`](plans/README.md) | 实施计划 | 跨批次实施计划；不代表长期真源 |
| [`tech/`](tech/README.md) | 技术架构 | 分层、组件职责与时间口径 |
| [`CHANGELOG.md`](CHANGELOG.md) | 变更记录 | 只记录已发生的可审查行为变更与实际验证 |

## 阅读顺序

查系统约束先读 [`tech/architecture.md`](tech/architecture.md) 与 [`contracts/`](contracts/README.md)；
执行开发与文档变更按 [`guides/`](guides/README.md)；判断某项功能是否已实现以
[`CHANGELOG.md`](CHANGELOG.md) 为准。
