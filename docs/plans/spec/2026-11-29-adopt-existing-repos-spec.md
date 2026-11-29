# adopt 存量仓接入自动化规格

| 适用范围 | `governance adopt --repo` 的输入、步骤、输出与幂等语义 |
| 不负责 | `init`/`sync` 的分发内容；检查器判定规则；消费仓业务语义裁决 |

## 1. 目标与范围

`adopt` 面向已有自建治理文档与钩子的存量仓，把 eval 接入过程中验证过的
机械步骤固化为命令。执行顺序：

```text
governance adopt --repo <仓>
  → init（幂等，写入受管文档/骨架/受管块）
  → 钩子合并
  → 配置收敛
  → 入口重建
  → ADR 重号
  → 候选清单输出
  → verify（结果如实报告，不阻塞 adopt 退出）
```

## 2. 步骤定义

### 2.1 init

直接调用现有 `init_repo`。已 init 过的仓不产生改动。

### 2.2 钩子合并

目标文件 `.pre-commit-config.yaml`；缺失时由 init 写入，已有时做合并：

- 注入 governance 三层钩子（`governance-commit-msg`、`governance-staged-fast`、
  `governance-verify`），id 已存在时跳过。
- 同义钩子按名单移除，名单随平台维护在 `adopt.py` 常量：
  `document-format`、`document-ownership`、`adr-governance`、
  `agent-entrypoints-sync`、`commit-message`（entry 指向
  `scripts/check_commit_message.py` 或 `scripts/check_document_*.py`、
  `scripts/check_agent_entrypoints_sync.py`、`scripts/check_adr_governance.py`）。
- `end-of-file-fixer` 追加 exclude：`docs/contracts/governance-toml.md`、
  manifest 声明的全部受管文档、`.claude/hooks/guard-git-write.py`；已有
  exclude 时取并集。
- ruff / ruff-format 追加 `exclude: ^\.claude/hooks/`，避免平台托管的
  `guard-git-write.py` 被格式化改写；已有 exclude 时跳过。
- 原子层：删除初稿中的示例层，按探测到的技术包重建 `[[atomic.layer]]`，并
  追加 `governance` 层（patterns 为 `governance.toml`、
  `.pre-commit-config.yaml`、`.claude/`）。

### 2.3 配置收敛

对生成的 `governance.toml`：

- `[repo] name` 回填主仓目录名：adopt 按工作流在 worktree 中执行，名称取
  `.git` 文件指向的主仓目录，而非工作副本目录。
- 技术包探测：存在 `pnpm-workspace.yaml` 或 `turbo.json`，或同时存在
  `package.json` 与 `apps/`/`packages/` 目录时判为 `ts-monorepo`；否则沿用
  初稿的 `python-service`。探测结果写入 `[repo] pack`，原子层按该包定义重建。
- 探测目录并追加 `excluded_prefixes`：`.claude/worktree/`、`out/`、
  `artifacts/`、`runs/` 在主仓或工作副本存在即加入；worktree 中未跟踪的
  本地目录只存在于主仓，探测必须同时看 `.git` 文件指向的主仓目录。已登记的
  前缀不重复。

### 2.4 入口重建

输入为旧 `AGENTS.md` 正文（缺失时跳过本步）：

1. 按任意级别标题切块，每块是标题行与其后到下一个标题前的正文；块内再按
   空行、列表项、表格与代码块切成条目——列表必须逐条比对，否则少量本仓
   条目会把整段列表稀释成「未覆盖」。
2. 对每个条目与平台受管文本（入口块全文与受管文档正文）做相似度：
   归一化空白后字符 3-gram 的 containment（条目 3-gram 被语料覆盖的占比）
   ≥ 0.7 判为「平台已覆盖」，丢弃；< 0.3 判为本仓特有，保留；其余进入灰区，
   保留并记入候选。用 containment 而非 Jaccard，是因为旧入口条目远短于语料，
   Jaccard 会被整体语料稀释到接近 0，无法识别真正重复的条目。
3. 旧 H1 标题由平台提供，丢弃；其余标题仅在该块存在保留条目时保留，并统一
   降为 H3，避免受管块外出现第二个二级标题或孤立标题。
4. 保留条目迁入 `## 本仓专属`（含引导行）；专属块超 `max_owner_lines` 或总
   入口行数超 `max_lines` 时保留原文并输出超限候选，不截断、不删除。
5. 重建后写入 AGENTS.md 与 CLAUDE.md（同内容）。

已符合「四受管块 + 本仓专属」结构的入口直接跳过（幂等）。

### 2.5 ADR 重号

init 写入的 `docs/decisions/ADR-0001-governance-baseline.md` 若与存量 ADR
编号冲突（目录内存在其他 `ADR-0001-*.md`）：改号为目录内最大编号 + 1，
同步正文 H1 中的编号。索引登记缺失输出为候选，不自动编辑索引。

### 2.6 候选清单

收集本次产生的裁决候选，按「文档裁决候选」格式打印到 stdout 并写入
`.governance-adopt-candidates.txt`；写入后把文件名追加到 `.gitignore`
（不存在则创建），确保候选文件不入库。上一轮候选已消解时删除残留文件。
固定候选：

- 灰区段落及其所属文件、行号。
- 受管章节宿主文档（DEVELOPMENT）出现在 `numbered_docs` 中，提示固定
  编号冲突风险。
- ADR 索引未登记项。
- 专属块超预算项。

## 3. 幂等与失败语义

- 全部步骤可重复执行；第二次运行无文件改动、无新增候选。
- `verify` 在 adopt 结束后执行一次，结果如实报告；失败不回滚 adopt 的写入。
- 输入异常（无 AGENTS.md、配置损坏）不 panic：跳过对应步骤并在候选清单
  说明。

## 4. 验收

| 场景 | 预期 |
|---|---|
| eval 形态样例仓（旧入口 + 自建钩子 + 重号 ADR + worktree） | 机械项全消，verify 只剩语义项，候选清单非空 |
| worktree 执行且本地目录只在主仓（`.claude/worktree/`、`out/`） | `excluded_prefixes` 含两者；候选文件被 `.gitignore` 忽略 |
| 对 adopt 过的仓再次 adopt | 无文件改动 |
| 空仓 | 等价于 init |
| 平台自测 | 全部通过 |
