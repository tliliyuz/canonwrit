# DOCUMENT GOVERNANCE — Document governance guide

> English translation of the authoritative Chinese document `docs/guides/document-governance.md` maintained by the governance platform. If the translation and the Chinese original differ, the Chinese original governs.

| Scope | Document ownership, fact states, conflict arbitration, and document-change gates |
| Out of scope | Markdown layout templates and ADR trigger conditions; they are in DOCUMENT_FORMAT and the decision index respectively |

This document defines how to discover, own, arbitrate, settle, and verify product and engineering facts: which document a fact should enter, and what to do when implementation and specification conflict. Titles, numbering, templates, and redundancy boundaries are defined by [DOCUMENT_FORMAT](document-format.md), and whether an architecture trade-off needs an ADR is defined by the [decision index](../decisions/README.md).

Before any Markdown addition, modification, deletion, or move begins, you must read this guide and DOCUMENT_FORMAT in full. Like the ADR check, this action is a mandatory prerequisite gate and cannot be skipped on the grounds of "only changing one sentence", "only adding a link", or "pure documentation".

## 1. Governance goals

- The specification is an input to implementation, not a retroactive record of existing code.
- One fact has only one authoritative source; other documents only reference it or record status.
- Clearly distinguish current implementation, approved goals, migration process, and verification results.
- Tests can only execute the specification and must not gain legitimacy for unauthorized behavior by their mere existence.
- Every exception has an owner, reason, deadline, and exit condition, and does not form an open-ended compatibility debt.

## 2. Document types and responsibilities

| Type | Question answered | Must not carry |
|---|---|---|
| Requirements specification | What to do, for whom, how to accept | Technical implementation steps |
| Architecture specification | Service boundaries, data layering, deployment topology, and evolution gates | Discussion history of important trade-offs |
| Interface contract | Endpoints, request fields, responses, and empty-state semantics | Page interaction, table structure |
| Environment variables | Key names, readers, and failure semantics | Deployment steps |
| Data definitions | Fields, coverage boundaries, and quality gaps | Product behavior definitions |
| Data model | Tables, columns, primary keys, indexes, idempotency keys, and persistence boundaries | State transitions and lifecycle, business rules |
| Run cycles | Cycle, idempotency keys, business-day splitting, and settlement | Table-creation DDL |
| ADR | Why a long-term solution was chosen | Current construction checklist |
| Plan | When, and in what dependency order, to deliver | Claiming a capability is already implemented |
| Guide | How to execute development and governance actions | Defining product behavior |
| Change log | Reviewable changes that happened and verification results | Future plans, unexecuted results |

Ownership is judged from this table's type definitions and each authoritative document's "Scope" and "Out of scope". The entry file's authoritative document matrix is a navigation index and a set of examples for this repository's authoritative sources, not an exhaustive ownership list: it lists existing documents and their topics for lookup; a missing row only means navigation has not been registered, and must not be read as the fact class having no authoritative source or as grounds to create a new document. Repository-unique authoritative sources are still registered by each repository in `canonwrit.toml`'s `[[doc_matrix]]` and rendered by `sync`; this table constrains only "what a type carries" and does not enumerate every file of every repository.

An authoritative document's "Scope" and "Out of scope" are inputs to the ownership judgment and must be written to be decidable: state which fact classes it receives and name the adjacent fact classes it does not; a document name, domain name, or "this domain" alone does not form a usable boundary.

Frontend facts are separated by class: interaction behavior (feedback, confirmation, async, capacity, state coverage, and so on), page form and page-level acceptance, component layering and inventory, visual style and design tokens, and frontend test strategy each stand as their own document; when such a class exists, register the single authoritative source per §7.2 or `[[doc_matrix]]`. Do not mix interaction rules, component design, and visual design in the same document. The platform floor for interaction behavior is in [FRONTEND_INTERACTION](frontend-interaction.md), and project additions and tightening are written in the project's frontend authoritative documents.

## 3. Fact state model

Each behavior that needs cross-document tracking can be in only one of the following states:

| State | Condition | May claim |
|---|---|---|
| `observed` | Evidenced from code, run results, or old documents, not yet arbitrated | "currently observed" |
| `proposed` | A reviewable proposal is raised, not yet confirmed by the owner | "suggested" |
| `specified` | The authoritative specification is confirmed and can yield clear acceptance criteria | "approved specification" |
| `implemented` | Implementation is complete but the required full verification is not done | "implemented, pending verification" |
| `verified` | The tests and gates the specification requires all have actual evidence this time | "verified" |
| `deprecated` | A replacement, observation window, and exit condition are provided | "deprecated, compatible in progress" |
| `retired` | Consumers have exited and the compatibility entry or old format is removed | "removed" |

Do not interpret "the document status is a confirmed design" as the feature being implemented; do not interpret an old test passing as its asserted behavior being authorized by the specification.

## 4. Document change gates

Any document change runs the format and governance pre-check first; when behavior is involved, continue with the fact and ADR gates:

```text
Read DOCUMENT_FORMAT and DOCUMENT_GOVERNANCE in full
  → list the fact classes this change contains
  → judge the receiving document for each class from the document types and each document's "Scope" / "Out of scope"
  → gather evidence for facts
  → classify conflicts
  → ADR check and arbitration
  → update the authoritative specification
  → derive acceptance criteria and tests
  → RED / GREEN / REFACTOR
  → update the change log and status
  → format, reference, link, and responsibility checks
```

Gate rules:

1. Do not edit any Markdown before reading both guides in full.
2. Do not propose a fix before gathering evidence; check at least the authoritative specification, current implementation, related tests, and recent commits.
3. When the authoritative source is missing or two authoritative documents define the same fact, pause tests and implementation.
4. The ADR check must precede the specification arbitration; matched items clear the gate per the decision index.
5. When implementation conflicts with a confirmed specification, fix the implementation by default; changing the specification requires an independent reason and explicit owner approval.
6. Until the owner explicitly chooses "implementation obeys the specification" or "change the specification", do not fixate either option with tests.
7. The completion statement must state the specification, implementation, and verification status separately, and must not cover all three with one "done".
8. Authoritative ownership is judged by **fact class**, not by change title: list fact classes first, then judge the receiving document for each from §2's document types and the candidate documents' "Scope" / "Out of scope"; the judgment is not based on whether the matrix happens to have a row, and a missing row does not mean no owner. When one change spans multiple fact classes, all receiving documents must be updated in the same change, and entry documents alone must not be edited. When no document receives a fact class after judging by definitions, handle it via the derived loop in §7.2 and do not silently stuff it into the entry document; record the "fact class → receiving document" judgment in this change's change log so it can be reviewed.

## 5. Conflict classification and handling

- Implementation deviates from the specification: the specification is already uniquely clear; treat it as a defect, keep the specification, and derive correct acceptance tests from it.
- Implementation leads, specification missing: mark `observed` and pause expansion; the owner arbitrates between deleting/converging or formally adopting.
- Migration state differs from target state: fully record current state, target state, migration steps, consumers, observation, exit gate, and deletion time; a single migration fact is defined in only one place, and other documents link to it.
- Authoritative document conflict: determine the single ownership per the entry file's authoritative matrix; the owning document keeps the definition, and other documents delete the duplicate description and switch to a link. When the matrix cannot decide, the owner confirms ownership first.

Do not choose the side more convenient to the current implementation, and do not choose formal adoption merely because the code already exists or the tests already pass.

## 6. Document arbitration candidate

Use the following format for each question to arbitrate, handling one logical fact at a time:

```text
Document arbitration candidate
- Candidate title:
- Discovery date: YYYY-MM-DD
- Current implementation facts:
- Current test facts:
- Single authoritative source:
- Conflict type: implementation deviation / implementation leads / migration state / document conflict
- Current state:
- Approved target state:
- Viable options: at least two
- ADR check result:
- Recommended ruling:
- Affected documents, tests, and implementation:
- Migration and exit conditions: write "not applicable" when not applicable
- Owner ruling: pending
```

A valid ruling only needs to name the selected option or course of action; wording is free and may be terse: for example, "yes, option 1" selects option 1, and "implementation obeys the specification, because ..." selects the former; no fixed phrasing or template is required.
Replying only "yes", "okay", "continue", or a bare link without naming an option does not constitute a ruling when several options exist.
The same applies to ADRs: name which ADR to create or revise, or that it is exempt, and keep pausing when the reply is ambiguous.

## 7. Redundancy, length, and authoritative document derivation

### 7.1 Redundancy and length control

- A section solves only one problem; a paragraph expresses only one topic and is split beyond five sentences.
- A non-authoritative projection keeps at most one summary paragraph or three summary items, then links the authoritative source.
- Historical process enters only ADRs or the change log; the current specification keeps no per-round discussion or temporary state.
- A complete list, matrix, schema, or state machine is maintained in only one copy; a second copy found must be converged on the spot.
- Do not add an authoritative document without owner approval; before adding one, explain the responsibility boundary and its receiving relationship with existing documents. An ADR's design approval does not replace this approval; the two are confirmed separately. Registering `authority_docs` in `canonwrit.toml` is the mechanical landing point for approval (that file belongs to the owner); the `new_authority_doc` check reports a new document that carries "Scope" metadata without registration. `init`/`adopt` first use `--plan` to list pending authoritative documents without writing, after which the owner approves creation with repeatable `--approve-doc <path>` options. Only type-A managed documents and scaffolds carrying "Scope" metadata fall under this gate; ADRs, directory indexes, and entry files do not. Unapproved documents are not created and the command returns 1; partial approval creates only approved documents. `--approve-doc` approves creation only and does not replace `authority_docs` registration: a new configuration records the approved documents actually created, while an existing configuration is not silently rewritten and the owner must register them before verification. `sync` rebuilds only managed documents already registered or present in HEAD and never creates authoritative documents silently during an upgrade.
- The entry file keeps only hard constraints and indexes; long exposition goes into authoritative documents under `docs/`. The total entry lines and the repository-specific block lines are enforced by the `entry_budget` check.

### 7.2 Authoritative document derivation loop

Before writing, judge each fact class from §2's type definitions and each document's "Scope" / "Out of scope"; if a fact class has no authoritative document declaring that it receives it, and the fact is judged to keep producing content, you must explicitly decide whether to create a new authoritative document, and must not silently stuff it into the entry document or create one merely because the matrix lacks a row. A new authoritative document must be scoped by document type (§2); it must not be named after a feature, domain, or batch, and must not receive multiple types of facts in one document—split cross-type content into the receiving document for each type. Creation requires owner approval per §7.1.

A new authoritative document must deliver a four-part set within the same change; missing one means the split is incomplete:

- Document body: contains "Scope" and "Out of scope" metadata and names the fact class it receives;
- Matrix registration: register the topic and path in `canonwrit.toml`'s `[[doc_matrix]]`; `sync` renders it into the entry;
- Backlink: add a line "facts of this class are in X" from the split or related old authoritative document so ownership is traceable;
- Write route: state in the document's change governance "which fact class belongs to this document", giving future content a clear landing point.

When the decision is not to create one, the fact class must be assigned to some existing authoritative document's receiving statement, so the decision leaves a trace that later readers can review.

### 7.3 Derived-translation rule

English and other translations are artifacts derived from the authoritative Chinese document; the Chinese original remains the single authoritative source, and a translation does not constitute a second authoritative source. Each translation carries a top annotation naming the Chinese source path and stating that ambiguity is governed by the Chinese original. When the Chinese specification changes, the corresponding translation is updated in the same change; a translation may change wording and examples, but rule semantics, thresholds, and exit conditions must correspond one-to-one with the original, and example values must stay illustrative rather than being read as defaults.

## 8. Review checklist

- [ ] one fact has only one authoritative source;
- [ ] translations correspond one-to-one with the Chinese original, name their Chinese source, and do not form a second authority;
- [ ] new facts land in the single authoritative document for their fact class; cross-fact-class changes update all receiving documents in the same change; new authoritative documents deliver the four-part set per §7.2 or leave a trace for not creating one;
- [ ] DOCUMENT_FORMAT and DOCUMENT_GOVERNANCE were read in full before modification;
- [ ] document type, section template, heading numbering, and entry grammar follow DOCUMENT_FORMAT;
- [ ] `AGENTS.md` and `CLAUDE.md` are byte-for-byte identical and the entry is within budget;
- [ ] the ADR check result satisfies governance rules;
- [ ] current state, target state, and implementation status are not mixed;
- [ ] migration exceptions include consumers, observation, and exit conditions;
- [ ] acceptance criteria can be directly turned into automated tests;
- [ ] the change log records only changes that actually happened and includes the date;
- [ ] there is no `TBD`, `TODO`, open-ended "temporary", or unverifiable description;
- [ ] links, titles, schema references, and version numbers are resolvable, with no absolute paths;
- [ ] there are no secrets, passwords, or token values;
- [ ] implementation and tests are not treated as specification sources;
- [ ] `canonwrit verify` and `git diff --check` both pass.

When any item is unmet, the document review must not pass, and subsequent tests or production implementation stay paused.

## 9. Incremental drift prevention

1. Modify facts in the single authoritative source and keep stable section links.
2. Run `canonwrit verify`; fix this repository's content per the failure list rather than changing the managed shared specification.
3. After modifying an authoritative document, search the repository for references to it and update only the truly affected projections and states; when moving or renaming a rule document, sync path references in guard hooks, script comments, pre-commit configuration, and command documents (`manifest_complete` only verifies managed blocks; the rest is covered by human effort under this rule).
4. A document marked `deprecated` keeps only the deprecation reason, migration entry, and historical notes, and must not add contract facts.
5. When behavior facts change, continue the ADR / specification / test gates; a pure ownership or navigation change does not expand into business implementation.
