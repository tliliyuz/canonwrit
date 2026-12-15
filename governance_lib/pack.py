"""初始化与同步：按 policy/manifest.toml 分发治理内容。

清单是唯一来源（ADR-0007），分发分四类：
- A 类 `managed_doc`：平台持有全文，`init`/`sync` 逐字下发；
- B 类 `section`：写入 owner 文档的受管章节，块外内容归 owner；
- C 类 `scaffold`：`init` 一次性写入的骨架文档，`sync` 不触碰；
- D 类检查器：由平台执行，消费仓不再复制脚本。

入口短文本来自 `policy/entry/*.md`，渲染成 `AGENTS.md` / `CLAUDE.md` 的主题块；
代码里不再枚举受管内容。`canonwrit.toml` 由 owner 维护，init 只在该文件不存在时
生成初稿；旧配置名 `governance.toml` 已于 ADR-0026 阶段三退役。
"""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from . import scaffold, syncstate
from .config import (
    CONFIG_FILE,
    DEFAULT_LANGUAGE,
    LANGUAGES,
    Config,
    config_path,
    doc_matrix_errors,
    load_config,
    normalize_doc_matrix_path,
)
from .hooks import emit_pre_commit
from .repo import Repo
from .resources import PLATFORM_ROOT

MANIFEST_FILE = PLATFORM_ROOT / "policy" / "manifest.toml"
CONTRACT_DOC = "docs/contracts/canonwrit-toml.md"
ENTRYPOINTS = ("AGENTS.md", "CLAUDE.md")
COMMAND_DIR = ".claude/commands/"
LEGACY_REVIEW_DOC = ".claude/commands/review.md"
LEGACY_REVIEW_TOPIC = "review"
LEGACY_REVIEW_TITLE = "# /review — 代码审查"
LEGACY_REVIEW_INTRO = (
    "按本文件审查当前分支或用户指定范围的改动，输出有证据的分级问题清单。`review`\n"
    "主题块由 `canonwrit sync` 维护，块之外的「本仓专属检查项」归本仓所有。"
)
MIGRATED_REVIEW_DOC = ".claude/commands/backend-review.md"
GUARD_HOOK_TARGET = ".claude/hooks/guard-git-write.py"
GUARD_HOOK_SOURCE = PLATFORM_ROOT / "hooks" / "guard-git-write.py"
EXAMPLE_CONFIG = PLATFORM_ROOT / "canonwrit.toml.example"
DOC_MATRIX_TOPIC = "doc-matrix"
# 受管块标记命名空间（ADR-0026 阶段三）：只识别新名；旧名只用于一次性旧审查迁移。
MARKER_NAMESPACE = "canonwrit"
RETIRED_MARKER_NAMESPACE = "governance"
DOC_MATRIX_OWNER_MARKER = "<!-- canonwrit:doc-matrix:owner -->"


@dataclass(frozen=True)
class LocalizedSource:
    """一个分发单元各语言下的源文件路径；键为语言代码。"""

    paths: dict[str, Path]

    def for_language(self, language: str) -> Path:
        try:
            return self.paths[language]
        except KeyError:
            raise ValueError(
                f"分发单元缺少语言 {language!r} 的源；已声明 {sorted(self.paths)}"
            ) from None

    def languages(self) -> tuple[str, ...]:
        return tuple(self.paths)


@dataclass(frozen=True)
class EntrySpec:
    topic: str
    sources: LocalizedSource


@dataclass(frozen=True)
class ManagedDocSpec:
    path: str
    sources: LocalizedSource


@dataclass(frozen=True)
class SectionSpec:
    doc: str
    topic: str
    sources: LocalizedSource


@dataclass(frozen=True)
class HostSpec:
    path: str
    topics: tuple[str, ...]
    titles: dict[str, str] = field(default_factory=dict)
    intros: dict[str, str] = field(default_factory=dict)

    def title_for(self, language: str) -> str:
        return self.titles.get(language) or self.titles.get(DEFAULT_LANGUAGE, "")

    def intro_for(self, language: str) -> str:
        return self.intros.get(language) or self.intros.get(DEFAULT_LANGUAGE, "")


@dataclass(frozen=True)
class RetireSpec:
    path: str
    superseded_by: str


@dataclass(frozen=True)
class Manifest:
    entries: tuple[EntrySpec, ...]
    docs: tuple[ManagedDocSpec, ...]
    sections: tuple[SectionSpec, ...]
    hosts: tuple[HostSpec, ...]
    scaffolds: tuple[str, ...]
    retires: tuple[RetireSpec, ...]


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


def _localized_text(item: dict, plural: str, singular: str) -> dict[str, str]:
    """宿主的标题/职责说明：接受按语言映射，兼容旧的单值（视为 zh）。"""
    raw = item.get(plural)
    if isinstance(raw, dict):
        return {str(lang): str(value) for lang, value in raw.items()}
    legacy = item.get(singular)
    if isinstance(legacy, str) and legacy:
        return {DEFAULT_LANGUAGE: legacy}
    return {}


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

    def _localized(item: dict) -> LocalizedSource:
        """接受 `sources = {zh=..., en=...}` 映射，兼容旧 `source` 单值（视为 zh）。"""
        if "sources" in item:
            raw = item["sources"]
            paths = {str(lang): _source(str(value)) for lang, value in raw.items()}
        else:
            paths = {DEFAULT_LANGUAGE: _source(str(item["source"]))}
        if not paths:
            raise ValueError("分发单元未声明任何语言源")
        return LocalizedSource(paths)

    entries = tuple(
        EntrySpec(str(item["topic"]), _localized(item))
        for item in data.get("entry", ())
    )
    docs = tuple(
        ManagedDocSpec(str(item["path"]), _localized(item))
        for item in data.get("managed_doc", ())
    )
    sections = tuple(
        SectionSpec(
            str(item["doc"]),
            str(item["topic"]),
            _localized(item),
        )
        for item in data.get("section", ())
    )
    hosts = tuple(
        HostSpec(
            str(item["path"]),
            tuple(str(topic) for topic in item["topics"]),
            _localized_text(item, "titles", "title"),
            _localized_text(item, "intros", "intro"),
        )
        for item in data.get("host", ())
    )
    scaffolds = tuple(str(item["path"]) for item in data.get("scaffold", ()))
    retires = tuple(
        RetireSpec(str(item["path"]).strip(), str(item["superseded_by"]).strip())
        for item in data.get("retire", ())
    )

    _unique([spec.topic for spec in entries], "entry topic")
    _unique([spec.path for spec in docs], "managed_doc path")
    _unique([f"{spec.doc}#{spec.topic}" for spec in sections], "section")
    _unique([host.path for host in hosts], "host path")
    _unique(list(scaffolds), "scaffold path")
    _unique([spec.path for spec in retires], "retire path")
    for host in hosts:
        if host.path.startswith(COMMAND_DIR) and not (host.titles and host.intros):
            raise ValueError(f"命令宿主 {host.path} 必须声明 title 与 intro")
    _validate_retires(retires, docs, sections, hosts, scaffolds)
    return Manifest(entries, docs, sections, hosts, scaffolds, retires)


def _validate_retires(
    retires: tuple[RetireSpec, ...],
    docs: tuple[ManagedDocSpec, ...],
    sections: tuple[SectionSpec, ...],
    hosts: tuple[HostSpec, ...],
    scaffolds: tuple[str, ...],
) -> None:
    """退役路径必须是仓内相对 POSIX 路径，且不得与分发单元重叠。"""
    distributed = (
        {spec.path for spec in docs}
        | {spec.doc for spec in sections}
        | {host.path for host in hosts}
        | set(scaffolds)
    )
    for spec in retires:
        parts = PurePosixPath(spec.path).parts
        if (
            not spec.path
            or spec.path.startswith("/")
            or "\\" in spec.path
            or ".." in parts
        ):
            raise ValueError(
                f"policy/manifest.toml 中 retire path 必须是仓内相对 POSIX 路径：{spec.path!r}"
            )
        if not spec.superseded_by:
            raise ValueError(
                f"policy/manifest.toml 中 retire 条目 {spec.path} 缺少 superseded_by"
            )
        if spec.path in distributed:
            raise ValueError(
                f"policy/manifest.toml 中 retire 路径与分发单元重叠：{spec.path}"
            )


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


def retirements() -> tuple[RetireSpec, ...]:
    return _MANIFEST.retires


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


def entry_text(topic: str, language: str = DEFAULT_LANGUAGE) -> str:
    """入口主题的正文；缺失或为空说明清单与源文件不一致。"""
    text = entry_spec(topic).sources.for_language(language).read_text(encoding="utf-8")
    text = text.strip("\n")
    if not text:
        raise ValueError(f"入口主题 {topic}（{language}）的源文件为空")
    return text


def render_block(topic: str, config: Config | None = None) -> str:
    """渲染主题受管块；检查与测试共用此口径。

    `doc-matrix` 会按 `config.doc_matrix` 注入本仓登记表，并让同主题行覆盖平台行；
    其余主题与配置无关，保持平台原文。语言取自 `config.language`（缺省中文）。
    """
    language = config.language if config is not None else DEFAULT_LANGUAGE
    text = entry_text(topic, language)
    if topic == DOC_MATRIX_TOPIC:
        text = _render_doc_matrix(text, config, language)
    ns = MARKER_NAMESPACE
    begin = f"<!-- {ns}:{topic} begin -->"
    end = f"<!-- {ns}:{topic} end -->"
    return f"{begin}\n{text}\n{end}"


# 文档矩阵表的表头、本仓登记区标题与说明随语言，其余结构一致（ADR-0028）。
DOC_MATRIX_TABLE_HEADER = {
    "zh": "| 主题 | 唯一权威来源 |",
    "en": "| Topic | Single source of truth |",
}
DOC_MATRIX_OWNER_HEADING = {
    "zh": "### 本仓登记",
    "en": "### Repository registrations",
}
DOC_MATRIX_OWNER_INTRO = {
    "zh": (
        "以下由 `canonwrit.toml` 的 `[[doc_matrix]]` 登记，`canonwrit sync` 渲染；"
        "同主题覆盖平台行。"
    ),
    "en": (
        "Registered in `canonwrit.toml`'s `[[doc_matrix]]` and rendered by "
        "`canonwrit sync`; a same-topic row overrides the platform row."
    ),
}


def _render_doc_matrix(
    text: str, config: Config | None, language: str = DEFAULT_LANGUAGE
) -> str:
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
    lines = _filter_platform_matrix_rows(lines, owner_topics, language)
    index = lines.index(DOC_MATRIX_OWNER_MARKER)
    if rows:
        lines[index] = _doc_matrix_owner_section(rows, language)
    else:
        del lines[index]
        if 0 < index < len(lines) and lines[index - 1] == "" and lines[index] == "":
            del lines[index]
    return "\n".join(lines)


def _filter_platform_matrix_rows(
    lines: list[str], owner_topics: set[str], language: str = DEFAULT_LANGUAGE
) -> list[str]:
    """去掉被本仓登记覆盖的平台行；无覆盖时原样返回。"""
    if not owner_topics:
        return lines
    header = DOC_MATRIX_TABLE_HEADER.get(language, DOC_MATRIX_TABLE_HEADER["zh"])
    # 中文表头兼容旧稿；英文矩阵用英文表头，二者都允许按需定位。
    candidates = [header, DOC_MATRIX_TABLE_HEADER["zh"]]
    start = None
    for candidate in candidates:
        try:
            start = lines.index(candidate)
            break
        except ValueError:
            continue
    if start is None:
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


def _doc_matrix_owner_section(rows, language: str = DEFAULT_LANGUAGE) -> str:
    body = "\n".join(
        f"| {row.topic.strip()} | `{normalize_doc_matrix_path(row.doc)}` |"
        for row in rows
    )
    heading = DOC_MATRIX_OWNER_HEADING.get(language, DOC_MATRIX_OWNER_HEADING["zh"])
    intro = DOC_MATRIX_OWNER_INTRO.get(language, DOC_MATRIX_OWNER_INTRO["zh"])
    header = DOC_MATRIX_TABLE_HEADER.get(language, DOC_MATRIX_TABLE_HEADER["zh"])
    return (
        f"{heading}\n\n"
        f"{intro}\n\n"
        f"{header}\n"
        "|---|---|\n"
        f"{body}"
    )


def managed_blocks(
    topics: tuple[str, ...] = ENTRY_TOPICS, config: Config | None = None
) -> tuple[str, ...]:
    """按清单顺序渲染一组主题块。"""
    return tuple(render_block(topic, config) for topic in topics)


def managed_doc_text(relative: str, language: str = DEFAULT_LANGUAGE) -> str:
    """A 类受管文档的平台版本。"""
    for spec in _MANIFEST.docs:
        if spec.path == relative:
            return spec.sources.for_language(language).read_text(encoding="utf-8")
    raise KeyError(f"policy/manifest.toml 未登记受管文档：{relative}")


def contract_doc_text() -> str:
    return managed_doc_text(CONTRACT_DOC)


def guard_hook_text() -> str:
    return GUARD_HOOK_SOURCE.read_text(encoding="utf-8")


def section_text(spec: SectionSpec, language: str = DEFAULT_LANGUAGE) -> str:
    text = spec.sources.for_language(language).read_text(encoding="utf-8").strip("\n")
    if not text:
        raise ValueError(f"受管章节 {spec.doc}#{spec.topic}（{language}）的源文件为空")
    return text


def render_section(
    spec: SectionSpec, language: str = DEFAULT_LANGUAGE
) -> tuple[str, str]:
    """B 类受管章节的块名与期望文本。"""
    key = f"section:{spec.topic}"
    ns = MARKER_NAMESPACE
    return key, f"<!-- {ns}:{key} begin -->\n{section_text(spec, language)}\n<!-- {ns}:{key} end -->"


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


def find_block(
    text: str, key: str, namespace: str = MARKER_NAMESPACE
) -> tuple[int, int] | None:
    """返回某块起止下标；缺失返回 None，只有开始标记时抛 ValueError。

    只识别新命名空间（ADR-0026 阶段三）：旧命名空间的块不再算受管块。
    一次性旧审查文件迁移可显式传 `namespace=RETIRED_MARKER_NAMESPACE`。
    """
    begin_marker = f"<!-- {namespace}:{key} begin -->"
    end_marker = f"<!-- {namespace}:{key} end -->"
    begin = text.find(begin_marker)
    if begin < 0:
        return None
    end = text.find(end_marker, begin)
    if end < 0:
        raise ValueError(
            f"受管块 {key} 只有开始标记，缺少结束标记；请手动补全后再同步"
        )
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


def _reject_retired_markers(text: str, path: str) -> None:
    """受管宿主或章节文档仍含旧标记命名空间时拒绝同步。

    ADR-0026 阶段三只识别新命名空间；旧标记块会被当成普通正文，继续同步会在
    文件末尾追加同名新块造成内容重复，因此直接报错，要求 owner 先把旧标记
    改成 `canonwrit:` 再同步。
    """
    marker = f"<!-- {RETIRED_MARKER_NAMESPACE}:"
    if marker in text:
        raise RuntimeError(
            f"{path} 仍含旧命名空间的受管块标记（{marker} …）；"
            "请把旧标记改成 canonwrit: 后重新运行 canonwrit sync"
        )


def install_managed(
    root: str | Path,
    *,
    preserve_managed_docs: tuple[str, ...] = (),
    approve_doc: tuple[str, ...] | None = None,
) -> list[str]:
    """按清单写入 A 类文档、guard 钩子、入口主题块与 B 类受管章节。"""
    root = Path(root)
    platform_root = activate_platform_root(root)
    config = load_config(root)
    language = config.language
    errors = doc_matrix_errors(config.doc_matrix)
    if errors:
        raise RuntimeError(
            "仓库配置（canonwrit.toml）的 [[doc_matrix]] 配置非法：" + "；".join(errors)
        )
    actions: list[str] = []
    approvals = None if approve_doc is None else _normalized_approvals(approve_doc)

    def _approved(relative: str, authority: bool) -> bool:
        """新建权威文档须在批准集合内；非权威文档不受限制。"""
        return approvals is None or relative in approvals or not authority

    for spec in _MANIFEST.docs:
        path = root / spec.path
        if (
            not path.exists()
            and spec.path not in preserve_managed_docs
            and not _approved(spec.path, True)
        ):
            actions.append(f"未创建未经负责人批准的权威文档 {spec.path}")
            continue
        if spec.path in preserve_managed_docs:
            actions.append(f"保留待人工归并的旧文档 {spec.path}")
            continue
        expected = managed_doc_text(spec.path, language)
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
        if existed:
            _reject_retired_markers(current, host.path)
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
            template = scaffold.template_for(
                doc, language, platform_root=platform_root
            )
            if template is None:
                actions.append(f"{doc} 缺失，跳过受管章节")
                continue
            if not _approved(doc, _is_authority_template(template)):
                actions.append(f"未创建未经负责人批准的权威文档 {doc}")
                continue
            _write(path, template)
            actions.append(f"创建 {doc}（含受管章节）")
        current = _read_text(path)
        _reject_retired_markers(current, doc)
        updated = current
        for spec in sections_for(doc):
            key, expected = render_section(spec, language)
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


def config_draft(
    repo_name: str,
    language: str = DEFAULT_LANGUAGE,
    *,
    authority_docs: tuple[str, ...] | None = None,
) -> str:
    """canonwrit.toml 初稿：回填仓名与语言，其余取自平台示例。"""
    text = EXAMPLE_CONFIG.read_text(encoding="utf-8")
    value = json.dumps(repo_name, ensure_ascii=False)
    updated, count = re.subn(r'(?m)^name = ".*"$', f"name = {value}", text, count=1)
    if count != 1:
        raise RuntimeError("canonwrit.toml.example 缺少 [repo] name 键，无法生成初稿")
    lang_value = json.dumps(language, ensure_ascii=False)
    updated, lang_count = re.subn(
        r'(?m)^language = ".*"$', f"language = {lang_value}", updated, count=1
    )
    if lang_count != 1:
        raise RuntimeError("canonwrit.toml.example 缺少顶层 language 键，无法生成初稿")
    if authority_docs is not None:
        authority_value = json.dumps(list(authority_docs), ensure_ascii=False)
        updated, authority_count = re.subn(
            r"(?m)^authority_docs = .*?$",
            f"authority_docs = {authority_value}",
            updated,
            count=1,
        )
        if authority_count != 1:
            raise RuntimeError(
                "canonwrit.toml.example 缺少 authority_docs 键，无法生成初稿"
            )
    return updated


def init_repo(
    root: str | Path,
    language: str = DEFAULT_LANGUAGE,
    *,
    preserve_managed_docs: tuple[str, ...] = (),
    approve_doc: tuple[str, ...] | None = None,
) -> list[str]:
    """一次性接入：清单骨架 + 配置初稿 + 受管内容。

    语言只有一处真源：仓级 `canonwrit.toml` 的 `language`。`language` 参数只用于
    首次生成配置初稿；配置已存在时一律以仓声明为准（ADR-0028）。
    """
    root = Path(root)
    platform_root = activate_platform_root(root)
    actions: list[str] = []
    approvals = None if approve_doc is None else _normalized_approvals(approve_doc)
    pending = pending_authority_docs(root, language)
    unapproved = sorted(pending - approvals) if approvals is not None else []
    config = root / CONFIG_FILE
    if config_path(root) is None:
        approved_pending = pending - set(unapproved)
        _write(
            config,
            config_draft(
                root.name,
                language,
                authority_docs=(
                    None if approvals is None else tuple(sorted(approved_pending))
                ),
            ),
        )
        actions.append(f"生成 {CONFIG_FILE}")
    language = load_config(root).language
    for relative in _MANIFEST.scaffolds:
        path = root / relative
        if path.exists():
            continue
        if relative in unapproved:
            actions.append(f"未创建未经负责人批准的权威文档 {relative}")
            continue
        template = scaffold.template_for(relative, language, platform_root=platform_root)
        if template is None:
            raise KeyError(f"policy/manifest.toml 的骨架 {relative}（{language}）没有模板")
        _write(path, template)
        actions.append(f"搭建 {relative}")
    pre_commit = root / scaffold.PRE_COMMIT_FILE
    if not pre_commit.exists():
        _write(pre_commit, scaffold.pre_commit_config(language))
        actions.append(f"写入 {scaffold.PRE_COMMIT_FILE}")
    else:
        actions.append(f"{scaffold.PRE_COMMIT_FILE} 已存在，未改动")
    settings = root / scaffold.SETTINGS_FILE
    if not settings.exists():
        _write(settings, scaffold.SETTINGS_JSON)
        actions.append(f"写入 {scaffold.SETTINGS_FILE}")
    actions.extend(
        install_managed(
            root,
            preserve_managed_docs=preserve_managed_docs,
            approve_doc=approve_doc,
        )
    )
    syncstate.write_baseline(root, language)
    return actions


def pending_authority_docs(root: str | Path, language: str | None = None) -> set[str]:
    """列出 init/adopt 将新建且属于权威文档的路径，ADR 不在范围内。"""
    root = Path(root)
    platform_root = activate_platform_root(root)
    if language is None:
        language = load_config(root).language if config_path(root) else DEFAULT_LANGUAGE
    pending = {spec.path for spec in _MANIFEST.docs if not (root / spec.path).exists()}
    for relative in _MANIFEST.scaffolds:
        if (root / relative).exists() or relative.startswith(EXEMPT_AUTHORITY_PREFIXES):
            continue
        if relative.rsplit("/", 1)[-1].lower() in EXEMPT_AUTHORITY_NAMES:
            continue
        template = scaffold.template_for(relative, language, platform_root=platform_root)
        if template is not None and _is_authority_template(template):
            pending.add(relative)
    return pending


EXEMPT_AUTHORITY_PREFIXES = ("docs/plans/", "docs/decisions/", "docs/changelog.md")
EXEMPT_AUTHORITY_NAMES = ("readme.md", "agents.md", "claude.md")


def _normalized_approvals(approvals: tuple[str, ...]) -> set[str]:
    """审批路径统一为仓库相对 POSIX 路径。"""
    return {
        path.replace("\\", "/").removeprefix("./") for path in approvals if path
    }


def _is_authority_template(template: str) -> bool:
    """与 new_authority_doc 检查使用相同的权威元数据判据。"""
    head = "\n".join(template.split("\n")[:40])
    return any(f"| {label} |" in head for label in ("适用范围", "Scope"))


# ---------------------------------------------------------------------------
# 退役通道（ADR-0007）
# ---------------------------------------------------------------------------

RETIRE_HOOK_FILE = ".pre-commit-config.yaml"


def retire_superseded(root: str | Path) -> list[str]:
    """删除 `[[retire]]` 登记的消费仓同源旧内容（脚本或文档），并清理对它的引用。

    同源关系由负责人在清单登记，本函数只处理精确路径，不做相似度扫描。钩子配置里的
    引用按位置区别处理：非 exclude 字段引用旧路径的整条钩子删除；exclude 里旧路径的
    分支就地剪除，其余分支与 owner 自有内容保持不变（ADR-0007、ADR-0011）。
    """
    root = Path(root)
    activate_platform_root(root)
    actions: list[str] = []
    for spec in _MANIFEST.retires:
        path = root / spec.path
        if path.is_file():
            path.unlink()
            actions.append(f"退役 {spec.path}（同源：{spec.superseded_by}）")

    hook_path = root / RETIRE_HOOK_FILE
    if not hook_path.exists():
        return actions
    text = _read_text(hook_path)
    updated, removed, pruned, warnings = prune_retired_references(text)
    if updated != text:
        _write(hook_path, updated)
    if removed:
        actions.append(f"移除 {removed} 个引用已退役内容的 pre-commit 钩子")
    if pruned:
        actions.append(
            f"清理 {RETIRE_HOOK_FILE} 的 exclude 中已退役路径：{'、'.join(pruned)}"
        )
    actions.extend(f"{RETIRE_HOOK_FILE} 的 exclude 未清理：{item}" for item in warnings)
    return actions


def retire_markers(path: str) -> tuple[str, str]:
    """退役路径在钩子配置里的两种写法：字面路径与正则转义路径。"""
    return path, _escape_path(path)


def prune_retired_references(text: str) -> tuple[str, int, list[str], list[str]]:
    """按退役台账清理钩子配置里的旧内容引用。

    返回 (新文本, 删除的钩子数, 剪除的退役路径, 未清理提示)。
    """
    paths = tuple(spec.path for spec in _MANIFEST.retires)
    markers = tuple(marker for path in paths for marker in retire_markers(path))
    updated, removed = remove_hook_entries(text, markers)
    updated, pruned, warnings = prune_retired_hook_excludes(updated, paths)
    return updated, removed, pruned, warnings


def remove_hook_entries(text: str, markers: tuple[str, ...]) -> tuple[str, int]:
    """删除块内命中 markers 的 pre-commit 钩子条目（含所属缩进块）。

    `exclude:` 行不参与匹配：排除清单里的旧路径由 `prune_retired_hook_excludes`
    就地剪除分支，不能因此删掉整条钩子。
    """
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
            body = "\n".join(
                item for item in block if not _HOOK_EXCLUDE_RE.match(item)
            )
            if not any(marker in body for marker in markers):
                kept.extend(block)
            else:
                removed += 1
            continue
        kept.append(line)
        index += 1
    return "\n".join(kept), removed


def sync_repo(root: str | Path) -> list[str]:
    """平台更新后刷新受管内容，并输出相对上次 sync 的逐仓差异。

    先按清单 `[[retire]]` 删除同源存量脚本并移除引用钩子（ADR-0007），再刷新受管
    内容，并只校正受管排除清单（ADR-0011）。骨架文档与受管块之外的正文不改；
    `canonwrit.toml` 不改；受管宿主或章节仍含旧命名空间标记时直接报错，不自动
    重复追加块（ADR-0026 阶段三）。仅把新增受管文档补入 `end-of-file-fixer` 的
    exclude，保证 `contract_pack` 的逐字比对前提。收尾读写
    `.governance-syncstate.json` 内容基线并附带差异行（ADR-0025），差异供负责人
    汇报、语义由执行会话补述。
    """
    root = Path(root)
    if config_path(root) is None:
        raise RuntimeError("未初始化：先运行 canonwrit init --repo <目标仓>")
    actions: list[str] = []
    baseline = syncstate.read_baseline(root)
    config = load_config(root)
    language = config.language
    actions.extend(retire_superseded(root))
    actions.extend(
        install_managed(root, approve_doc=_approved_for_sync(root, config))
    )
    actions.extend(_sync_eof_exclude(root))
    diff = syncstate.diff_against_baseline(baseline, language)
    actions.extend(f"相对上次 sync：{line}" for line in diff)
    syncstate.write_baseline(root, language)
    return actions


def _approved_for_sync(root: str | Path, config: Config) -> tuple[str, ...]:
    """sync 只重建已登记或此前已接收的文档，不静默新增权威文档。"""
    approved = set(config.authority_docs)
    head = Repo(root).head_files()
    if head is not None:
        approved.update(head)
    return tuple(sorted(approved))


# ---------------------------------------------------------------------------
# pre-commit 钩子排除（ADR-0011）
# ---------------------------------------------------------------------------

_HOOK_EXCLUDE_RE = re.compile(r"^(\s*)exclude:\s*(.*)$")
_QUOTE_CHARS = ("'", '"')


def managed_exclude_entries() -> tuple[str, ...]:
    """end-of-file-fixer 必须排除的受管路径：全部 A 类文档与 guard 钩子。

    平台源可能没有结尾换行，钩子补换行会让 `contract_pack` 永久判漂移。
    """
    return (*(spec.path for spec in _MANIFEST.docs), GUARD_HOOK_TARGET)


def _hook_block_end(lines: list[str], start: int) -> int:
    """从 `- id:` 行起按缩进确定钩子条目的结束下标（不含）。"""
    indent = lines[start][: len(lines[start]) - len(lines[start].lstrip())]
    end = start + 1
    while end < len(lines) and lines[end].strip() and lines[end].startswith(indent + "  "):
        end += 1
    return end


def _field_indent(lines: list[str], start: int) -> str:
    return lines[start][: len(lines[start]) - len(lines[start].lstrip())] + "  "


def _exclude_line_index(block: list[str]) -> int | None:
    for index, line in enumerate(block[1:], 1):
        if _HOOK_EXCLUDE_RE.match(line):
            return index
    return None


def ensure_hook_exclude(text: str, hook_id: str, exclude: str) -> tuple[str, bool]:
    """钩子条目没有 exclude 行时追加给定正则；已有 exclude 原样保留。

    用于 adopt 首次注入 ruff 的目录排除；受管路径的增量校正见
    `ensure_managed_eof_exclude`。
    """
    lines = text.split("\n")
    out: list[str] = []
    changed = False
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.strip() != f"- id: {hook_id}":
            out.append(line)
            index += 1
            continue
        end = _hook_block_end(lines, index)
        block = lines[index:end]
        out.extend(block)
        if _exclude_line_index(block) is None:
            out.append(f"{_field_indent(lines, index)}exclude: {exclude}")
            changed = True
        index = end
    return "\n".join(out), changed


def ensure_managed_eof_exclude(text: str) -> tuple[str, bool, str | None]:
    """把受管路径并入 end-of-file-fixer 的 exclude；只增不减，幂等。

    返回 (新文本, 是否修改, 提示)。已有 exclude 覆盖全部受管路径时不改动；
    格式无法安全合并时不改写并返回提示，交由人工处理（ADR-0011）。
    """
    entries = managed_exclude_entries()
    lines = text.split("\n")
    out: list[str] = []
    changed = False
    warning: str | None = None
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.strip() != "- id: end-of-file-fixer":
            out.append(line)
            index += 1
            continue
        end = _hook_block_end(lines, index)
        block = lines[index:end]
        exclude_index = _exclude_line_index(block)
        if exclude_index is None:
            block.append(f"{_field_indent(lines, index)}exclude: {_render_exclude(entries)}")
            changed = True
        else:
            indent, value = _HOOK_EXCLUDE_RE.match(block[exclude_index]).groups()
            merged, reason = _merge_exclude(value.strip(), entries)
            if merged is not None:
                block[exclude_index] = f"{indent}exclude: {merged}"
                changed = True
            elif reason is not None:
                warning = warning or reason
        out.extend(block)
        index = end
    return "\n".join(out), changed, warning


def _merge_exclude(
    value: str, entries: tuple[str, ...] | list[str]
) -> tuple[str | None, str | None]:
    """并入未被现有 exclude 覆盖的受管路径；返回 (新值, 无法合并的原因)。"""
    if not value:
        return _render_exclude(entries), None
    quote, body = _split_quotes(value)
    try:
        pattern = re.compile(body)
    except re.error:
        return None, f"exclude 正则无法解析：{value}"
    missing = [entry for entry in entries if not pattern.search(entry)]
    if not missing:
        return None, None
    parts = _wrapped_alternatives(body)
    if parts is None:
        return None, f"exclude 格式无法安全追加受管路径：{value}"
    parts.extend(_escape_path(entry) for entry in missing)
    return f"{quote}^({'|'.join(parts)})${quote}", None


def _split_quotes(value: str) -> tuple[str, str]:
    """拆出 YAML 引号；未成对时按无引号处理，交给正则编译判定。"""
    if len(value) >= 2 and value[0] in _QUOTE_CHARS and value[-1] == value[0]:
        return value[0], value[1:-1]
    return "", value


def _wrapped_alternatives(body: str) -> list[str] | None:
    """拆 `^(a|b)$` 的顶层分支；不是该形态或括号不配对时返回 None。"""
    if not body.startswith("^(") or not body.endswith(")$"):
        return None
    return _split_top_level(body[2:-2])


def _split_top_level(expression: str) -> list[str] | None:
    """按顶层 `|` 切分正则分支；嵌套组、字符类与转义内部不切。"""
    parts: list[str] = []
    current: list[str] = []
    depth = 0
    in_class = False
    escaped = False
    for char in expression:
        if escaped:
            current.append(char)
            escaped = False
            continue
        if char == "\\":
            current.append(char)
            escaped = True
            continue
        if in_class:
            current.append(char)
            if char == "]":
                in_class = False
            continue
        if char == "[":
            in_class = True
            current.append(char)
            continue
        if char == "(":
            depth += 1
            current.append(char)
            continue
        if char == ")":
            depth -= 1
            if depth < 0:
                return None
            current.append(char)
            continue
        if char == "|" and depth == 0:
            parts.append("".join(current))
            current = []
            continue
        current.append(char)
    if depth != 0 or in_class or escaped:
        return None
    parts.append("".join(current))
    return parts


def _render_exclude(entries: tuple[str, ...] | list[str]) -> str:
    return "^(" + "|".join(_escape_path(entry) for entry in entries) + ")$"


def _escape_path(entry: str) -> str:
    # 保留路径中的连字符可读性，只转义正则元字符。
    return re.escape(entry).replace(r"\-", "-")


def _branch_references(branch: str, targets: dict[str, str]) -> bool:
    """分支是否以某个退役路径开头且仍能匹配该路径。

    只覆盖「是旧路径的写法变体」的情形：`governance-toml.md.bak` 不是旧路径，
    `docs/contracts/.*` 这类宽泛写法也不是，都不提示。
    """
    normalized = branch.replace("\\", "")
    for path in targets:
        if not normalized.startswith(path):
            continue
        try:
            if re.search(branch, path):
                return True
        except re.error:
            continue
    return False


def prune_retired_hook_excludes(
    text: str, paths: tuple[str, ...] | list[str]
) -> tuple[str, list[str], list[str]]:
    """从钩子 exclude 正则中剪除已退役路径的分支。

    只剪除与退役路径完全相等的分支（字面写法或正则转义写法），其余分支原样保留；
    整行只剩退役分支时删除该行。分支边界无法安全判定时原样保留并给出提示，交由人工
    处理（ADR-0007、ADR-0011）。

    返回 (新文本, 剪除的退役路径, 未清理提示)。
    """
    targets = {path.replace("\\", ""): path for path in paths}
    markers = [marker for path in paths for marker in retire_markers(path)]
    if not targets:
        return text, [], []
    lines = text.split("\n")
    out: list[str] = []
    pruned: list[str] = []
    warnings: list[str] = []
    for line in lines:
        match = _HOOK_EXCLUDE_RE.match(line)
        if not match:
            out.append(line)
            continue
        indent, value = match.groups()
        quote, body = _split_quotes(value.strip())
        parts = _wrapped_alternatives(body)
        wrapped = parts is not None
        if parts is None:
            parts = _split_top_level(body)
        if parts is None:
            if any(marker in body for marker in markers):
                warnings.append(f"exclude 格式无法安全解析：{value.strip()}")
            out.append(line)
            continue
        kept = [item for item in parts if item.replace("\\", "") not in targets]
        if len(kept) == len(parts):
            if any(_branch_references(item, targets) for item in parts):
                warnings.append(f"exclude 含退役路径但不是独立分支：{value.strip()}")
            out.append(line)
            continue
        for item in parts:
            key = item.replace("\\", "")
            if key in targets and targets[key] not in pruned:
                pruned.append(targets[key])
        if not kept:
            continue
        joined = "|".join(kept)
        rendered = f"^({joined})$" if wrapped else joined
        out.append(f"{indent}exclude: {quote}{rendered}{quote}")
    return "\n".join(out), pruned, warnings


def _sync_eof_exclude(root: Path) -> list[str]:
    path = root / scaffold.PRE_COMMIT_FILE
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    updated, changed, warning = ensure_managed_eof_exclude(text)
    if changed:
        _write(path, updated)
        return [f"更新 {scaffold.PRE_COMMIT_FILE} 的 end-of-file-fixer 受管排除"]
    if warning:
        return [f"{scaffold.PRE_COMMIT_FILE} 的 end-of-file-fixer 排除未校正：{warning}"]
    return []


def _upsert_blocks(
    text: str,
    *,
    host: HostSpec,
    repo_name: str,
    create: bool,
    config: Config | None = None,
) -> str:
    """替换已有主题块或追加缺失主题块；返回完整的新文件文本。"""
    language = config.language if config is not None else DEFAULT_LANGUAGE
    platform_root = active_platform_root()
    blocks = tuple(render_block(topic, config) for topic in host.topics)
    if create:
        if host.title_for(language):
            return scaffold.command_document(
                host.title_for(language),
                host.intro_for(language),
                blocks,
                language=language,
                platform_root=platform_root,
            )
        return scaffold.entry_document(
            repo_name, blocks, language=language, platform_root=platform_root
        )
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
        span = find_block(text, LEGACY_REVIEW_TOPIC, namespace=RETIRED_MARKER_NAMESPACE)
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
    language = config.language
    _write(
        target,
        scaffold.command_document(
            host.title_for(language),
            host.intro_for(language),
            blocks,
            owner,
            language=language,
            platform_root=active_platform_root(),
        ),
    )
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
