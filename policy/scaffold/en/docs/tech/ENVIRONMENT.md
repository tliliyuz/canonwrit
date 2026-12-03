# ENVIRONMENT — Environment variables

| Scope | This repository's environment variable key names, readers, and failure semantics |
| Out of scope | The secret values themselves and their on-disk storage; see docs/tech/ENVIRONMENT_CONVENTIONS.md |

This document answers "which environment keys this repository has, who reads them, and how they fail when missing or invalid". The key list must be bidirectionally consistent with
`.env.example`; when a local `.env` exists it must also cover all keys. When there is no environment-variable surface, keep the list empty and `env_keys` skips the comparison.

## 1. Reading and failure semantics

Fill in for this repository's implementation: the configuration loading entry point, defaults, and how missing or invalid values fail (startup failure, degradation, or
explicit error).

## 2. Key list

| Key | Reader | Required | Failure semantics |
|---|---|---|---|
| (none yet) | | | |

Register key names row by row; key names use uppercase letters, digits, and underscores; do not register keys outside the table.

## 3. Template and on-disk storage

- `.env.example`: the checked-in key list; key rows exist and values are left empty.
- `.env`: the local secrets file, injected by name and not committed; when present it must cover all keys.

## 4. Adding a key

First change the code reader and failure semantics, then update `.env.example`, this document's key list, and deployment configuration in sync;
register cross-repository shared keys per `docs/tech/ENVIRONMENT_CONVENTIONS.md`.
