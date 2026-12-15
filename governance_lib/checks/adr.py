"""ADR 治理检查：索引边界、状态、编号唯一、链接与未决措辞。"""

from __future__ import annotations

import re

from ..context import CheckContext

LINK_RE = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
TITLE_RE = re.compile(r"^# ADR-(\d{4})(?!\d)")
STATUS_RE = re.compile(r"^\|\s*状态\s*\|\s*(\S+)\s*\|")
VALID_STATUS = {"proposed", "accepted", "superseded", "deprecated"}
PENDING_WORDING_RE = re.compile(r"拟部分替代|待负责人裁决为 accepted")


def run(ctx: CheckContext, failures: list[str]) -> None:
    decisions_dir = ctx.config.decisions_dir
    decisions = ctx.repo.root / decisions_dir
    index = decisions / "README.md"
    if not index.exists():
        failures.append(f"{decisions_dir}/README.md 不存在")
        return

    # ADR 名称由各仓决定；决策目录中除固定索引外的 Markdown 文件都参与校验。
    adr_files = sorted(
        path
        for path in decisions.iterdir()
        if path.is_file()
        and path.suffix.lower() == ".md"
        and path.name.lower() != "readme.md"
    )
    if not adr_files:
        failures.append(f"{decisions_dir}/ 下没有任何 ADR")

    by_number: dict[str, list[str]] = {}
    for path in adr_files:
        text = path.read_text(encoding="utf-8")
        first_h1 = next((line for line in text.splitlines() if line.startswith("# ")), "")
        number = TITLE_RE.match(first_h1)
        if number:
            by_number.setdefault(number.group(1), []).append(path.name)
        else:
            failures.append(f"{path.name} 缺少 # ADR-NNNN 标题")
    for number, names in sorted(by_number.items()):
        if len(names) > 1:
            failures.append(
                f"ADR 编号 {number} 被 {len(names)} 份文件重复使用：{'、'.join(sorted(names))}"
            )

    for path in adr_files:
        text = path.read_text(encoding="utf-8")
        statuses = [line for line in text.split("\n") if STATUS_RE.match(line)]
        if len(statuses) != 1:
            failures.append(f"{path.name} 应有且仅有一个「状态」元数据行，实际 {len(statuses)} 行")
            continue
        status = STATUS_RE.match(statuses[0]).group(1)
        if status not in VALID_STATUS:
            failures.append(
                f"{path.name} 状态 {status} 不合法；只允许 {'/'.join(sorted(VALID_STATUS))}"
            )
        if PENDING_WORDING_RE.search(text):
            failures.append(f"{path.name} 残留未决措辞（拟部分替代/待裁决）")

    index_text = index.read_text(encoding="utf-8")
    linked: set[str] = set()
    for match in LINK_RE.finditer(index_text):
        target = match.group(1)
        if target.startswith(("http://", "https://", "mailto:", "/", "#")):
            continue
        resolved = (index.parent / target).resolve()
        if not resolved.exists():
            failures.append(f"{decisions_dir}/README.md 引用了不存在的文件 {target}")
        elif resolved.parent == decisions.resolve():
            linked.add(resolved.name)

    names = {path.name for path in adr_files}
    for missing in sorted(names - linked):
        failures.append(f"{missing} 未出现在 {decisions_dir}/README.md 的任何索引中")
    for stale in sorted(linked - names):
        failures.append(f"{decisions_dir}/README.md 索引了不存在的 {stale}")
