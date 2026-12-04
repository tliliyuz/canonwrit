"""sync 状态基线：让「相对上次 sync 新增了什么」成为机器可答的问题（ADR-0025）。

`canonwrit.toml` 只存受管内容的当前哈希用于漂移比对，没有记录上次 sync 时平台
内容状态，导致逐仓差异汇报依赖会话记忆。本模块在每次 `init`/`sync` 后把平台侧
各分发单元的内容指纹落盘到 `.governance-syncstate.json`（随仓提交），下次
`sync` 开始时读取旧基线、结束时写回新基线，并输出逐条目差异。

指纹不解决语义：变化对应哪个 ADR、负责人该怎么裁决，仍由执行会话按差异清单补述。
状态文件读写失败不阻断 sync：它只服务差异汇报，不是门禁前提。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

STATE_FILE = ".governance-syncstate.json"


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def content_fingerprints(language: str = "zh") -> dict[str, str]:
    """采集平台分发单元的内容指纹：A 类文档、guard 钩子、入口主题块、B 类章节、骨架。

    指纹按仓库声明的语言取平台源，使差异汇报与消费仓实际刷新到的内容一致。
    """
    from . import pack

    fingerprints: dict[str, str] = {}
    for spec in pack.managed_docs():
        fingerprints[f"doc:{spec.path}"] = _digest(
            pack.managed_doc_text(spec.path, language)
        )
    fingerprints[f"hook:{pack.GUARD_HOOK_TARGET}"] = _digest(pack.guard_hook_text())
    from .config import Config

    config = Config(language=language)
    for host in pack.manifest().hosts:
        for topic in host.topics:
            fingerprints[f"entry:{host.path}#{topic}"] = _digest(
                pack.render_block(topic, config)
            )
    for spec in pack.manifest().sections:
        fingerprints[f"section:{spec.doc}#{spec.topic}"] = _digest(
            pack.section_text(spec, language)
        )
    for relative in pack.manifest().scaffolds:
        template = pack.scaffold.template_for(
            relative, language, platform_root=pack.active_platform_root()
        )
        if template is not None:
            fingerprints[f"scaffold:{relative}"] = _digest(template)
    return fingerprints


def read_baseline(root: Path) -> dict[str, str] | None:
    """读上次 sync 的基线；文件缺失或损坏时返回 None（视为首次接入）。"""
    try:
        data = json.loads((root / STATE_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    baseline = data.get("fingerprints") if isinstance(data, dict) else None
    if not isinstance(baseline, dict):
        return None
    return {str(key): str(value) for key, value in baseline.items()}


def write_baseline(root: Path, language: str = "zh") -> None:
    """把当前平台内容状态写为新基线；失败静默——汇报机制不得拖垮 sync。"""
    state = {"fingerprints": content_fingerprints(language)}
    try:
        (root / STATE_FILE).write_text(
            json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except OSError:
        pass


def diff_against_baseline(
    baseline: dict[str, str] | None, language: str = "zh"
) -> list[str]:
    """对比基线与当前平台内容，返回人读的差异行。

    首次接入（基线为 None）只报登记事实：对刚接入的仓，「全部内容」就是差异，
    逐条输出没有信息量。
    """
    if baseline is None:
        return ["首次接入：无上次基线，本次 sync 后的全部分发内容即为初始状态"]
    current = content_fingerprints(language)
    changed: list[str] = []
    for key in sorted(set(baseline) | set(current)):
        old, new = baseline.get(key), current.get(key)
        if old == new:
            continue
        if old is None:
            changed.append(f"新增 {key}")
        elif new is None:
            changed.append(f"移除 {key}")
        else:
            changed.append(f"内容更新 {key}")
    return changed
