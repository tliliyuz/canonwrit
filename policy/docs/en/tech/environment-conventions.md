# ENVIRONMENT_CONVENTIONS — Environment variables and secret conventions

> English translation of the authoritative Chinese document `docs/tech/environment-conventions.md` maintained by the governance platform. If the translation and the Chinese original differ, the Chinese original governs.

| Scope | Key registration, on-disk storage, and by-name reference of sensitive values |
| Out of scope | Concrete key names and the list of readers; see each repository's `docs/tech/environment.md` |

This document constrains the full path of a sensitive value from "being provided" to "being referenced": the value is a long-term project fact, must be written to the local `.env` within the same session, and afterwards is referenced only by name and does not disappear with the session or command. Configuration keys are in the [governance configuration contract](../contracts/canonwrit-toml.md).

## 1. Key registration

- Every environment key must appear in both `.env.example` (the key list) and `docs/tech/environment.md` (key name, reader, and failure semantics); the `env_keys` check compares the two key sets bidirectionally.
- The key list is maintained in exactly one place, `environment.md`. Other Markdown documents mention at most two declared keys in a summary and then link to this document; `env_keys` reports documents that enumerate three or more declared keys, exempting history records, plans, ADRs, and this conventions document.
- A registered key must have a reader: a literal read in source, a prefix-concatenated dynamic read, or a read in an operations script exempted by `env_scan_exclude` all count. A dead key with no reader anywhere is reported by `env_keys` and must be removed from the key list, not kept "just in case".
- `.env.example` writes only key names with empty values or placeholder notes, never real secrets; secret values do not enter the repository, documentation, or commit messages.

## 2. Writing values to disk

- A value, regardless of its source (owner dictation, peer provision, external document), is written as `key=value` into the local `.env` within the same session; create `.env` if it is missing. Leave a value empty if unknown; do not guess, and do not reuse the value of another key.
- `.env` is the designated, Git-ignored persistent location; writing to `.env` does not violate "secrets do not enter the repository".
- After writing, reference only by name: do not repeat the literal value into commands, leave it in the session, or write it into the knowledge base or any Markdown. On a new session, read the value from `.env` by name.

## 3. Local verification

- `env_keys` requires, when the local `.env` exists, that its key set covers all keys declared in `.env.example`: the key rows must exist and the values may be empty.
- When `.env` does not exist (fresh clone or CI), skip the local side and compare only `.env.example` with `environment.md`; the `env_local` configuration key can change the local file path, defaulting to `.env`.
