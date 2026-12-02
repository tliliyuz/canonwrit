# ADR-0021 — sync 退役消费仓同源存量脚本

## 元数据

| 状态 | accepted |
|---|---|
| 日期 | 2026-12-02 |
| 决策人 | 负责人 |
| 相关决策 | ADR-0007、ADR-0011、ADR-0018 |

## 背景

平台检查器已经承接了消费仓自建治理脚本的职责：`env_keys` 覆盖 `.env.example` 与
`docs/tech/ENVIRONMENT.md` 的双向一致及本机 `.env` 覆盖，`document_format`、
`document_ownership`、`adr`、`entrypoints` 与提交信息门禁也各有对应实现。但消费仓
仍保留同源旧脚本与 pre-commit 钩子，同一规则存在两份实现：平台更新后，旧脚本继续
按旧语义运行，形成「平台内容已更新、消费仓仍执行过期逻辑」的漂移。`adopt` 只在
接入时按 `adopt.py` 硬编码名单移除部分同义钩子，`sync` 对存量脚本不做任何处理，
也没有检查器发现残留。

负责人要求：每次 `sync` 前检查治理仓已有与消费仓过期的内容，消费仓中被平台内容
取代的同源脚本直接删除；本轮只处理清理，不处理补齐。

ADR 检查命中第 5 项「改变核心机制」（`sync` 增加退役动作）与第 7 项「跨规范影响」
（搬运清单、`sync` 语义、检查器注册与 adopt 规格）。

## 决策问题

如何把「消费仓某个脚本与平台内容同源且已过期」这一语义判定，转化为 `sync` 可执行、
`verify` 可拦截、且不依赖启发式相似度的机械机制？

## 备选方案

### 方案 A：维持现状，由各消费仓手工清理

不改平台机制，各仓自行删除脚本与钩子。成本最低，但同源判定没有落盘记录，清理
进度不可核查；新接入仓没有清理入口；`adopt.py` 的硬编码名单继续与平台实现分叉。

### 方案 B：清单登记 `[[retire]]`、sync 执行、检查器拦截（采纳）

- `policy/manifest.toml` 新增 `[[retire]]` 退役登记，字段 `path`（消费仓相对路径）
  与 `superseded_by`（平台承接方说明）；同源关系由负责人在清单登记，作为语义
  裁决的唯一记录点。
- `sync` 先执行退役通道：删除登记路径的文件、移除 `.pre-commit-config.yaml` 中
  引用该路径的钩子条目，并把删除与移除数量报告到动作清单；重复执行幂等。
- 新增 `retired` 检查器：登记路径仍有文件、或 pre-commit 仍引用登记路径时失败，
  提示「运行 governance sync 清理」；未同步的消费仓在 `check`/`verify` 阶段被拦截。
- `adopt` 复用同一退役通道，删除 `adopt.py` 的 `SYNONYM_HOOK_MARKERS` 硬编码名单。

### 方案 C：按内容相似度或哈希自动判定同源

扫描消费仓脚本与平台检查器源码的相似度，超过阈值即删除。放弃了人工登记，但同源
是语义关系而非文本关系：检查器移植后写法不同、业务脚本夹带治理逻辑时都会误判；
且自动删除不可审查，违反「检查器只自动化可机械裁决的边界，不用正则替代负责人对
产品语义的裁决」。

## 决策

采用方案 B。

- 选了什么：以 `[[retire]]` 作为同源退役的唯一登记点；`sync` 每次先删文件、再移除
  引用钩子、后刷新受管内容；`retired` 检查把未同步的残留变成可见失败；`adopt`
  与 `sync` 共用同一通道。
- 放弃了什么：在消费仓 `governance.toml` 增加退役开关或名单；按相似度、哈希或
  脚本命名自动判定同源；`sync` 静默删除不报告；保留 adopt 的独立同义名单。
- 为什么：同源判定是负责人语义裁决，只能落在可审查、可追溯的清单里；执行与检查
  必须同源，否则未同步的仓会继续把旧脚本跑成事实标准；登记在平台清单保证所有
  消费仓同一清理口径。
- 代价是什么：`sync` 的删除动作不可撤销，只能依赖消费仓 Git 历史回滚；平台每新增
  一条退役都要发版并维护 `superseded_by` 说明；未同步的消费仓 `verify` 立即失败，
  形成一次集中清理义务；清单路径校验与重叠校验成为新的维护面。

## 边界

- 只删除 `[[retire]]` 登记的精确路径文件，不按相似度扫描，不删除未登记脚本（例如
  消费仓业务专用的 `check_no_raw_sql.py`、`check_async_io.py`）。
- 只处理 `.pre-commit-config.yaml` 中的钩子条目与文件本身，不改
  `.claude/settings.json` 等其他接线。
- `sync` 只改工作区，不代替消费仓提交；删除须由消费仓按自身 worktree 流程入库。
- 退役路径必须是仓内相对 POSIX 路径，不得与 A/B/C 类分发单元或宿主路径重叠，
  `superseded_by` 不得为空；非法登记在清单加载时直接报错。
- `retired` 与其他检查一致，可由消费仓 `[checks] retired = false` 关闭，默认开启。

## 后果

- 首批登记六个同源脚本：`scripts/check_adr_governance.py`、
  `scripts/check_agent_entrypoints_sync.py`、`scripts/check_commit_message.py`、
  `scripts/check_document_format.py`、`scripts/check_document_ownership.py`、
  `scripts/check_env_example_keys.py`；三个存量消费仓下一次 `sync` 会删除文件并
  移除引用钩子。
- 未执行 `sync` 的消费仓，`governance verify` 会因 `retired` 检查失败；这是预期的
  强制清理信号，不是回归。
- `adopt` 移除同义钩子的范围由清单驱动，覆盖范围从原五个脚本扩展到登记全集；
  接入行为不再依赖 `adopt.py` 常量。
- 平台检查器总数从十二项增至十三项；`DEVELOPMENT` 目录结构与架构说明同步更新。

## 验证方式

- 样本：平台仓、`tests/fixtures.py` 的 clean 与 violating 夹具、adopt 夹具仓。
- 指标：登记路径存在时一次 `sync` 删除文件并移除引用钩子，第二次 `sync` 无退役
  动作；`retired` 对残留文件与钩子引用分别报错，`sync` 后通过；重复登记、非法路径、
  空 `superseded_by`、与分发单元重叠的登记在清单加载时失败；全量 unittest 与
  `governance verify` 通过。
- 成本口径：一次全量 unittest 与一次 `governance verify`，无新增运行时依赖与服务。

## 验收条件

- `policy/manifest.toml` 含六条 `[[retire]]` 登记，路径与 `superseded_by` 完整。
- `sync_repo` 在写入受管内容前执行退役，动作清单包含删除与钩子移除说明，重复
  执行幂等；退役路径不进入 `install_managed` 的写入集合。
- `CHECK_REGISTRY` 注册 `retired` 检查；clean 夹具通过，残留夹具报错并提示运行
  `governance sync`。
- `adopt` 删除同源存量脚本并移除引用钩子，`adopt.py` 不再保留硬编码同义名单。
- `docs/tech/architecture.md` §6、`docs/guides/DEVELOPMENT.md` §6/§8、adopt 规格
  §2.2 与 `docs/CHANGELOG.md` 同步更新，决策索引登记 ADR-0021。
- 全量 unittest、`governance verify` 与 `git diff --check` 通过；`AGENTS.md` 与
  `CLAUDE.md` 逐字节一致。

## 修订记录

- 2026-12-02 创建。承接负责人「每次 sync 前检查治理仓已有与消费仓过期的同源内容并
  清理，本轮只清理不补齐」的指令；作为本批次规格。