# Governance configuration contract

> English translation of the authoritative Chinese document `docs/contracts/canonwrit-toml.md` maintained by the governance platform. If the translation and the Chinese original differ, the Chinese original governs.

| Scope | The consumer repository's `canonwrit.toml`, managed entry blocks, contract documents, and the init/sync flow |
| Out of scope | Each repository's business specifications and directory structure; the checker implementation and L0 rule text live in the governance platform repository |

This document is packaged into consumer repositories by the governance platform and is byte-for-byte identical to the platform version. In-repository edits are detected as drift at `verify` time; run `canonwrit sync` to update instead of editing by hand.

## 1. File ownership

| File | Owner | Maintenance |
|---|---|---|
| `canonwrit.toml` | Consumer repository | Maintained by hand by the owner; write only this repository's differences; the platform never rewrites it silently |
| `docs/contracts/canonwrit-toml.md` | Platform | Written by `init` / `sync`; do not edit by hand |
| `docs/guides/sdd.md`, `docs/guides/architecture-baseline.md`, `docs/guides/communication.md`, `docs/guides/worktree.md`, `docs/guides/document-governance.md`, `docs/guides/document-format.md`, `docs/tech/time-conventions.md`, `docs/tech/environment-conventions.md` | Platform | Written byte-for-byte by `init` / `sync`; do not edit by hand |
| Managed topic blocks in `AGENTS.md`, `CLAUDE.md` | Platform | Written by `init` / `sync`; content outside the blocks belongs to the owner |
| The `verification` and `resources` managed sections of `docs/guides/development.md` | Platform | `sync` replaces only inside the section blocks; content outside belongs to the owner |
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

Merge rules: a key with the same name lets L2 override L1; `[atomic]` and `[time]` merge by section; undeclared keys fall back to defaults. Top-level keys must appear before any `[section]` (TOML rule); a top-level key mistakenly written under `[checks]` is read compatibly but is not the way to write new configuration. The legacy configuration name `governance.toml` is retired; the platform reads only `canonwrit.toml`.

The platform-side `policy/manifest.toml` is the single manifest of distributed content (entry short texts, full managed documents, managed sections, hosts, and one-time scaffolds). The manifest is not shipped by `init`; the consumer repository maintains only its own `canonwrit.toml` differences.

## 3. Key list

| Key | Type | Default | Meaning |
|---|---|---|---|
| `branches_integration` | string | `dev` | Integration branch name: worktrees are created from it and merged back into it after acceptance; must be a non-empty Git branch name without whitespace. `main` remains the fixed protected branch name |
| `language` | string | `zh` | Distribution content language, one of `zh` \| `en`; written by `init`/`adopt` via `--lang`, maintained by the owner, and refreshed by `sync` only per this declaration without rewriting this key |
| `[repo] name` | string | repository directory name | Repository identifier |
| `[repo] pack` | string | `python-service` | Selects the L1 technology pack |
| `excluded_prefixes` | string array | `[]` | Directory prefixes excluded from document structure checks |
| `numbered_docs` | string array | `[]` | Documents whose H2 must use continuous integer numbering; section host documents are included automatically and need no registration |
| `authority_docs` | string array | `[]` | Documents that must declare "Scope" and "Out of scope" before the body; must not point to `docs/plans/` (plans are not a long-term truth source). A new document carrying "Scope" metadata without registration is reported by `new_authority_doc`; registering this key is the mechanical landing point of owner approval for a new document. `--approve-doc` in `init`/`adopt` approves creation only and does not replace this key; a new configuration records approved documents actually created, while an existing configuration requires owner registration |
| `[[doc_matrix]]` | table array | `[]` | This repository's authoritative document matrix rows (`topic` + `doc`); a file-type `doc` under `docs/` must also be registered in `authority_docs`, and `doc` must not point to `docs/plans/` |
| `history_docs` | string array | `["docs/changelog.md"]` | Documents allowed to contain implementation dates and commit evidence |
| `deprecated_docs` | string array | `[]` | Documents that must not receive new content |
| `decisions_dir` | string | `docs/decisions` | ADR directory |
| `env_example` | string | `.env.example` | Environment key list file |
| `environment_doc` | string | `docs/tech/environment.md` | Authoritative environment-variable document |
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
python <platform path>/governance.py init --repo <target repo> --plan
python <platform path>/governance.py adopt --repo <target repo> --plan
python <platform path>/governance.py adopt --repo <target repo> --approve-doc <approved path>
python <platform path>/governance.py init --repo <target repo>
python <platform path>/governance.py sync --repo <target repo>
```

The two lines above are kept in module-entry form (`governance.py` is the platform script entry); after installation use the main commands `canonwrit init --repo <target repo>` and `canonwrit sync --repo <target repo>`. The legacy alias `governance` is retired (`canonwrit verify`, `canonwrit hooks`, and so on).

- `init`/`adopt --plan`: lists only the authoritative document candidates that would be created, without writing any files. Type-A managed documents and scaffolds carrying "Scope" metadata are candidates; ADRs, directory indexes, and entry files are not.
- `init`/`adopt --approve-doc <path>`: creates the specified documents with owner approval and accepts repeated options. Unapproved documents are not created, the command returns 1, and partial approval creates only approved documents. Approval covers creation only and does not replace `authority_docs` registration. A new configuration records approved documents actually created; an existing configuration is not silently rewritten, and the owner must register them before verification.
- `init`: generates a draft `canonwrit.toml` per `policy/manifest.toml` (`[repo] name` takes the target directory name), writes this contract document and all standard documents, builds the scaffold document set (including `docs/tech/environment.md`), fills the managed sections of `DEVELOPMENT`, writes `.pre-commit-config.yaml`, and injects the managed blocks of the entry and layered review commands. Re-running produces no changes.
- `sync`: updates managed content to the platform's current version per the manifest, without changing `canonwrit.toml`, scaffold documents, or body text outside managed blocks. A missing managed document is rebuilt only when registered in `authority_docs` or present in HEAD, so an upgrade never creates authoritative documents silently. It errors when uninitialized; run `init` first. It errors when a managed host or section document still contains legacy `governance:` markers instead of appending duplicate blocks. The old `.claude/commands/review.md` is migrated to `backend-review.md` on first sync: owner-specific body outside the old managed block is preserved, the new topic blocks are written, and then the old file is deleted; when the target file already exists or the old block is incomplete, the old file is not deleted and only a manual-handling hint is printed in the result.
- `.pre-commit-config.yaml` is written by `init` when missing and left untouched when present. Installing git hooks requires `pre-commit install` and `pre-commit install --hook-type commit-msg --hook-type pre-push`.

## 5. Drift gates

- `manifest_complete`: the source files of the entry items, managed documents, and managed sections declared in the manifest must exist and be non-empty; each host's topic set and each section host's topic set must match the manifest exactly, reporting both unregistered and missing blocks; scaffolds must have a corresponding template. Retired paths must be absent, path-like migration targets must exist, and active Markdown plus TOML/YAML/JSON/INI/CFG configuration must not reference retired paths. Historical references in the changelog, decisions, and plans are exempt; pre-commit references follow the retirement cleanup rules.
- `hook_wiring`: validates configured governance hooks and the Claude guard matcher. Outside CI, if any local governance Git hook is installed, all three entry points (`pre-commit`, `commit-msg`, and `pre-push`) must be present and executable on POSIX systems. CI and clones without local hooks skip the installation check. This check is read-only; it does not install hooks or rewrite Git configuration.
- `contract_pack`: this document, all standard documents, the guard hook copy, and the platform version are byte-for-byte identical; the topic blocks of the two entry files, the managed sections of `DEVELOPMENT`, and the platform template agree (the `doc-matrix` block is rendered by the repository's `[[doc_matrix]]`); when the three layered review command files exist, the `review-common` block and the `backend-review` / `frontend-review` / `doc-review` topic blocks are checked respectively (a missing file is not an error). When inconsistent, it suggests running `canonwrit sync`.
- `doc_matrix`: `[[doc_matrix]]` `topic` is non-empty and unique, `doc` is a repository-relative path whose target exists; a file-type `doc` under `docs/` must also be written into `authority_docs`. Directory-type `doc` is exempt from the authoritative-metadata requirement. Neither `authority_docs` nor `[[doc_matrix]]` may point to `docs/plans/`: plans are not a long-term truth source. Directory index, numbering, and ADR reference rules are in `docs/guides/document-format.md`.
- `entrypoints`: `AGENTS.md` and `CLAUDE.md` must be byte-for-byte identical.
- `entry_budget`: total entry lines do not exceed `[entrypoints] max_lines`; outside managed blocks only a level-2 heading "Repository-specific" is allowed, and that block does not exceed `max_owner_lines`. Shared standards go into `docs/`, and the entry keeps only hard constraints and indexes.
- Topic blocks are delimited by `<!-- canonwrit:<topic> begin -->` and `end` (the legacy `governance:` marker is retired and no longer recognized); the entry carries the four topics `intro`, `core`, `hard-constraints`, and `doc-matrix`; the three layered review commands each carry a `review-common` and respectively carry `backend-review`, `frontend-review`, and `doc-review`. Managed sections use `<!-- canonwrit:section:<topic> begin -->`, the section heading does not carry a number, and headings inside the block do not occupy the host's H2 numbering sequence. The `doc-matrix` block consists of the platform table and this repository's `[[doc_matrix]]` table; a repository row with the same topic overrides the platform row.

## 6. Upgrade flow

1. The platform updates rules, checks, or this contract text.
2. Each consumer repository runs `canonwrit sync` to refresh managed content.
3. Fix repository code per the `verify` failure list; the fix belongs to the owner.
4. Commit after full `verify` passes.

## 7. Hand-editing boundary

Shared specifications are defined only on the platform; consumer repositories do not copy or locally rewrite them. Entry short texts live in the platform's `policy/entry/`, managed sections live in `policy/sections/`, and adding or modifying them requires updating `policy/manifest.toml` and then syncing each repository. Differences a repository genuinely needs are written as configuration keys (such as `[[doc_matrix]]`, `[time] allow_paths`, `excluded_prefixes`) or body text outside blocks; when a new shared rule is needed, register the item on the platform and add a check first, then sync each repository, avoiding inconsistency from each repository defining its own. To extend this repository's authoritative document matrix, register `[[doc_matrix]]` and run `canonwrit sync`; do not hand-edit the entry block.
