"""治理配置：pack 默认值 + 仓库 canonwrit.toml 覆盖。

配置分三层：
- L0 基线规则（policy/）不参与解析，是文本约束；
- L1 技术包（packs/<pack>.toml）提供工具链与原子层默认值；
- L2 仓库事实（canonwrit.toml）覆盖同名键。

只使用标准库 `tomllib`，不引入第三方依赖。
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .resources import PLATFORM_ROOT

# 配置文件名（ADR-0026 阶段三）：只读 canonwrit.toml，平台不改写 owner 配置。
CONFIG_FILE = "canonwrit.toml"

# 分发语言：仓级声明，缺省中文；英文是派生译本，中文原件仍为权威（ADR-0028）。
LANGUAGES: tuple[str, ...] = ("zh", "en")
DEFAULT_LANGUAGE = "zh"

DEFAULT_LAYERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "config",
        (
            "pyproject.toml",
            "requirements.txt",
            ".env.example",
            "Dockerfile",
            "docker-compose.yml",
            "alembic.ini",
        ),
    ),
    ("infra", ("app/infra/", "gateway/")),
    ("models", ("app/models/", "db/migrations/")),
    (
        "service",
        (
            "app/services/",
            "app/tasks/",
            "app/tools/",
            "app/agent/",
            "app/core/",
            "app/dao/",
            "app/utils/",
            "app/cli.py",
        ),
    ),
    (
        "api",
        (
            "app/routers/",
            "app/schemas/",
            "app/middleware/",
            "app/main.py",
            "app/dependencies.py",
            "app/capabilities.py",
        ),
    ),
    ("tests", ("tests/",)),
    ("docs", ("docs/", "policy/", "*.md", "AGENTS.md", "CLAUDE.md", "README.md")),
    (
        "ci",
        (
            "scripts/",
            ".github/",
            ".claude/",
            ".pre-commit-config.yaml",
            ".gitignore",
            ".gitattributes",
            ".editorconfig",
        ),
    ),
)


@dataclass(frozen=True)
class DocMatrixRow:
    """`canonwrit.toml` 的 `[[doc_matrix]]` 行：本仓权威文档矩阵的补充或覆盖。"""

    topic: str
    doc: str


@dataclass(frozen=True)
class Config:
    name: str = "governance-platform"
    pack: str = "python-service"
    language: str = DEFAULT_LANGUAGE
    branches_integration: str = "dev"
    excluded_prefixes: tuple[str, ...] = ()
    numbered_docs: tuple[str, ...] = ()
    authority_docs: tuple[str, ...] = ()
    doc_matrix: tuple[DocMatrixRow, ...] = ()
    history_docs: tuple[str, ...] = ("docs/changelog.md",)
    deprecated_docs: tuple[str, ...] = ()
    decisions_dir: str = "docs/decisions"
    env_example: str = ".env.example"
    environment_doc: str = "docs/tech/environment.md"
    env_local: str = ".env"
    env_scan_exclude: tuple[str, ...] = ()
    layers: tuple[tuple[str, tuple[str, ...]], ...] = DEFAULT_LAYERS
    closing_layers: frozenset[str] = frozenset({"tests", "docs"})
    max_implementation_layers: int = 1
    disabled_checks: tuple[str, ...] = ()
    toolchain: dict[str, str] = field(default_factory=dict)
    business_timezone: str = ""
    time_forbid: tuple[tuple[str, tuple[str, ...], str], ...] = ()
    time_allow_paths: tuple[str, ...] = ()
    entry_max_lines: int = 120
    entry_max_owner_lines: int = 40


def _read_toml(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def _layers_from_toml(data: dict) -> tuple[tuple[str, tuple[str, ...]], ...] | None:
    entries = data.get("layer")
    if not entries:
        return None
    return tuple(
        (entry["name"], tuple(entry.get("patterns", ()))) for entry in entries
    )


def config_path(repo_root: str | Path) -> Path | None:
    """仓库实际使用的配置文件：canonwrit.toml；不存在时返回 None。

    旧配置名 `governance.toml` 已于 ADR-0026 阶段三退役，不再回退读取。
    """
    repo_root = Path(repo_root)
    preferred = repo_root / CONFIG_FILE
    if preferred.exists():
        return preferred
    return None


def load_config(repo_root: str | Path) -> Config:
    """读取仓库治理配置；缺失时回落到默认技术包。"""
    repo_root = Path(repo_root).resolve()
    repo_data: dict = {}
    path = config_path(repo_root)
    if path is not None:
        repo_data = _read_toml(path)

    repo_section = repo_data.get("repo", {})
    pack = repo_section.get("pack", "python-service")
    pack_path = PLATFORM_ROOT / "packs" / f"{pack}.toml"
    pack_data = _read_toml(pack_path) if pack_path.exists() else {}
    # 仓库文件的顶层键优先；pack 与仓库文件中「误写在 [checks] 等段内」的顶层键
    # 也被兼容读取，避免 TOML 键序错误导致配置静默丢失。
    for section in (pack_data, repo_data):
        for key in ("excluded_prefixes", "numbered_docs", "authority_docs", "history_docs",
                    "deprecated_docs", "decisions_dir", "env_example", "environment_doc",
                    "env_local", "env_scan_exclude"):
            if key not in repo_data and key in section.get("checks", {}):
                repo_data.setdefault(key, section["checks"][key])

    atomic_section = repo_data.get("atomic", {})
    pack_atomic = pack_data.get("atomic", {})
    layers = (
        _layers_from_toml(atomic_section)
        or _layers_from_toml(pack_atomic)
        or DEFAULT_LAYERS
    )
    closing = atomic_section.get("closing_layers") or pack_atomic.get(
        "closing_layers", ["tests", "docs"]
    )
    max_layers = atomic_section.get("max_implementation_layers") or pack_atomic.get(
        "max_implementation_layers", 1
    )

    toolchain = dict(pack_data.get("toolchain", {}))
    toolchain.update(repo_data.get("toolchain", {}))

    time_pack = pack_data.get("time", {})
    time_repo = repo_data.get("time", {})
    time_data = {**time_pack, **time_repo}
    default_globs = ("*.py", "*.ts", "*.tsx", "*.js", "*.jsx")
    time_forbid = tuple(
        (
            str(entry["pattern"]),
            tuple(entry.get("globs", default_globs)),
            str(entry.get("message", "")),
        )
        for section in (time_pack, time_repo)
        for entry in section.get("forbid", ())
        if entry.get("pattern")
    )
    time_allow_paths = tuple(
        [*time_pack.get("allow_paths", ()), *time_repo.get("allow_paths", ())]
    )

    def _key(name: str, default):
        value = repo_data.get(name)
        if value is None:
            value = pack_data.get(name)
        return default if value is None else value

    entrypoints = repo_data.get("entrypoints", {})
    entry_max_lines = int(entrypoints.get("max_lines", Config.entry_max_lines))
    entry_max_owner_lines = int(
        entrypoints.get("max_owner_lines", Config.entry_max_owner_lines)
    )

    language = str(repo_data.get("language", DEFAULT_LANGUAGE)).strip() or DEFAULT_LANGUAGE
    if language not in LANGUAGES:
        raise ValueError(
            "canonwrit.toml 的 language 必须是 " + "/".join(LANGUAGES)
            + f"，实际为 {language!r}；请 owner 手工修正"
        )

    branch_raw = str(_key("branches_integration", Config.branches_integration))
    integration_branch = branch_raw.strip()
    if (
        not integration_branch
        or any(ch.isspace() for ch in integration_branch)
        or integration_branch.startswith("-")
        or ".." in integration_branch
        or integration_branch.startswith("/")
        or integration_branch.endswith("/")
    ):
        raise ValueError(
            "canonwrit.toml 的 branches_integration 必须是非空、不含空白且不以 - 开头的 Git 分支名，"
            f"实际为 {branch_raw!r}；请 owner 手工修正"
        )

    raw_doc_matrix = repo_data.get("doc_matrix", ())
    if isinstance(raw_doc_matrix, dict):
        raw_doc_matrix = [raw_doc_matrix]
    doc_matrix = tuple(
        DocMatrixRow(str(item.get("topic", "")).strip(), str(item.get("doc", "")).strip())
        for item in raw_doc_matrix
    )

    return Config(
        name=repo_section.get("name", repo_root.name),
        pack=pack,
        language=language,
        branches_integration=integration_branch,
        excluded_prefixes=tuple(_key("excluded_prefixes", ())),
        numbered_docs=tuple(_key("numbered_docs", ())),
        authority_docs=tuple(_key("authority_docs", ())),
        doc_matrix=doc_matrix,
        history_docs=tuple(_key("history_docs", Config.history_docs)),
        deprecated_docs=tuple(_key("deprecated_docs", ())),
        decisions_dir=_key("decisions_dir", Config.decisions_dir),
        env_example=_key("env_example", Config.env_example),
        environment_doc=_key("environment_doc", Config.environment_doc),
        env_local=_key("env_local", Config.env_local),
        env_scan_exclude=tuple(_key("env_scan_exclude", ())),
        layers=layers,
        closing_layers=frozenset(closing),
        max_implementation_layers=int(max_layers),
        disabled_checks=tuple(
            name for name, enabled in repo_data.get("checks", {}).items() if not enabled
        ),
        toolchain=toolchain,
        business_timezone=str(time_data.get("business_timezone", "")),
        time_forbid=time_forbid,
        time_allow_paths=time_allow_paths,
        entry_max_lines=entry_max_lines,
        entry_max_owner_lines=entry_max_owner_lines,
    )


def normalize_doc_matrix_path(path: str) -> str:
    """统一 `[[doc_matrix]]` 的路径写法：反斜杠转正斜杠、去首尾空白。"""
    return path.replace("\\", "/").strip()


def doc_matrix_path_unsafe(path: str) -> bool:
    if path.startswith("/") or re.match(r"^[A-Za-z]:", path):
        return True
    return any(part == ".." for part in path.split("/"))


def doc_matrix_errors(rows: tuple[DocMatrixRow, ...]) -> list[str]:
    """`[[doc_matrix]]` 的结构校验；路径存在性与权威文档联动由检查器负责。"""
    errors: list[str] = []
    seen: set[str] = set()
    for index, row in enumerate(rows, 1):
        topic = row.topic.strip()
        path = normalize_doc_matrix_path(row.doc)
        if not topic:
            errors.append(f"[[doc_matrix]] 第 {index} 行 topic 为空")
        elif topic in seen:
            errors.append(f"[[doc_matrix]] 第 {index} 行 topic 重复：{topic}")
        else:
            seen.add(topic)
        if not path:
            errors.append(f"[[doc_matrix]] 第 {index} 行 doc 为空")
        elif doc_matrix_path_unsafe(path):
            errors.append(
                f"[[doc_matrix]] 第 {index} 行 doc 必须是仓内相对路径：{row.doc}"
            )
    return errors
