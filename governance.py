#!/usr/bin/env python3
"""governance-platform 命令行入口。

子命令：
- check    tier 2：暂存区快速检查（pre-commit）
- verify   tier 3：全量终验（pre-push / CI）
- commit-msg tier 1：提交信息检查（commit-msg）
- hooks    输出三层 pre-commit 配置
- init     在目标仓初始化 governance.toml
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from governance_lib.checks.commit_message import commit_msg
from governance_lib.config import load_config
from governance_lib.hooks import emit_pre_commit
from governance_lib.repo import Repo
from governance_lib.runner import staged_fast, verify


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="governance.py", description=__doc__)
    parser.add_argument("--repo", default=".", help="目标仓库根目录（默认当前目录）")
    sub = parser.add_subparsers(dest="command", required=True)

    check_parser = sub.add_parser("check", help="暂存区快速检查")
    check_parser.add_argument("--staged", action="store_true", help="检查暂存区（默认）")
    check_parser.add_argument("--fast", action="store_true", help="快速模式（默认）")

    sub.add_parser("verify", help="全量终验")

    msg_parser = sub.add_parser("commit-msg", help="提交信息检查")
    msg_parser.add_argument("file", help="提交信息文件路径")

    sub.add_parser("hooks", help="输出三层 pre-commit 配置")
    sub.add_parser("init", help="在目标仓初始化 governance.toml")

    args = parser.parse_args(argv)
    root = Path(args.repo).resolve()

    if args.command == "check":
        return staged_fast(Repo(root))
    if args.command == "verify":
        return verify(Repo(root))
    if args.command == "commit-msg":
        return commit_msg(Path(args.file))
    if args.command == "hooks":
        entry = Path(__file__).resolve().as_posix()
        print(emit_pre_commit(entry))
        return 0
    if args.command == "init":
        return _init(root)
    return 2


def _init(root: Path) -> int:
    target = root / "governance.toml"
    if target.exists():
        print(f"{target} 已存在，跳过")
    else:
        example = Path(__file__).resolve().parent / "governance.toml.example"
        if not example.exists():
            print("找不到 governance.toml.example", file=sys.stderr)
            return 1
        target.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
        print(f"已写入 {target}")
    config = load_config(root)
    print(f"已识别技术包：{config.pack}；当前层定义 {len(config.layers)} 个")
    print("把 `governance.py hooks` 的输出加入 .pre-commit-config.yaml 即可启用三层钩子。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))