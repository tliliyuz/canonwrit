# P4 规格：初始化骨架、主题受管块与钩子托管

## 1. 背景

ADR-0004 裁决：`init` 要对空仓库一次搭出能通过 `verify` 的治理骨架；入口文件
的通用规范按主题拆成多个受管块；钩子入口统一为 `python -m governance_lib`；
`guard-git-write` 收归平台托管。本规格给出验收条件与行为契约。

## 2. 交付物

| 产物 | 位置 | 归属 |
|---|---|---|
| 骨架模板（一次性，owner 所有） | 决策索引 + ADR-0001、开发指南、架构说明、变更记录、`.env.example` 注释样例 | owner，init 只在缺失时写 |
| `.pre-commit-config.yaml` 模板 | 消费仓根 | init 缺失时写，按 `python -m governance_lib` 接线；已存在不动 |
| 主题受管块 | `AGENTS.md`、`CLAUDE.md` 内 | 平台，块正文由 `policy/CORE_RULES.md` 渲染 |
| guard 钩子权威副本 | 平台 `hooks/guard-git-write.py` → 消费仓 `.claude/hooks/` | 平台，逐字比对 |
| 骨架生成器 | `governance_lib/scaffold.py` | 平台 |
| 新检查 `hook_wiring` | `governance_lib/checks/hook_wiring.py` | 平台 |

## 3. 行为契约

### 3.1 init（在 ADR-0003 基础上扩展）

按顺序执行，全部「缺失才写」，已有文件一律不动：

1. `governance.toml`（沿用 ADR-0003 规则；示例中 `business_timezone` 留空）。
2. 最小文档集：
   - `docs/decisions/README.md`（含触发清单、裁决流程、ADR-0001 索引行与元数据）
   - `docs/decisions/adr-0001-governance-baseline.md`（状态 accepted）
   - `docs/guides/development.md`（含「适用范围/不负责」元数据）
   - `docs/tech/architecture.md`（含元数据）
   - `docs/changelog.md`（空记录头）
   - `docs/tech/environment.md` 与 `.env.example` **不生成**：两侧键集为空时
     `env_keys` 检查按现状跳过，owner 有真实键时再按契约创建两侧。
3. `.pre-commit-config.yaml`：缺失时写入三层钩子模板；已存在时打印需要追加的
   三个钩子片段，不写文件。
4. guard 钩子：`.claude/hooks/guard-git-write.py` 缺失时写入权威副本；
   `.claude/settings.json` 缺失时写入最小注册配置，已存在时打印合并片段。
5. 契约文档与入口主题块（见 3.2）。

### 3.2 主题受管块

- 主题与顺序由 `pack.py` 内注册表固定，初版主题：`contract`（原契约块）、
  `sdd`、`attribution`、`intent`，正文取自 `policy/CORE_RULES.md` §1、§2、§3。
- 标记对 `<!-- governance:<主题> begin/end -->`；渲染时 L0 章节标题映射为
  块内小标题，块间以空行分隔，整体仍插在入口文件末尾。
- 块正文改动 → 各仓 `sync` 对齐；`contract_pack` 逐字比对每个主题块。
- 只有 begin 没有 end 的块：报错且不写文件（沿用 ADR-0003 语义）。

### 3.3 sync

刷新主题受管块、契约文档与 guard 钩子权威副本；不碰 `governance.toml`、骨架
文档、`.pre-commit-config.yaml` 与受管块之外的正文。未初始化报错。

### 3.4 hook_wiring 检查

- `.pre-commit-config.yaml` 存在时：必须包含 `commit-msg`、
  `check --staged --fast`、`verify` 三个治理钩子，且 `entry` 均为
  `python -m governance_lib ...` 形式；缺失或形式不对即失败并提示修法。
- 文件不存在时不报（骨架尚未搭的仓由 `contract_pack`/`entrypoints` 报）。
- 默认启用。

## 4. 验收条件

1. 空仓库执行 `init` 后 `verify` 立即通过；连续两次 `init` 第二次零改动。
2. 已有自定义内容的仓执行 `init`：原有文件全部保留，受管块只出现一组。
3. 篡改任一主题块、契约文档或 guard 钩子副本，`verify` 失败且消息含主题名；
   `sync` 后恢复通过。
4. `.pre-commit-config.yaml` 缺治理钩子或 `entry` 写了绝对路径，
   `hook_wiring` 失败；按统一形式补齐后通过。
5. 渲染块的内容与 `policy/CORE_RULES.md` 对应章节语义一致（改 L0 后重渲染，
   测试断言块文本随 L0 变化，证明无第二份拷贝）。
6. 平台本仓自身执行 `init`/`sync` 后 `verify` 通过（平台是自己的第一个消费仓）。
7. 全部测试通过（当前 60 项为基线，预期新增 ≥15 项）。

## 5. 非目标

- 不改写消费仓已存在的 `.pre-commit-config.yaml` 与 `.claude/settings.json`。
- 不迁移各消费仓（eval/DFG/smb 接入、memhub 旧脚本清理是后续独立任务）。
- 不实现远端分发；平台仍以本地可编辑安装使用。
- 骨架模板正文不做按技术栈差异化，通用 minimum 由 L1/L2 后续覆盖。
