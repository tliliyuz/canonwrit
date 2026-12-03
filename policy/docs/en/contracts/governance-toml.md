# Governance configuration contract

> English translation of the authoritative Chinese document `docs/contracts/governance-toml.md` maintained by the governance platform. If the translation and the Chinese original differ, the Chinese original governs.

| Scope | The consumer repository's `canonwrit.toml`, managed entry blocks, contract documents, and the init/sync flow |
| Out of scope | Each repository's business specifications and directory structure; the checker implementation and L0 rule text live in the governance platform repository |

This document is packaged into consumer repositories by the governance platform and is byte-for-byte identical to the platform version. In-repository edits are detected as drift at `verify` time; run `canonwrit sync` to update instead of editing by hand.

## 1. File ownership

| File | Owner | Maintenance |
|---|---|---|
| `canonwrit.toml` (legacy name `governance.toml` compatible fallback) | Consumer repository | Maintained by hand by the owner; write only this repository's differences; the owner renames it at will, the platform never rewrites it silently |
| `docs/contracts/governance-toml.md` | Platform | Written by `init` / `sync`; do not edit by hand |
| `docs/guides/SDD.md`, `docs/guides/ARCHITECTURE_BASELINE.md`, `docs/guides/COMMUNICATION.md`, `docs/guides/WORKTREE.md`, `docs/guides/DOCUMENT_GOVERNANCE.md`, `docs/guides/DOCUMENT_FORMAT.md`, `docs/tech/TIME_CONVENTIONS.md`, `docs/tech/ENVIRONMENT_CONVENTIONS.md` | Platform | Written byte-for-byte by `init` / `sync`; do not edit by hand |
| Managed topic blocks in `AGENTS.md`, `CLAUDE.md` | Platform | Written by `init` / `sync`; content outside the blocks belongs to the owner |
| The `verification` and `resources` managed sections of `docs/guides/DEVELOPMENT.md` | Platform | `sync` replaces only inside the section blocks; content outside belongs to the owner |
| The `review-common` block and per-layer topic blocks in `.claude/commands/backend-review.md`, `frontend-review.md`, `doc-review.md` | Platform | Written by `init` / `sync`; content outside the blocks belongs to the owner |
| `.claude/hooks/guard-git-write.py` | Platform | Written by `init` / `sync`; do not edit by hand |
| All other documents and code | Consumer repository | Maintained by hand by the owner |

## 2. Configuration layering and merging

Governance rules have three layers; the consumer repository declares only its own differences:

| Layer | Carrier | Content |
|---|---|---|
| L0 baseline | Platform `policy/` | Text rules every repository follows; cannot be trimmed per repository |
| L1 technology pack | Platform `packs/<pack>.toml` | Toolchain commands and atomic-layer defaults |
| L2 repository facts | Consumer repository `canonwrit.toml` | Excluded prefixes, document lists, layer overrides, timezone, and other differences |

Merge rules: a key with the same name lets L2 override L1; `[atomic]` and `[time]` merge by section; undeclared keys fall back to defaults. Top-level keys must appear before any `[section]` (TOML rule); a top-level key mistakenly written under `[checks]` is read compatibly but is not the way to write new configuration. The configuration file name prefers `canonwrit.toml`, falling back to `governance.toml` when absent; the rename is performed by the owner, the platform never rewrites it silently, and only `sync` prints a migration hint when the repository has only the legacy name.

The platform-side `policy/manifest.toml` is the single manifest of distributed content (entry short texts, full managed documents, managed sections, hosts, and one-time scaffolds). The manifest is not shipped by `init`; the consumer repository maintains only its own `canonwrit.toml` differences.

## 3. Key list

| Key | Type | Default | Meaning |
|---|---|---|---|
| `language` | string | `zh` | Distribution content language, one of `zh` \| `en`; written by `init`/`adopt` via `--lang`, maintained by the owner, and refreshed by `sync` only per this declaration without rewriting this key |
| `[repo] name` | string | repository directory name | Repository identifier |
| `[repo] pack` | string | `python-service` | Selects the L1 technology pack |
| `excluded_prefixes` | string array | `[]` | Directory prefixes excluded from document structure checks |
| `numbered_docs` | string array | `[]` | Documents whose H2 must use continuous integer numbering; section host documents are included automatically and need no registration |
| `authority_docs` | string array | `[]` | Documents that must declare "Scope" and "Out of scope" before the body; must not point to `docs/plans/` (plans are not a long-term truth source) |
| `[[doc_matrix]]` | table array | `[]` | This repository's authoritative document matrix rows (`topic` + `doc`); a file-type `doc` under `docs/` must also be registered in `authority_docs`, and `doc` must not point to `docs/plans/` |
| `history_docs` | string array | `["docs/CHANGELOG.md"]` | Documents allowed to contain implementation dates and commit evidence |
| `deprecated_docs` | string array | `[]` | Documents that must not receive new content |
| `decisions_dir` | string | `docs/decisions` | ADR directory |
| `env_example` | string | `.env.example` | Environment key list file |
| `environment_doc` | string | `docs/tech/ENVIRONMENT.md` | Authoritative environment-variable document |
| `env_local` | string | `.env` | Local secrets file; when present it must cover all keys in `env_example` (Git-ignored) |
| `env_scan_exclude` | string array | `[]` | Extra exemption prefixes for the code-side environment key scan; `tests/` is always exempt |
| `[checks] <name>` | boolean | enabled | Write `false` explicitly to disable the corresponding check |
| `[entrypoints] max_lines` | integer | `120` | Maximum total entry file lines (`entry_budget`) |
| `[entrypoints] max_owner_lines` | integer | `40` | Maximum lines of the "Repository-specific" section |
| `[atomic] max_implementation_layers` | integer | `1` | Implementation layers allowed per commit |
| `[atomic] closing_layers` | string array | `["tests", "docs"]` | Closing layers that may share the implementation commit |
| `[[atomic.layer]]` | table array | technology-pack default | File-to-implementation-layer mapping (`name` + `patterns`) |
| `[toolchain]` | string table | technology-pack default | Toolchain commands for CI and documentation references |
| `[time] business_timezone` | string | empty | This repository's single business timezone; declaring it enables `time_conventions` |
| `[time] allow_paths` | string array | `[]` | Extra exemptions for the timezone check |
| `[[time.forbid]]` | table array | `[]` | Extra forbidden timezone rules (`pattern` / `globs` / `message`) |

`[[doc_matrix]]` registers this repository's unique authoritative sources: when a `topic` matches a platform matrix topic it overrides the platform row, otherwise it is appended as a "Repository registrations" row. No top-level key may follow the start of a table array; appending at the end of the file is safest.

The keys of the `[time]` section must appear before `[[time.forbid]]` (TOML rule). When `business_timezone` is not declared the timezone check is skipped entirely, easing gradual onboarding for unmigrated repositories; other checks are enabled by default.

## 4. Init and sync

```text
python <platform path>/governance.py init --repo <target repo>
python <platform path>/governance.py sync --repo <target repo>
```

The two lines above are kept in module-entry form (`governance.py` is the platform script entry); after installation use the main commands `canonwrit init --repo <target repo>` and `canonwrit sync --repo <target repo>`. The main command name has switched to `canonwrit`, and `governance` remains usable during stage two (`canonwrit verify`, `canonwrit hooks`, and so on).

- `init`: generates a draft `canonwrit.toml` per `policy/manifest.toml` (`[repo] name` takes the target directory name; does not regenerate when a legacy-name file exists), writes this contract document and all standard documents, builds the scaffold document set (including `docs/tech/ENVIRONMENT.md`), fills the managed sections of `DEVELOPMENT`, writes `.pre-commit-config.yaml`, and injects the managed blocks of the entry and layered review commands. Re-running produces no changes.
- `sync`: updates managed content to the platform's current version per the manifest, without changing `canonwrit.toml`, scaffold documents, or body text outside managed blocks. It errors when uninitialized; run `init` first. When the repository has only the legacy configuration name it prints a migration hint and does not rewrite the owner's configuration; managed markers are recognized across the new and legacy namespaces and old marker blocks are migrated in place to the new name `canonwrit:`. The old `.claude/commands/review.md` is migrated to `backend-review.md` on first sync: owner-specific body outside the old managed block is preserved, the new topic blocks are written, and then the old file is deleted; when the target file already exists or the old block is incomplete, the old file is not deleted and only a manual-handling hint is printed in the result.
- `.pre-commit-config.yaml` is written by `init` when missing and left untouched when present. Installing git hooks requires `pre-commit install` and `pre-commit install --hook-type commit-msg --hook-type pre-push`.

## 5. Drift gates

- `manifest_complete`: the source files of the entry items, managed documents, and managed sections declared in the manifest must exist and be non-empty; each host's topic set and each section host's topic set must match the manifest exactly, reporting both unregistered and missing blocks; scaffolds must have a corresponding template.
- `contract_pack`: this document, all standard documents, the guard hook copy, and the platform version are byte-for-byte identical; the topic blocks of the two entry files, the managed sections of `DEVELOPMENT`, and the platform template agree (the `doc-matrix` block is rendered by the repository's `[[doc_matrix]]`); when the three layered review command files exist, the `review-common` block and the `backend-review` / `frontend-review` / `doc-review` topic blocks are checked respectively (a missing file is not an error). When inconsistent, it suggests running `canonwrit sync`.
- `doc_matrix`: `[[doc_matrix]]` `topic` is non-empty and unique, `doc` is a repository-relative path whose target exists; a file-type `doc` under `docs/` must also be written into `authority_docs`. Directory-type `doc` is exempt from the authoritative-metadata requirement. Neither `authority_docs` nor `[[doc_matrix]]` may point to `docs/plans/`: plans are not a long-term truth source. Directory index, numbering, and ADR reference rules are in `docs/guides/DOCUMENT_FORMAT.md`.
- `entrypoints`: `AGENTS.md` and `CLAUDE.md` must be byte-for-byte identical.
- `entry_budget`: total entry lines do not exceed `[entrypoints] max_lines`; outside managed blocks only a level-2 heading "Repository-specific" is allowed, and that block does not exceed `max_owner_lines`. Shared standards go into `docs/`, and the entry keeps only hard constraints and indexes.
- Topic blocks are delimited by `<!-- canonwrit:<topic> begin -->` and `end` (during the migration window the legacy `governance:` marker is still recognized and migrated in place to the new name during `sync`); the entry carries the four topics `intro`, `core`, `hard-constraints`, and `doc-matrix`; the three layered review commands each carry a `review-common` and respectively carry `backend-review`, `frontend-review`, and `doc-review`. Managed sections use `<!-- canonwrit:section:<topic> begin -->`, the section heading does not carry a number, and headings inside the block do not occupy the host's H2 numbering sequence. The `doc-matrix` block consists of the platform table and this repository's `[[doc_matrix]]` table; a repository row with the same topic overrides the platform row.

## 6. Upgrade flow

1. The platform updates rules, checks, or this contract text.
2. Each consumer repository runs `canonwrit sync` to refresh managed content.
3. Fix repository code per the `verify` failure list; the fix belongs to the owner.
4. Commit after full `verify` passes.

## 7. Hand-editing boundary

Shared specifications are defined only on the platform; consumer repositories do not copy or locally rewrite them. Entry short texts live in the platform's `policy/entry/`, managed sections live in `policy/sections/`, and adding or modifying them requires updating `policy/manifest.toml` and then syncing each repository. Differences a repository genuinely needs are written as configuration keys (such as `[[doc_matrix]]`, `[time] allow_paths`, `excluded_prefixes`) or body text outside blocks; when a new shared rule is needed, register the item on the platform and add a check first, then sync each repository, avoiding inconsistency from each repository defining its own. To extend this repository's authoritative document matrix, register `[[doc_matrix]]` and run `canonwrit sync`; do not hand-edit the entry block.
