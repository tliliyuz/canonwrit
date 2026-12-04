# ADR-0029 — ADR 变更语义单源：收进受管 DOCUMENT_FORMAT 并由各仓引用

| 属性 | 值 |
|---|---|
| 状态 | accepted |
| 日期 | 2026-12-04 |
| 决策人 | 负责人 |
| 相关决策 | [ADR-0007](ADR-0007-transport-manifest.md)、[ADR-0017](ADR-0017-fact-level-ownership.md)、[ADR-0028](ADR-0028-language-variants.md) |

## 背景

「修订 / 替代 / 澄清」这套 ADR 变更判定语义原先分散在两处：受管下发的
`DOCUMENT_FORMAT §3.2`（只说「修订写入同一修订记录」）与各仓自有的
`docs/decisions/README.md`（C 类骨架，`sync` 不下发）。两者归属不同、内容不一致：
平台与 DynamicFocusGroup、eval-platform-for-ai 的副本把「修订」写成直接改原 ADR，
而 memhub 的旧副本写成「accepted 不修改正文、修订=新建 ADR」。同一件事在不同仓结论
相反，ADR 被反复叠加；平台改规则也无法自动覆盖存量仓。

## 决策问题

如何在不动各仓自有触发清单与索引的前提下，让 ADR 变更类型（修订 / 替代 / 澄清）只有
一个权威来源，并随 `sync` 自动收敛所有仓？

## 备选方案

- **方案 A（写入 `docs/decisions/README.md` 的 B 类受管章节）**：语义单源，但把
  `decisions/README.md` 变成受管章节宿主，会被 `document_format` 自动纳入 H2 连续
  整数编号检查，迫使平台与各仓把原本的语义小标题改成数字编号；且各仓该文档高度
  定制，受管块和本仓内容并存易重复。
- **方案 B（收进 A 类 `DOCUMENT_FORMAT §3.2`，各仓链接，采纳）**：变更类型定义放进
  已经逐字下发、且本就承载 ADR 模板与「修订写入同一修订记录」的 A 类指南，各仓
  `decisions/README.md` 删除各自的变更类型表述、改为一句指针。语义只有一个源，
  不引入受管块宿主，不触发编号检查，也不改动各仓触发清单与索引。
- **方案 C（维持各仓自持，仅修 memhub 副本）**：成本最低，但每个存量仓仍需各自维护，
  规则双源问题依旧，会再次漂移。

## 决策

采用方案 B：把「命中不等于必须新建 + 修订 / 替代 / 澄清三档」的完整定义写进 A 类
`docs/guides/DOCUMENT_FORMAT.md §3.2`（含英文译本，随 `sync` 下发）；平台、
`policy/scaffold/{zh,en}` 与 `scaffold.py` 的新仓骨架把各自原来的变更类型表述替换为
一句指向该节的指针；各消费仓 `docs/decisions/README.md` 同样删除自有表述、改为指针，
只保留本仓触发清单、索引与模板。

## 边界

- 本决策只统一「修订 / 替代 / 澄清」与「命中不等于必须新建」的判定语义；各仓触发
  清单条目、索引、记录位置与模板仍归本仓所有。
- 触发清单编号各仓可不同，`DOCUMENT_FORMAT §3.2` 不绑定「1–8」编号。
- `DOCUMENT_FORMAT` 原已承载 ADR 模板与修订写法，本次只扩展 `§3.2` 的变更类型定义，
  不改变其「格式与模板」的职责边界。

## 后果

- 变更语义只有一个权威来源，`sync` 后所有仓一致；再改规则只需改平台源。
- `decisions/README.md` 仍为纯 owner 文档，不被 `sync` 写入；只需一次性删除各自重复
  的变更类型表述并改为指针。
- 代价：读者在 `decisions/README.md` 需要一次跳转到 `DOCUMENT_FORMAT §3.2` 才能看到
  完整定义；该跳转由指针承担。

## 验收条件

- `DOCUMENT_FORMAT §3.2` 与英文译本同一变更内更新，语义逐条对应；
- 平台、`policy/scaffold/{zh,en}`、`scaffold.py` 与三个消费仓的 `docs/decisions/README.md`
  不再各自定义变更类型，改为指向 `DOCUMENT_FORMAT §3.2`，且不出现「修订=新建 ADR」等相反口径；
- 平台与三个消费仓 `canonwrit verify` 通过。

## 修订记录

- 2026-12-04：创建。
