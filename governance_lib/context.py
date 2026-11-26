"""检查上下文与检查项定义（避免 checks 包内循环导入）。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .config import Config
from .repo import Repo


@dataclass(frozen=True)
class CheckContext:
    repo: Repo
    config: Config
    staged: list[str] | None = None  # None = 全量扫描

    @property
    def staged_mode(self) -> bool:
        return self.staged is not None


@dataclass(frozen=True)
class Check:
    name: str
    run: Callable[[CheckContext, list[str]], None]


def is_excluded(relative: str, prefixes: tuple[str, ...]) -> bool:
    return relative.startswith(prefixes)