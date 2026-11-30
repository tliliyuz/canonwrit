"""检查执行器：单进程串行执行全部治理检查。"""

from __future__ import annotations

import sys
from pathlib import Path

from .checks import CHECK_REGISTRY
from .checks.commit_message import commit_msg  # noqa: F401  对外导出
from .config import Config, load_config
from .context import CheckContext
from .repo import Repo


def staged_fast(
    repo: Repo,
    *,
    staged: list[str] | None = None,
    config: Config | None = None,
    quiet: bool = False,
) -> int:
    """tier 2：只检查暂存区涉及的文件与轻量全仓不变量。"""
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
        config = load_config(repo.root)
    from .pack import activate_platform_root

    activate_platform_root(repo.root)
    context = CheckContext(repo=repo, config=config, staged=staged)
    total = 0
    for check in CHECK_REGISTRY:
        if check.name in config.disabled_checks:
            continue
        failures: list[str] = []
        check.run(context, failures)
        if failures:
            total += len(failures)
            if not quiet:
                for message in failures:
                    print(f"[{check.name}] {message}", file=sys.stderr)
    if total:
        if not quiet:
            print(f"{label}失败：{total} 项", file=sys.stderr)
        return 1
    if not quiet:
        print(f"{label}通过")
    return 0