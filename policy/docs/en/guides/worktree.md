# WORKTREE — Branch and worktree loop

> English translation of the authoritative Chinese document `docs/guides/worktree.md` maintained by the governance platform. If the translation and the Chinese original differ, the Chinese original governs.

| Scope | The branch origin, worktree target, merge and cleanup, and forbidden paths of every change |
| Out of scope | The Git remote authorization boundary and hook implementation; see the entry hard constraints and each repository's `.claude/hooks/` respectively |

This document is the detail behind the "branch and worktree" hard constraint in the entry. Except for read-only operations, every change is completed on a dedicated branch and in a dedicated worktree, so the integration branch can always serve as the integration baseline.

## 1. Branches and target

- The integration branch is declared per repository as `branches_integration` in `canonwrit.toml`, defaulting to `dev`; every change (features, bug fixes, documentation, and governance changes) creates a `feat/<topic>`, `fix/<topic>`, or `docs/<topic>` branch from the integration branch; implementing directly on `main` or the integration branch is forbidden.
- Implementing directly on `main` or the integration branch still requires the owner's explicit authorization for that operation. A task dispatch authorizes the local commits, acceptance merge back to the integration branch, and worktree/branch cleanup that the task requests; do not ask again for those steps. The dispatcher tracks closure and takes over cleanup when the worker was not assigned to merge.
- A worktree must be created with `git worktree add .claude/worktree/<topic> -b <branch> <integration-branch>`; copying a directory or only switching branches without creating a worktree does not satisfy the loop.
- The worktree directory is only allowed at the singular `.claude/worktree/<topic>`. Do not use the `EnterWorktree` tool to create a worktree: that tool's managed root is hardcoded to the plural `.claude/worktrees/`, and passing a custom path triggers a permission-root relocation confirmation.
- The plural `.claude/worktrees/` is deliberately not added to `.gitignore`: once it appears, it means some tool bypassed this loop, and you should stop working in that directory and migrate to a compliant worktree.
- Read-only queries, running check scripts, viewing Git status, and other operations that produce no commit do not create a worktree.
- **Specification first**: for changes that settle a specification or an ADR ruling, the specification documents (including rulings, contracts, and managed texts) must first be finalized, verified, and merged into the integration branch from a `docs/<topic>` worktree; only then may an implementation worktree be created based on that specification. Specification documents drafted inside an implementation worktree are not committed with the implementation batch. Process documents during implementation, such as acceptance records and batch progress, are committed on the implementation branch.

## 2. Merge and cleanup

- After finishing, run in order: verify → commit → switch back to the integration branch to merge → `git worktree remove` + `git branch -d`; do not stay on the feature branch for long.
- Check the working-tree state before merging; when there are uncommitted changes, an abnormal branch state, or merge conflicts, resolve them first and do not integrate with a dirty working tree.
- `main` receives only the stable state merged from the integration branch; merging the integration branch into `main` is decided by the owner.

## 3. Failure and recovery

- When you find a plural `.claude/worktrees/`, a copied directory, or another bypass artifact, first confirm there are no uncommitted changes, then rebuild the worktree at the compliant path; do not keep committing in the bypassed directory.
- When worktree or branch cleanup fails, first list the occupying processes and unmerged commits, resolve them, and then delete; do not use force deletion to cover up unsaved changes.
