"""检查执行器：单进程串行执行全部治理检查。"""

from __future__ import annotations

import sys
from pathlib import Path

from .checks import CHECK_REGISTRY
from .checks.commit_message import commit_msg  # noqa: F401  对外导出
from .config import Config, load_config
from .context import CheckContext
from .repo import Repo

# tier 2 降级为警告的检查：它们比对「已安装受管内容相对平台版本」的漂移与完备性，
# 收敛手段是 canonwrit sync，而不属于本次暂存变更；pre-commit 只告警不阻塞，
# 全量保证由 tier 3 承担（ADR-0001 修订）。仓库自身违规仍在 tier 2 阻塞。
TIER2_DRIFT_WARNING_CHECKS = frozenset({"contract_pack", "manifest_complete"})


def staged_fast(
    repo: Repo,
    *,
    staged: list[str] | None = None,
    config: Config | None = None,
    quiet: bool = False,
) -> int:
    """tier 2：只检查暂存区涉及的文件与轻量全仓不变量；平台受管漂移只告警。"""
    if staged is None:
        staged = repo.staged_files()
    return _execute(repo, config, staged, quiet, label="暂存区快速检查")


def verify(
    repo: Repo, *, config: Config | None = None, quiet: bool = False
) -> int:
    """tier 3：全量终验，供 pre-push 与 CI 使用。"""
    return _execute(repo, config, None, quiet, label="批量终验")


def _execute(
    repo: Repo,
    config: Config | None,
    staged: list[str] | None,
    quiet: bool,
    *,
    label: str,
) -> int:
    if config is None:
        try:
            config = load_config(repo.root)
        except (OSError, ValueError) as exc:
            if not quiet:
                print(f"配置无法解析：{exc}", file=sys.stderr)
            return 1
    from .pack import activate_platform_root

    activate_platform_root(repo.root)
    context = CheckContext(repo=repo, config=config, staged=staged)
    blocking = 0
    drift = 0
    tier2 = staged is not None
    for check in CHECK_REGISTRY:
        if check.name in config.disabled_checks:
            continue
        failures: list[str] = []
        check.run(context, failures)
        if not failures:
            continue
        if tier2 and check.name in TIER2_DRIFT_WARNING_CHECKS:
            drift += len(failures)
            if not quiet:
                for message in failures:
                    print(f"[警告][{check.name}] {message}", file=sys.stderr)
            continue
        blocking += len(failures)
        if not quiet:
            for message in failures:
                print(f"[{check.name}] {message}", file=sys.stderr)
    if blocking:
        if not quiet:
            print(f"{label}失败：{blocking} 项", file=sys.stderr)
        return 1
    if not quiet:
        if drift:
            print(
                f"{label}通过（{drift} 项平台受管漂移降级为警告；"
                "运行 canonwrit sync 收敛）"
            )
        else:
            print(f"{label}通过")
    return 0