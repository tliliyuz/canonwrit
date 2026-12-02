"""检查注册表。"""

from __future__ import annotations

from ..context import Check, CheckContext
from . import (
    adr,
    atomic_layers,
    contract_pack,
    document_format,
    document_ownership,
    doc_matrix,
    entry_budget,
    entrypoints,
    env_keys,
    hook_wiring,
    manifest_complete,
    retired,
    time_conventions,
)

CHECK_REGISTRY: list[Check] = [
    Check("entrypoints", entrypoints.run),
    Check("entry_budget", entry_budget.run),
    Check("contract_pack", contract_pack.run),
    Check("manifest_complete", manifest_complete.run),
    Check("doc_matrix", doc_matrix.run),
    Check("adr", adr.run),
    Check("document_format", document_format.run),
    Check("document_ownership", document_ownership.run),
    Check("env_keys", env_keys.run),
    Check("atomic_layers", atomic_layers.run),
    Check("time_conventions", time_conventions.run),
    Check("hook_wiring", hook_wiring.run),
    Check("retired", retired.run),
]
