"""原子提交层纯度：单次提交至多一个实现层。

实现层 = 不在收尾层（tests/docs）中的已定义层；未知文件归入 other，同样按
实现层计。与旧门禁的差异：不再强制 tests/docs 收尾层单独提交——收尾层可与
一个实现层同提交，避免为满足门禁制造无意义提交。
"""

from __future__ import annotations

import fnmatch

from ..context import CheckContext

MERGE_HEADS = (".git/MERGE_HEAD",)

# sync 生成的状态文件：随任一提交产生，不构成独立实现层（ADR-0025）。
GENERATED_STATE = (".governance-syncstate.json",)


def run(ctx: CheckContext, failures: list[str]) -> None:
    if ctx.staged is None:
        return
    files = [
        path
        for path in ctx.staged
        if path and path.replace("\\", "/") not in GENERATED_STATE
    ]
    if not files:
        return
    if any((ctx.repo.root / marker).exists() for marker in MERGE_HEADS):
        return  # 合并提交的原子性由被合并分支的提交链保证

    layers: list[str] = []
    implementation: list[str] = []
    for path in files:
        layer = _classify(path, ctx.config.layers)
        if layer not in layers:
            layers.append(layer)
        if layer not in ctx.config.closing_layers and layer not in implementation:
            implementation.append(layer)

    if len(implementation) > ctx.config.max_implementation_layers:
        failures.append(
            f"本次提交包含 {len(implementation)} 个实现层（{'、'.join(implementation)}），"
            f"允许至多 {ctx.config.max_implementation_layers} 个；跨层变更必须按依赖链拆成独立提交"
        )
    if len(files) > 20:
        failures.append(f"本次提交 {len(files)} 个文件，请确认已按依赖链拆分（原子提交通常 ≤ 20 文件）")


def _classify(path: str, layers) -> str:
    normalized = path.replace("\\", "/")
    for name, patterns in layers:
        for pattern in patterns:
            if pattern.endswith("/"):
                if normalized.startswith(pattern):
                    return name
            elif fnmatch.fnmatch(normalized, pattern) or normalized == pattern:
                return name
    return "other"