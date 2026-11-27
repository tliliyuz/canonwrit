# P0 — 治理搬运清单规格

| 适用范围 | `policy/manifest.toml` 的条目模型、分发类别、同步语义与完备性验收 |
| 不负责 | 消费仓迁移排期；迁移按负责人指示暂不执行 |

本规格把「通用规范如何搬运」定义成可执行对象。清单是平台分发内容的唯一来源：
`init` 产物、`sync` 覆盖范围、入口渲染内容都从清单推导，不再散落在代码常量里。

## 1. 问题

平台此前的受管内容由 `pack.py` 的若干元组枚举，只能回答「已选择同步的文件是否
一致」，不能回答「应当同步的条目是否都在清单里」。检查全绿时清单仍可能缺项，
入口也因此成为新增规范的默认倾倒场。

## 2. 条目模型

清单为 `policy/manifest.toml`，五类条目：

| 表 | 字段 | 语义 |
|---|---|---|
| `[[entry]]` | `topic`、`source` | 渲染进入口的短文本；整块替换 |
| `[[managed_doc]]` | `path`、`source` | 平台持有全文，逐字下发 |
| `[[section]]` | `doc`、`topic`、`source` | 写入 owner 文档的受管章节；块外归 owner |
| `[[host]]` | `path`、`topics` | 受管块宿主及其允许的主题集合 |
| `[[scaffold]]` | `path` | `init` 一次性写入的骨架文档 |

`source` 一律相对平台根目录解析；`path` / `doc` 相对消费仓根目录。

## 3. 分发类别

- A 类（整份逐字）：`managed_doc`。`init`/`sync` 写入平台版本，`contract_pack`
  逐字校验，漂移即失败。
- B 类（章节级）：`section`。宿主文档由 owner 维护，只有
  `<!-- governance:section:<topic> begin/end -->` 之间的内容由平台同步。
- C 类（一次性骨架）：`scaffold`。只在缺失时写入，`sync` 不触碰。
- D 类（不搬，只查）：检查器由平台执行，消费仓不再复制脚本。

## 4. 入口

入口只允许承载 `[[host]]` 声明的主题块。`init` 生成受管块与「本仓专属」；块外
二级标题除「## 本仓专属」外由 `entry_budget` 拒绝。行数上限是结果约束：入口
文本来自 `policy/entry/*.md`，长文放 `docs/guides/` 与 `docs/tech/`。

## 5. 完备性

`manifest_complete` 检查：

1. 清单可解析；`entry`、`section` 的主题不重复；每个 `source` 存在且非空。
2. 每个宿主的受管块主题集合与清单完全一致：缺块报缺失，多出未登记主题报未知。
3. 每个 `section` 的宿主文档存在，且章节标记集合与清单一致。
4. 骨架路径不参与漂移判定，但 `init` 必须按清单逐个写出。

`contract_pack` 继续负责 A 类文件、入口块、受管章节与 guard 钩子的内容一致性。

## 6. 验收条件

- AC-1：空仓 `init` 后，`verify` 通过；入口只含清单声明的主题块。
- AC-2：入口出现未登记主题块（如旧 `contract` 块）时 `manifest_complete` 报错。
- AC-3：入口删掉某个登记主题块时 `manifest_complete` 报错。
- AC-4：新增受管文档只改清单与源文件，`init` 后自动落地，无需改代码。
- AC-5：`DEVELOPMENT` 的受管章节由 `sync` 局部刷新，块外 owner 内容保持不变。
- AC-6：清单源文件缺失或为空时，`verify` 报错并指出条目。
- AC-7：`AGENTS.md` 与 `CLAUDE.md` 逐字节一致，入口总行数不超过预算。