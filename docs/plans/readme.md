# 变更规格与实施计划（plans/）

本目录记录**跨批次实施计划**：所有变更规格都在 `spec/` 子目录，按日期或编号命名；P0–P6 已迁入 `spec/`。它不是长期真源：变更的长期结论要
沉淀进 [`contracts/`](../contracts/readme.md)、[`guides/`](../guides/readme.md) 与
[`tech/`](../tech/readme.md)，实施历史进 [`changelog.md`](../changelog.md) 与
[`decisions/`](../decisions/readme.md)。平台自身的 P 计划不随 `init` 下发；本目录的
[`readme.md`](readme.md) 与 [`roadmap.md`](roadmap.md) 是 init 骨架，会下发到新仓。

| 文档 | 主题 | 状态 |
|---|---|---|
| [ROADMAP](roadmap.md) | 理想排期：方向与阶段划分 | 维护中 |
| [2026-11-27](spec/2026-11-27-governance-completeness-spec.md) | 治理完备性与钩子运行时契约 | 已实施 |
| [2026-11-29](spec/2026-11-29-adopt-existing-repos-spec.md) | adopt 存量仓接入自动化（ADR-0011） | 已实施 |
| [2026-12-03](spec/2026-12-03-language-variants-spec.md) | 治理内容按语言分发（ADR-0028） | 实施中 |
| [P0](spec/p0-transport-manifest-spec.md) | 搬运清单（ADR-0007） | 已实施 |
| [P1](spec/p1-skeleton-spec.md) | 治理检查骨架 | 已实施 |
| [P2](spec/p2-time-conventions-spec.md) | 时间与时区封装 | 已实施 |
| [P3](spec/p3-init-packaging-spec.md) | 初始化打包与契约防漂移 | 已实施 |
| [P4](spec/p4-init-scaffold-spec.md) | 初始化骨架与受管块 | 已实施 |
| [P5](spec/p5-full-generic-rules-spec.md) | 入口承载通用规范与审查命令 | 已实施 |
| [P6](spec/p6-entry-budget-spec.md) | 入口预算与通用标准文档（ADR-0006） | 已实施 |
| [Markdown 文件命名迁移](spec/2026-12-07-lowercase-doc-names-spec.md) | 平台与存量仓路径迁移（ADR-0031） | 规格已定 |

## 阅读顺序

判断某项行为当前是什么，读对应权威文档而非本目录；判断某项功能是否已实现，读
[CHANGELOG](../changelog.md)；需要追溯某次变更的设计取舍时再读对应计划与其关联 ADR。
