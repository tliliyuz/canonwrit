"""`.env.example` 与 `docs/tech/ENVIRONMENT.md` 键集双向一致检查。

两侧都不存在时视为该仓没有环境变量面，跳过而不判失败；只存在一侧说明
部署侧或事实侧缺失，判失败。
"""

from __future__ import annotations

import re

from ..context import CheckContext

ENV_KEY_RE = re.compile(r"^(?:# ?)?([A-Z][A-Z0-9_]*)=")
DOC_KEY_RE = re.compile(r"^\|\s*`([A-Z][A-Z0-9_]*)`\s*\|")


def run(ctx: CheckContext, failures: list[str]) -> None:
    env_path = ctx.repo.root / ctx.config.env_example
    doc_path = ctx.repo.root / ctx.config.environment_doc
    if not env_path.exists() and not doc_path.exists():
        return
    if not env_path.exists():
        failures.append(f"{ctx.config.env_example} 不存在")
        return
    if not doc_path.exists():
        failures.append(f"{ctx.config.environment_doc} 不存在")
        return

    env_keys = _read_keys(env_path, ENV_KEY_RE, ctx.config.env_example, failures)
    doc_keys = _read_keys(doc_path, DOC_KEY_RE, ctx.config.environment_doc, failures)
    if not env_keys or not doc_keys:
        failures.append(
            f"键集为空（{ctx.config.env_example} {len(env_keys)} 键、"
            f"{ctx.config.environment_doc} {len(doc_keys)} 键）；两侧都应为空时说明解析规则已与文档脱节"
        )
        return

    for key in sorted(env_keys - doc_keys):
        failures.append(f"{ctx.config.env_example} 的 {key} 未出现在 {ctx.config.environment_doc} 的键清单中")
    for key in sorted(doc_keys - env_keys):
        failures.append(f"{ctx.config.environment_doc} 的 {key} 未出现在 {ctx.config.env_example} 中")


def _read_keys(path, pattern, label, failures) -> set[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        failures.append(f"{label} 无法读取：{exc}")
        return set()
    keys: set[str] = set()
    for raw_line in text.split("\n"):
        match = pattern.match(raw_line.rstrip("\r"))
        if match:
            keys.add(match.group(1))
    return keys