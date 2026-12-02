"""环境变量键集的入库一致与本地落盘检查。

三层约束：
- `.env.example`（键清单）与 `docs/tech/ENVIRONMENT.md`（读取方事实）双向一致；
- 本机 `.env` 存在时，其键集须覆盖 `.env.example` 声明的全部键，值可为空但键行
  必须存在；`.env` 不存在（新克隆或 CI）时跳过本地侧。
- `.env.example` 与 `ENVIRONMENT.md` 都不存在时视为该仓没有环境变量面，跳过；
  骨架已建但未登记键且 `.env.example` 不存在时同样跳过。
"""

from __future__ import annotations

import re
from pathlib import Path

from ..context import CheckContext

ENV_KEY_RE = re.compile(r"^(?:# ?)?([A-Z][A-Z0-9_]*)=")
DOC_KEY_RE = re.compile(r"^\|\s*`([A-Z][A-Z0-9_]*)`\s*\|")


def run(ctx: CheckContext, failures: list[str]) -> None:
    env_path = ctx.repo.root / ctx.config.env_example
    doc_path = ctx.repo.root / ctx.config.environment_doc
    if not env_path.exists() and not doc_path.exists():
        return
    if not doc_path.exists():
        failures.append(f"{ctx.config.environment_doc} 不存在")
        return

    doc_keys = _read_keys(doc_path, DOC_KEY_RE, ctx.config.environment_doc, failures)
    if not env_path.exists():
        if not doc_keys:
            return
        failures.append(f"{ctx.config.env_example} 不存在")
        return

    env_keys = _read_keys(env_path, ENV_KEY_RE, ctx.config.env_example, failures)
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

    _check_local(
        ctx.config.env_local,
        ctx.repo.root / ctx.config.env_local,
        ctx.config.env_example,
        env_keys,
        failures,
    )


def _check_local(
    label: str, path: Path, declared_in: str, declared: set[str], failures: list[str]
) -> None:
    if not path.exists():
        return
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        failures.append(f"{label} 无法读取：{exc}")
        return
    local_keys = _keys_from_text(text, ENV_KEY_RE)
    for key in sorted(declared - local_keys):
        failures.append(
            f"本机 {label} 缺少 {declared_in} 声明的键 {key}（值可为空，但键行必须存在）"
        )


def _read_keys(path: Path, pattern: re.Pattern[str], label: str, failures: list[str]) -> set[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        failures.append(f"{label} 无法读取：{exc}")
        return set()
    return _keys_from_text(text, pattern)


def _keys_from_text(text: str, pattern: re.Pattern[str]) -> set[str]:
    keys: set[str] = set()
    for raw_line in text.split("\n"):
        match = pattern.match(raw_line.rstrip("\r"))
        if match:
            keys.add(match.group(1))
    return keys