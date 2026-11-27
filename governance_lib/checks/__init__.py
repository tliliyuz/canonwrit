"""检查注册表。"""

from __future__ import annotations

from ..context import Check, CheckContext
from . import (
    adr,
    atomic_layers,
    contract_pack,
    document_format,
    document_ownership,
    entrypoints,
    env_keys,
    hook_wiring,
    time_conventions,
)

CHECK_REGISTRY: list[Check] = [
    Check("entrypoints", entrypoints.run),
    Check("contract_pack", contract_pack.run),
    Check("adr", adr.run),
    Check("document_format", document_format.run),
    Check("document_ownership", document_ownership.run),
    Check("env_keys", env_keys.run),
    Check("atomic_layers", atomic_layers.run),
    Check("time_conventions", time_conventions.run),
    Check("hook_wiring", hook_wiring.run),
]
