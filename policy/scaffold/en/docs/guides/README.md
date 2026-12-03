# Operating guides (guides/)

This directory explains how to perform development, documentation changes, and governance checks; it defines "how to do things" and does not define system behavior or external contracts.

| Topic | Guide | Coverage |
|---|---|---|
| Specification-driven development | [SDD.md](SDD.md) | ADR checks, specification and acceptance, RED/GREEN, minimal implementation |
| Document structure, numbering, and redundancy | [DOCUMENT_FORMAT.md](DOCUMENT_FORMAT.md) | All Markdown documents in the repository |
| Document ownership, conflict arbitration, and state governance | [DOCUMENT_GOVERNANCE.md](DOCUMENT_GOVERNANCE.md) | Entry mirrors, fact states, arbitration order |
| Development environment, commands, and branch loop | [DEVELOPMENT.md](DEVELOPMENT.md) | This repository's commands, verification matrix, commit and worktree loop |

## Reading order

Read [DOCUMENT_FORMAT](DOCUMENT_FORMAT.md) and [DOCUMENT_GOVERNANCE](DOCUMENT_GOVERNANCE.md) before making changes;
follow [SDD](SDD.md) for business changes; follow [DEVELOPMENT](DEVELOPMENT.md) for the development environment, verification, and branches.
