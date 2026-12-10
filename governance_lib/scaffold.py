"""治理骨架模板：init 在空仓一次性写入的最小文档与钩子接线。

骨架内的文档是「一次性模板，归 owner 所有」：只在本仓缺失该文件时写入，
`sync` 不触碰，owner 可自由改写。受管内容（契约文档、通用标准文档、主题块、
guard 钩子）归 pack.py 管理。

模板正文按语言存放在 `policy/scaffold/{zh,en}/<目标路径>`（ADR-0028）。为兼容
只拷贝代码的局部安装，中文模板在本文件内保留一份常量作兜底；文件存在时优先读文件。
`policy/scaffold/` 与 `policy/entry/`、`policy/sections/` 一样，其相对链接按消费仓
布局解析，不参与平台仓自身的文档结构检查。
"""

from __future__ import annotations

from pathlib import Path

from .hooks import emit_pre_commit

PLATFORM_ROOT = Path(__file__).resolve().parents[1]
SCAFFOLD_DIR = "policy/scaffold"

DECISIONS_INDEX = """\
# 决策索引

| 适用范围 | 本仓的重要架构决策与其状态 |
| 不负责 | 业务实现的细节记录；实施历史进 CHANGELOG |

## ADR 变更类型

「修订 / 替代 / 澄清」的判定与归档动作统一见 [DOCUMENT_FORMAT §3.2](../guides/document-format.md)；命中触发项不等于必须新建编号。本节不再重复定义，以该指南为唯一权威。

## 触发清单

改变、推翻或绕过 `accepted` 决策；改变系统边界、公共契约、数据与安全；在两个以上
可行方案中为核心机制或关键依赖选定长期方案；引入难以安全回滚的不可逆性；需同时改
两份以上权威规范且共同依赖一个设计取舍；形成长期例外——任一真命中时先出 ADR 候选。
向后兼容字段扩展只有形成新的长期约束才命中；普通功能同步多处文档不自动命中跨规范项。
同一核心设计取舍命中多项时只归一个决策族，优先修订能承载该主题的原 ADR。

<!-- canonwrit:section:decision-families begin -->
<!-- canonwrit:section:decision-families end -->

| 决策族 | 当前承载 ADR | 当前有效范围 |
|---|---|---|
| 治理基线 | [ADR-0001](adr-0001-governance-baseline.md) | 本仓治理基线 |

## 不触发范围

已有规范唯一确定实现方式；局部、可替换、低成本回滚的实现细节；不改变外部行为的重构
或性能优化；让实现重新符合既有规范的 Bug 修复；文案、注释、链接与格式修复；短期实验。
同时符合排除项与触发项时，以触发项为准并交由负责人裁决。

## 记录结构

每条 ADR 必须写全四栏：选了什么、放弃了什么、为什么、**代价是什么**。结构性、不可逆或
跨批次的改动，还必须在「验证方式」写明样本、指标与成本口径；其余写「不适用」并给理由。

## 裁决与记录

命中时先出 ADR 候选（标题、命中项、待决问题、至少两个方案、长期影响），负责人裁决前
暂停规格与实现。候选与检查结果必须回答：归属哪个决策族、当前由哪份 ADR 承载、为什么
修订承载 ADR 不足。新建 ADR 必须二选一声明：替代哪份既有 ADR 的哪条核心前提；或这是
现有 ADR 均不承载的新决策族，且经负责人批准。实施计划、迁移批次、状态推进与临时折中
本身不构成新建理由。

未命中时必须记录 `ADR 检查 1–8：否`，只写「无需 ADR」不满足审查要求；记录写在相关
规范或当次 CHANGELOG 条目。规格评审缺 ADR 检查结果时阻止进入验收测试设计。审查不能只
检查「有没有 ADR」，还要按 `DOCUMENT_FORMAT` §3.2 核对归档动作：修订是否更新原 ADR 并
保留带日期的修订记录；替代是否写明核心前提、新 ADR 写目标态、旧 ADR 标 `superseded`
且双方与索引互链；澄清是否只补规范、修实现或记 CHANGELOG，没有错误新建编号。发现明显
命中项却没有 ADR 或豁免记录，或归档动作不成立时作为阻断问题。

## 当前索引

| 编号 | 标题 | 状态 |
|---|---|---|
| [ADR-0001](adr-0001-governance-baseline.md) | 治理基线 | accepted |
"""

ADR_0001 = """\
# ADR-0001 — 治理基线

## 元数据

| 状态 | accepted |
|---|---|
| 日期 | 未定 |

## 背景

本仓接入 canonwrit，采用三层钩子与批量终验的提交治理模型。

## 决策

- 选了什么：以 `canonwrit.toml` 声明本仓事实；通用规范由平台统一下发，本仓不自行定义。
- 放弃了什么：本仓维护整套独立治理规范。
- 为什么：单一真源便于统一升级，避免各仓规则漂移。
- 代价是什么：升级依赖平台同步；本仓特有规则的表达空间受限。

## 验证方式

不适用：治理基线为机制选择，收益以跨仓规则一致性衡量，不设单独实验。
"""

DEVELOPMENT = """\
# 开发指南

| 适用范围 | 本仓的开发环境、命令、验证矩阵、提交与分支闭环 |
| 不负责 | 产品与架构口径；口径见 architecture 与各契约文档 |

## 1. 环境

按本仓技术栈补充：依赖安装、运行入口与本地服务说明。

## 2. 命令

```text
# 按本仓技术栈补充常用命令
```

<!-- canonwrit:section:verification begin -->
<!-- canonwrit:section:verification end -->

<!-- canonwrit:section:resources begin -->
<!-- canonwrit:section:resources end -->
"""

ARCHITECTURE = """\
# 架构说明

| 适用范围 | 本仓的系统拓扑、组件职责与关键机制 |
| 不负责 | 通用治理规范；规范见 AGENTS.md 的受管块 |

本节是 `init` 后的架构基线；内容要求见 `docs/guides/architecture-baseline.md`，
基线未填写完整前不开始功能实现。每节写当前事实，不写占位。

## 1. 系统边界与非目标

上下游系统、调用方向与明确不做的非目标。

## 2. 模块划分与依赖

每个模块一句话职责；模块依赖必须单向，画成依赖图。

## 3. 数据与持久化

存储选型、schema 归属、迁移方式与数据生命周期。

## 4. 接口与接线

对外契约位置；前端或调用方到真实接口的完整链路。

## 5. 质量属性假设

性能目标、并发与容量假设、可用性与失败语义。

## 6. 扩展点

当前预留的扩展位置与触发条件；没有就写「无」。

## 7. 关键机制

按本仓实际情况补充。
"""

ENVIRONMENT = """\
# ENVIRONMENT — 环境变量

| 适用范围 | 本仓环境变量的键名、读取方与失败语义 |
| 不负责 | 密钥值本身及其本机落盘；见 docs/tech/environment-conventions.md |

本文件回答「本仓有哪些环境键、由谁读取、缺失或非法时如何失败」。键清单必须与
`.env.example` 双向一致；本机 `.env` 存在时还须覆盖全部键。没有环境变量面时保留
空清单，`env_keys` 会跳过比对。

## 1. 读取方式与失败语义

按本仓实现补充：配置加载入口、默认值、缺失或非法值的失败方式（启动失败、降级或
显式报错）。

## 2. 键清单

| 键 | 读取方 | 必需 | 失败语义 |
|---|---|---|---|
| （暂无） | | | |

逐行登记键名；键名使用大写字母、数字与下划线，表格之外不登记键。

## 3. 模板与本机落盘

- `.env.example`：入库的键清单，键行存在、值留空。
- `.env`：本机密钥文件，按名注入，不进入仓库；存在时须覆盖全部键。

## 4. 新增键流程

先改代码读取方与失败语义，再同步更新 `.env.example`、本文件的键清单与部署配置；
跨仓共享的键按 `docs/tech/environment-conventions.md` 登记。
"""

CHANGELOG = """\
# 变更记录

按日期追加本仓的行为变更；实施细节与验收证据进 ADR。
"""

SETTINGS_JSON = """\
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python \\"${CLAUDE_PROJECT_DIR}/.claude/hooks/guard-git-write.py\\""
          }
        ]
      },
      {
        "matcher": "PowerShell",
        "hooks": [
          {
            "type": "command",
            "command": "python \\"${CLAUDE_PROJECT_DIR}/.claude/hooks/guard-git-write.py\\""
          }
        ]
      }
    ]
  }
}
"""

DOCS_INDEX = """\
# 文档中心

本目录按「契约、决策、指南、计划、技术」分层。查约束先看契约与指南，查历史先看决策与
变更记录，查实施计划看 plans。根入口见 [AGENTS.md](../AGENTS.md)。

## 文档分层

| 目录或文件 | 职责 | 内容规则 |
|---|---|---|
| [`contracts/`](contracts/README.md) | 对外契约 | 本仓依赖的平台契约与接口口径 |
| [`decisions/`](decisions/README.md) | 架构决策记录 | 重要选择的替代方案与后果；不能代替当前规范 |
| [`guides/`](guides/README.md) | 操作指南与通用标准 | SDD、文档格式、文档治理、开发指南 |
| [`plans/`](plans/README.md) | 实施计划 | 跨批次实施计划；不代表长期真源 |
| [`tech/`](tech/README.md) | 技术架构 | 分层、组件职责与时间口径 |
| [`changelog.md`](changelog.md) | 变更记录 | 只记录已发生的可审查行为变更与实际验证 |

## 阅读顺序

查系统约束先读 [`tech/architecture.md`](tech/architecture.md) 与 [`contracts/`](contracts/README.md)；
执行开发与文档变更按 [`guides/`](guides/README.md)；判断某项功能是否已实现以
[`changelog.md`](changelog.md) 为准。
"""

CONTRACTS_INDEX = """\
# 对外契约（contracts/）

本目录定义本仓的**对外契约**：其他系统或模块依赖的接口、Schema 与口径。契约变更按
SDD 先出裁决再实施。

| 文档 | 内容 |
|---|---|
| [canonwrit-toml.md](canonwrit-toml.md) | `canonwrit.toml` 键清单、受管文件归属与漂移门禁 |

## 阅读顺序

接入或升级治理平台先读 [canonwrit-toml.md](canonwrit-toml.md)；本仓独有的对外接口
按主题新增文档并在本表登记。
"""

GUIDES_INDEX = """\
# 操作指南（guides/）

本目录说明如何执行开发、文档变更与治理校验，定义「怎么做」，不定义系统行为或对外契约。
行为与契约以 [`contracts/`](../contracts/README.md) 与 [`tech/`](../tech/README.md) 为准。

| 主题 | 指南 | 覆盖范围 |
|---|---|---|
| 规范驱动开发 | [sdd.md](sdd.md) | ADR 检查、规格与验收、RED/GREEN、最小实现 |
| 架构基线与最小实现边界 | [architecture-baseline.md](architecture-baseline.md) | init 后的架构基线、设计原则、真实链路纵切 |
| 架构分层模式选型 | [architecture-layering.md](architecture-layering.md) | 按层、按域、monorepo 与微服务的选项、判据与声明方式 |
| 前端交互基线 | [frontend-interaction.md](frontend-interaction.md) | 反馈、确认、数据容量、表单承载、状态覆盖与最小验收场景 |
| 产品健壮性与防呆基线 | [product-robustness.md](product-robustness.md) | 输入校验、错误语义、权限与幂等、事务与配置快速失败、导入导出校验 |
| 汇报与沟通 | [communication.md](communication.md) | 消息意图判定、输出层级、术语与标识符、评审与指令口径 |
| 分支与 worktree 闭环 | [worktree.md](worktree.md) | 分支来源、单数落点、合并与清理、禁用路径 |
| 文档结构、编号与冗余 | [document-format.md](document-format.md) | 仓库内全部 Markdown 文档 |
| 文档归属、冲突裁决与状态治理 | [document-governance.md](document-governance.md) | 入口镜像、事实状态、裁决顺序 |
| 开发环境、命令与验证矩阵 | [development.md](development.md) | 本仓的命令、验证矩阵、提交粒度与目录结构 |

## 阅读顺序

改动前先读 [DOCUMENT_FORMAT](document-format.md) 与 [DOCUMENT_GOVERNANCE](document-governance.md)；
业务变更按 [SDD](sdd.md) 走；涉及开发环境与验证按 [DEVELOPMENT](development.md)，分支与
worktree 按 [WORKTREE](worktree.md)。
"""

PLANS_INDEX = """\
# 实施计划（plans/）

本目录记录**跨批次实施计划**：批次划分、依赖、回滚与进度。单批次变更不写计划文件；
跨批次变更规格按日期命名放在 `spec/` 子目录。
本目录不是长期真源：结论沉淀进权威文档，实施历史进 [CHANGELOG](../changelog.md)。

| 文档 | 内容 |
|---|---|
| [roadmap.md](roadmap.md) | 理想排期：大致方向与阶段划分，不承诺时间、不作准入门槛 |
| （暂无） | 其余为跨批次实施计划 |

## 阅读顺序

判断当前行为以权威文档为准，判断是否已实现以 [CHANGELOG](../changelog.md) 为准；
需要了解某次跨批次变更的拆解与进度时再读本目录。
"""

TECH_INDEX = """\
# 技术架构（tech/）

本目录定义本仓的**技术架构、时间与环境口径**。

| 文档 | 内容 |
|---|---|
| [architecture.md](architecture.md) | 系统分层、组件职责与关键机制 |
| [environment.md](environment.md) | 环境变量：键名、读取方与失败语义 |
| [time-conventions.md](time-conventions.md) | 时间与时区：存储、解析、展示口径 |
| [environment-conventions.md](environment-conventions.md) | 环境变量与密钥：键登记、本机落盘与按名引用 |

## 阅读顺序

先读 [architecture](architecture.md) 看整体；涉及时间的存储、解析与展示时读
[TIME_CONVENTIONS](time-conventions.md)，涉及环境键与失败语义时读
[ENVIRONMENT](environment.md)，涉及密钥等敏感值时读
[ENVIRONMENT_CONVENTIONS](environment-conventions.md)；决策由来见 [`../decisions/`](../decisions/README.md)。
"""

ROADMAP_TEMPLATE = """# 理想排期

| 适用范围 | 本仓的方向与阶段划分：大致要去哪，不承诺时间 |
| 不负责 | 具体任务进度与验收；进度以 CHANGELOG 为准 |

> 本文是**理想排期**，不是承诺也不是准入关卡：临时需求随时可插入；某项功能是否已
> 实现以 [CHANGELOG](../changelog.md) 为准；单次变更不要求回填本文。

## 阶段总览

| 阶段 | 目标 | 状态 |
|---|---|---|
| （暂无） | | |

## 维护约定

- 只在方向或阶段划分变化时更新；日常需求与单个变更不必写进本文。
- 跨多批次的实施拆解见 `spec/` 子目录中的计划文件，或记在仓外任务跟踪。
"""

ROBUSTNESS_ACCEPTANCE = """\
# 健壮性验收场景登记

| 适用范围 | 本仓对防呆基线的落实登记：十项维度逐项记录验收场景、RED 判据与验收测试入口 |
| 不负责 | 防呆条款本身（见 [PRODUCT_ROBUSTNESS](../../docs/guides/product-robustness.md)）；前端交互场景细则（见 [FRONTEND_INTERACTION](../../docs/guides/frontend-interaction.md)） |

本文件由 `canonwrit init` 一次性写入骨架，归本仓 owner 所有：维度、批次与状态取值由治理
平台统一定义，场景、判据与验收测试入口由本仓填写。防呆基线见
[PRODUCT_ROBUSTNESS](../../docs/guides/product-robustness.md)，前端交互场景见
[FRONTEND_INTERACTION](../../docs/guides/frontend-interaction.md)。

## 1. 场景登记

<!-- canonwrit:robustness begin -->
| 编号 | 维度 | 基线批次 | 验收场景 | RED 判据 | 验收测试入口 | 状态 | 说明 |
|---|---|---|---|---|---|---|---|
| R1 | 输入与数据校验 | 批次一 | 提交缺字段、越界或非法枚举的输入，服务端拒绝并给出字段级原因 | 服务端缺二次校验时，非法值被接受、被静默修正，或只由客户端校验拦截 |  | 待交付 | 依据 PRODUCT_ROBUSTNESS §1 |
| R2 | API 错误与恢复语义 | 批次一 | 接口出错时返回统一问题详情与语义正确的状态码 | 错误被 200 包裹，或响应含堆栈、原始异常与内部标识 |  | 待交付 | 依据 PRODUCT_ROBUSTNESS §2 |
| R3 | 反馈与状态覆盖 | 批次一 | 操作失败与加载、空、禁用状态都有可见反馈 | 失败无提示或状态缺失，用户无法判断操作是否生效 |  | 待交付 | 依据 FRONTEND_INTERACTION §12 |
| R4 | 数据容量与分页 | 批次一 | 数据量超过单页容量时按声明分页返回并给出总量 | 静默截断数据，或分页参数缺失导致只能取到首页 |  | 待交付 | 依据 FRONTEND_INTERACTION §5 |
| R5 | 权限与访问边界 | 批次二 | 越权调用写接口返回 403 或 404，且不泄露对象存在性 | 仅在界面隐藏入口，服务端未校验权限或归属 |  | 待交付 | 依据 PRODUCT_ROBUSTNESS §3 |
| R6 | 幂等与防重 | 批次二 | 同一写请求重放两次，最终状态与执行一次相同 | 重复提交产生两条记录或两次副作用 |  | 待交付 | 依据 PRODUCT_ROBUSTNESS §4 |
| R7 | 事务与数据完整性 | 批次二 | 跨对象写入中途失败时不留下半提交状态 | 部分写入已落库且无补偿路径，失败无任何记录 |  | 待交付 | 依据 PRODUCT_ROBUSTNESS §5 |
| R8 | 配置与环境快速失败 | 批次二 | 缺失必需配置时启动即失败并点名缺失项 | 运行到用到该配置时才报错，或以空值静默继续 |  | 待交付 | 依据 PRODUCT_ROBUSTNESS §6 |
| R9 | 后台任务重试与超时 | 批次二 | 后台任务失败在管理面或日志可见，含原因与最近执行时间 | 任务失败只留在进程内状态，重试无上限且无失败终态 |  | 待交付 | 依据 PRODUCT_ROBUSTNESS §7 |
| R10 | 导入与导出校验 | 批次二 | 导入含错误行时按声明口径处理并给出行号与字段级错误 | 部分入库且无明细报告，或超限文件被静默接受 |  | 待交付 | 依据 PRODUCT_ROBUSTNESS §8 |
<!-- canonwrit:robustness end -->

## 2. 填写规则

- 状态只取「待交付」「已覆盖」「不适用」三态：场景与判据已写好、验收测试尚未实现时为
  「待交付」；验收测试已落地且入口指向仓内真实存在的文件时为「已覆盖」；本仓确实不存在
  该类失败面时为「不适用」，并在说明写明理由。
- 验收测试入口填仓内路径，可附测试名（如 `tests/test_x.py::test_y`）；标为「已覆盖」时该
  路径必须真实存在，否则按未覆盖处理。
- 维度编号、维度名与基线批次由平台定义，不得改写或删行；本仓补充场景只填后四列。
- 场景必须能在错误输入、错误操作、错误环境或部分失败下制造业务 RED；只写「已处理」
  或「已校验」不算场景。
"""

TEMPLATES: dict[str, str] = {
    "docs/README.md": DOCS_INDEX,
    "docs/contracts/README.md": CONTRACTS_INDEX,
    "docs/guides/README.md": GUIDES_INDEX,
    "docs/plans/README.md": PLANS_INDEX,
    "docs/plans/roadmap.md": ROADMAP_TEMPLATE,
    "docs/tech/README.md": TECH_INDEX,
    "docs/decisions/README.md": DECISIONS_INDEX,
    "docs/decisions/adr-0001-governance-baseline.md": ADR_0001,
    "docs/guides/development.md": DEVELOPMENT,
    "docs/tech/architecture.md": ARCHITECTURE,
    "docs/tech/environment.md": ENVIRONMENT,
    "docs/changelog.md": CHANGELOG,
    "tests/acceptance/robustness.md": ROBUSTNESS_ACCEPTANCE,
}

SCAFFOLD_DOCS: tuple[tuple[str, str], ...] = tuple(TEMPLATES.items())

PRE_COMMIT_FILE = ".pre-commit-config.yaml"
GUARD_HOOK_FILE = ".claude/hooks/guard-git-write.py"
SETTINGS_FILE = ".claude/settings.json"

ENTRY_OWNER = """\
## 本仓专属

> 本节由 `canonwrit sync` 跳过，只写本仓差异。

- 真源位置：按本仓补充（数据库表、外部系统、采集入口）。
- 模块与目录：按本仓补充。
- 额外约束：按本仓补充。
"""

COMMAND_OWNER = """\
## 本仓专属检查项

> 本节归本仓所有，`canonwrit sync` 不触碰。

### 模块与权威文档

| 路径 | 模块 | 权威文档 |
|---|---|---|
| （按本仓补充） | | |

### 额外检查项

- （按本仓补充：数据口径、契约形状、分层边界等）
"""

ENTRY_OWNER_EN = """\
## Repository-specific

> `canonwrit sync` skips this section; keep only differences specific to this repository.

- Sources of truth: fill in for this repository (database tables, external systems, ingestion points).
- Modules and directories: fill in for this repository.
- Additional constraints: fill in for this repository.
"""

COMMAND_OWNER_EN = """\
## Repository-specific checks

> This section belongs to the repository; `canonwrit sync` does not touch it.

### Modules and authoritative documents

| Path | Module | Authoritative document |
|---|---|---|
| (fill in for this repository) | | |

### Additional checks

- (fill in for this repository: data definitions, contract shapes, layering boundaries, and so on)
"""


def _platform_root(platform_root: str | Path | None) -> Path:
    return Path(platform_root) if platform_root is not None else PLATFORM_ROOT


def _template_file(relative: str, language: str, platform_root: Path) -> Path:
    return platform_root / SCAFFOLD_DIR / language / relative


def template_for(
    path: str,
    language: str = "zh",
    platform_root: str | Path | None = None,
) -> str | None:
    """按清单路径与语言取骨架模板；空仓 init 与章节宿主补建共用。

    先读 `policy/scaffold/<language>/<path>`；中文另以内置常量兜底，供只拷贝代码
    的局部安装降级使用。英文没有内置兜底，缺文件即视为缺变体。
    """
    root = _platform_root(platform_root)
    candidate = _template_file(path, language, root)
    if candidate.is_file():
        return candidate.read_text(encoding="utf-8")
    if language == "zh":
        return TEMPLATES.get(path)
    return None


def _owner_text(
    filename: str, language: str, fallback: str, platform_root: str | Path | None
) -> str:
    root = _platform_root(platform_root)
    candidate = root / SCAFFOLD_DIR / language / "_owner" / filename
    if candidate.is_file():
        return candidate.read_text(encoding="utf-8")
    return fallback


def entry_owner(language: str = "zh", platform_root: str | Path | None = None) -> str:
    fallback = ENTRY_OWNER if language == "zh" else ENTRY_OWNER_EN
    return _owner_text("entry.md", language, fallback, platform_root)


def command_owner(language: str = "zh", platform_root: str | Path | None = None) -> str:
    fallback = COMMAND_OWNER if language == "zh" else COMMAND_OWNER_EN
    return _owner_text("command.md", language, fallback, platform_root)


def entry_document(
    repo_name: str,
    blocks: tuple[str, ...],
    language: str = "zh",
    platform_root: str | Path | None = None,
) -> str:
    """入口文件初次生成：标题 + 清单主题块（含 intro）+ 本仓专属占位。"""
    title = f"{repo_name} Agent 指南" if language == "zh" else f"{repo_name} Agent Guide"
    return (
        f"# {title}\n\n"
        + "\n\n".join(blocks)
        + f"\n\n{entry_owner(language, platform_root)}"
    )


def command_document(
    title: str,
    intro: str,
    blocks: tuple[str, ...],
    owner: str | None = None,
    language: str = "zh",
    platform_root: str | Path | None = None,
) -> str:
    """命令文档初次生成：标题 + 职责 + 受管块 + 本仓专属段落。"""
    if owner is None:
        owner = command_owner(language, platform_root)
    return (
        f"# {title}\n\n"
        f"{intro}\n\n"
        + "\n\n".join(blocks)
        + f"\n\n{owner}"
    )


def pre_commit_config(language: str = "zh") -> str:
    """三层钩子配置；入口统一 `python -m governance_lib`（ADR-0004）。"""
    return emit_pre_commit(language=language)


def scaffold_docs() -> tuple[tuple[str, str], ...]:
    """全部骨架文档（相对路径, 文本）；调用方只写缺失的文件。"""
    return SCAFFOLD_DOCS
