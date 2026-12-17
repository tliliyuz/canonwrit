# WORKTREE — 分支与 worktree 闭环

| 适用范围 | 所有修改的分支来源、worktree 落点、合并与清理、禁用路径 |
| 不负责 | Git 远端授权边界与钩子实现；分别见入口硬约束与各仓 `.claude/hooks/` |

本文件是入口硬约束中「分支与 worktree」的细则。除只读操作外，所有修改都在独立分支
与独立 worktree 中完成，使集成分支始终可作为集成基线。

## 1. 分支与落点

- 集成分支由各仓在 `canonwrit.toml` 的 `branches_integration` 声明，默认 `dev`；
  所有修改（含功能、Bug 修复、文档与治理变更）从集成分支创建 `feat/<主题>`、
  `fix/<主题>` 或 `docs/<主题>` 分支，禁止直接在 `main` 或集成分支上实现。
- 直接在 `main` 或集成分支上实现仍须负责人针对当次操作显式授权；派单已授权任务范围内要求的本地提交、验收后合回集成分支与 worktree/分支清理，无须重复请示。派单方负责跟踪闭环；未委托执行者合回时，由派单方接手收尾。
- worktree 必须由 `git worktree add .claude/worktree/<主题> -b <分支> <集成分支>` 创建；
  复制目录或只切分支不建 worktree 均不满足闭环。
- worktree 目录只允许单数 `.claude/worktree/<主题>`。禁止用 `EnterWorktree` 工具
  创建 worktree：该工具的托管根硬编码为复数 `.claude/worktrees/`，传入自选路径会
  触发 permission-root relocation 确认。
- 复数 `.claude/worktrees/` 故意不加入 `.gitignore`：一旦出现，说明有工具绕过了
  本闭环，应停止在该目录继续工作，迁移到合规 worktree。
- 只读查询、运行检查脚本、查看 Git 状态等不产生提交的操作不创建 worktree。
- **规范先行**：涉及规范定稿或 ADR 裁决的变更，规范文档（含裁决、契约与受管文本）
  必须先在 `docs/<主题>` worktree 中定稿、验证并合入集成分支，然后才允许基于该规范
  创建实现 worktree；在实现 worktree 内起草的规范文档不随实现批次提交。实现期间的
  验收记录、批次进度等过程性文档随实现分支提交。

## 2. 合并与清理

- 完成后依次执行：验证 → 提交 → 切回集成分支合并 → `git worktree remove` +
  `git branch -d`；不长期停留在特性分支。
- 合并前检查工作区状态；存在未提交修改、分支状态异常或合并冲突时先解决，不得带着
  脏工作区集成。
- `main` 只接收从集成分支合并的稳定状态；集成分支合入 `main` 由负责人决定。

## 3. 失败与恢复

- 发现复数 `.claude/worktrees/`、复制目录或其他绕过产物时，先确认没有未提交改动，
  再在合规路径重建 worktree；不在绕过目录上继续提交。
- worktree 或分支清理失败时，先列出占用进程与未合并提交，解决后再删除；不得用强制
  删除掩盖未保存的改动。
