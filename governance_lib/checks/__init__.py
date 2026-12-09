"""检查注册表。"""

from __future__ import annotations

from ..context import Check, CheckContext
from . import (
    adr,
    atomic_layers,
    browser_dialogs,
    contract_pack,
    document_format,
    document_ownership,
    doc_matrix,
    entry_budget,
    entrypoints,
    env_keys,
    hook_wiring,
    manifest_complete,
    new_authority_doc,
    robustness_coverage,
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
    Check("new_authority_doc", new_authority_doc.run),
    Check("env_keys", env_keys.run),
    Check("atomic_layers", atomic_layers.run),
    Check("time_conventions", time_conventions.run),
    Check("hook_wiring", hook_wiring.run),
    Check("robustness_coverage", robustness_coverage.run),
    Check("browser_dialogs", browser_dialogs.run),
]
