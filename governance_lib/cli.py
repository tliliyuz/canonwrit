"""`canonwrit` 命令行实现（阶段二期间 `governance` 别名仍可用）。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .adopt import adopt_repo
from .checks.commit_message import commit_msg
from .config import load_config
from .hooks import emit_pre_commit
from .pack import init_repo, sync_repo
from .repo import Repo
from .runner import staged_fast, verify


def main(argv: list[str] | None = None) -> int:
    return _run(sys.argv[1:] if argv is None else argv)


def _repo_option(parser: argparse.ArgumentParser) -> None:
    """子命令内也接受 `--repo`，与全局写法等价。"""
    parser.add_argument(
        "--repo", default=argparse.SUPPRESS, help="目标仓库根目录（默认当前目录）"
    )


def _run(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="canonwrit", description="统一开发治理体系的检查入口"
    )
    parser.add_argument("--repo", default=".", help="目标仓库根目录（默认当前目录）")
    sub = parser.add_subparsers(dest="command", required=True)

    check_parser = sub.add_parser("check", help="暂存区快速检查（tier 2）")
    check_parser.add_argument("--staged", action="store_true", help="检查暂存区（默认）")
    check_parser.add_argument("--fast", action="store_true", help="快速模式（默认）")
    _repo_option(check_parser)

    verify_parser = sub.add_parser("verify", help="全量终验（tier 3）")
    _repo_option(verify_parser)

    msg_parser = sub.add_parser("commit-msg", help="提交信息检查（tier 1）")
    msg_parser.add_argument("file", help="提交信息文件路径")
    _repo_option(msg_parser)

    hooks_parser = sub.add_parser("hooks", help="输出三层 pre-commit 配置")
    _repo_option(hooks_parser)

    init_parser = sub.add_parser(
        "init", help="初始化目标仓：治理骨架 + 配置初稿 + 受管内容"
    )
    _repo_option(init_parser)

    sync_parser = sub.add_parser("sync", help="同步平台契约文档与入口受管块")
    _repo_option(sync_parser)

    adopt_parser = sub.add_parser("adopt", help="存量仓一次性接入：init + 钩子合并 + 入口重建")
    _repo_option(adopt_parser)

    args = parser.parse_args(argv)
    root = Path(getattr(args, "repo", ".")).resolve()

    if args.command == "check":
        return staged_fast(Repo(root))
    if args.command == "verify":
        return verify(Repo(root))
    if args.command == "commit-msg":
        return commit_msg(Path(args.file))
    if args.command == "hooks":
        print(emit_pre_commit())
        return 0
    if args.command == "init":
        return _init(root)
    if args.command == "sync":
        return _sync(root)
    if args.command == "adopt":
        return _adopt(root)
    return 2


def _init(root: Path) -> int:
    try:
        actions = init_repo(root)
    except OSError as exc:
        print(f"初始化失败：{exc}", file=sys.stderr)
        return 1
    print("\n".join(actions) if actions else "已是最新，无需改动")
    config = load_config(root)
    print(f"已识别技术包：{config.pack}；当前层定义 {len(config.layers)} 个")
    print(
        "下一步：安装 git 钩子——`pre-commit install` 与 "
        "`pre-commit install --hook-type commit-msg --hook-type pre-push`；"
        "配置片段可随时用 `canonwrit hooks` 查看。"
    )
    return 0


def _sync(root: Path) -> int:
    try:
        actions = sync_repo(root)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print(f"同步失败：{exc}", file=sys.stderr)
        return 1
    diff = [action for action in actions if action.startswith("相对上次 sync：")]
    rest = [action for action in actions if not action.startswith("相对上次 sync：")]
    if rest:
        print("\n".join(rest))
    elif not diff:
        print("已是最新，无需改动")
    if diff:
        print("—— 逐仓差异（供汇报；语义说明按对应 ADR 补述）——")
        print("\n".join(line.removeprefix("相对上次 sync：") for line in diff))
        print(
            "提示：新增或更新的受管文档须纳入后续相关任务的必读清单；"
            "平台通用行与本仓登记行同等权威，不因措辞跨仓通用而降权。"
        )
    return 0


def _adopt(root: Path) -> int:
    try:
        actions = adopt_repo(root)
    except (OSError, ValueError) as exc:
        print(f"接入失败：{exc}", file=sys.stderr)
        return 1
    print("\n".join(actions) if actions else "已是最新，无需改动")
    candidates_file = root / ".governance-adopt-candidates.txt"
    if candidates_file.exists():
        print(candidates_file.read_text(encoding="utf-8"))
        print("以上为需要负责人裁决的候选；本文件不入库。")
    code = verify(Repo(root))
    print("提示：语义项未裁决前 verify 可能失败，属预期；按候选清单逐项处理。")
    return 0
