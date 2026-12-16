# 决策索引

| 适用范围 | 本仓的重要架构决策与其状态 |
| 不负责 | 业务实现的细节记录；实施历史进 CHANGELOG |

## ADR 变更类型

「修订 / 替代 / 澄清」的判定与归档动作统一见 [DOCUMENT_FORMAT §3.2](../guides/document-format.md)；命中触发项不等于必须新建编号。本节不再重复定义，以该指南为唯一权威。

## 触发清单

改变、推翻或绕过 `accepted` 决策；改变系统边界、公共契约、数据与安全；在两个以上
可行方案中为核心机制或关键依赖选定长期方案；引入难以安全回滚的不可逆性；需同时改
两份以上权威规范且共同依赖一个设计取舍；形成长期例外——任一真命中时先出 ADR 候选。
向后兼容字段扩展只有形成新的长期约束才命中；普通功能同步多处文档不自动命中跨规范项。
同一核心设计取舍命中多项时只归一个决策族，优先修订能承载该主题的原 ADR。

<!-- canonwrit:section:decision-families begin -->
<!-- canonwrit:section:decision-families end -->

| 决策族 | 当前承载 ADR | 当前有效范围 |
|---|---|---|
| 治理基线 | [ADR-0001](adr-0001-governance-baseline.md) | 本仓治理基线 |

## 不触发范围

已有规范唯一确定实现方式；局部、可替换、低成本回滚的实现细节；不改变外部行为的重构
或性能优化；让实现重新符合既有规范的 Bug 修复；文案、注释、链接与格式修复；短期实验。
同时符合排除项与触发项时，以触发项为准并交由负责人裁决。

<!-- canonwrit:section:decision-process begin -->
<!-- canonwrit:section:decision-process end -->

## 当前索引

| 编号 | 标题 | 状态 |
|---|---|---|
| [ADR-0001](adr-0001-governance-baseline.md) | 治理基线 | accepted |
