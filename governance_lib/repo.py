"""仓库事实读取：文件遍历、暂存区、新增行。

检查器只通过本模块接触 Git 与文件系统；测试可在非 Git 目录上运行，
此时暂存区信息回落为「给定文件的全量内容」。
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "venv", ".mypy_cache"}


@dataclass(frozen=True)
class Repo:
    root: Path

    def __post_init__(self) -> None:
        object.__setattr__(self, "root", Path(self.root).resolve())

    def is_git(self) -> bool:
        return (self.root / ".git").exists()

    def files(self) -> list[str]:
        """参与检查的文件集。

        Git 仓按 ignore 语义取文件：`git ls-files --cached --others --exclude-standard`
        同时纳入已跟踪与未跟踪但未被忽略的文件，`.gitignore` 命中的目录（如 `.e2e/`）
        不再进入检查；非 Git 目录回落全量遍历并跳过硬编码的构建产物目录。
        """
        if self.is_git():
            listed = self._try_git(
                "ls-files", "--cached", "--others", "--exclude-standard", "-z"
            )
            if listed is not None:
                collected: list[str] = []
                for name in listed.split("\0"):
                    if not name:
                        continue
                    if any(part in SKIP_DIRS for part in Path(name).parts):
                        continue
                    if not (self.root / name).is_file():
                        continue
                    collected.append(name)
                return sorted(set(collected))
        collected = []
        for path in self.root.rglob("*"):
            if not path.is_file():
                continue
            if any(part in SKIP_DIRS for part in path.relative_to(self.root).parts):
                continue
            collected.append(path.relative_to(self.root).as_posix())
        return sorted(collected)

    def markdown_files(self, excluded_prefixes: tuple[str, ...] = ()) -> list[str]:
        return [
            path
            for path in self.files()
            if path.lower().endswith(".md") and not path.startswith(excluded_prefixes)
        ]

    def read(self, relative: str) -> str | None:
        try:
            return (self.root / relative).read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            return None

    def staged_files(self) -> list[str]:
        if not self.is_git():
            return []
        output = self._git(
            "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"
        )
        return [name for name in output.split("\0") if name]

    def added_files(self) -> list[str]:
        """相对 HEAD 新加入索引的文件（暂存区新增，不含修改与重命名）。"""
        if not self.is_git():
            return []
        output = self._try_git("diff", "--cached", "--name-only", "--diff-filter=A", "-z")
        if output is None:
            return []
        return [name for name in output.split("\0") if name]

    def head_files(self) -> set[str] | None:
        """HEAD 树中的文件集；无提交（或非 Git）时返回 None。"""
        if not self.is_git():
            return None
        listed = self._try_git("ls-tree", "-r", "--name-only", "-z", "HEAD")
        if listed is None:
            return None
        return {name for name in listed.split("\0") if name}

    def git_hooks_dir(self) -> Path | None:
        """只读解析 Git 实际使用的 hooks 目录，不改写任何配置。"""
        if not self.is_git():
            return None
        output = self._try_git("rev-parse", "--git-path", "hooks")
        if output is None:
            return None
        path = Path(output.strip())
        return path if path.is_absolute() else self.root / path

    def files_not_in_head(self) -> list[str] | None:
        """工作区（含未跟踪）相对 HEAD 树新增的文件；无 HEAD 时返回 None。

        无提交的仓无法判定基线，调用方应跳过而不是把全部文件当新增。
        """
        head = self.head_files()
        if head is None:
            return None
        return [path for path in self.files() if path not in head]

    def added_lines(self, *, markdown_only: bool = False) -> dict[str, list[tuple[int, str]]]:
        """返回新增行；非 Git 仓回落为给定/全部文件的全量内容。"""
        if not self.is_git():
            additions: dict[str, list[tuple[int, str]]] = {}
            for relative in self.markdown_files():
                text = self.read(relative)
                if text is not None:
                    additions[relative] = list(enumerate(text.split("\n"), 1))
            return additions

        pathspec = ["--", "*.md", "*.MD", "*.Md", "*.mD"] if markdown_only else []
        diff = self._git(
            "diff", "--cached", "--no-color", "--unified=0", "--diff-filter=ACMR", *pathspec
        )
        additions = _parse_added_diff(diff)
        if markdown_only:
            additions = {
                path: lines
                for path, lines in additions.items()
                if path.lower().endswith(".md")
            }
        return additions

    def _git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        return result.stdout.decode("utf-8", "surrogateescape")

    def _try_git(self, *args: str) -> str | None:
        """执行 Git 子命令；Git 缺失或返回非零时返回 None，供调用方回落。"""
        try:
            result = subprocess.run(
                ["git", *args],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        except OSError:
            return None
        if result.returncode != 0:
            return None
        return result.stdout.decode("utf-8", "surrogateescape")


def _parse_added_diff(diff: str) -> dict[str, list[tuple[int, str]]]:
    additions: dict[str, list[tuple[int, str]]] = {}
    current: str | None = None
    new_line = 0
    for raw in diff.splitlines():
        if raw.startswith("+++ b/"):
            current = raw[len("+++ b/"):]
            additions.setdefault(current, [])
            continue
        if current is None:
            continue
        if raw.startswith("@@"):
            match = __import__("re").search(r"\+(\d+)(?:,(\d+))?", raw)
            if match:
                new_line = int(match.group(1))
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            additions[current].append((new_line, raw[1:]))
            new_line += 1
        elif not raw.startswith("-"):
            new_line += 1
    return additions
