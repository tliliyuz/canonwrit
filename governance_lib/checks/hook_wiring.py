"""钩子接线检查：治理钩子的存在、入口统一、跨 shell 覆盖与本机安装状态。

- `.pre-commit-config.yaml`：三层治理钩子存在且入口统一为 `python -m governance_lib`。
- `.claude/settings.json`：注册了 guard 钩子时，matcher 必须同时覆盖 Bash 与 PowerShell，
  否则 Windows 上用另一种 shell 跑 git 可绕过门禁（规格：2026-11-27 治理完备性规格）。
- Git 实际 hooks 目录：仅在非 CI 且本机已安装治理钩子时校验三个阶段齐备与 POSIX 执行权限；
  无本机安装时跳过，不改写 hooks 目录或 Git 配置。
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from ..context import CheckContext
from ..hooks import MODULE_ENTRY

PRE_COMMIT_FILE = ".pre-commit-config.yaml"
SETTINGS_FILE = ".claude/settings.json"
GUARD_MARKER = "guard-git-write"

# 三个治理钩子的关键片段：id 与其 stages。
EXPECTED_HOOKS = (
    ("governance-commit-msg", "commit-msg"),
    ("governance-staged-fast", "pre-commit"),
    ("governance-verify", "pre-push"),
)

# 允许的入口形式：`python -m governance_lib ...`（ADR-0004）。
MODULE_ENTRY_RE = re.compile(r"entry:\s*python -m governance_lib\b")


def run(ctx: CheckContext, failures: list[str]) -> None:
    _check_pre_commit(ctx, failures)
    _check_settings(ctx, failures)
    _check_installed_git_hooks(ctx, failures)


def _check_pre_commit(ctx: CheckContext, failures: list[str]) -> None:
    path = ctx.repo.root / PRE_COMMIT_FILE
    if not path.exists():
        return  # 尚未接线：由 entrypoints/骨架提示，不在此报错
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        failures.append(f"{PRE_COMMIT_FILE} 无法读取")
        return

    for hook_id, stage in EXPECTED_HOOKS:
        pattern = re.compile(
            rf"- id:\s*{re.escape(hook_id)}\n(?:(?!      - id:).)*?stages:\s*\[{re.escape(stage)}\]",
            re.DOTALL,
        )
        match = pattern.search(text)
        if not match:
            failures.append(
                f"{PRE_COMMIT_FILE} 缺少治理钩子 {hook_id}（stages: [{stage}]）；"
                f"执行 canonwrit hooks 查看标准片段"
            )
            continue
        block = match.group(0)
        if not MODULE_ENTRY_RE.search(block):
            failures.append(
                f"{PRE_COMMIT_FILE} 的 {hook_id} 入口不是「{MODULE_ENTRY}」形式；"
                f"ADR-0004 要求统一模块入口，执行 canonwrit hooks 查看标准片段"
            )


def _check_settings(ctx: CheckContext, failures: list[str]) -> None:
    path = ctx.repo.root / SETTINGS_FILE
    if not path.exists():
        return  # 未配置 Claude 钩子：跳过
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        failures.append(f"{SETTINGS_FILE} 无法解析为 JSON")
        return
    matchers: list[str] = []
    entries = data.get("hooks", {}).get("PreToolUse", [])
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict):
            continue
        hooks = entry.get("hooks", [])
        commands = " ".join(
            str(hook.get("command", "")) for hook in hooks if isinstance(hook, dict)
        )
        if GUARD_MARKER in commands:
            matchers.append(str(entry.get("matcher", "")).lower())
    if not matchers:
        return  # 未注册 guard 钩子：由模板与文档提示
    joined = " ".join(matchers)
    shells = (("bash", "Bash"), ("powershell", "PowerShell"))
    for needle, label in shells:
        if needle not in joined:
            failures.append(
                f"{SETTINGS_FILE} 的 guard 钩子 matcher 未覆盖 {label}；"
                f"Windows 上用未覆盖的 shell 运行 git 会绕过门禁，"
                f"请为新 shell 增加同一条 guard 钩子"
            )


def _check_installed_git_hooks(ctx: CheckContext, failures: list[str]) -> None:
    """只在本机钩子已启用时检查安装，不把 CI 或新克隆当作缺陷。"""
    if _running_in_ci():
        return
    state = _local_git_hooks_state(ctx)
    if state is None:
        return
    installed, local_failures = state
    if not installed:
        return  # 普通 verify 兼容新克隆；adopt 会单独报告未安装
    failures.extend(local_failures)


def local_git_hooks_report(ctx: CheckContext) -> str:
    """adopt 的显式接入状态报告；零安装也要说明未生效和验证步骤。"""
    if _running_in_ci():
        return "CI 环境跳过本机 Git 钩子安装验收。"
    state = _local_git_hooks_state(ctx)
    if state is None:
        return "无法定位本机 Git hooks 目录，未确认钩子安装状态。"
    installed, failures = state
    if not installed:
        return (
            "本机治理 Git 钩子未安装，接入尚未确认生效；执行 "
            "`pre-commit install --hook-type pre-commit --hook-type commit-msg "
            "--hook-type pre-push`，随后运行 `canonwrit verify` 验证安装。"
        )
    if failures:
        return "本机治理 Git 钩子安装未通过：" + "；".join(failures)
    return "本机治理 Git 钩子的 pre-commit、commit-msg、pre-push 三阶段均已安装。"


def _local_git_hooks_state(
    ctx: CheckContext,
) -> tuple[bool, list[str]] | None:
    if not (ctx.repo.root / PRE_COMMIT_FILE).is_file():
        return None
    hooks_dir = ctx.repo.git_hooks_dir()
    if hooks_dir is None:
        return None

    required_hooks = tuple(stage for _, stage in EXPECTED_HOOKS)
    installed = [
        name for name in required_hooks if _is_pre_commit_hook(hooks_dir / name)
    ]
    if not installed:
        return False, []  # 新克隆中的空 hooks 目录不阻断普通 verify

    failures: list[str] = []
    for hook_name in required_hooks:
        path = hooks_dir / hook_name
        if not _is_pre_commit_hook(path):
            failures.append(
                f"本机 Git 钩子未完整安装：缺少 {hook_name}；"
                "执行 pre-commit install --hook-type pre-commit "
                "--hook-type commit-msg --hook-type pre-push"
            )
        elif os.name != "nt" and not os.access(path, os.X_OK):
            failures.append(f"本机 Git 钩子 {path} 没有执行权限")
    return True, failures


def _is_pre_commit_hook(path: Path) -> bool:
    """只把 pre-commit 生成的入口视为本检查管理的本机安装。"""
    if not path.is_file():
        return False
    try:
        return "File generated by pre-commit" in path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return False


def _running_in_ci() -> bool:
    markers = (
        "CI",
        "GITHUB_ACTIONS",
        "GITLAB_CI",
        "TF_BUILD",
        "BUILDKITE",
        "CIRCLECI",
        "TRAVIS",
        "JENKINS_URL",
        "TEAMCITY_VERSION",
        "APPVEYOR",
    )
    return any(
        os.environ.get(name, "").strip().lower() not in {"", "0", "false", "no"}
        for name in markers
    )
