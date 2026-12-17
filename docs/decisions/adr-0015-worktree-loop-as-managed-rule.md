# ADR-0015 — 分支与 worktree 闭环作为受管规范

## 元数据

| 状态 | accepted |
|---|---|
| 日期 | 2026-12-01 |
| 决策人 | 负责人 |
| 相关决策 | ADR-0006、ADR-0009、ADR-0013 |

## 背景

三个存量消费仓的 `docs/guides/development.md` 各自维护同一套分支与 worktree 规则：
所有修改从 `dev` 拉独立分支与 worktree，落点只允许单数 `.claude/worktree/<主题>`，
禁用 `EnterWorktree` 的复数 `.claude/worktrees/`，验收后 `--no-ff` 合回并清理。文本
高度一致但归各仓所有：平台只分发一句「修改从 `dev` 拉分支与 worktree」，落点、禁用
路径与清理细节不在受管内容中。新仓 `init` 或存量仓 `adopt` 无法保证获得这些细则；
规则漂移时也没有单一权威来源可以收敛。

## 决策问题

是否把这些已在存量仓稳定执行的 worktree 规则升为平台受管内容，并让入口硬约束直接
携带落点与禁用路径？

## 备选方案

### 方案 A

新增受管文档 `docs/guides/worktree.md` 承载完整规则；入口硬约束改为一行带落点与
禁用路径的硬约束并链接该文档；平台仓自身改用 `.claude/worktree/` 并在检查中排除。

### 方案 B

只把规则写入入口硬约束的多行文本，不新增文档。入口承载操作细节，超出「硬约束与
索引」的定位，且没有完整权威来源。

### 方案 C

新增 `development.md` 受管章节。存量仓 DEVELOPMENT 的 H2 编号与章节位置各不相同，
`sync` 只能追加，eval 已出现受管章节重复追加；落点不稳定。

## 决策

选方案 A。

- 选了什么：新增受管文档 `docs/guides/worktree.md`；入口硬约束写单数落点与禁用路径
  并链接该文档；平台仓自身使用 `.claude/worktree/`，检查排除该前缀。
- 放弃了什么：让各仓继续维护各自的 worktree 段落；只靠一句入口硬约束。
- 为什么：worktree 规则跨仓一致、可完整表述、可逐字下发；入口保证每个会话先看到
  落点与禁用路径，细则有唯一权威来源。
- 代价是什么：新增一份受管文档与一份入口硬约束文本；平台仓需把 worktree 移入仓内
  并排除检查；存量仓的下一次 `sync` 会新增该文档，owner 段落中的重复文本需要各仓
  自行收敛。

边界：

- 只约束分支来源、落点、合并与清理；Git 远端授权边界与钩子实现仍由入口硬约束与
  各仓钩子负责。
- 负责人对当次操作的显式直提授权保留为例外，授权不跨任务复用。
- 不新增检查器；落点与禁用路径靠入口文本与评审兜底。
- 集成分支名归各仓事实：由 `canonwrit.toml` 的 `branches_integration` 声明（默认
  `dev`），受管文本以「集成分支」表述，不写死分支名；`main` 仍为固定保护分支名。

## 后果

- 新仓 `init` 与存量仓 `sync` 都获得同一份 `worktree.md` 和入口落点约束。
- 平台仓自身改用 `.claude/worktree/`，该前缀加入 `excluded_prefixes` 与 `.gitignore`。
- 存量仓的 owner worktree 段落成为重复描述，应在后续 `sync` 时收敛为链接。
- 入口总行数不变（替换一行硬约束）。

## 验证方式

- 样本：`init` 夹具检查 `worktree.md` 安装、入口硬约束含单数落点与禁用路径；
  全量测试与平台批量终验。
- 指标：全量测试通过；平台 `governance verify` 全绿；`AGENTS.md` 与 `CLAUDE.md`
  逐字节一致。
- 成本口径：每次 `init`/`sync` 多写一个 Markdown 文件；不新增检查器与依赖。

## 验收条件

- `policy/manifest.toml` 登记 `docs/guides/worktree.md`，`init`/`sync` 写入并与平台
  源逐字一致。
- 入口 `hard-constraints` 块包含单数 `.claude/worktree/<主题>`、禁用复数
  `.claude/worktrees/` 与 `EnterWorktree`，并链接 `docs/guides/worktree.md`。
- 文档矩阵平台行指向 `worktree.md`，DEVELOPMENT 行不再声称承担分支闭环。
- 平台仓 `excluded_prefixes` 与 `.gitignore` 覆盖 `.claude/worktree/`，平台自身的
  worktree 落在该路径。
- 平台 `governance verify` 与全量测试通过，入口镜像一致。

## 修订记录

- 2026-12-01 创建，accepted。
- 2026-12-17：集成分支名改为各仓声明（`branches_integration`，默认 `dev`），入口硬约束、`worktree.md` 与配置契约不再写死 `dev`；命中触发项 1/3/7，方案 A 经负责人裁决。