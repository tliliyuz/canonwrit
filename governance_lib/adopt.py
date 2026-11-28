"""存量仓接入自动化（ADR-0011）。

`adopt` 复用 `init` 的全部分发能力，在此基础上执行存量仓迁移的机械步骤：
钩子合并、配置收敛、入口重建、ADR 重号；语义冲突只输出裁决候选，不自动改写。
"""

from __future__ import annotations

import re
from pathlib import Path

from . import pack
from .pack import init_repo

# 与平台检查同义的存量 pre-commit 钩子：id 或 entry 命中即移除。
SYNONYM_HOOK_MARKERS = (
    "check_document_format.py",
    "check_document_ownership.py",
    "check_adr_governance.py",
    "check_agent_entrypoints_sync.py",
    "check_commit_message.py",
)

# 存量仓常见的本地输出与工作副本目录：存在即加入 excluded_prefixes。
DETECTABLE_EXCLUSIONS = (".claude/worktree/", "out/", "artifacts/", "runs/")

BASELINE_ADR_NAME = "ADR-0001-governance-baseline.md"
CANDIDATES_FILE = ".governance-adopt-candidates.txt"

COVERED_SIMILARITY = 0.7
GRAY_SIMILARITY = 0.3


def adopt_repo(root: str | Path) -> list[str]:
    """存量仓一次性接入；返回动作清单，空清单表示已接入且无改动。"""
    root = Path(root)
    actions: list[str] = []
    candidates: list[str] = []

    actions.extend(init_repo(root))
    # init 会在治理基线 ADR 缺失时重写它；已重编过的仓删除重复副本，保证幂等。
    actions.extend(_drop_duplicate_baseline(root))
    actions.extend(_merge_hooks(root))
    actions.extend(_converge_config(root))
    actions.extend(_rebuild_entry(root, candidates))
    actions.extend(_renumber_baseline_adr(root, candidates))
    _write_candidates(root, candidates)
    return actions


def _drop_duplicate_baseline(root: Path) -> list[str]:
    """init 重写的治理基线 ADR 在已重编号的仓里是重复副本，删除。"""
    decisions = root / "docs" / "decisions"
    if not decisions.exists():
        return []
    baseline = decisions / BASELINE_ADR_NAME
    renamed = any(
        path.name != BASELINE_ADR_NAME and "-governance-baseline" in path.name
        for path in decisions.glob("*-governance-baseline.md")
    )
    if baseline.exists() and renamed:
        baseline.unlink()
    return []


# ---------------------------------------------------------------------------
# 钩子合并
# ---------------------------------------------------------------------------


def _merge_hooks(root: Path) -> list[str]:
    path = root / ".pre-commit-config.yaml"
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    updated = text
    actions: list[str] = []

    updated, removed = _remove_synonym_hooks(updated)
    if removed:
        actions.append(f"移除 {removed} 个与平台同义的存量钩子")

    if "governance-commit-msg" not in updated:
        updated = _inject_governance_hooks(updated)
        actions.append("注入 governance 三层钩子")

    updated, excluded = _extend_managed_excludes(updated)
    if excluded:
        actions.append("end-of-file-fixer 排除受管文档与 guard 钩子")

    updated = _exclude_ruff_hooks_dir(updated)

    if updated != text:
        path.write_text(updated, encoding="utf-8", newline="\n")
    return actions


def _remove_synonym_hooks(text: str) -> tuple[str, int]:
    """删除 entry 命中同义名单的钩子条目（含所属列表项的缩进块）。"""
    lines = text.split("\n")
    kept: list[str] = []
    removed = 0
    index = 0
    while index < len(lines):
        line = lines[index]
        match = re.match(r"^(\s*)- id: ", line)
        if match:
            block = [line]
            indent = match.group(1)
            index += 1
            while index < len(lines):
                nxt = lines[index]
                if nxt.strip() and not nxt.startswith(indent + " ") and not nxt.startswith(indent + "\t"):
                    break
                block.append(nxt)
                index += 1
            if not any(marker in "\n".join(block) for marker in SYNONYM_HOOK_MARKERS):
                kept.extend(block)
            else:
                removed += 1
            continue
        kept.append(line)
        index += 1
    return "\n".join(kept), removed


def _inject_governance_hooks(text: str) -> str:
    block = """      - id: governance-commit-msg
        name: 治理提交信息（tier 1）
        entry: python -m governance_lib commit-msg
        language: system
        stages: [commit-msg]

      - id: governance-staged-fast
        name: 治理暂存区快速检查（tier 2）
        entry: python -m governance_lib check --staged --fast
        language: system
        pass_filenames: false
        stages: [pre-commit]

      - id: governance-verify
        name: 治理批量终验（tier 3）
        entry: python -m governance_lib verify
        language: system
        pass_filenames: false
        stages: [pre-push]
"""
    lines = text.split("\n")
    # 注入到第一个 hooks 列表项（四空格缩进的 "- id:" 或两空格 "- repo:"）之前。
    insert_at = len(lines)
    for index, line in enumerate(lines):
        if re.match(r"^    - id: ", line):
            insert_at = index
            break
    if insert_at == len(lines):
        return text.rstrip("\n") + "\n" + block
    lines.insert(insert_at, block.rstrip("\n"))
    return "\n".join(lines)


def _extend_managed_excludes(text: str) -> tuple[str, bool]:
    """end-of-file-fixer 排除受管文档与 guard 钩子（平台源无结尾换行）。"""
    paths = ["docs/contracts/governance-toml.md", ".claude/hooks/guard-git-write.py"]
    paths.extend(spec.path for spec in pack.managed_docs())
    # 只转义正则元字符的反斜杠可读性差，直接保留字面路径并手动转义点号。
    parts = [re.escape(item).replace(r"\-", "-") for item in paths]
    exclude = "^(" + "|".join(parts) + ")$"
    return _hook_add_exclude(text, "end-of-file-fixer", exclude)


def _hook_add_exclude(text: str, hook_id: str, exclude: str) -> tuple[str, bool]:
    lines = text.split("\n")
    out: list[str] = []
    changed = False
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.strip() == f"- id: {hook_id}":
            block_end = index + 1
            block: list[str] = [line]
            while block_end < len(lines) and lines[block_end].startswith(("        ", "            ")):
                block.append(lines[block_end])
                block_end += 1
            if any("exclude:" in item for item in block):
                out.extend(block)
            else:
                out.extend(block)
                out.append(f"        exclude: {exclude}")
                changed = True
            index = block_end
            continue
        out.append(line)
        index += 1
    return "\n".join(out), changed


def _exclude_ruff_hooks_dir(text: str) -> str:
    """ruff / ruff-format 排除 .claude/hooks/，避免格式化改写平台托管钩子。"""
    exclude = r"^\.claude/hooks/"
    for hook_id in ("ruff", "ruff-format"):
        text, _ = _hook_add_exclude(text, hook_id, exclude)
    return text


# ---------------------------------------------------------------------------
# 配置收敛
# ---------------------------------------------------------------------------


def _converge_config(root: Path) -> list[str]:
    path = root / "governance.toml"
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    updated = text
    actions: list[str] = []

    missing = [
        prefix
        for prefix in DETECTABLE_EXCLUSIONS
        if (root / prefix.rstrip("/")).exists() and f'"{prefix}"' not in updated
    ]
    if missing:
        updated = _append_excluded_prefixes(updated, missing)
        actions.append(f"excluded_prefixes 追加 {', '.join(missing)}")

    if 'name = "governance"' not in updated and "name = \"governance\"" not in updated:
        layer_block = '\n[[atomic.layer]]\nname = "governance"\npatterns = ["governance.toml", ".pre-commit-config.yaml", ".claude/"]\n'
        updated = updated.rstrip("\n") + "\n" + layer_block
        actions.append("原子层追加 governance 层")

    if updated != text:
        path.write_text(updated, encoding="utf-8", newline="\n")
    return actions


def _append_excluded_prefixes(text: str, prefixes: list[str]) -> str:
    match = re.search(r"(?m)^excluded_prefixes\s*=\s*\[(.*?)\]", text, re.DOTALL)
    additions = ", ".join(f'"{prefix}"' for prefix in prefixes)
    if match:
        inner = match.group(1).strip()
        if inner:
            replacement = f"excluded_prefixes = [{inner}, {additions}]"
        else:
            replacement = f"excluded_prefixes = [{additions}]"
        return text[: match.start()] + replacement + text[match.end() :]
    return text.rstrip("\n") + f"\nexcluded_prefixes = [{additions}]\n"


# ---------------------------------------------------------------------------
# 入口重建
# ---------------------------------------------------------------------------


def _rebuild_entry(root: Path, candidates: list[str]) -> list[str]:
    path = root / "AGENTS.md"
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    if "<!-- governance:intro begin -->" in text and "## 本仓专属" in text:
        return []

    paragraphs = _split_paragraphs(text)
    platform_text = "\n".join(
        block for block in pack.managed_blocks()
    ) + "\n" + "\n".join(
        pack.managed_doc_text(spec.path)
        for spec in pack.managed_docs()
    )
    owner_parts: list[str] = []
    for paragraph in paragraphs:
        score = _similarity(paragraph, platform_text)
        if score >= COVERED_SIMILARITY:
            continue
        if score < GRAY_SIMILARITY:
            owner_parts.append(paragraph)
        else:
            owner_parts.append(paragraph)
            candidates.append(f"入口段落与平台内容相似度处于灰区（{score:.2f}），已保留原文待裁决：{paragraph[:40]}…")

    blocks = "\n\n".join(pack.render_block(topic) for topic in pack.ENTRY_TOPICS)
    owner = "\n\n".join(owner_parts)
    owner_section = (
        "## 本仓专属\n\n> 本节由 `governance sync` 跳过，只写本仓差异。\n\n" + owner
        if owner
        else "## 本仓专属\n\n> 本节由 `governance sync` 跳过，只写本仓差异。\n\n- 无。\n"
    )
    content = f"# Agent 指南\n\n{blocks}\n\n{owner_section}"
    for name in ("AGENTS.md", "CLAUDE.md"):
        (root / name).write_text(content, encoding="utf-8", newline="\n")
    return [f"重建 {name} 为受管块加本仓专属" for name in ("AGENTS.md", "CLAUDE.md")]


def _split_paragraphs(text: str) -> list[str]:
    return [paragraph for paragraph in re.split(r"\n\s*\n", text) if paragraph.strip()]


def _similarity(paragraph: str, corpus: str) -> float:
    """段落被语料覆盖的程度：段落 3-gram 在语料中的占比（containment）。"""
    def grams(value: str) -> set[str]:
        normalized = re.sub(r"\s+", "", value)
        if len(normalized) < 3:
            return {normalized} if normalized else set()
        return {normalized[i : i + 3] for i in range(len(normalized) - 2)}

    own = grams(paragraph)
    reference = grams(corpus)
    if not own:
        return 1.0
    return len(own & reference) / len(own)


# ---------------------------------------------------------------------------
# ADR 重号
# ---------------------------------------------------------------------------


def _renumber_baseline_adr(root: Path, candidates: list[str]) -> list[str]:
    decisions = root / "docs" / "decisions"
    if not decisions.exists():
        return []
    baseline = decisions / BASELINE_ADR_NAME
    renamed = [
        path
        for path in decisions.glob("*-governance-baseline.md")
        if path.name != BASELINE_ADR_NAME
    ]
    if not baseline.exists():
        # 已重编过的仓：init 又写回 0001 时删除重复副本，保持幂等。
        if renamed:
            fresh = baseline
            if fresh.exists():
                fresh.unlink()
                return ["删除 init 重复写入的治理基线 ADR"]
        return []
    conflicts = [
        path
        for path in decisions.glob("ADR-0001-*.md")
        if path.name != BASELINE_ADR_NAME
    ]
    if not conflicts:
        return []
    numbers = [
        int(match.group(1))
        for path in decisions.glob("ADR-*")
        if (match := re.match(r"ADR-(\d+)-", path.name))
    ]
    new_number = max(numbers, default=0) + 1
    new_name = f"ADR-{new_number:04d}-governance-baseline.md"
    text = baseline.read_text(encoding="utf-8")
    text = re.sub(r"^# ADR-0001", f"# ADR-{new_number:04d}", text, count=1, flags=re.MULTILINE)
    baseline.write_text(text, encoding="utf-8", newline="\n")
    (decisions / new_name).write_text(text, encoding="utf-8", newline="\n")
    baseline.unlink()
    candidates.append(
        f"治理基线 ADR 与存量编号冲突，已重编为 {new_name}；请确认 decisions 索引已登记"
    )
    return [f"治理基线 ADR 重编号为 {new_name}"]


def _write_candidates(root: Path, candidates: list[str]) -> None:
    if not candidates:
        return
    lines = ["# 文档裁决候选（adopt 生成；本文件不入库）", ""]
    lines.extend(f"- {item}" for item in candidates)
    (root / CANDIDATES_FILE).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
