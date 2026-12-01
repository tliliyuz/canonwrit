"""初始化与同步：按 policy/manifest.toml 分发治理内容。

清单是唯一来源（ADR-0007），分发分四类：
- A 类 `managed_doc`：平台持有全文，`init`/`sync` 逐字下发；
- B 类 `section`：写入 owner 文档的受管章节，块外内容归 owner；
- C 类 `scaffold`：`init` 一次性写入的骨架文档，`sync` 不触碰；
- D 类检查器：由平台执行，消费仓不再复制脚本。

入口短文本来自 `policy/entry/*.md`，渲染成 `AGENTS.md` / `CLAUDE.md` 的主题块；
代码里不再枚举受管内容。`governance.toml` 由 owner 维护，init 只在缺失时生成初稿。
"""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from . import scaffold
from .config import Config, doc_matrix_errors, load_config, normalize_doc_matrix_path
from .hooks import emit_pre_commit

PLATFORM_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_FILE = PLATFORM_ROOT / "policy" / "manifest.toml"
CONTRACT_DOC = "docs/contracts/governance-toml.md"
ENTRYPOINTS = ("AGENTS.md", "CLAUDE.md")
COMMAND_DIR = ".claude/commands/"
LEGACY_REVIEW_DOC = ".claude/commands/review.md"
LEGACY_REVIEW_TOPIC = "review"
LEGACY_REVIEW_TITLE = "# /review — 代码审查"
LEGACY_REVIEW_INTRO = (
    "按本文件审查当前分支或用户指定范围的改动，输出有证据的分级问题清单。`review`\n"
    "主题块由 `governance sync` 维护，块之外的「本仓专属检查项」归本仓所有。"
)
MIGRATED_REVIEW_DOC = ".claude/commands/backend-review.md"
GUARD_HOOK_TARGET = ".claude/hooks/guard-git-write.py"
GUARD_HOOK_SOURCE = PLATFORM_ROOT / "hooks" / "guard-git-write.py"
EXAMPLE_CONFIG = PLATFORM_ROOT / "governance.toml.example"
DOC_MATRIX_TOPIC = "doc-matrix"
DOC_MATRIX_OWNER_MARKER = "<!-- governance:doc-matrix:owner -->"


@dataclass(frozen=True)
class EntrySpec:
    topic: str
    source: Path


@dataclass(frozen=True)
class ManagedDocSpec:
    path: str
    source: Path


@dataclass(frozen=True)
class SectionSpec:
    doc: str
    topic: str
    source: Path


@dataclass(frozen=True)
class HostSpec:
    path: str
    topics: tuple[str, ...]
    title: str = ""
    intro: str = ""


@dataclass(frozen=True)
class Manifest:
    entries: tuple[EntrySpec, ...]
    docs: tuple[ManagedDocSpec, ...]
    sections: tuple[SectionSpec, ...]
    hosts: tuple[HostSpec, ...]
    scaffolds: tuple[str, ...]


def platform_root_for(root: str | Path) -> Path:
    """解析平台内容源：目标仓自身是平台检出（含 policy/manifest.toml）时用本检出。

    多 worktree 并行修改 policy 时，安装的 `governance` 命令按模块加载位置解析
    平台根，会把其他检出的受管内容覆盖到本仓；本函数消除该歧义。
    """
    root = Path(root)
    local_manifest = root / "policy" / "manifest.toml"
    if local_manifest.is_file():
        return root.resolve()
    return PLATFORM_ROOT


_ACTIVE_ROOT: Path | None = None


def active_platform_root() -> Path:
    """当前生效的平台内容源；未激活时回退到模块安装位置。"""
    return _ACTIVE_ROOT or PLATFORM_ROOT


def activate_platform_root(root: str | Path) -> Path:
    """把平台内容源切换到 `platform_root_for(root)` 并重载清单，返回生效根。"""
    global _ACTIVE_ROOT, _MANIFEST, MANAGED_DOCS, ENTRY_TOPICS
    resolved = platform_root_for(root)
    if resolved == _ACTIVE_ROOT:
        return resolved
    _ACTIVE_ROOT = resolved
    _MANIFEST = load_manifest(resolved / "policy" / "manifest.toml")
    MANAGED_DOCS = tuple(spec.path for spec in _MANIFEST.docs)
    ENTRY_TOPICS = _host_topics(ENTRYPOINTS[0])
    return resolved


def _unique(values: list[str], kind: str) -> None:
    seen: set[str] = set()
    for value in values:
        if value in seen:
            raise ValueError(f"policy/manifest.toml 中 {kind} 重复：{value}")
        seen.add(value)


def load_manifest(path: str | Path = MANIFEST_FILE) -> Manifest:
    """读取并校验清单；重复条目直接报错，避免静默覆盖。"""
    path = Path(path)
    with path.open("rb") as handle:
        data = tomllib.load(handle)

    base = path.resolve().parent.parent  # 清单位于 <平台根>/policy/manifest.toml
    fallback = PLATFORM_ROOT

    def _source(value: str) -> Path:
        """本地检出缺失的源文件回退到模块安装位置（部分拷贝容错）。"""
        resolved = (base / value).resolve()
        return resolved if resolved.is_file() else (fallback / value).resolve()

    entries = tuple(
        EntrySpec(str(item["topic"]), _source(item["source"]))
        for item in data.get("entry", ())
    )
    docs = tuple(
        ManagedDocSpec(str(item["path"]), _source(item["source"]))
        for item in data.get("managed_doc", ())
    )
    sections = tuple(
        SectionSpec(
            str(item["doc"]),
            str(item["topic"]),
            _source(item["source"]),
        )
        for item in data.get("section", ())
    )
    hosts = tuple(
        HostSpec(
            str(item["path"]),
            tuple(str(topic) for topic in item["topics"]),
            str(item.get("title", "")),
            str(item.get("intro", "")),
        )
        for item in data.get("host", ())
    )
    scaffolds = tuple(str(item["path"]) for item in data.get("scaffold", ()))

    _unique([spec.topic for spec in entries], "entry topic")
    _unique([spec.path for spec in docs], "managed_doc path")
    _unique([f"{spec.doc}#{spec.topic}" for spec in sections], "section")
    _unique([host.path for host in hosts], "host path")
    _unique(list(scaffolds), "scaffold path")
    for host in hosts:
        if host.path.startswith(COMMAND_DIR) and not (host.title and host.intro):
            raise ValueError(f"命令宿主 {host.path} 必须声明 title 与 intro")
    return Manifest(entries, docs, sections, hosts, scaffolds)


_MANIFEST = load_manifest()

MANAGED_DOCS: tuple[str, ...] = tuple(spec.path for spec in _MANIFEST.docs)


def manifest() -> Manifest:
    return _MANIFEST


def managed_docs() -> tuple[ManagedDocSpec, ...]:
    return _MANIFEST.docs


def hosts() -> tuple[HostSpec, ...]:
    return _MANIFEST.hosts


def sections() -> tuple[SectionSpec, ...]:
    return _MANIFEST.sections


def scaffold_paths() -> tuple[str, ...]:
    return _MANIFEST.scaffolds


def _host_topics(path: str) -> tuple[str, ...]:
    for host in _MANIFEST.hosts:
        if host.path == path:
            return host.topics
    return ()


ENTRY_TOPICS: tuple[str, ...] = _host_topics(ENTRYPOINTS[0])


def entry_spec(topic: str) -> EntrySpec:
    for spec in _MANIFEST.entries:
        if spec.topic == topic:
            return spec
    raise KeyError(f"policy/manifest.toml 未登记入口主题：{topic}")


def entry_text(topic: str) -> str:
    """入口主题的正文；缺失或为空说明清单与源文件不一致。"""
    text = entry_spec(topic).source.read_text(encoding="utf-8").strip("\n")
    if not text:
        raise ValueError(f"入口主题 {topic} 的源文件为空")
    return text


def render_block(topic: str, config: Config | None = None) -> str:
    """渲染主题受管块；检查与测试共用此口径。

    `doc-matrix` 会按 `config.doc_matrix` 注入本仓登记表，并让同主题行覆盖平台行；
    其余主题与配置无关，保持平台原文。
    """
    text = entry_text(topic)
    if topic == DOC_MATRIX_TOPIC:
        text = _render_doc_matrix(text, config)
    begin = f"<!-- governance:{topic} begin -->"
    end = f"<!-- governance:{topic} end -->"
    return f"{begin}\n{text}\n{end}"


def _render_doc_matrix(text: str, config: Config | None) -> str:
    rows = tuple(
        row
        for row in (config.doc_matrix if config is not None else ())
        if row.topic.strip() and row.doc.strip()
    )
    lines = text.split("\n")
    if DOC_MATRIX_OWNER_MARKER not in lines:
        if rows:
            raise ValueError(
                "policy/entry/doc-matrix.md 缺少本仓登记占位标记 "
                f"{DOC_MATRIX_OWNER_MARKER}"
            )
        return text

    owner_topics = {row.topic.strip() for row in rows}
    lines = _filter_platform_matrix_rows(lines, owner_topics)
    index = lines.index(DOC_MATRIX_OWNER_MARKER)
    if rows:
        lines[index] = _doc_matrix_owner_section(rows)
    else:
        del lines[index]
        if 0 < index < len(lines) and lines[index - 1] == "" and lines[index] == "":
            del lines[index]
    return "\n".join(lines)


def _filter_platform_matrix_rows(lines: list[str], owner_topics: set[str]) -> list[str]:
    """去掉被本仓登记覆盖的平台行；无覆盖时原样返回。"""
    if not owner_topics:
        return lines
    header = "| 主题 | 唯一权威来源 |"
    try:
        start = lines.index(header)
    except ValueError:
        return lines
    end = start + 2  # 表头与分隔行
    while end < len(lines) and lines[end].startswith("|"):
        end += 1
    kept = lines[: start + 2]
    for line in lines[start + 2 : end]:
        if _first_cell(line) not in owner_topics:
            kept.append(line)
    return kept + lines[end:]


def _first_cell(line: str) -> str:
    return line.strip().strip("|").split("|")[0].strip()


def _doc_matrix_owner_section(rows) -> str:
    body = "\n".join(
        f"| {row.topic.strip()} | `{normalize_doc_matrix_path(row.doc)}` |"
        for row in rows
    )
    return (
        "### 本仓登记\n\n"
        "以下由 `governance.toml` 的 `[[doc_matrix]]` 登记，`governance sync` 渲染；同主题覆盖平台行。\n\n"
        "| 主题 | 唯一权威来源 |\n"
        "|---|---|\n"
        f"{body}"
    )


def managed_blocks(
    topics: tuple[str, ...] = ENTRY_TOPICS, config: Config | None = None
) -> tuple[str, ...]:
    """按清单顺序渲染一组主题块。"""
    return tuple(render_block(topic, config) for topic in topics)


def managed_doc_text(relative: str) -> str:
    """A 类受管文档的平台版本。"""
    for spec in _MANIFEST.docs:
        if spec.path == relative:
            return spec.source.read_text(encoding="utf-8")
    raise KeyError(f"policy/manifest.toml 未登记受管文档：{relative}")


def contract_doc_text() -> str:
    return managed_doc_text(CONTRACT_DOC)


def guard_hook_text() -> str:
    return GUARD_HOOK_SOURCE.read_text(encoding="utf-8")


def section_text(spec: SectionSpec) -> str:
    text = spec.source.read_text(encoding="utf-8").strip("\n")
    if not text:
        raise ValueError(f"受管章节 {spec.doc}#{spec.topic} 的源文件为空")
    return text


def render_section(spec: SectionSpec) -> tuple[str, str]:
    """B 类受管章节的块名与期望文本。"""
    key = f"section:{spec.topic}"
    return key, f"<!-- governance:{key} begin -->\n{section_text(spec)}\n<!-- governance:{key} end -->"


def sections_for(doc: str) -> tuple[SectionSpec, ...]:
    return tuple(spec for spec in _MANIFEST.sections if spec.doc == doc)


def section_docs() -> tuple[str, ...]:
    seen: list[str] = []
    for spec in _MANIFEST.sections:
        if spec.doc not in seen:
            seen.append(spec.doc)
    return tuple(seen)


# ---------------------------------------------------------------------------
# 受管块定位与状态
# ---------------------------------------------------------------------------


def find_block(text: str, key: str) -> tuple[int, int] | None:
    """返回某块起止下标；缺失返回 None，只有开始标记时抛 ValueError。"""
    begin_marker = f"<!-- governance:{key} begin -->"
    end_marker = f"<!-- governance:{key} end -->"
    begin = text.find(begin_marker)
    if begin < 0:
        return None
    end = text.find(end_marker, begin)
    if end < 0:
        raise ValueError(f"受管块 {key} 只有开始标记，缺少结束标记；请手动补全后再同步")
    return begin, end + len(end_marker)


def block_state(text: str, key: str, expected: str) -> str:
    """块状态：missing / dangling / stale / ok。"""
    try:
        span = find_block(text, key)
    except ValueError:
        return "dangling"
    if span is None:
        return "missing"
    start, end = span
    return "ok" if text[start:end] == expected else "stale"


def install_managed(root: str | Path) -> list[str]:
    """按清单写入 A 类文档、guard 钩子、入口主题块与 B 类受管章节。"""
    root = Path(root)
    activate_platform_root(root)
    config = load_config(root)
    errors = doc_matrix_errors(config.doc_matrix)
    if errors:
        raise RuntimeError(
            "governance.toml 的 [[doc_matrix]] 配置非法：" + "；".join(errors)
        )
    actions: list[str] = []

    for spec in _MANIFEST.docs:
        path = root / spec.path
        expected = managed_doc_text(spec.path)
        if not path.exists() or _read_text(path) != expected:
            _write(path, expected)
            actions.append(f"写入 {spec.path}")

    hook_target = root / GUARD_HOOK_TARGET
    hook_expected = guard_hook_text()
    if not hook_target.exists() or _read_text(hook_target) != hook_expected:
        _write(hook_target, hook_expected)
        actions.append(f"写入 {GUARD_HOOK_TARGET}")

    _migrate_legacy_review(root, config, actions)

    for host in _MANIFEST.hosts:
        path = root / host.path
        existed = path.exists()
        current = _read_text(path) if existed else ""
        updated = _upsert_blocks(
            current,
            host=host,
            repo_name=root.name,
            create=not existed,
            config=config,
        )
        if not existed or updated != current:
            _write(path, updated)
            actions.append(f"{'创建' if not existed else '更新'} {host.path}")

    for doc in section_docs():
        path = root / doc
        if not path.exists():
            template = scaffold.template_for(doc)
            if template is None:
                actions.append(f"{doc} 缺失，跳过受管章节")
                continue
            _write(path, template)
            actions.append(f"创建 {doc}（含受管章节）")
        current = _read_text(path)
        updated = current
        for spec in sections_for(doc):
            key, expected = render_section(spec)
            span = find_block(updated, key)
            if span is None:
                updated = updated.rstrip("\n") + "\n\n" + expected + "\n"
            else:
                start, end = span
                if updated[start:end] != expected:
                    updated = updated[:start] + expected + updated[end:]
        if updated != current:
            _write(path, updated)
            actions.append(f"更新 {doc} 的受管章节")
    return actions


def config_draft(repo_name: str) -> str:
    """governance.toml 初稿：回填仓名，其余取自平台示例。"""
    text = EXAMPLE_CONFIG.read_text(encoding="utf-8")
    value = json.dumps(repo_name, ensure_ascii=False)
    updated, count = re.subn(r'(?m)^name = ".*"$', f"name = {value}", text, count=1)
    if count != 1:
        raise RuntimeError("governance.toml.example 缺少 [repo] name 键，无法生成初稿")
    return updated


def init_repo(root: str | Path) -> list[str]:
    """一次性接入：清单骨架 + 配置初稿 + 受管内容。"""
    root = Path(root)
    actions: list[str] = []
    for relative in _MANIFEST.scaffolds:
        path = root / relative
        if path.exists():
            continue
        template = scaffold.template_for(relative)
        if template is None:
            raise KeyError(f"policy/manifest.toml 的骨架 {relative} 没有模板")
        _write(path, template)
        actions.append(f"搭建 {relative}")
    config = root / "governance.toml"
    if not config.exists():
        _write(config, config_draft(root.name))
        actions.append("生成 governance.toml")
    pre_commit = root / scaffold.PRE_COMMIT_FILE
    if not pre_commit.exists():
        _write(pre_commit, scaffold.pre_commit_config())
        actions.append(f"写入 {scaffold.PRE_COMMIT_FILE}")
    else:
        actions.append(f"{scaffold.PRE_COMMIT_FILE} 已存在，未改动")
    settings = root / scaffold.SETTINGS_FILE
    if not settings.exists():
        _write(settings, scaffold.SETTINGS_JSON)
        actions.append(f"写入 {scaffold.SETTINGS_FILE}")
    actions.extend(install_managed(root))
    return actions


def sync_repo(root: str | Path) -> list[str]:
    """平台更新后刷新受管内容；不改配置、骨架文档与受管块之外的正文。"""
    root = Path(root)
    if not (root / "governance.toml").exists():
        raise RuntimeError("未初始化：先运行 governance init --repo <目标仓>")
    return install_managed(root)


def _upsert_blocks(
    text: str,
    *,
    host: HostSpec,
    repo_name: str,
    create: bool,
    config: Config | None = None,
) -> str:
    """替换已有主题块或追加缺失主题块；返回完整的新文件文本。"""
    blocks = tuple(render_block(topic, config) for topic in host.topics)
    if create:
        if host.title:
            return scaffold.command_document(host.title, host.intro, blocks)
        return scaffold.entry_document(repo_name, blocks)
    updated = text
    for topic, expected in zip(host.topics, blocks):
        span = find_block(updated, topic)
        if span is None:
            updated = updated.rstrip("\n") + "\n\n" + expected + "\n"
        else:
            start, end = span
            if updated[start:end] != expected:
                updated = updated[:start] + expected + updated[end:]
    return updated


def _migrate_legacy_review(root: Path, config: Config, actions: list[str]) -> None:
    """一次性把旧审查命令迁到后端命令，保留块外的本仓专属正文。"""
    legacy = root / LEGACY_REVIEW_DOC
    target = root / MIGRATED_REVIEW_DOC
    if not legacy.is_file():
        return
    if target.exists():
        actions.append(
            f"{LEGACY_REVIEW_DOC} 与 {MIGRATED_REVIEW_DOC} 并存；"
            "确认本仓专属内容已迁移后手动删除旧文件"
        )
        return
    try:
        text = _read_text(legacy)
        span = find_block(text, LEGACY_REVIEW_TOPIC)
    except (OSError, UnicodeError, ValueError):
        actions.append(
            f"{LEGACY_REVIEW_DOC} 无法安全迁移；请手动处理后删除旧文件"
        )
        return
    if span is None:
        actions.append(
            f"{LEGACY_REVIEW_DOC} 不含旧审查受管块，无法自动合并；请手动迁移后删除旧文件"
        )
        return
    host = next(
        (item for item in _MANIFEST.hosts if item.path == MIGRATED_REVIEW_DOC),
        None,
    )
    if host is None:
        return
    start, end = span
    owner = _legacy_owner_content(text[:start], text[end:])
    blocks = tuple(render_block(topic, config) for topic in host.topics)
    _write(target, scaffold.command_document(host.title, host.intro, blocks, owner))
    legacy.unlink()
    actions.append(
        f"迁移 {LEGACY_REVIEW_DOC} 到 {MIGRATED_REVIEW_DOC} 并保留块外内容"
    )


def _legacy_owner_content(before: str, after: str) -> str:
    """合并旧命令块外正文；只剥离旧版生成的标题与职责说明，避免重复。"""
    head = before.strip("\n")
    if head.startswith(LEGACY_REVIEW_TITLE):
        head = head[len(LEGACY_REVIEW_TITLE) :].lstrip("\n")
        if head.startswith(LEGACY_REVIEW_INTRO):
            head = head[len(LEGACY_REVIEW_INTRO) :].lstrip("\n")
    parts = (head, after.strip("\n"))
    return "\n\n".join(part for part in parts if part) or scaffold.COMMAND_OWNER


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # 统一 LF：跨平台比对与同步不因换行风格产生假漂移。
    path.write_text(text, encoding="utf-8", newline="\n")