"""提交信息检查：拒绝任何 Co-Authored-By 署名行（tier 1）。"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SIGNATURE_RE = re.compile(r"^co-authored-by:", re.IGNORECASE | re.MULTILINE)


def commit_msg(path: Path, *, quiet: bool = False) -> int:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        print(f"无法读取提交信息：{exc}", file=sys.stderr)
        return 1
    if SIGNATURE_RE.search(text):
        if not quiet:
            print(
                "提交信息含 Co-Authored-By 署名（不区分署名工具），被禁止；请移除署名后重试。",
                file=sys.stderr,
            )
        return 1
    return 0