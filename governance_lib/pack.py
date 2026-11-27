"""初始化与同步：把治理配置契约打包进消费仓。

受管内容有两类：
- `docs/contracts/governance-toml.md`：由平台发布，消费仓只读；
- `AGENTS.md` 与 `CLAUDE.md` 内的受管块：同一段引用，平台生成。

`governance.toml` 不归平台所有：`init` 只在缺失时生成初稿，之后由 owner 维护。
"""

from __future__ import annotations

from pathlib import Path

CONTRACT_BEGIN = "<!-- governance:contract begin -->"
CONTRACT_END = "<!-- governance:contract end -->"
CONTRACT_DOC = "docs/contracts/governance-toml.md"
ENTRYPOINTS = ("AGENTS.md", "CLAUDE.md")

CONTRACT_BLOCK = f"""\
{CONTRACT_BEGIN}
> 治理契约：本仓的通用治理规范由 governance-platform 统一维护，配置键集、初始化与
> 升级流程见 [治理配置契约]({CONTRACT_DOC})。本段由 `governance sync` 生成，
> 请勿手改；通用规范不要在本仓自行定义，需要变更时先在平台更新后同步。
{CONTRACT_END}"""

PLATFORM_ROOT = Path(__file__).resolve().parents[1]
CONTRACT_SOURCE = PLATFORM_ROOT / CONTRACT_DOC
EXAMPLE_CONFIG = PLATFORM_ROOT / "governance.toml.example"


def contract_doc_text() -> str:
    """平台当前契约文档文本；缺失说明安装不完整。"""
    return CONTRACT_SOURCE.read_text(encoding="utf-8")


def find_block(text: str) -> tuple[int, int] | None:
    """返回受管块的起止下标；缺失返回 None，只有开始标记时抛 ValueError。"""
    begin = text.find(CONTRACT_BEGIN)
    if begin < 0:
        return None
    end = text.find(CONTRACT_END, begin)
    if end < 0:
        raise ValueError("治理契约块只有开始标记，缺少结束标记；请手动补全后再同步")
    return begin, end + len(CONTRACT_END)


def block_state(text: str) -> str:
    """受管块状态：missing / dangling / stale / ok。"""
    try:
        span = find_block(text)
    except ValueError:
        return "dangling"
    if span is None:
        return "missing"
    start, end = span
    return "ok" if text[start:end] == CONTRACT_BLOCK else "stale"


def install_managed(root: str | Path) -> list[str]:
    """写入契约文档与入口受管块；只在内容变化时写文件，返回动作描述。"""
    root = Path(root)
    actions: list[str] = []

    doc = root / CONTRACT_DOC
    expected = contract_doc_text()
    if not doc.exists() or _read_text(doc) != expected:
        _write(doc, expected)
        actions.append(f"写入 {CONTRACT_DOC}")

    for name in ENTRYPOINTS:
        path = root / name
        existed = path.exists()
        current = _read_text(path) if existed else ""
        updated = _upsert_block(current, repo_name=root.name, create=not existed)
        if not existed or updated != current:
            _write(path, updated)
            actions.append(f"{'创建' if not existed else '更新'} {name}")
    return actions


def init_repo(root: str | Path) -> list[str]:
    """一次性接入：生成配置初稿，再打包受管内容。"""
    root = Path(root)
    actions: list[str] = []
    config = root / "governance.toml"
    if not config.exists():
        _write(config, EXAMPLE_CONFIG.read_text(encoding="utf-8"))
        actions.append("生成 governance.toml")
    actions.extend(install_managed(root))
    return actions


def sync_repo(root: str | Path) -> list[str]:
    """平台更新后刷新受管内容；不改配置与受管块之外的正文。"""
    root = Path(root)
    if not (root / "governance.toml").exists():
        raise RuntimeError("未初始化：先运行 governance init --repo <目标仓>")
    return install_managed(root)


def _upsert_block(text: str, *, repo_name: str, create: bool) -> str:
    if create:
        return f"# {repo_name} Agent 指南\n\n{CONTRACT_BLOCK}\n"
    span = find_block(text)
    if span is not None:
        start, end = span
        return text[:start] + CONTRACT_BLOCK + text[end:]
    if not text:
        return f"{CONTRACT_BLOCK}\n"
    if text.endswith("\n\n"):
        separator = ""
    elif text.endswith("\n"):
        separator = "\n"
    else:
        separator = "\n\n"
    return f"{text}{separator}{CONTRACT_BLOCK}\n"


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # 统一 LF：跨平台比对与同步不因换行风格产生假漂移。
    path.write_text(text, encoding="utf-8", newline="\n")