# ARCHITECTURE BASELINE — Architecture baseline and minimal-implementation boundary

> English translation of the authoritative Chinese document `docs/guides/architecture-baseline.md` maintained by the governance platform. If the translation and the Chinese original differ, the Chinese original governs.

| Scope | The architecture baseline after each consumer repository's `init`, and the minimum boundary of a "minimal implementation" |
| Out of scope | Technology-stack commands and atomic layers (see `packs/` and `canonwrit.toml`); product requirements and interface fields (see each repository's specs and `docs/contracts/`) |

This document is the full text of the architecture requirements in the entry's "Core rules". [SDD](sdd.md) governs the "specification before implementation" flow; this document governs the architecture baseline before the flow starts and how minimal a "minimal implementation" really is. Both apply at the same time, and the stricter one prevails on conflict.

## 1. Goal and scope

- After `init` and before the first feature enters specification and implementation, a new repository must write the architecture baseline in `docs/tech/architecture.md`; do not start implementation before the baseline holds.
- When an existing repository adds a subsystem, changes the deployment topology, or introduces new storage and external dependencies, update the same baseline first.
- The architecture baseline writes current facts and explicit assumptions, not a vision; a different technology stack does not change any requirement of this document.

## 2. Content of the architecture baseline

`docs/tech/architecture.md` must answer at least the questions in the table below; write a reviewable conclusion for each, not a placeholder.

| Item | Must answer |
|---|---|
| System boundary and dependencies | Who the upstream and downstream are, the call direction, and explicit non-goals |
| Module breakdown | One sentence of responsibility per module; the dependency direction between modules can be drawn as a one-way graph |
| Data and persistence | Storage choice, schema ownership, migration method, data lifecycle |
| Interfaces and wiring | Location of external contracts; the full path from the frontend or caller to the real interface |
| Quality-attribute assumptions | Performance targets, concurrency and capacity assumptions, availability, and failure semantics |
| Extension points | Reserved extension points and their trigger conditions; write "none" if there are none |

Non-goals must be listed explicitly; "we'll deal with it later" does not count as a non-goal.

## 3. Design principles and pattern selection

- **High cohesion and low coupling** is checked with two operational criteria: changing one requirement touches only one module; module dependencies are one-way and acyclic. When this cannot be met, adjust the boundary first and do not hide coupling behind abstraction layers.
- **Quality attributes are declared as needed**: performance, availability, and scalability commit only to the targets and assumptions written in the baseline; a module without such a declaration must not use words like "high-performance" or "high-availability" in its completion statement.
- **Design patterns are chosen by problem**: first state the problem to solve and the simple solution being given up, then introduce the pattern or abstraction layer; do not pattern for the pattern's sake, and do not reserve abstraction because "it might be used later".
- **Complexity budget**: for each new dependency, service, cache, or message queue, register its responsibility, alternatives, and exit condition in the baseline.
- **Packaging and layering forms are defined elsewhere**: this section gives only design patterns and coupling criteria; the selection of directory and packaging forms (by layer, by domain, monorepo, microservices) is in [ARCHITECTURE_LAYERING](architecture-layering.md).

## 4. Minimal-implementation boundary

A "minimal implementation" means the smallest usable vertical slice, not a placeholder implementation. A feature's minimal implementation must satisfy all of:

1. **Real persistence**: data lands in the storage declared by the baseline, including table creation or migration; do not replace a declared database with memory, temporary files, or local JSON.
2. **Real reads and writes**: all create, read, update, and delete operations involved in the acceptance criteria are implemented; do not implement only queries and display.
3. **Real interfaces**: interfaces are registered in `docs/contracts/` and can be really called; do not have only empty-shell endpoints.
4. **Real wiring**: the frontend or caller calls the real interface and does not point to throwaway scripts, a mock server, static JSON, or local files.
5. **End-to-end evidence**: the completion statement attaches a verification record of the real call chain (request → storage → UI or output).

The following forms are not minimal implementations and must not be delivered as a feature:

- a static page or a backend-less demo page posing as a feature;
- hardcoded or built-in sample data directly serving as business data;
- an interface that exists without a caller, or that has no implementation and returns only a fixed structure;
- a frontend pointing at a mock through a throwaway script or proxy;
- replacing behavior in the acceptance criteria with TODO, FIXME, or comments.

**Phased exception**: when part of the chain genuinely must be delivered first, register the migration state per [DOCUMENT_GOVERNANCE](document-governance.md) §5 (current capability, target state, consumers, switch point, and exit condition), and externally visible behavior must not pretend to be complete.

## 5. Acceptance and review

- The architecture baseline is reviewed together with the specification confirmation; without a baseline, or when the baseline clearly disagrees with the actual implementation, do not enter implementation and acceptance.
- A feature-completion review always answers five questions: is storage real, are reads and writes real, does the interface have a caller, does the wiring point to a real service, and is the evidence reproducible.
- The judgments above rely on human review; the checker only verifies that documents exist and are structured, and does not replace semantic arbitration.

## 6. Change governance

- Changes to the architecture baseline run the ADR check per each repository's [decision index](../decisions/readme.md); changing the system boundary, storage, or external contracts requires arbitration before changing the baseline.
- This document is distributed by the governance platform; changes to shared requirements go through the platform repository's `policy/` and manifest, not direct edits in consumer repositories.
