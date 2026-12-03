"""时间与时区规范：声明业务时区，禁止无时区构造与按进程时区解析时间。

规则分两条轴：存储与接口使用 UTC 绝对时刻（由 L0 文本约束与各仓接口测试覆盖）；
本检查只裁决源码里能机械识别的写法——无时区构造、按进程时区解析裸时间串、
截取 ISO 字符串的时钟位。业务时区在 `canonwrit.toml` 的 `[time]` 声明（旧名
`governance.toml` 兼容），未声明
时检查整体跳过，避免阻断尚未迁移的仓库。
"""

from __future__ import annotations

import fnmatch
import re

from ..context import CheckContext

SOURCE_GLOBS = ("*.py", "*.ts", "*.tsx", "*.js", "*.jsx")

DEFAULT_FORBID: tuple[tuple[str, tuple[str, ...], str], ...] = (
    (
        r"\bdatetime\.utcnow\s*\(",
        ("*.py",),
        "datetime.utcnow() 返回 naive 时间；改用 datetime.now(UTC)",
    ),
    (
        r"\bdatetime\.now\s*\(\s*\)",
        ("*.py",),
        "datetime.now() 不带时区；改用 datetime.now(UTC) 或显式时区",
    ),
    (
        r"\bdatetime\.today\s*\(\s*\)",
        ("*.py",),
        "datetime.today() 依赖进程时区；改用 datetime.now(UTC)",
    ),
    (
        r"\bdate\.today\s*\(\s*\)",
        ("*.py",),
        "date.today() 依赖进程时区；日界必须显式时区",
    ),
    (
        r"\bnew\s+Date\s*\(\s*[\w$\[\].]+\s*\.replace\s*\(",
        ("*.ts", "*.tsx", "*.js", "*.jsx"),
        "禁止按进程时区解析裸时间字符串；先按显式时区转成 ISO UTC",
    ),
    (
        r"\.slice\s*\(\s*11\s*,\s*19\s*\)",
        ("*.ts", "*.tsx", "*.js", "*.jsx"),
        "禁止截取 ISO 串的时钟位；展示必须经显式 timeZone 的格式化函数",
    ),
    (
        r"\.replace\s*\(\s*['\"]T['\"]\s*,\s*['\"] ['\"]\s*\)",
        ("*.ts", "*.tsx", "*.js", "*.jsx"),
        "禁止把 ISO 串替换成空格后直接展示；展示必须经显式 timeZone 的格式化函数",
    ),
)

DEFAULT_ALLOW_PATHS = (
    "tests/",
    "test/",
    "conftest.py",
    "*.test.ts",
    "*.test.tsx",
    "*.test.js",
    "*.test.jsx",
    "*.spec.ts",
    "*.spec.tsx",
    "*.spec.js",
    "*.spec.jsx",
)

TIMEZONE_RE = re.compile(
    r"^(?:[A-Za-z][A-Za-z0-9_+\-]*/[A-Za-z0-9_+\-]+|[+-]\d{2}:\d{2}|UTC)$"
)


def run(ctx: CheckContext, failures: list[str]) -> None:
    timezone = ctx.config.business_timezone.strip()
    if not timezone:
        return
    if not TIMEZONE_RE.fullmatch(timezone):
        failures.append(
            f"[time] business_timezone 非法：{timezone!r}；"
            "必须是 IANA 名（如 Asia/Shanghai）或 ±HH:MM"
        )
        return

    files = ctx.staged if ctx.staged is not None else ctx.repo.files()
    allow_paths = DEFAULT_ALLOW_PATHS + ctx.config.time_allow_paths
    rules = DEFAULT_FORBID + ctx.config.time_forbid
    for relative in files:
        if not _is_source(relative):
            continue
        if relative.startswith(ctx.config.excluded_prefixes):
            continue
        if _is_allowed(relative, allow_paths):
            continue
        text = ctx.repo.read(relative)
        if text is None:
            continue
        for line_number, line in enumerate(text.splitlines(), 1):
            for pattern, globs, message in rules:
                if not _matches(relative, globs):
                    continue
                if re.search(pattern, line):
                    failures.append(f"{relative}:{line_number} {message}")


def _is_source(relative: str) -> bool:
    return _matches(relative, SOURCE_GLOBS)


def _matches(relative: str, globs: tuple[str, ...]) -> bool:
    return any(fnmatch.fnmatch(relative, glob) for glob in globs)


def _is_allowed(relative: str, patterns: tuple[str, ...]) -> bool:
    name = relative.rsplit("/", 1)[-1]
    for pattern in patterns:
        if pattern.endswith("/"):
            if relative.startswith(pattern) or f"/{pattern}" in relative:
                return True
        elif fnmatch.fnmatch(relative, pattern) or fnmatch.fnmatch(name, pattern):
            return True
    return False
