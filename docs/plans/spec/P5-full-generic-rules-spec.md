# P5 规格：入口完整通用规范与审查命令受管

决策依据：[ADR-0005](../../decisions/ADR-0005-full-generic-rules-in-entry.md)。
本文定义交付物、行为契约与验收条件；消费仓迁移不在本规格内。

## 1. 交付物

| 项 | 位置 | 说明 |
|---|---|---|
| L0 完整规则 | `policy/CORE_RULES.md` | §1–§3 补全；§4–§10 编号不变；新增 §11–§15 |
| 主题注册表 | `governance_lib/pack.py` | 全部 L0 章节各成一块；`review` 块挂到审查命令 |
| 审查命令模板 | `governance_lib/scaffold.py` | 生成 `.claude/commands/review.md` |
| 初始化修复 | `governance_lib/{pack,scaffold,hooks}.py`、`governance.toml.example`、`governance_lib/cli.py` | 见 §3.5 |
| guard 钩子 | `hooks/guard-git-write.py` | `--no-verify` 转 `ask` |
| 平台自身入口 | `AGENTS.md`/`CLAUDE.md` | 重写为「前言 + 块 + 本仓专属」 |
| 测试 | `tests/test_checks.py` | 新增与更新验收用例 |

## 2. 非目标

- 不迁移任何消费仓：不执行 `sync`、不删除各仓既有正文、不安装 git 钩子。
- 不改动 `hook_wiring` 对三层钩子的既有判定口径。
- 不新增平台文档类型（不引入 `DOCUMENT_GOVERNANCE` 等仓级指南）。

## 3. 行为契约

### 3.1 主题块覆盖全部 L0 章节

- 注册表按章节顺序固定：`contract`（指针块，§0）、`sdd`（§1）、
  `attribution`（§2）、`intent`（§3）、`secrets`（§4）、`git`（§5）、
  `atomic`（§6）、`commit-message`（§7）、`docs`（§8）、`truth-source`（§9）、
  `time`（§10）、`branch`（§11）、`scope`（§12）、`environment`（§13）、
  `review`（§14）、`doc-matrix`（§15）。
- 块正文逐字取自 L0 对应章节（去掉章节标题后的正文，或整节含标题，二选一
  但必须一致）；平台代码不得持有第二份规则文本。
- 入口文件（`AGENTS.md`/`CLAUDE.md`）安装全部块；审查命令另承载 `review` 块。
  同一主题可以出现在多个宿主，正文仍以 L0 为唯一来源。
- L0 缺章节时渲染直接报错，不得静默跳过。

### 3.2 入口文件结构

`init` 创建入口文件时写入：

```text
# <仓库名> Agent 指南

<通用前言：入口文件职责 + 指向 DEVELOPMENT 与本文档矩阵>

<!-- 主题块，按注册表顺序 -->

## 本仓专属

> 本节归本仓所有，`governance sync` 不触碰。

- 按本仓补充真源、模块清单与额外硬约束。
```

已存在的入口文件不被重排：缺块追加在末尾，块外正文保留。

### 3.3 审查命令

`init` 在 `.claude/commands/review.md` 缺失时生成：标题、一句职责说明、
`review` 受管块、`## 本仓专属检查项` 占位（模块表 + 权威文档清单）。
`sync` 只维护块内文本；块外内容原样保留。`contract_pack` 在文件存在时校验
块状态（缺失 / 残块 / 漂移），文件不存在时不报错。

### 3.4 初始化产物六项修复

1. `governance.toml` 的 `[repo] name` 等于目标目录名。
2. `[checks]` 含 `hook_wiring = true`。
3. `init` 尾行提示安装 git 钩子（`pre-commit install` 与
   `--hook-type commit-msg --hook-type pre-push`），不再提示粘贴 `hooks` 输出。
4. `governance.toml` 头注释表述为「init 生成的初稿，按本仓调整」。
5. `.pre-commit-config.yaml` 第 2、3 层钩子含 `pass_filenames: false`；
   第 1 层（commit-msg）保留文件名参数。
6. `guard-git-write` 对含 `--no-verify` 的 git 命令返回 `ask`；
   `git commit -n` 同义。理由文案说明「绕过全部治理门禁，需负责人针对
   当前命令裁决」。

### 3.5 幂等与归属

- `init` 只写缺失文件；重复执行不产生新写入。
- `sync` 不改骨架文档、`governance.toml`、`.pre-commit-config.yaml`、
  `.claude/settings.json`。

## 4. 验收条件

| 编号 | 条件 |
|---|---|
| AC-1 | 空目录 `init` 后 `verify` 通过，`AGENTS.md` 含全部入口主题块 |
| AC-2 | `AGENTS.md` 与 `CLAUDE.md` 逐字节一致 |
| AC-3 | 每个块正文与 L0 对应章节一致；改动 L0 后未 `sync` 的仓被 `contract_pack` 判漂移 |
| AC-4 | `governance.toml` 的 `[repo] name` 为目录名，`[checks]` 含 `hook_wiring` |
| AC-5 | 生成的 `.pre-commit-config.yaml` 第 2、3 层有 `pass_filenames: false`，第 1 层没有 |
| AC-6 | `.claude/commands/review.md` 由 `init` 生成，含 `review` 块与本仓专属占位；块漂移被检出；块外内容被 `sync` 保留 |
| AC-7 | `git commit --no-verify` 与 `git commit -n` 触发 `ask`；`git commit -m` 无输出 |
| AC-8 | 重复 `init` 无新写入；平台自身 `verify` 与全部测试通过 |