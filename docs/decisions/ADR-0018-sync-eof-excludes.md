# ADR-0018 — sync 校正 end-of-file-fixer 受管排除清单

## 元数据

| 状态 | accepted |
|---|---|
| 日期 | 2026-12-02 |
| 决策人 | 负责人 |
| 相关决策 | ADR-0011、ADR-0015 |

## 背景

平台受管文档按字节与平台源比对（`contract_pack`），平台源不一定带结尾换行；
消费仓的 `end-of-file-fixer` 若覆盖受管文档，会自动补换行，导致 `contract_pack`
永久判漂移。ADR-0011 的 adopt 已把受管文档与 guard 钩子写入该钩子的 exclude，
但只执行一次；ADR-0015 新增 `docs/guides/WORKTREE.md` 为受管文档后，早期接入仓的
exclude 不会随 `sync` 刷新。2026-12-02 在 eval-platform-for-ai 实测：sync 写入
WORKTREE.md 后，提交钩子补了结尾换行，tier 2 检查报 `contract_pack` 漂移，阻断提交。

既有实现还有第二处缺口：`_hook_add_exclude` 在钩子块已有 `exclude:` 行时直接跳过，
不合并缺失路径，因此即使重新 `adopt` 也不能修复已有清单。

## 决策问题

`sync` 是否应负责维持 `end-of-file-fixer` 的受管排除清单，使其与当前受管文档集合
一致？边界在哪里？

## 备选方案

### 方案 A

`sync` 在安装受管内容后校正该钩子的 exclude（本 ADR 采用）：

- `.pre-commit-config.yaml` 不存在或没有 `end-of-file-fixer` 钩子时跳过；
- 钩子没有 exclude 时追加；已有 exclude 时合并缺失的受管路径；
- 只增不减，保留 owner 自定义的排除项与原有正则形态；
- 计算后无变化时不写文件，保证幂等。

### 方案 B

不改 `sync`，在接入文档中要求升级平台后重新 `adopt`。零代码成本，但重新 adopt
会重跑钩子合并与入口重建，副作用大，且 owner 难以判断何时需要；实测已经漏过一次。

### 方案 C

在 `contract_pack` 比对时忽略结尾换行差异。把分发一致性问题转嫁给检查器，掩盖
其他以字节比对为前提的漂移，不采用。

## 决策

选方案 A。

- 选了什么：`sync` 负责维持受管文档集合与该钩子 exclude 的一致性；合并逻辑与
  `adopt` 共用同一实现，adopt 的一次性语义不变。
- 放弃了什么：`sync`「不改配置」的严格边界——`.pre-commit-config.yaml` 的该钩子
  exclude 成为平台维护的派生事实。
- 为什么：exclude 是受管内容逐字一致的前提条件，属于分发完备性；由平台推导比让
  每个消费仓人工跟进可靠；只增不减、幂等、缺钩子跳过，风险可控。
- 代价是什么：`sync` 首次会在消费仓修改一行仓属配置并产生一个动作提示；若 exclude
  格式无法识别，只能提示人工处理，不能自动修复。

边界：

- 只维护 `end-of-file-fixer` 的 exclude；不改其他钩子、其他配置与启动参数。
- 只追加受管文档与 guard 钩子的路径；不删除 owner 的排除项。
- 格式无法识别且确有缺失时输出提示，不改写文件；下次 `sync` 继续提示。
- ruff 钩子的 `.claude/hooks/` 排除仍由 adopt 首次注入，不在本决策范围。

## 后果

- 早期接入仓在下一次 `sync` 后自动获得 WORKTREE.md 等新受管文档的排除，不再被
  提交钩子改写。
- `sync` 输出新增「更新 .pre-commit-config.yaml 的 end-of-file-fixer 受管排除」动作。
- `contract_pack` 的字节比对前提保持不变；无新增检查器。
- 平台自身 `.pre-commit-config.yaml` 没有该钩子，`sync --repo .` 不受影响。

## 验证方式

- 样本：单测覆盖无 exclude、已有 exclude 缺路径、分组正则、已完整（幂等）、无钩子、
  无配置文件、格式无法识别六类夹具。
- 指标：全量测试通过；平台 `governance verify` 通过；对 eval 重跑 `sync` 输出与
  文件内容符合预期。
- 成本口径：每次 `sync` 多读取一次 `.pre-commit-config.yaml`；仅在缺失路径时写回。

## 验收条件

- `sync_repo` 在存在 `end-of-file-fixer` 钩子且 exclude 缺受管路径时补入全部缺失项。
- 已完整时文件内容与修改时间不变，`sync` 不返回对应动作。
- 无配置文件或无该钩子时跳过，不创建、不报错。
- 已有 exclude 中的自定义项与正则形态保留；无法解析时不改写并给出提示。
- `adopt` 复用同一合并逻辑，删除重复实现。
- `DEVELOPMENT` §8、`docs/CHANGELOG.md` 与决策索引同步。
- 全量测试与 `governance verify` 通过，入口镜像一致。

## 修订记录

- 2026-12-02 创建。负责人指示修复消费仓实测出的分发缺口后，按本方案实施。