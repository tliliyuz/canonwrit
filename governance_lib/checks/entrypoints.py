"""根级治理镜像检查：AGENTS.md 与 CLAUDE.md 必须逐字节一致。"""

from __future__ import annotations

from ..context import CheckContext

ENTRYPOINTS = ("AGENTS.md", "CLAUDE.md")


def run(ctx: CheckContext, failures: list[str]) -> None:
    root = ctx.repo.root
    for name in ENTRYPOINTS:
        if not (root / name).exists():
            failures.append(f"{name} 不存在")
    agents = root / "AGENTS.md"
    claude = root / "CLAUDE.md"
    if agents.exists() and claude.exists() and agents.read_bytes() != claude.read_bytes():
        failures.append("AGENTS.md 与 CLAUDE.md 必须逐字节一致")