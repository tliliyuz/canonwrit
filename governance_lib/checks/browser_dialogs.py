"""原生弹窗扫描：业务代码不得用 window.alert/confirm/prompt 承载反馈与确认。

依据 FRONTEND_INTERACTION §2（禁止用原生弹窗承载业务确认、反馈与表单输入）与 §12
（最小浏览器验收场景的扫描项）。检查只匹配可机械识别的调用形态：显式全局限定
（window/globalThis/self/top/parent）与裸调用；排除测试、构建与 vendor 目录、配置里的
`excluded_prefixes`，并跳过字符串字面量内的偶发命中，避免把文案或断言当成调用。

误报兜底是行内的 `canonwrit-allow-dialog` 豁免标记，理由须记入本仓权威文档——检查器
不裁决产品语义，也不替负责人判断某处弹窗是否可接受。
"""

from __future__ import annotations

import fnmatch
import re

from ..context import CheckContext

SOURCE_GLOBS = ("*.ts", "*.tsx", "*.js", "*.jsx", "*.mjs", "*.cjs", "*.vue", "*.svelte")

DEFAULT_ALLOW_PATHS = (
    "tests/",
    "test/",
    "__tests__/",
    "e2e/",
    "spec/",
    "*.test.ts",
    "*.test.tsx",
    "*.test.js",
    "*.test.jsx",
    "*.spec.ts",
    "*.spec.tsx",
    "*.spec.js",
    "*.spec.jsx",
    "*.stories.ts",
    "*.stories.tsx",
    "dist/",
    "build/",
    "coverage/",
    "vendor/",
    ".next/",
)

ALLOW_MARKER = "canonwrit-allow-dialog"

# 匹配 alert/confirm/prompt 调用：可选全局限定符，前置不得是标识符或成员访问点，
# 因此 `this.alert(`、`toast.confirm(`、`myPrompt(` 不会命中。
DIALOG_CALL_RE = re.compile(
    r"(?<![\w.$])(?:(?:window|globalThis|self|top|parent)\s*\.\s*)?"
    r"(?:alert|confirm|prompt)\s*\("
)


def run(ctx: CheckContext, failures: list[str]) -> None:
    files = ctx.staged if ctx.staged is not None else ctx.repo.files()
    for relative in files:
        if not _matches(relative, SOURCE_GLOBS):
            continue
        if relative.startswith(ctx.config.excluded_prefixes):
            continue
        if _is_allowed(relative, DEFAULT_ALLOW_PATHS):
            continue
        text = ctx.repo.read(relative)
        if text is None:
            continue
        for line_number, line in enumerate(text.splitlines(), 1):
            if ALLOW_MARKER in line:
                continue
            for match in DIALOG_CALL_RE.finditer(line):
                if _in_string(line, match.start()):
                    continue
                token = match.group(0).strip()
                failures.append(
                    f"{relative}:{line_number} 业务代码调用原生弹窗 {token}；"
                    "按 FRONTEND_INTERACTION §2 改用页面内反馈与确认组件"
                    f"（确需保留须在同行标注 {ALLOW_MARKER} 并在本仓权威文档记录理由）"
                )


def _matches(relative: str, globs: tuple[str, ...]) -> bool:
    return any(fnmatch.fnmatch(relative, glob) for glob in globs)


def _is_allowed(relative: str, patterns: tuple[str, ...]) -> bool:
    for pattern in patterns:
        if pattern.endswith("/"):
            if relative.startswith(pattern) or f"/{pattern}" in relative:
                return True
        elif fnmatch.fnmatch(relative, pattern):
            return True
    return False


def _in_string(line: str, index: int) -> bool:
    """粗略判断 index 前是否已进入未闭合的引号字符串，跳过文案里的偶发命中。"""
    quotes = 0
    escaped = False
    for char in line[:index]:
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
        elif char in ("'", '"', "`"):
            quotes += 1
    return quotes % 2 == 1
