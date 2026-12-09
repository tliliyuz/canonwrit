# Operating guides (guides/)

This directory explains how to perform development, documentation changes, and governance checks; it defines "how to do things" and does not define system behavior or external contracts. Behavior and contracts are defined in [`contracts/`](../contracts/README.md) and [`tech/`](../tech/README.md).

| Topic | Guide | Coverage |
|---|---|---|
| Specification-driven development | [sdd.md](sdd.md) | ADR checks, specification and acceptance, RED/GREEN, minimal implementation |
| Architecture baseline and minimal implementation boundary | [architecture-baseline.md](architecture-baseline.md) | Post-init baseline, design principles, real end-to-end slices |
| Architecture layering pattern selection | [architecture-layering.md](architecture-layering.md) | Options and decision criteria for layer, domain, monorepo, and microservice layouts |
| Frontend interaction baseline | [frontend-interaction.md](frontend-interaction.md) | Feedback, confirmation, data capacity, form carriers, state coverage, minimal acceptance scenarios |
| Product robustness and foolproofing baseline | [product-robustness.md](product-robustness.md) | Input validation, error semantics, permissions and idempotency, transactions and fail-fast configuration, import/export validation |
| Reporting and communication | [communication.md](communication.md) | Intent classification, output abstraction, terminology and identifiers, review and instruction conventions |
| Branch and worktree loop | [worktree.md](worktree.md) | Branch sources, singular landing path, merge and cleanup, forbidden paths |
| Document structure, numbering, and redundancy | [document-format.md](document-format.md) | All Markdown documents in the repository |
| Document ownership, conflict arbitration, and state governance | [document-governance.md](document-governance.md) | Entry mirrors, fact states, arbitration order |
| Development environment, commands, and verification matrix | [development.md](development.md) | Commands, verification matrix, commit granularity, directory structure |

## Reading order

Read [DOCUMENT_FORMAT](document-format.md) and [DOCUMENT_GOVERNANCE](document-governance.md) before making changes;
follow [SDD](sdd.md) for business changes; follow [DEVELOPMENT](development.md) for the development environment and verification,
and [WORKTREE](worktree.md) for branches and worktrees.
