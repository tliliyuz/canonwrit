# Operating guides (guides/)

This directory explains how to perform development, documentation changes, and governance checks; it defines "how to do things" and does not define system behavior or external contracts. Behavior and contracts are defined in [`contracts/`](../contracts/README.md) and [`tech/`](../tech/README.md).

| Topic | Guide | Coverage |
|---|---|---|
| Specification-driven development | [SDD.md](SDD.md) | ADR checks, specification and acceptance, RED/GREEN, minimal implementation |
| Architecture baseline and minimal implementation boundary | [ARCHITECTURE_BASELINE.md](ARCHITECTURE_BASELINE.md) | Post-init baseline, design principles, real end-to-end slices |
| Architecture layering pattern selection | [ARCHITECTURE_LAYERING.md](ARCHITECTURE_LAYERING.md) | Options and decision criteria for layer, domain, monorepo, and microservice layouts |
| Frontend interaction baseline | [FRONTEND_INTERACTION.md](FRONTEND_INTERACTION.md) | Feedback, confirmation, data capacity, form carriers, state coverage, minimal acceptance scenarios |
| Product robustness and foolproofing baseline | [PRODUCT_ROBUSTNESS.md](PRODUCT_ROBUSTNESS.md) | Input validation, error semantics, permissions and idempotency, transactions and fail-fast configuration, import/export validation |
| Reporting and communication | [COMMUNICATION.md](COMMUNICATION.md) | Intent classification, output abstraction, terminology and identifiers, review and instruction conventions |
| Branch and worktree loop | [WORKTREE.md](WORKTREE.md) | Branch sources, singular landing path, merge and cleanup, forbidden paths |
| Document structure, numbering, and redundancy | [DOCUMENT_FORMAT.md](DOCUMENT_FORMAT.md) | All Markdown documents in the repository |
| Document ownership, conflict arbitration, and state governance | [DOCUMENT_GOVERNANCE.md](DOCUMENT_GOVERNANCE.md) | Entry mirrors, fact states, arbitration order |
| Development environment, commands, and verification matrix | [DEVELOPMENT.md](DEVELOPMENT.md) | Commands, verification matrix, commit granularity, directory structure |

## Reading order

Read [DOCUMENT_FORMAT](DOCUMENT_FORMAT.md) and [DOCUMENT_GOVERNANCE](DOCUMENT_GOVERNANCE.md) before making changes;
follow [SDD](SDD.md) for business changes; follow [DEVELOPMENT](DEVELOPMENT.md) for the development environment and verification,
and [WORKTREE](WORKTREE.md) for branches and worktrees.
