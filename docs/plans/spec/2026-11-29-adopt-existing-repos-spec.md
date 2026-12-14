# adopt 存量仓接入自动化规格

| 适用范围 | `governance adopt --repo` 的输入、步骤、输出与幂等语义 |
| 不负责 | `init`/`sync` 的分发内容；检查器判定规则；消费仓业务语义裁决 |

## 1. 目标与范围

`adopt` 面向已有自建治理文档与钩子的存量仓，把 eval 接入过程中验证过的
机械步骤固化为命令。执行顺序：

```text
governance adopt --repo <仓>
  → 识别冲突旧权威文档并保留原文
  → init（幂等，写入受管文档/骨架/受管块；冲突 A 类文档跳过覆盖）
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
- 同义钩子按 `policy/manifest.toml` 的 `[[retire]]` 退役登记移除（ADR-0007）：
  `adopt` 复用 `sync` 的退役通道，删除登记路径的存量脚本并移除
  `.pre-commit-config.yaml` 中引用它的钩子条目；平台检查器的承接关系是本判定的
  唯一依据，不再单独维护同义名单。
- `end-of-file-fixer` 追加 exclude：`docs/contracts/canonwrit-toml.md`、
  manifest 声明的全部受管文档、`.claude/hooks/guard-git-write.py`；已有
  exclude 时取并集。
- ruff / ruff-format 追加 `exclude: ^\.claude/hooks/`，避免平台托管的
  `guard-git-write.py` 被格式化改写；已有 exclude 时跳过。
- 原子层：删除初稿中的示例层，按探测到的技术包重建 `[[atomic.layer]]`，并
  追加 `governance` 层（patterns 为 `governance.toml`、
  `.pre-commit-config.yaml`、`.claude/`）。
- 不安装本机 Git 钩子，不修改 `.git/config` 或自定义 `core.hooksPath`；本机钩子
  是否已安装由 `hook_wiring` 只读判定。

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

init 写入的 `docs/decisions/adr-0001-governance-baseline.md` 若与存量 ADR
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
- 与平台受管文档路径重合且内容不一致的旧 A 类权威文档：保留原文，不由 `adopt`
  覆盖；负责人先人工归并事实职责，再运行 `sync` 安装平台受管文本。
- 旧权威文档与平台受管规范的职责归属：列出既有、带「适用范围」/`Scope` 元数据
  的非受管文档，人工确认事实类归属，不自动删改或搬运条款。
- `.env.example` 与 `docs/tech/environment.md` 的职责边界：只把键集一致性交给
  `env_keys`，语义职责由负责人人工验收。
- 项目附加或配置无法解析的 `PreToolUse` guard：候选要求人工实测其是否误拦正常提交、
  验收合回 `dev`、worktree 移除与分支清理；平台 guard 的单元测试不代替本仓 guard 验收。

候选不是验收通过证明；冲突 A 类文档保留时，平台漂移检查可以继续失败，直到负责人
完成归并并执行 `sync`。候选文件仍按现有方式写入 `.gitignore`。

### 2.7 迁移引用与本机钩子检查

- `manifest_complete` 校验 `[[retire]].superseded_by` 中写成仓内相对路径的目标确实
  存在；旧路径不得残留于活动 Markdown 或 TOML/YAML/JSON/INI/CFG 配置。变更记录、
  决策文档与计划规格可保留历史路径；`.pre-commit-config.yaml` 继续按退役清理语义
  单独检查。检查只报告，不改写文档或配置。
- `hook_wiring` 只读检查 Git 实际 hooks 目录。CI 环境或未安装本机治理钩子时跳过；
  本机已出现治理钩子时，要求 `pre-commit`、`commit-msg`、`pre-push` 三阶段均存在，
  POSIX 平台还须有执行权限。检查不安装钩子、不改写钩子文件或 Git 配置。
- `adopt` 调用后的专用接入报告总要说明本机钩子状态：零安装时明确标为「未安装、
  接入尚未确认生效」，给出安装命令和 `canonwrit verify` 复验步骤；部分安装时列出
  缺项；完整安装时确认三阶段已安装。报告不改变普通 `verify` 的新克隆/CI 兼容行为。
- 本机检查可通过 `pre-commit install --hook-type pre-commit --hook-type commit-msg
  --hook-type pre-push` 补齐；负责人执行安装后重新运行 `canonwrit verify`。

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
| 旧 A 类文档与受管规范路径冲突 | 原内容保留，人工候选指出归并项，`adopt` 不伪造 `verify` 通过 |
| 活动文档或配置残留退役路径，或路径型承接目标不存在 | `manifest_complete` 报错，不自动改写 |
| CI / 新克隆没有本机 Git 钩子 | `hook_wiring` 不因此失败且不改写本机配置 |
| 本机钩子仅安装部分阶段或 POSIX 执行权限缺失 | `hook_wiring` 报出缺项或权限问题 |
| 存量仓 `adopt` 时零本机钩子 | 明确报告未生效、安装命令与复验命令；普通 `verify` 不因缺少本机钩子失败 |
| 存在附加项目 guard | 候选要求在本仓实测提交、合回 `dev` 与清理，平台 guard 单测不可替代 |
| 平台自测 | 全部通过 |
