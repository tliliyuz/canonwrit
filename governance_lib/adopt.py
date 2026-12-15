"""存量仓接入自动化（ADR-0011）。

`adopt` 复用 `init` 的全部分发能力，在此基础上执行存量仓迁移的机械步骤：
钩子合并、配置收敛、入口重建、ADR 重号；语义冲突只输出裁决候选，不自动改写。
"""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

from . import pack
from .config import DEFAULT_LANGUAGE, config_path, load_config
from .pack import init_repo, retire_superseded

# 存量仓常见的本地输出与工作副本目录：存在即加入 excluded_prefixes。
DETECTABLE_EXCLUSIONS = (".claude/worktree/", "out/", "artifacts/", "runs/")

BASELINE_ADR_NAME = "adr-0001-governance-baseline.md"
ADR_TITLE_NUMBER_RE = re.compile(r"^# ADR-(\d{4})(?!\d)")


def _decision_markdown_files(decisions: Path) -> list[Path]:
    return sorted(
        path
        for path in decisions.iterdir()
        if path.is_file()
        and path.suffix.lower() == ".md"
        and path.name.lower() != "readme.md"
    )


def _decision_number(path: Path) -> int | None:
    text = path.read_text(encoding="utf-8")
    first_h1 = next((line for line in text.splitlines() if line.startswith("# ")), "")
    match = ADR_TITLE_NUMBER_RE.match(first_h1)
    return int(match.group(1)) if match else None


def _is_governance_baseline(path: Path) -> bool:
    if "governance-baseline" in path.name.lower():
        return True
    text = path.read_text(encoding="utf-8")
    first_h1 = next((line for line in text.splitlines() if line.startswith("# ")), "")
    return "治理基线" in first_h1 or "governance baseline" in first_h1.lower()
CANDIDATES_FILE = ".governance-adopt-candidates.txt"

# 入口重建的固定文本随语言（ADR-0028）。
ENTRY_TITLE = {"zh": "# Agent 指南", "en": "# Agent Guide"}
OWNER_HEADING = {"zh": "## 本仓专属", "en": "## Repository-specific"}
OWNER_INTRO = {
    "zh": "> 本节由 `canonwrit sync` 跳过，只写本仓差异。",
    "en": "> `canonwrit sync` skips this section; keep only differences specific to this repository.",
}

COVERED_SIMILARITY = 0.7
GRAY_SIMILARITY = 0.3

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+")
TABLE_ROW_RE = re.compile(r"^\s*\|")
FENCE_RE = re.compile(r"^\s*(```|~~~)")

GOVERNANCE_LAYER = (
    '[[atomic.layer]]\nname = "governance"\n'
    'patterns = ["canonwrit.toml", ".pre-commit-config.yaml", ".claude/"]'
)


def adopt_repo(
    root: str | Path,
    language: str = DEFAULT_LANGUAGE,
    *,
    approve_doc: tuple[str, ...] | None = None,
) -> list[str]:
    """存量仓一次性接入；返回动作清单，空清单表示已接入且无改动。"""
    root = Path(root)
    pack.activate_platform_root(root)
    if config_path(root) is not None:
        language = load_config(root).language
    actions: list[str] = []
    candidates: list[str] = []

    preserved_docs, manual_candidates = _legacy_review_inputs(root, language)
    actions.extend(
        init_repo(
            root,
            language,
            preserve_managed_docs=preserved_docs,
            approve_doc=approve_doc,
        )
    )
    candidates.extend(manual_candidates)
    # init 会按 --lang 生成配置；已有配置则沿用 owner 声明，后续步骤统一以配置为准。
    language = load_config(root).language
    # init 会在治理基线 ADR 缺失时重写它；已重编过的仓删除重复副本，保证幂等。
    actions.extend(_drop_duplicate_baseline(root))
    # 退役通道与 sync 共用（ADR-0007）：删除登记路径的同源旧脚本并移除引用钩子。
    actions.extend(retire_superseded(root))
    actions.extend(_merge_hooks(root, language))
    actions.extend(_converge_config(root, language))
    actions.extend(_rebuild_entry(root, candidates, language))
    actions.extend(_renumber_baseline_adr(root, candidates))
    _write_candidates(root, candidates)
    return actions


def _legacy_review_inputs(
    root: Path, language: str
) -> tuple[tuple[str, ...], list[str]]:
    """保护冲突的旧权威文档，并把无法语义判定的归属留给负责人。"""
    manifest = pack.load_manifest(
        pack.active_platform_root() / "policy" / "manifest.toml"
    )
    managed = {spec.path for spec in manifest.docs}
    preserved: list[str] = []
    authority_docs: list[str] = []
    docs_root = root / "docs"
    if docs_root.exists():
        for path in sorted(docs_root.rglob("*")):
            if not path.is_file() or path.suffix.lower() != ".md":
                continue
            relative = path.relative_to(root).as_posix()
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                continue
            if relative in managed:
                if text != pack.managed_doc_text(relative, language):
                    preserved.append(relative)
                continue
            if "| 适用范围 |" in text or "| Scope |" in text:
                authority_docs.append(relative)

    candidates: list[str] = []
    if preserved:
        names = "、".join(preserved)
        candidates.append(
            f"旧权威文档 {names} 与平台受管规范存在内容冲突，已保留原文件；"
            "请人工归并事实职责，再运行 canonwrit sync 安装受管正文"
        )
    if authority_docs:
        candidates.append(
            f"存量权威文档 {', '.join(authority_docs)} 的事实职责需人工与平台受管规范归并；"
            "保留各自权威边界，不自动删改或搬运语义条款"
        )

    env_template = root / ".env.example"
    env_doc = root / "docs" / "tech" / "environment.md"
    if env_template.exists() or env_doc.exists():
        candidates.append(
            "请人工验收 .env.example 环境模板与 docs/tech/environment.md 说明文档的职责边界；"
            "键集一致性由 env_keys 机械检查，语义分工不自动推断"
        )
    if _has_additional_pretool_guard(root):
        candidates.append(
            "发现项目附加或无法判定的 PreToolUse guard；请在本仓人工实测其是否误拦"
            "正常提交、验收合回 dev、worktree 移除与分支清理，不能只依据平台 guard 测试通过"
        )
    return tuple(preserved), candidates


def _has_additional_pretool_guard(root: Path) -> bool:
    """项目额外的 PreToolUse 命令需人工验证，不以平台 guard 测试代替。"""
    settings = root / ".claude" / "settings.json"
    if not settings.is_file():
        return False
    try:
        data = json.loads(settings.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return True  # 配置无法解析时不能断言没有附加 guard
    if not isinstance(data, dict):
        return True
    hooks = data.get("hooks", {})
    if not isinstance(hooks, dict):
        return bool(hooks)
    entries = hooks.get("PreToolUse", [])
    if not isinstance(entries, list):
        return True
    for entry in entries:
        if not isinstance(entry, dict):
            return True
        commands = entry.get("hooks", [])
        if not isinstance(commands, list):
            return True
        for hook in commands:
            if not isinstance(hook, dict):
                return True
            command = str(hook.get("command", ""))
            has_extra_command = any(
                operator in command for operator in ("&&", "||", ";", "|", "\n")
            )
            if command and (
                pack.GUARD_HOOK_TARGET not in command or has_extra_command
            ):
                return True
    return False


def _drop_duplicate_baseline(root: Path) -> list[str]:
    """init 重写的治理基线 ADR 在已重编号的仓里是重复副本，删除。"""
    decisions = root / "docs" / "decisions"
    if not decisions.exists():
        return []
    baseline = decisions / BASELINE_ADR_NAME
    renamed = any(
        path.name != BASELINE_ADR_NAME
        and _is_governance_baseline(path)
        for path in _decision_markdown_files(decisions)
    )
    if baseline.exists() and renamed:
        baseline.unlink()
    return []


# ---------------------------------------------------------------------------
# 钩子合并
# ---------------------------------------------------------------------------


HOOK_NAMES = {
    "zh": (
        "治理提交信息（tier 1）",
        "治理暂存区快速检查（tier 2）",
        "治理批量终验（tier 3）",
    ),
    "en": (
        "Governance commit message (tier 1)",
        "Governance staged fast checks (tier 2)",
        "Governance full verification (tier 3)",
    ),
}


def _merge_hooks(root: Path, language: str = DEFAULT_LANGUAGE) -> list[str]:
    path = root / ".pre-commit-config.yaml"
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    updated = text
    actions: list[str] = []

    updated, removed, pruned, warnings = pack.prune_retired_references(updated)
    if removed:
        actions.append(f"移除 {removed} 个与平台同义的存量钩子")
    if pruned:
        actions.append(
            f"清理 .pre-commit-config.yaml 的 exclude 中已退役路径：{'、'.join(pruned)}"
        )
    actions.extend(
        f".pre-commit-config.yaml 的 exclude 未清理：{item}" for item in warnings
    )

    if "governance-commit-msg" not in updated:
        updated = _inject_governance_hooks(updated, language)
        actions.append("注入 governance 三层钩子")

    updated, excluded, warning = pack.ensure_managed_eof_exclude(updated)
    if excluded:
        actions.append("end-of-file-fixer 排除受管文档与 guard 钩子")
    if warning:
        actions.append(f"end-of-file-fixer 排除清单未校正：{warning}")

    updated = _exclude_ruff_hooks_dir(updated)

    if updated != text:
        path.write_text(updated, encoding="utf-8", newline="\n")
    return actions


def _inject_governance_hooks(text: str, language: str = DEFAULT_LANGUAGE) -> str:
    commit_name, staged_name, verify_name = HOOK_NAMES.get(
        language, HOOK_NAMES["zh"]
    )
    block = f"""      - id: governance-commit-msg
        name: {commit_name}
        entry: python -m governance_lib commit-msg
        language: system
        stages: [commit-msg]

      - id: governance-staged-fast
        name: {staged_name}
        entry: python -m governance_lib check --staged --fast
        language: system
        pass_filenames: false
        stages: [pre-commit]

      - id: governance-verify
        name: {verify_name}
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


def _exclude_ruff_hooks_dir(text: str) -> str:
    """ruff / ruff-format 排除 .claude/hooks/，避免格式化改写平台托管钩子。"""
    exclude = r"^\.claude/hooks/"
    for hook_id in ("ruff", "ruff-format"):
        text, _ = pack.ensure_hook_exclude(text, hook_id, exclude)
    return text


# ---------------------------------------------------------------------------
# 配置收敛
# ---------------------------------------------------------------------------


def _converge_config(root: Path, language: str = DEFAULT_LANGUAGE) -> list[str]:
    path = config_path(root)
    if path is None:
        return []
    text = path.read_text(encoding="utf-8")
    updated = text
    actions: list[str] = []

    updated, lang_changed = _ensure_language(updated, language)
    if lang_changed:
        actions.append(f"顶层 language 声明为 {language}")

    detected = _detect_pack(root)
    updated, pack_changed = _set_repo_value(updated, "pack", detected)
    if pack_changed:
        actions.append(f"[repo] pack 设为 {detected}")

    name = _repo_name(root)
    updated, name_changed = _set_repo_value(updated, "name", name)
    if name_changed:
        actions.append(f"[repo] name 回填为 {name}")

    layers = _render_pack_layers(detected)
    with_layers = _replace_atomic_layers(updated, layers)
    if with_layers != updated:
        actions.append(f"原子层重建为 {detected} 包定义并追加 governance 层")
    updated = with_layers

    bases = (root, _main_repo_root(root))
    missing = [
        prefix
        for prefix in DETECTABLE_EXCLUSIONS
        if any((base / prefix.rstrip("/")).exists() for base in bases)
        and f'"{prefix}"' not in updated
    ]
    if missing:
        updated = _append_excluded_prefixes(updated, missing)
        actions.append(f"excluded_prefixes 追加 {', '.join(missing)}")

    if updated != text:
        path.write_text(updated, encoding="utf-8", newline="\n")
    return actions


def _detect_pack(root: Path) -> str:
    """按仓内信号选择技术包；无法判断时沿用 python-service 默认。"""
    if (root / "pnpm-workspace.yaml").exists() or (root / "turbo.json").exists():
        return "ts-monorepo"
    if (root / "package.json").exists() and (
        (root / "apps").is_dir() or (root / "packages").is_dir()
    ):
        return "ts-monorepo"
    return "python-service"


def _main_repo_root(root: Path) -> Path:
    """主仓目录：adopt 在 worktree 中执行时，未跟踪的本地目录只存在于主仓。"""
    dot_git = root / ".git"
    if dot_git.is_file():
        content = dot_git.read_text(encoding="utf-8", errors="replace").strip()
        if content.startswith("gitdir:"):
            gitdir = Path(content.split(":", 1)[1].strip())
            if not gitdir.is_absolute():
                gitdir = (root / gitdir).resolve()
            # worktree 的 gitdir 形如 <主仓>/.git/worktrees/<名称>。
            if gitdir.parent.name == "worktrees" and gitdir.parent.parent.name == ".git":
                return gitdir.parent.parent.parent
    return root


def _repo_name(root: Path) -> str:
    """仓名取主仓目录：adopt 在 worktree 中执行时不能用工作副本目录名。"""
    return _main_repo_root(root).name


def _set_repo_value(text: str, key: str, value: str) -> tuple[str, bool]:
    """只改 [repo] 段内指定键，避免误改原子层的 name 键。"""
    section = re.search(r"(?ms)^\[repo\]\n(.*?)(?=^\[|\Z)", text)
    if section is None:
        return text, False
    body, count = re.subn(
        rf'(?m)^{key} = ".*"$', f'{key} = "{value}"', section.group(0), count=1
    )
    if count == 0:
        return text, False
    return text[: section.start()] + body + text[section.end() :], body != section.group(0)


def _ensure_language(text: str, language: str) -> tuple[str, bool]:
    """配置缺 language 顶层键时补上；已有该键则不动（owner 所有，不静默改写）。"""
    if re.search(r"(?m)^language\s*=", text):
        return text, False
    line = f'language = "{language}"'
    lines = text.split("\n")
    for index, current in enumerate(lines):
        if current.lstrip().startswith("["):
            lines.insert(index, line)
            lines.insert(index + 1, "")
            return "\n".join(lines), True
    return text.rstrip("\n") + "\n" + line + "\n", True


def _render_pack_layers(pack_name: str) -> str:
    pack_path = pack.active_platform_root() / "packs" / f"{pack_name}.toml"
    data = tomllib.loads(pack_path.read_text(encoding="utf-8"))
    blocks: list[str] = []
    for layer in data.get("atomic", {}).get("layer", ()):
        patterns = ", ".join(json.dumps(item, ensure_ascii=False) for item in layer["patterns"])
        name = json.dumps(layer["name"], ensure_ascii=False)
        blocks.append(f"[[atomic.layer]]\nname = {name}\npatterns = [{patterns}]")
    blocks.append(GOVERNANCE_LAYER)
    return "\n\n".join(blocks)


def _strip_atomic_layers(text: str) -> str:
    out: list[str] = []
    skipping = False
    for line in text.split("\n"):
        stripped = line.strip()
        if stripped == "[[atomic.layer]]":
            skipping = True
            continue
        if skipping and stripped.startswith("[") and stripped != "[[atomic.layer]]":
            skipping = False
        if skipping:
            continue
        out.append(line)
    return "\n".join(out).rstrip("\n") + "\n"


def _replace_atomic_layers(text: str, layers: str) -> str:
    return _strip_atomic_layers(text).rstrip("\n") + "\n\n" + layers + "\n"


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


def _rebuild_entry(
    root: Path, candidates: list[str], language: str = DEFAULT_LANGUAGE
) -> list[str]:
    path = root / "AGENTS.md"
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    owner_heading = OWNER_HEADING.get(language, OWNER_HEADING["zh"])
    try:
        has_intro = pack.find_block(text, "intro") is not None
    except ValueError:
        has_intro = False
    if has_intro and owner_heading in text:
        return []

    config = load_config(root)
    corpus = _platform_corpus(config)
    owner_blocks = _owner_blocks(text, corpus, candidates)
    owner = "\n\n".join(owner_blocks).strip()

    owner_body = owner if owner else "- 无。" if language == "zh" else "- None."
    owner_intro = OWNER_INTRO.get(language, OWNER_INTRO["zh"])
    owner_section = f"{owner_heading}\n\n{owner_intro}\n\n" + owner_body
    blocks = "\n\n".join(
        pack.render_block(topic, config) for topic in pack.ENTRY_TOPICS
    )
    title = ENTRY_TITLE.get(language, ENTRY_TITLE["zh"])
    content = f"{title}\n\n{blocks}\n\n{owner_section}"

    owner_lines = len(owner_section.splitlines())
    if owner_lines > config.entry_max_owner_lines:
        candidates.append(
            f"「本仓专属」共 {owner_lines} 行，超过上限 {config.entry_max_owner_lines}；"
            "请把详细说明迁到 docs/ 下的权威文档，入口只保留硬约束与索引"
        )
    total_lines = len(content.splitlines())
    if total_lines > config.entry_max_lines:
        candidates.append(
            f"入口共 {total_lines} 行，超过上限 {config.entry_max_lines}；请精简本仓专属或外移通用内容"
        )

    for name in ("AGENTS.md", "CLAUDE.md"):
        (root / name).write_text(content, encoding="utf-8", newline="\n")
    return [f"重建 {name} 为受管块加本仓专属" for name in ("AGENTS.md", "CLAUDE.md")]


def _platform_corpus(config) -> str:
    return "\n".join(pack.managed_blocks(config=config)) + "\n" + "\n".join(
        pack.managed_doc_text(spec.path, config.language) for spec in pack.managed_docs()
    )


def _owner_blocks(text: str, corpus: str, candidates: list[str]) -> list[str]:
    """按标题分块、按条目去重，产出不含 H1/H2 的本仓专属正文。

    旧入口的标题由平台受管块提供：H1 直接丢弃，其余标题在正文存活时统一
    降为 H3，避免块外出现第二个二级标题。列表项逐条比对，整段列表不再被
    少量本仓条目稀释成一个「未覆盖」大段。
    """
    blocks: list[str] = []
    seen: set[str] = set()
    for heading, body in _split_heading_units(text):
        kept: list[str] = []
        for item in _split_items(body):
            score = _similarity(item, corpus)
            if score >= COVERED_SIMILARITY:
                continue
            normalized = re.sub(r"\s+", "", item)
            if normalized in seen:
                continue
            seen.add(normalized)
            kept.append(item)
            if score >= GRAY_SIMILARITY:
                preview = re.sub(r"\s+", " ", item).strip()[:40]
                candidates.append(
                    f"入口段落与平台内容相似度处于灰区（{score:.2f}），已保留原文待裁决：{preview}…"
                )
        if not kept:
            continue
        rendered = "\n\n".join(kept)
        if heading and not heading.startswith("# "):
            _, title = _heading_parts(heading)
            rendered = f"### {title}\n\n{rendered}"
        blocks.append(rendered)
    return blocks


def _split_heading_units(text: str) -> list[tuple[str | None, list[str]]]:
    """按任意级别标题切块；每块是标题行（或 None）与其后到下一个标题前的正文。"""
    units: list[tuple[str | None, list[str]]] = []
    heading: str | None = None
    body: list[str] = []
    for line in text.split("\n"):
        if HEADING_RE.match(line):
            if heading is not None or any(item.strip() for item in body):
                units.append((heading, body))
            heading = line
            body = []
        else:
            body.append(line)
    if heading is not None or any(item.strip() for item in body):
        units.append((heading, body))
    return units


def _heading_parts(line: str) -> tuple[int, str]:
    match = HEADING_RE.match(line)
    if match is None:
        return (0, line)
    return (len(match.group(1)), match.group(2).strip())


def _split_items(lines: list[str]) -> list[str]:
    """把正文切成独立条目：空行分段、列表项逐条、表格整体、代码块整体。"""
    items: list[str] = []
    current: list[str] = []
    in_fence = False
    in_table = False
    for line in lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            current.append(line)
            continue
        if in_fence:
            current.append(line)
            continue
        if not line.strip():
            if current:
                items.append("\n".join(current))
                current = []
            in_table = False
            continue
        is_list = bool(LIST_ITEM_RE.match(line))
        is_table = bool(TABLE_ROW_RE.match(line))
        if is_list or (is_table and not in_table):
            if current:
                items.append("\n".join(current))
                current = []
        in_table = is_table
        current.append(line)
    if current:
        items.append("\n".join(current))
    return items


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
        for path in _decision_markdown_files(decisions)
        if _is_governance_baseline(path)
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
        for path in _decision_markdown_files(decisions)
        if path.name != BASELINE_ADR_NAME
        if _decision_number(path) == 1
    ]
    if not conflicts:
        return []
    numbers = [
        number
        for path in _decision_markdown_files(decisions)
        if (number := _decision_number(path)) is not None
    ]
    new_number = max(numbers, default=0) + 1
    new_name = f"adr-{new_number:04d}-governance-baseline.md"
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
    path = root / CANDIDATES_FILE
    if not candidates:
        if path.exists():
            path.unlink()  # 上一轮的候选已消解，删除残留文件
        return
    lines = ["# 文档裁决候选（adopt 生成；本文件不入库）", ""]
    lines.extend(f"- {item}" for item in candidates)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    _ensure_gitignore_line(root, CANDIDATES_FILE)


def _ensure_gitignore_line(root: Path, name: str) -> None:
    """候选文件只供会话内裁决，必须被 Git 忽略。"""
    path = root / ".gitignore"
    if path.exists():
        text = path.read_text(encoding="utf-8")
        if name in {line.strip() for line in text.splitlines()}:
            return
        if text and not text.endswith("\n"):
            text += "\n"
        path.write_text(text + name + "\n", encoding="utf-8", newline="\n")
        return
    path.write_text(name + "\n", encoding="utf-8", newline="\n")
