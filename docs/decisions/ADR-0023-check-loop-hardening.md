# ADR-0023 — 检查闭环补强：遍历语义、权威类型、目录索引、引用域与环境键反向校验

## 元数据

| 状态 | accepted |
|---|---|
| 日期 | 2026-12-02 |
| 决策人 | 负责人 |
| 相关决策 | ADR-0002、ADR-0007、ADR-0014、ADR-0017、ADR-0019、ADR-0022 |

## 背景

消费仓实测与门禁复盘列出一组检查盲区，其中五项属于可机械裁决但尚无判据的
代理边界：

1. 权威登记无类型约束：`doc_matrix` 与 `authority_docs` 只验路径与元数据，
   memhub 把 7 份 `docs/plans/*-spec.md` 登记为权威文档，违反「计划不是长期
   真源」的 SDD 边界。
2. 环境键无代码侧校验：`env_keys` 只做 `.env.example`、`ENVIRONMENT.md` 与本机
   `.env` 的三方比对，代码读取但未登记的键没有信号。
3. 文件遍历硬编码：`Repo.SKIP_DIRS` 不读 Git ignore 语义，memhub 的 `.e2e/`
   噪声占其 verify 失败的六成。
4. ADR 编号裸引用无检查：相对链接的悬空由 `document_format` 兜底，但正文裸写
   `ADR-NNNN` 既不校验存在性，也分不清本仓与平台来源。
5. 目录 README 缺存在性信号：`DOCUMENT_FORMAT §3.3` 要求目录索引，但只有
   `manifest_complete` 校验清单登记项，memhub 缺三份目录 README 无门禁报错。

前端交互事实类不属本决策范围：交互底线已由 ADR-0019 承接，其余分文规则见
`DOCUMENT_GOVERNANCE §2`。

ADR 检查命中第 5 项「改变核心机制」（遍历与三个检查的判据）与第 7 项
「跨规范影响」（契约文档、示例配置、平台自身文档与存量消费仓）。

## 决策问题

五个盲区如何以各自最小的机械判据闭环，同时不把语义裁决伪装成正则？

## 备选方案

### 方案 A：五项各自最小机制闭环（采纳）

- 遍历语义：`Repo` 在 Git 仓用 `git ls-files --cached --others --exclude-standard`
  取参与检查的文件集；非 Git 目录回落现有遍历与 `SKIP_DIRS`；`excluded_prefixes`
  保留，继续表达「tracked 但不治理」的目录。
- 权威类型闸：`authority_docs` 与 `[[doc_matrix]]` 禁止指向 `docs/plans/`；
  计划索引行由平台矩阵渲染，不经 L2 登记。
- 目录索引：`document_format` 对 `docs/`、`contracts/`、`guides/`、`plans/`、
  `tech/`、`decisions/` 六个标准目录检查 README 存在性（目录内含其他 Markdown
  时）；`ROADMAP` 等专题文件不替代索引。
- 引用域：现行文档正文中的 `ADR-NNNN` 必须是相对链接，或显式标注来源
  （`平台 ADR-NNNN` / `governance-platform ADR-NNNN`）；`decisions_dir`、
  `docs/plans/`、`history_docs` 与排除片段豁免。
- 环境键反向校验：`env_keys` 扫描源码字面量读取（`os.environ[...]`、
  `os.environ.get(...)`、`os.getenv(...)`、`process.env.X`），代码读取但未在
  `.env.example` 登记的键报错；测试路径默认豁免，`env_scan_exclude` 追加前缀。

### 方案 B：逐项单独立项，其余维持人工兜底

放弃理由：五项都已在消费仓实证，判据成本低；逐项立项把同一根因拆成五轮
流程成本，且盲区在等待期间继续产生噪声失败。

### 方案 C：全面机械化

实现完整 gitignore 引擎、禁止一切裸 ADR 编号、对环境键做动态解析。放弃理由：
完整 ignore 引擎重复 Git 已提供的语义；全文档禁止裸编号会误伤历史计划与
decisions 内部的交叉引用；动态键名无法可靠解析，只会制造误报。

## 决策

负责人裁决采纳方案 A：

- 选了什么：五个最小机械判据；`env_scan_exclude` 配置键；契约与
  `DOCUMENT_FORMAT` 的对应规则文本。
- 放弃了什么：自研 gitignore 引擎与全量噪声容忍；plans 的 L2 权威登记能力；
  把目录 README 扩张进 `manifest_complete`；全文档 ADR 编号强制；环境键的
  AST 与动态分析。
- 为什么：五项都是已实证的机械盲区，判据不改变 owner 的语义空间；共同根因是
  门禁把可机械裁决的代理边界留给了人工。
- 代价是什么：Git 不可用时回落到全量遍历（ignore 内噪声重现）；消费仓
  `sync` 后 `verify` 可能出现新失败（plans 登记迁出、补目录 README、补 ADR
  链接或来源标注、补环境键登记）；新增一个配置键与契约行；平台自身文档需
  当次补齐引用。

## 边界

- 遍历只决定「哪些文件参与检查」；`excluded_prefixes` 的语义不变。
- 权威类型闸只拦 `docs/plans/`；平台矩阵中指向 `docs/plans/README.md` 的索引行
  由平台渲染，不属于 L2 登记，不受影响。
- 目录 README 只覆盖 `DOCUMENT_FORMAT §3.3` 的六个标准目录；各仓自建目录
  （如 `docs/specs/`）不强制；`ROADMAP` 保持可选。
- 引用域只查现行文档正文；`decisions_dir`、`docs/plans/`、`history_docs`、
  排除片段、代码块与行内代码不在判据内。
- 环境键扫描只识别字面量形态；动态键名不在判据内；测试路径默认豁免，
  `env_scan_exclude` 按目录前缀追加豁免。
- 前端交互事实类不属本决策范围（见 ADR-0019 与 `DOCUMENT_GOVERNANCE §2`）。

## 后果

- ignore 目录（如 `.e2e/`）不再进入任何检查，验噪显著下降。
- plans 规格不能再登记为权威；目录缺 README、正文裸写 ADR 编号、代码读取
  未登记键都会在 `verify` 报错。
- 消费仓 `sync` 后的新失败属预期收敛项，由各仓 owner 当次修复。
- 契约文档、示例配置与 `DOCUMENT_FORMAT` 增加对应规则与键说明。

## 验证方式

- 样本：平台仓自身、clean 与 violating 夹具，以及五项各自的正反例（ignore
  目录、plans 登记、目录 README、链接与裸引用、源码键登记）。
- 指标：每项至少一对正反例先 RED 后 GREEN；全量 unittest 与
  `governance verify` 通过；入口镜像与 `git diff --check` 通过。
- 成本口径：一次全量 unittest 与一次 `governance verify`。

## 验收条件

- `Repo.files()` 在 Git 仓排除 ignore 文件，非 Git 回落不变；`excluded_prefixes`
  仍在全量模式下生效。
- `document_format`：六目录 README 存在性、受管块编号透明与裸引用规则生效。
- `doc_matrix`：`docs/plans/` 的 `authority_docs` 与 `[[doc_matrix]]` 登记报错。
- `env_keys`：代码读取未登记键报错；注册后通过；`env_scan_exclude` 生效。
- 全量测试、`governance sync` 后 `governance verify`、`git diff --check`、
  `AGENTS.md ≡ CLAUDE.md` 通过。

## 修订记录

- 2026-12-02 起草并提交负责人裁决为 accepted。