# 治理平台架构

| 适用范围 | 治理平台自身的分层、组件职责与三层钩子模型 |
| 不负责 | 消费仓的业务架构；各仓技术栈细节由 packs/ 承载 |

## 1. 分层

治理平台把规则分成三层，消费仓只声明自己的差异：

| 层 | 载体 | 内容 |
|---|---|---|
| L0 基线 | `policy/CORE_RULES.md` | 所有仓共同遵守的文本规则，不可按仓裁剪 |
| L1 技术包 | `packs/<pack>.toml` | 工具链命令与原子层默认值，按技术栈选择 |
| L2 仓库事实 | `governance.toml` | 排除前缀、编号文档、权威文档、层覆盖等差异 |

## 2. 组件

- `governance.py`：命令行入口，提供 `check`、`verify`、`commit-msg`、`hooks`、
  `init`、`sync`。
- `governance_lib/config.py`：读取 L1/L2 配置并合并为不可变 `Config`。
- `governance_lib/repo.py`：文件遍历、暂存区与新增行读取；非 Git 目录回落为全量内容。
- `governance_lib/pack.py`：初始化与同步，写入契约文档、主题块与受管钩子。
- `governance_lib/checks/`：八项可机械裁决的检查，互不依赖，全部返回失败消息列表。
- `governance_lib/runner.py`：单进程串行执行检查，供两种模式复用。

## 3. 三层钩子

| 层级 | 时点 | 内容 | 成本 |
|---|---|---|---|
| tier 1 | commit-msg | 提交信息（无工具署名行） | 常数 |
| tier 2 | pre-commit | 暂存区文件级治理检查 | 与变更规模成正比 |
| tier 3 | pre-push / CI | 全量终验 | 与仓库规模成正比，每批次一次 |

原子提交门禁只保留层纯度：单次提交至多一个实现层；tests/docs 收尾层可同提交。
旧门禁「实现层不得与收尾层混合」已取消，避免为满足门禁制造无意义提交。

## 4. 运行方式

在消费仓根目录执行：

```text
python <治理平台路径>/governance.py check --staged --fast
python <治理平台路径>/governance.py verify
```

`check` 读取暂存区文件列表；`verify` 全量扫描。两者共用同一检查注册表，
不存在「快检通过、全量却漏项」的双实现漂移。

## 5. 时间与时区

时间口径分两条轴：存储与接口使用 UTC 绝对时刻；业务与展示按仓库声明的
`business_timezone` 统一格式化。`time_conventions` 检查在仓库声明
`[time] business_timezone` 后才启用，内置禁止无时区构造、按进程时区解析裸时间
字符串与截取 ISO 时钟位的规则；未声明的仓库不受影响。规则与验收条件见
[P2 时间与时区规范封装规格](plans/P2-time-conventions-spec.md)，决策见
[ADR-0002](decisions/ADR-0002-time-conventions.md)。

## 6. 契约打包

`init` 与 `sync` 把四类受管内容写进消费仓：配置契约文档
[治理配置契约](contracts/governance-toml.md)、`AGENTS.md`/`CLAUDE.md` 内按主题
界定的一组受管块（`<!-- governance:<主题> begin -->`，覆盖 L0 全部章节）、
`.claude/commands/review.md` 的 `review` 块，以及 `.claude/hooks/guard-git-write.py`
权威副本。`contract_pack` 检查逐字比对上述内容与平台版本，漂移即失败并提示运行
`sync`；块正文由平台从 `policy/CORE_RULES.md` 对应章节渲染，平台不持有第二份
规则文本。受管内容归平台所有，消费仓只维护 `governance.toml` 差异与块外正文。
规格见 [P4 初始化骨架规格](plans/P4-init-scaffold-spec.md)、
[P5 完整通用规范规格](plans/P5-full-generic-rules-spec.md)，决策见
[ADR-0004](decisions/ADR-0004-init-scaffold-managed-blocks.md) 与
[ADR-0005](decisions/ADR-0005-full-generic-rules-in-entry.md)。