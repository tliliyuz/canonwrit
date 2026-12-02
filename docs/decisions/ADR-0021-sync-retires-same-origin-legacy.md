# ADR-0021 — sync 一次性退役同源存量脚本

## 元数据

| 状态 | accepted |
|---|---|
| 日期 | 2026-12-02 |
| 决策人 | 负责人 |
| 相关决策 | ADR-0007、ADR-0011、ADR-0018、ADR-0020 |

## 背景

消费仓历史遗留的治理脚本与平台检查器同源：`scripts/check_env_example_keys.py`
对应 `env_keys`，其余五个分别对应 `document_format`、`document_ownership`、`adr`、
`entrypoints` 与提交信息门禁。新接入契约已要求钩子统一走 `python -m governance_lib`，
`adopt` 接入时也移除同义钩子，因此「消费仓自建治理脚本」的产生机制已经消除；剩下
的六个脚本是平台能力形成前的一次性沉积物。

`sync` 此前只有新增与刷新，没有删除这一反向操作；存量脚本与引用它们的 pre-commit
钩子没有清理入口。负责人要求本轮只清理、不补齐。

## 决策问题

如何以最小治理面完成一次性清理，并给 `sync`/`adopt` 提供可复用的删除通道，同时
不把一次性沉积物清理升格为常驻治理规则？

## 备选方案

### 方案 A：手工逐仓删除

直接在各消费仓删除六类脚本与钩子，不改平台。没有复用入口，`adopt` 继续依赖
`adopt.py` 硬编码名单，下一次平台能力形成后仍需重复手工清理。

### 方案 B：清单迁移台账、sync 执行、并入 manifest_complete 校验（采纳）

- `policy/manifest.toml` 新增 `[[retire]]` 迁移台账，字段 `path`（消费仓相对路径）
  与 `superseded_by`（平台承接方说明）；同源关系由负责人在清单登记，作为语义
  裁决的唯一记录点。
- `sync` 先执行退役通道：删除登记路径的文件、移除 `.pre-commit-config.yaml` 中
  引用该路径的钩子条目，并把动作报告到动作清单；重复执行幂等。
- 残留文件与钩子引用并入 `manifest_complete`（清单声明退役而落盘仍存在即清单与
  落盘不一致），不新增检查器，检查器总数保持十二项。
- `adopt` 复用同一退役通道，删除 `adopt.py` 的 `SYNONYM_HOOK_MARKERS` 硬编码名单。

### 方案 C：常驻独立 retired 检查器（起草后放弃）

为退役登记单独新增第 13 项检查器，在每次 `check`/`verify` 中运行。一次性清理完成
后该检查长期空转，把「曾有沉积物」误当成「持续产生沉积物」，属于因果倒推；负责人
裁决收缩为方案 B 的并入方式。

## 决策

采用方案 B。

- 选了什么：以 `[[retire]]` 作为同源退役的唯一登记点；`sync` 每次先删文件、再移除
  引用钩子、后刷新受管内容；残留判定并入 `manifest_complete`；`adopt` 与 `sync`
  共用同一通道。
- 放弃了什么：独立 `retired` 检查器与注册表条目；在消费仓 `governance.toml` 增加
  退役开关或名单；按相似度、哈希或脚本命名自动判定同源；删除业务脚本；把本通道
  用于平台移除已分发内容。
- 为什么：产生机制已消除，剩余为一次性沉积物；常驻检查会让一个不再发生的事件
  长期占用治理面。清单台账只增加数据、不增加检查概念，`sync` 删除是分发缺失的
  反向操作，成本低且被 `adopt` 复用。
- 代价是什么：删除不可逆，只能依赖消费仓 Git 历史回滚；台账只增不减，需要负责人
  定期审视；`manifest_complete` 的失败语义变宽，需在失败信息中明确指向退役；
  未 `sync` 的消费仓会出现在既有检查的失败列表里。

## 边界

- 只删除 `[[retire]]` 登记的精确路径文件，不做相似度扫描；消费仓业务脚本（例如
  `check_no_raw_sql.py`、`check_async_io.py`）不进入退役登记。
- 只处理 `.pre-commit-config.yaml` 中的钩子条目与文件本身，不改
  `.claude/settings.json` 等其他接线。
- 平台移除已分发文档、骨架或入口不属于本通道：按 ADR-0020，消费仓存量归 owner，
  `sync` 不触碰。
- `sync` 只改工作区，不代替消费仓提交；删除须由消费仓按自身 worktree 流程入库。
- 退役路径必须是仓内相对 POSIX 路径，不得与 A/B/C 类分发单元或宿主路径重叠，
  `superseded_by` 不得为空；非法登记在清单加载时直接报错。

## 后果

- 首批登记六个同源脚本：`scripts/check_adr_governance.py`、
  `scripts/check_agent_entrypoints_sync.py`、`scripts/check_commit_message.py`、
  `scripts/check_document_format.py`、`scripts/check_document_ownership.py`、
  `scripts/check_env_example_keys.py`；三个存量消费仓下一次 `sync` 会删除文件并
  移除引用钩子，之后由各仓提交删除。
- 未执行 `sync` 的消费仓，`manifest_complete` 会报告残留并提示运行
  `governance sync`；不新增检查项，检查器总数保持十二项。
- `adopt` 移除同义钩子的范围由清单驱动，不再依赖 `adopt.py` 常量。
- 未来平台移除已分发内容仍按 ADR-0020 的 owner 政策处理，本台账不扩张到该场景。

## 验证方式

- 样本：平台仓、`tests/fixtures.py` 的 clean 与 violating 夹具、adopt 夹具仓。
- 指标：登记路径存在时一次 `sync` 删除文件并移除引用钩子，第二次 `sync` 无退役
  动作；`manifest_complete` 对残留文件与钩子引用分别报错，`sync` 后通过；重复登记、
  非法路径、空 `superseded_by`、与分发单元重叠的登记在清单加载时失败；全量
  unittest 与 `governance verify` 通过。
- 成本口径：一次全量 unittest 与一次 `governance verify`，无新增运行时依赖与服务。

## 验收条件

- `policy/manifest.toml` 含六条 `[[retire]]` 登记，路径与 `superseded_by` 完整。
- `sync_repo` 在写入受管内容前执行退役，动作清单包含删除与钩子移除说明，重复
  执行幂等；退役路径不进入 `install_managed` 的写入集合。
- `CHECK_REGISTRY` 保持十二项；`manifest_complete` 对残留文件与钩子引用报错并
  提示运行 `governance sync`，clean 夹具通过。
- `adopt` 删除同源存量脚本并移除引用钩子，`adopt.py` 不再保留硬编码同义名单。
- `docs/tech/architecture.md` §6、`docs/guides/DEVELOPMENT.md` §6/§8、adopt 规格
  §2.2 与 `docs/CHANGELOG.md` 同步更新，决策索引登记 ADR-0021。
- 全量 unittest、`governance verify` 与 `git diff --check` 通过；`AGENTS.md` 与
  `CLAUDE.md` 逐字节一致。

## 修订记录

- 2026-12-02 创建。承接负责人「每次 sync 前检查治理仓已有与消费仓过期的同源内容并
  清理，本轮只清理不补齐」的指令；初稿曾以独立 `retired` 检查器承载残留判定。
- 2026-12-02 收缩。负责人指出一次性清理不应升格为常驻治理（因果倒推）；独立检查
  并入 `manifest_complete`，检查器保持十二项，本决策定位为一次性退役通道。