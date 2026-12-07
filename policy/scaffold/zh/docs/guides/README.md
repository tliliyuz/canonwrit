# 操作指南（guides/）

本目录说明如何执行开发、文档变更与治理校验，定义「怎么做」，不定义系统行为或对外契约。
行为与契约以 [`contracts/`](../contracts/README.md) 与 [`tech/`](../tech/README.md) 为准。

| 主题 | 指南 | 覆盖范围 |
|---|---|---|
| 规范驱动开发 | [SDD.md](SDD.md) | ADR 检查、规格与验收、RED/GREEN、最小实现 |
| 架构基线与最小实现边界 | [ARCHITECTURE_BASELINE.md](ARCHITECTURE_BASELINE.md) | init 后的架构基线、设计原则、真实链路纵切 |
| 架构分层模式选型 | [ARCHITECTURE_LAYERING.md](ARCHITECTURE_LAYERING.md) | 按层、按域、monorepo 与微服务的选项、判据与声明方式 |
| 前端交互基线 | [FRONTEND_INTERACTION.md](FRONTEND_INTERACTION.md) | 反馈、确认、数据容量、表单承载、状态覆盖与最小验收场景 |
| 产品健壮性与防呆基线 | [PRODUCT_ROBUSTNESS.md](PRODUCT_ROBUSTNESS.md) | 输入校验、错误语义、权限与幂等、事务与配置快速失败、导入导出校验 |
| 汇报与沟通 | [COMMUNICATION.md](COMMUNICATION.md) | 消息意图判定、输出层级、术语与标识符、评审与指令口径 |
| 分支与 worktree 闭环 | [WORKTREE.md](WORKTREE.md) | 分支来源、单数落点、合并与清理、禁用路径 |
| 文档结构、编号与冗余 | [DOCUMENT_FORMAT.md](DOCUMENT_FORMAT.md) | 仓库内全部 Markdown 文档 |
| 文档归属、冲突裁决与状态治理 | [DOCUMENT_GOVERNANCE.md](DOCUMENT_GOVERNANCE.md) | 入口镜像、事实状态、裁决顺序 |
| 开发环境、命令与验证矩阵 | [DEVELOPMENT.md](DEVELOPMENT.md) | 本仓的命令、验证矩阵、提交粒度与目录结构 |

## 阅读顺序

改动前先读 [DOCUMENT_FORMAT](DOCUMENT_FORMAT.md) 与 [DOCUMENT_GOVERNANCE](DOCUMENT_GOVERNANCE.md)；
业务变更按 [SDD](SDD.md) 走；涉及开发环境与验证按 [DEVELOPMENT](DEVELOPMENT.md)，分支与
worktree 按 [WORKTREE](WORKTREE.md)。
