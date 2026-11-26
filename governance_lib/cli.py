"""`governance` 命令行实现。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .checks.commit_message import commit_msg
from .config import load_config
from .hooks import emit_pre_commit
from .repo import Repo
from .runner import staged_fast, verify


def main(argv: list[str] | None = None) -> int:
    return _run(sys.argv[1:] if argv is None else argv)


def _run(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="governance", description="统一开发治理体系的检查入口"
    )
    parser.add_argument("--repo", default=".", help="目标仓库根目录（默认当前目录）")
    sub = parser.add_subparsers(dest="command", required=True)

    check_parser = sub.add_parser("check", help="暂存区快速检查（tier 2）")
    check_parser.add_argument("--staged", action="store_true", help="检查暂存区（默认）")
    check_parser.add_argument("--fast", action="store_true", help="快速模式（默认）")

    sub.add_parser("verify", help="全量终验（tier 3）")

    msg_parser = sub.add_parser("commit-msg", help="提交信息检查（tier 1）")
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
        entry = Path(__file__).resolve().parents[2].as_posix()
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
        example = Path(__file__).resolve().parents[2] / "governance.toml.example"
        if not example.exists():
            print("找不到 governance.toml.example", file=sys.stderr)
            return 1
        target.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
        print(f"已写入 {target}")
    config = load_config(root)
    print(f"已识别技术包：{config.pack}；当前层定义 {len(config.layers)} 个")
    print("把 `governance hooks` 的输出加入 .pre-commit-config.yaml 即可启用三层钩子。")
    return 0