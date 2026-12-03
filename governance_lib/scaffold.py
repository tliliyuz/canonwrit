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

## 创建门禁

新功能、Bug 修复、行为变更与架构调整先执行 ADR 检查，命中项在解除门禁前不进入
规格、测试与实现。命中检查项不等于必须新增编号：先判断归档动作是修订原 ADR 还是
新建 ADR，只有「替代」才分配新编号；澄清与实现纠偏不得新建 ADR。

## 触发清单

改变、推翻或绕过 `accepted` 决策；改变系统边界、公共契约、数据与安全；在两个以上
可行方案中为核心机制或关键依赖选定长期方案；引入难以安全回滚的不可逆性；需同时改
两份以上权威规范且共同依赖一个设计取舍；形成长期例外——任一真命中时先出 ADR 候选。
向后兼容字段扩展只有形成新的长期约束才命中；普通功能同步多处文档不自动命中跨规范项。

## 不触发范围

已有规范唯一确定实现方式；局部、可替换、低成本回滚的实现细节；不改变外部行为的重构
或性能优化；让实现重新符合既有规范的 Bug 修复；文案、注释、链接与格式修复；短期实验。
同时符合排除项与触发项时，以触发项为准并交由负责人裁决。

## 记录结构

每条 ADR 必须写全四栏：选了什么、放弃了什么、为什么、**代价是什么**。结构性、不可逆或
跨批次的改动，还必须在「验证方式」写明样本、指标与成本口径；其余写「不适用」并给理由。

## 裁决与记录

命中时先出 ADR 候选（标题、命中项、待决问题、至少两个方案、长期影响），负责人裁决前
暂停规格与实现。未命中时必须记录 `ADR 检查 1–8：否`，只写「无需 ADR」不满足审查要求；
记录写在相关规范或当次 CHANGELOG 条目。规格评审缺 ADR 检查结果时阻止进入验收测试设计；
审查发现明显命中项却没有 ADR 或豁免记录时作为阻断问题。

## 当前索引

| 编号 | 标题 | 状态 |
|---|---|---|
| [ADR-0001](ADR-0001-governance-baseline.md) | 治理基线 | accepted |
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

本节是 `init` 后的架构基线；内容要求见 `docs/guides/ARCHITECTURE_BASELINE.md`，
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
| 不负责 | 密钥值本身及其本机落盘；见 docs/tech/ENVIRONMENT_CONVENTIONS.md |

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
跨仓共享的键按 `docs/tech/ENVIRONMENT_CONVENTIONS.md` 登记。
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
| [`CHANGELOG.md`](CHANGELOG.md) | 变更记录 | 只记录已发生的可审查行为变更与实际验证 |

## 阅读顺序

查系统约束先读 [`tech/architecture.md`](tech/architecture.md) 与 [`contracts/`](contracts/README.md)；
执行开发与文档变更按 [`guides/`](guides/README.md)；判断某项功能是否已实现以
[`CHANGELOG.md`](CHANGELOG.md) 为准。
"""

CONTRACTS_INDEX = """\
# 对外契约（contracts/）

本目录定义本仓的**对外契约**：其他系统或模块依赖的接口、Schema 与口径。契约变更按
SDD 先出裁决再实施。

| 文档 | 内容 |
|---|---|
| [governance-toml.md](governance-toml.md) | `canonwrit.toml` 键清单、受管文件归属与漂移门禁 |

## 阅读顺序

接入或升级治理平台先读 [governance-toml.md](governance-toml.md)；本仓独有的对外接口
按主题新增文档并在本表登记。
"""

GUIDES_INDEX = """\
# 操作指南（guides/）

本目录说明如何执行开发、文档变更与治理校验，定义「怎么做」，不定义系统行为或对外契约。

| 主题 | 指南 | 覆盖范围 |
|---|---|---|
| 规范驱动开发 | [SDD.md](SDD.md) | ADR 检查、规格与验收、RED/GREEN、最小实现 |
| 文档结构、编号与冗余 | [DOCUMENT_FORMAT.md](DOCUMENT_FORMAT.md) | 仓库内全部 Markdown 文档 |
| 文档归属、冲突裁决与状态治理 | [DOCUMENT_GOVERNANCE.md](DOCUMENT_GOVERNANCE.md) | 入口镜像、事实状态、裁决顺序 |
| 开发环境、命令与分支闭环 | [DEVELOPMENT.md](DEVELOPMENT.md) | 本仓的命令、验证矩阵、提交与 worktree 闭环 |

## 阅读顺序

改动前先读 [DOCUMENT_FORMAT](DOCUMENT_FORMAT.md) 与 [DOCUMENT_GOVERNANCE](DOCUMENT_GOVERNANCE.md)；
业务变更按 [SDD](SDD.md) 走；涉及开发环境、验证与分支按 [DEVELOPMENT](DEVELOPMENT.md)。
"""

PLANS_INDEX = """\
# 实施计划（plans/）

本目录记录**跨批次实施计划**：批次划分、依赖、回滚与进度。单批次变更不写计划文件；
跨批次变更规格按日期命名放在 `spec/` 子目录。
本目录不是长期真源：结论沉淀进权威文档，实施历史进 [CHANGELOG](../CHANGELOG.md)。

| 文档 | 内容 |
|---|---|
| [ROADMAP.md](ROADMAP.md) | 理想排期：大致方向与阶段划分，不承诺时间、不作准入门槛 |
| （暂无） | 其余为跨批次实施计划 |

## 阅读顺序

判断当前行为以权威文档为准，判断是否已实现以 [CHANGELOG](../CHANGELOG.md) 为准；
需要了解某次跨批次变更的拆解与进度时再读本目录。
"""

TECH_INDEX = """\
# 技术架构（tech/）

本目录定义本仓的**技术架构、时间与环境口径**。

| 文档 | 内容 |
|---|---|
| [architecture.md](architecture.md) | 系统分层、组件职责与关键机制 |
| [ENVIRONMENT.md](ENVIRONMENT.md) | 环境变量：键名、读取方与失败语义 |
| [TIME_CONVENTIONS.md](TIME_CONVENTIONS.md) | 时间与时区：存储、解析、展示口径 |
| [ENVIRONMENT_CONVENTIONS.md](ENVIRONMENT_CONVENTIONS.md) | 环境变量与密钥：键登记、本机落盘与按名引用 |

## 阅读顺序

先读 [architecture](architecture.md) 看整体；涉及时间的存储、解析与展示时读
[TIME_CONVENTIONS](TIME_CONVENTIONS.md)，涉及环境键与失败语义时读
[ENVIRONMENT](ENVIRONMENT.md)，涉及密钥等敏感值时读
[ENVIRONMENT_CONVENTIONS](ENVIRONMENT_CONVENTIONS.md)；决策由来见 [`../decisions/`](../decisions/README.md)。
"""

ROADMAP_TEMPLATE = """# 理想排期

| 适用范围 | 本仓的方向与阶段划分：大致要去哪，不承诺时间 |
| 不负责 | 具体任务进度与验收；进度以 CHANGELOG 为准 |

> 本文是**理想排期**，不是承诺也不是准入关卡：临时需求随时可插入；某项功能是否已
> 实现以 [CHANGELOG](../CHANGELOG.md) 为准；单次变更不要求回填本文。

## 阶段总览

| 阶段 | 目标 | 状态 |
|---|---|---|
| （暂无） | | |

## 维护约定

- 只在方向或阶段划分变化时更新；日常需求与单个变更不必写进本文。
- 跨多批次的实施拆解见 `spec/` 子目录中的计划文件，或记在仓外任务跟踪。
"""

TEMPLATES: dict[str, str] = {
    "docs/README.md": DOCS_INDEX,
    "docs/contracts/README.md": CONTRACTS_INDEX,
    "docs/guides/README.md": GUIDES_INDEX,
    "docs/plans/README.md": PLANS_INDEX,
    "docs/plans/ROADMAP.md": ROADMAP_TEMPLATE,
    "docs/tech/README.md": TECH_INDEX,
    "docs/decisions/README.md": DECISIONS_INDEX,
    "docs/decisions/ADR-0001-governance-baseline.md": ADR_0001,
    "docs/guides/DEVELOPMENT.md": DEVELOPMENT,
    "docs/tech/architecture.md": ARCHITECTURE,
    "docs/tech/ENVIRONMENT.md": ENVIRONMENT,
    "docs/CHANGELOG.md": CHANGELOG,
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
