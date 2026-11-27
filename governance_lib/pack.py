"""初始化与同步：把治理受管内容打包进消费仓，并搭建一次性骨架。

受管内容有四类（ADR-0004、ADR-0005）：
- `docs/contracts/governance-toml.md`：由平台发布，消费仓只读；
- `AGENTS.md` 与 `CLAUDE.md` 内的主题受管块：正文由 policy/CORE_RULES.md 渲染，
  覆盖全部 L0 章节；
- `.claude/commands/review.md` 内的 `review` 受管块：公共审查口径，块外归 owner；
- `.claude/hooks/guard-git-write.py`：平台权威副本（hooks/guard-git-write.py）。

骨架（决策索引、开发指南、架构说明、CHANGELOG、pre-commit 接线等）是一次性
模板，归 owner 所有：init 只在缺失时写入，sync 不触碰。

`governance.toml` 不归平台所有：`init` 只在缺失时生成初稿，之后由 owner 维护。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from . import scaffold
from .hooks import emit_pre_commit

CONTRACT_DOC = "docs/contracts/governance-toml.md"
ENTRYPOINTS = ("AGENTS.md", "CLAUDE.md")
REVIEW_DOC = ".claude/commands/review.md"
GUARD_HOOK_TARGET = ".claude/hooks/guard-git-write.py"
PLATFORM_ROOT = Path(__file__).resolve().parents[1]
GUARD_HOOK_SOURCE = PLATFORM_ROOT / "hooks" / "guard-git-write.py"
L0_SOURCE = str(Path("policy") / "CORE_RULES.md")
CONTRACT_SOURCE = PLATFORM_ROOT / CONTRACT_DOC
L0_PATH = PLATFORM_ROOT / "policy" / "CORE_RULES.md"
EXAMPLE_CONFIG = PLATFORM_ROOT / "governance.toml.example"

# 原契约块（ADR-0003）向后兼容的标记；旧仓 sync 时会被主题块组替换。
CONTRACT_BEGIN = "<!-- governance:contract begin -->"
CONTRACT_END = "<!-- governance:contract end -->"


def contract_doc_text() -> str:
    """平台当前契约文档文本；缺失说明安装不完整。"""
    return CONTRACT_SOURCE.read_text(encoding="utf-8")


def guard_hook_text() -> str:
    """平台 guard 钩子权威副本文本。"""
    return GUARD_HOOK_SOURCE.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# 主题受管块：主题与顺序固定；正文从 L0 渲染，不在代码里复制规则文本。
# ---------------------------------------------------------------------------

# (主题名, L0 章节号, 块内小标题)
TOPICS: tuple[tuple[str, str, str], ...] = (
    ("contract", "0", "治理契约"),
    ("sdd", "1", "规范驱动开发（SDD）"),
    ("attribution", "2", "归因与信息沉淀"),
    ("intent", "3", "意图判断与响应边界"),
    ("secrets", "4", "密钥与环境变量"),
    ("git", "5", "Git 授权边界"),
    ("atomic", "6", "原子提交"),
    ("commit-message", "7", "提交信息"),
    ("docs", "8", "文档治理"),
    ("truth-source", "9", "真源边界"),
    ("time", "10", "时间与时区"),
    ("branch", "11", "分支与 worktree 闭环"),
    ("scope", "12", "范围与交付"),
    ("environment", "13", "验收环境与资源"),
    ("review", "14", "代码审查"),
    ("doc-matrix", "15", "权威文档矩阵"),
)

REVIEW_TOPIC = "review"
ENTRY_TOPICS: tuple[str, ...] = tuple(item[0] for item in TOPICS)
REVIEW_TOPICS: tuple[str, ...] = (REVIEW_TOPIC,)

# 受管块宿主：入口文件承载全部 L0 章节（编号连续可读）；审查命令另承载 review 块。
HOSTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (ENTRYPOINTS[0], ENTRY_TOPICS),
    (ENTRYPOINTS[1], ENTRY_TOPICS),
    (REVIEW_DOC, REVIEW_TOPICS),
)


def _l0_sections() -> dict[str, str]:
    """把 L0 文本按 `## N. 标题` 切成 {章节号: 章节正文（含标题行）}。"""
    text = L0_PATH.read_text(encoding="utf-8")
    sections: dict[str, str] = {}
    current: list[str] = []
    number = "0"
    for line in text.split("\n"):
        if line.startswith("## "):
            if current:
                sections[number] = "\n".join(current).strip("\n")
            head = line[3:].strip()
            number = head.split(".")[0].strip() if "." in head else "0"
            current = [line]
        else:
            current.append(line)
    if current:
        sections[number] = "\n".join(current).strip("\n")
    return sections


def topic_block(topic: str, number: str, title: str) -> str:
    """渲染单个主题块；正文取自 L0 对应章节，缺失章节为显式错误。"""
    begin = f"<!-- governance:{topic} begin -->"
    end = f"<!-- governance:{topic} end -->"
    if topic == "contract":
        body = (
            f"> 本仓的通用治理规范由 governance-platform 统一维护，配置键集、初始化与\n"
            f"> 升级流程见 [治理配置契约]({CONTRACT_DOC})。以下受管块由 `governance sync`\n"
            f"> 生成，请勿手改；通用规范不要在本仓自行定义，需要变更时先在平台更新后同步。"
        )
        return f"{begin}\n{body}\n{end}"
    sections = _l0_sections()
    if number not in sections:
        raise ValueError(f"policy/CORE_RULES.md 缺少 §{number}，无法渲染主题 {topic}")
    return f"{begin}\n{sections[number]}\n{end}"


def _topic_spec(topic: str) -> tuple[str, str, str]:
    for item in TOPICS:
        if item[0] == topic:
            return item
    raise KeyError(f"未注册的主题：{topic}")


def render_block(topic: str) -> str:
    """按主题名渲染期望块文本（检查与测试的唯一口径）。"""
    return topic_block(*_topic_spec(topic))


def managed_blocks(topics: tuple[str, ...] = ENTRY_TOPICS) -> tuple[str, ...]:
    """按注册表顺序渲染指定主题集合。"""
    return tuple(render_block(topic) for topic in topics)


# ---------------------------------------------------------------------------
# 受管块定位与状态
# ---------------------------------------------------------------------------


def find_block(text: str, topic: str) -> tuple[int, int] | None:
    """返回某主题块的起止下标；缺失返回 None，只有开始标记时抛 ValueError。"""
    begin_marker = f"<!-- governance:{topic} begin -->"
    end_marker = f"<!-- governance:{topic} end -->"
    begin = text.find(begin_marker)
    if begin < 0:
        return None
    end = text.find(end_marker, begin)
    if end < 0:
        raise ValueError(f"受管块 {topic} 只有开始标记，缺少结束标记；请手动补全后再同步")
    return begin, end + len(end_marker)


def block_state(text: str, topic: str, expected: str) -> str:
    """某主题块状态：missing / dangling / stale / ok。"""
    try:
        span = find_block(text, topic)
    except ValueError:
        return "dangling"
    if span is None:
        return "missing"
    start, end = span
    return "ok" if text[start:end] == expected else "stale"


def install_managed(root: str | Path) -> list[str]:
    """写入契约文档、guard 钩子、入口主题块与审查主题块；只在内容变化时写文件。"""
    root = Path(root)
    actions: list[str] = []

    doc = root / CONTRACT_DOC
    expected = contract_doc_text()
    if not doc.exists() or _read_text(doc) != expected:
        _write(doc, expected)
        actions.append(f"写入 {CONTRACT_DOC}")

    hook_target = root / GUARD_HOOK_TARGET
    hook_expected = guard_hook_text()
    if not hook_target.exists() or _read_text(hook_target) != hook_expected:
        _write(hook_target, hook_expected)
        actions.append(f"写入 {GUARD_HOOK_TARGET}")

    for name, topics in HOSTS:
        path = root / name
        existed = path.exists()
        current = _read_text(path) if existed else ""
        updated = _upsert_blocks(
            current, name=name, topics=topics, repo_name=root.name, create=not existed
        )
        if not existed or updated != current:
            _write(path, updated)
            actions.append(f"{'创建' if not existed else '更新'} {name}")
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
    """一次性接入：骨架 + 配置初稿 + 受管内容。"""
    root = Path(root)
    actions: list[str] = []
    for relative, text in scaffold.scaffold_docs():
        path = root / relative
        if not path.exists():
            _write(path, text)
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
    name: str,
    topics: tuple[str, ...],
    repo_name: str,
    create: bool,
) -> str:
    """替换已有主题块或追加缺失主题块；返回完整的新文件文本。"""
    blocks = managed_blocks(topics)
    if create:
        if name == REVIEW_DOC:
            return scaffold.review_command(blocks)
        return scaffold.entry_document(repo_name, blocks)
    updated = text
    for topic, expected in zip(topics, blocks):
        span = find_block(updated, topic)
        if span is None:
            updated = updated.rstrip("\n") + "\n\n" + expected + "\n"
        else:
            start, end = span
            if updated[start:end] != expected:
                updated = updated[:start] + expected + updated[end:]
    return updated


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # 统一 LF：跨平台比对与同步不因换行风格产生假漂移。
    path.write_text(text, encoding="utf-8", newline="\n")