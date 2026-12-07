## 3. Authoritative document matrix

Before starting a task, read the documents that match the scope of change: when the scope covers a topic, decide for each relevant row of the matrix whether to read it and state the reason; platform-generic rows and repository-registered rows are equally authoritative and must not be downgraded because their wording is cross-repository generic. When a target document does not exist yet, write the specification first and never infer a design without one. The table below lists the authoritative sources the platform guarantees; repository-specific authoritative sources are registered in `canonwrit.toml`'s `[[doc_matrix]]` and rendered by `canonwrit sync` in the "Repository registrations" table. A repository row with the same topic replaces the corresponding platform row.

| Topic | Single source of truth |
|---|---|
| System topology, component responsibilities, and key mechanisms | `docs/tech/architecture.md` |
| External contracts | `docs/contracts/` (`README.md` is the index) |
| Specification-driven development: ADR checks, specs, acceptance tests, and minimal implementation | `docs/guides/SDD.md` |
| Architecture baseline and the minimum boundary of a minimal implementation | `docs/guides/ARCHITECTURE_BASELINE.md` |
| Architecture layering modes: options, selection criteria, and declaration | `docs/guides/ARCHITECTURE_LAYERING.md` |
| Frontend interaction baseline: feedback, confirmation, data capacity, form hosting, and state coverage | `docs/guides/FRONTEND_INTERACTION.md` |
| Product robustness and foolproofing: input validation, error semantics, idempotency, transactions, and config fail-fast | `docs/guides/PRODUCT_ROBUSTNESS.md` |
| Reporting and communication: message-intent classification, abstraction level, terminology, and identifiers | `docs/guides/COMMUNICATION.md` |
| Environment variables: key names, readers, and failure semantics | `docs/tech/ENVIRONMENT.md` |
| Registration, on-disk storage, and by-name reference of secrets | `docs/tech/ENVIRONMENT_CONVENTIONS.md` |
| Development environment, commands, verification matrix, and commit granularity | `docs/guides/DEVELOPMENT.md` |
| Branch and worktree loop: branch origin, target, merge, and cleanup | `docs/guides/WORKTREE.md` |
| Document titles, numbering, templates, and redundancy boundaries | `docs/guides/DOCUMENT_FORMAT.md` |
| Document ownership, conflict arbitration, fact states, and entry mirrors | `docs/guides/DOCUMENT_GOVERNANCE.md` |
| Time and time zones: storage, parsing, display, and business timezone | `docs/tech/TIME_CONVENTIONS.md` |
| Cross-batch implementation plans and change specs (not a long-term truth source; only references truth sources) | `docs/plans/README.md` (index; concrete specs under `spec/`) |
| Important architecture decisions | `docs/decisions/README.md` (governance rules and index; concrete decisions in `ADR-NNNN-*.md`) |
| Behavior change log (appended by date) | `docs/CHANGELOG.md` |

<!-- canonwrit:doc-matrix:owner -->

When documents conflict or the implementation leads the specification, do not choose the side that is convenient to implement: first produce an arbitration candidate and obtain the owner's valid ruling.
