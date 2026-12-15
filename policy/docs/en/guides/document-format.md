# DOCUMENT FORMAT — Document format standard

> English translation of the authoritative Chinese document `docs/guides/document-format.md` maintained by the governance platform. If the translation and the Chinese original differ, the Chinese original governs.

| Scope | The structure, numbering, expression, and redundancy boundary of Markdown documents in the repository |
| Out of scope | Fact ownership, conflict arbitration, and ADR trigger conditions; see DOCUMENT_GOVERNANCE and the decision index |

This document defines only the structure, numbering, expression, and redundancy boundary of documents. Fact ownership and maintenance flow are defined by [DOCUMENT_GOVERNANCE](document-governance.md), and architecture trade-offs are defined by the [decision index](../decisions/README.md).

## 1. General format

### 1.1 Titles and metadata

- Each file allows only one H1, in the form `# English identifier — English title`; ADRs use `# ADR-NNNN — title`, and README, CHANGELOG, and entry files may be exceptions per their own templates.
- Authoritative specifications, technical documents, data documents, plans, and guides place a metadata table after the H1, with fields ordered "document status, last update, scope, out of scope, related decisions"; a field with no value writes "none" rather than omitting the row.
- Authoritative specifications, technical documents, and data documents must fill "Scope" and "Out of scope".
- Specification and plan statuses use only `observed / proposed / specified / implemented / verified / deprecated / retired`; ADRs use `proposed / accepted / deprecated / superseded`.

### 1.2 Heading levels and numbering

- The H2 of authoritative specifications, technical documents, data documents, and guides uses continuous integers: `## 1. ...`, `## 2. ...`, with no gaps.
- An H3 is used as `### 2.1 ...` when two or more parallel topics exist under the same H2; when there is only one sub-topic, write it directly as an H2.
- An H4 is used only in a long section with two or more parallel sub-topics within an H3; do not simulate a heading with a bolded paragraph lead.
- Heading numbers express document structure, not version, priority, or implementation order.
- ADRs use fixed semantic headings and do not manually number sections; options use `### Option A`, `### Option B`.
- Managed section headings carry no numeric number (for example, `## Verification matrix`); the block delimited by `canonwrit:section:*` markers is transparent to the host's numbering sequence; H2 headings outside the block must still use continuous numbering. Section host documents are automatically included in the numbering check and are not exempt because `numbered_docs` does not register them; a directory index `README.md` used as a host keeps its semantic headings and is not automatically included, and must be explicitly registered in `numbered_docs` when numbering is required.

### 1.3 Paragraphs, lists, and tables

- A paragraph expresses only one topic and is recommended to be no more than five sentences; beyond that, split it into subsections, lists, or tables.
- Use an unordered list for parallel requirements, an ordered list for strict order, and a table for status mapping or field comparison.
- Items in the same list use consistent grammar and punctuation; complete sentences end with a semicolon and the last item with a period, and phrase lists have no sentence-ending punctuation.
- Each table row expresses one independently reviewable fact; a cell must not be stuffed with a multi-stage implementation log.
- A vertical bar inside a table cell must be escaped, otherwise the whole table is misparsed.
- Commands, schemas, state machines, and flow charts use code blocks; do not carry ordinary prose in code blocks.

### 1.4 Links and references

- Use a relative link on the first reference to a document in this repository; afterwards a stable document name or section number may be used.
- References within the same repository always use relative paths; do not write absolute paths, which break on another machine.
- Across documents, reference only authoritative facts and do not copy whole definitions; a reference must state the connection point.
- When a section is renumbered, sync all references in the repository; when a file moves, sync the directory index and backlinks.
- Do not use a bare path in place of a clickable link, except for paths in code blocks or commands.
- When referencing an ADR number in the body, use a relative link whose target is the actual ADR file under this repository's `docs/decisions/`; when a platform decision genuinely must be referenced and this repository lacks the file, write `platform ADR-NNNN`, `canonwrit ADR-NNNN`, or `governance-platform ADR-NNNN`. Bare numbers are exempt inside `docs/decisions/`, `docs/plans/`, and the change log.

### 1.5 File names

- Lowercase letters, digits, and hyphens are general naming recommendations. Markdown file names have no shared machine-enforced format; each consumer repository chooses names for its own documents.
- The recommendation does not override platform fixed paths: managed files registered in `policy/manifest.toml`, entry files, the configured `decisions_dir/README.md`, and `README.md` required by standard documentation directories are read, written, and checked at their declared exact paths. A repository-owned path does not become a platform fixed path by implication.
- In-repository Markdown links continue to use filesystem resolution and existence checks for their relative targets; paths are not rewritten and old-path aliases are not searched. The host filesystem's own case behavior still applies. `ADR-NNNN` is an identifier in decision content; ADR validation scans Markdown files in the decisions directory other than the index and validates the H1 number, independent of the file name format.
- Markdown discovery treats the extension case-insensitively. Naming style does not affect H1, heading hierarchy, links, managed blocks, entry mirroring, or other structural checks.

## 2. Content organization and redundancy

### 2.1 Single responsibility

| Document type | Answers only | Must not carry |
|---|---|---|
| ADR | Why this long-term solution was chosen | Current construction checklist, repeated specifications |
| Specification and technical documents | Currently effective goals, boundaries, failure semantics, acceptance gates | Discussion process, per-commit records |
| Plans and roadmap | Goals, scope, dependencies, exit gates | Test cases, per-batch operating steps |
| Test cases | Preconditions, operations, expectations | Scheduling, implementation approach, completion statements |
| Change log | Changes that happened and actual verification | Future plans, unexecuted results |
| README | Navigation, entry, shortest usage notes | Specialized specification bodies |
| Entry file | Hard constraints and authoritative document matrix | Long general exposition |

### 2.2 Projection length

- A non-authoritative document keeps at most one summary paragraph or three summary items for the same fact, and links the authoritative source.
- Implementation batches, acceptance matrices, field definitions, and state machines each have only one complete version.
- Historical background stays only in ADRs and the change log; a specification body keeps only conclusions that affect current behavior.
- When a second copy of the same list appears in a document, keep the one whose responsibility fits best and turn the rest into links.

### 2.3 Current state and target state

- `observed`, `proposed`, `specified`, and implemented states must be shown in separate sections or tables.
- Proposed content must be marked in its title or metadata and must not be mixed into accepted entries without a status.
- Completion status is evidenced only in the plan summary and the change log; a specification states only currently effective behavior and approved-but-unimplemented goals.

## 3. Document type templates

### 3.1 Authoritative specifications, technical documents, data documents, and guides

```text
# NAME — title

metadata table

responsibility statement / navigation

## 1. Goals and scope
## 2. Core definitions or structure
## 3. Behavior, boundaries, or execution rules
## 4. Failure and safety semantics
## 5. Acceptance or verification
## 6. Current status and gates
## 7. Change governance
```

Sections may be added or merged by topic, but the numbering within a document must be continuous, and the section order keeps "definition → behavior → constraint → acceptance → status".

### 3.2 ADR

```text
# ADR-NNNN — title

metadata table: status, date, decision maker, related decisions

## Context
## Decision question
## Alternatives
## Decision
## Boundaries
## Consequences
## Acceptance criteria
## Revision record
```

- An accepted ADR keeps no undecided wording such as "candidate" or "suggest adopting"; historical candidate content goes into the alternatives.
- A matched ADR trigger does not necessarily require a new number: first decide the archival action (amend / supersede / clarify), then whether to create a new ADR.
- **Amendment**: a local scope, parameter, or responsibility convergence within the same decision family, with the core boundary unchanged. Update the original ADR directly and keep a dated revision record without assigning a new number; outdated clauses in the text must be changed to the current semantics in place, not merely contradicted by an appended note. The currently effective decision is defined once each in the decision and boundaries.
- **Supersede**: overturn the core premise, or change the system boundary, data ownership, security model, irreversible migration, or long-term compatibility commitment. A new ADR fully defines the target state, and the old ADR is marked `superseded` and keeps its historical content; do not rewrite it as a current specification.
- **Clarification / implementation fix**: does not change an accepted decision; only supplements the single authoritative specification, fixes implementation, or cleans up documentation; do not create a new ADR, record it in the specification or CHANGELOG.
- Amendments and supersessions must form a traceable relationship across the original ADR, the new ADR (if any), and the index.

### 3.3 README and directory index

The root README is for external readers meeting the repository for the first time and is organized per the structure below, which may be trimmed per project but must not mix in a maintainer's perspective:

- Project positioning: one paragraph on what the project is and what problem it solves.
- Core features: the main capabilities the project offers, in language an external reader can understand.
- Architecture diagram: a component or data-flow sketch carried in a code block (for example, Mermaid).
- Quick start: the minimum steps from installation to a working run, listing dependency requirements.
- Documentation entry: index links pointing to the documentation center.

Expression boundary of the root README:

- Aimed at first-time visitors: project coined terms and abbreviations give a full name or explanation on first use; common technical and industry terms need no explanation.
- Do not write maintainer-perspective content such as internal progress, batch scheduling, or migration phases; these go only into the change log and decision records.
- Do not copy specification bodies, ADR bodies, or complete environment guides; give only summaries and links.

A directory README writes only "this directory's responsibility, file index, reading order". When the platform standard directories `docs/`, `docs/contracts/`, `docs/guides/`, `docs/plans/`, `docs/tech/`, `docs/decisions/` contain Markdown files, they must provide a `README.md` whose existence is checked by `document_format`; repository-custom directories and `ROADMAP` are not included.

### 3.4 Change log

- New entries go at the top of the file, in the form `- **topic (YYYY-MM-DD, type/status)**: summary`.
- Each entry records only one logical change and may contain three short paragraphs—scope, verification, and status—without a follow-up checklist.
- The actual commands and results must match this execution; content not run must not be written as passed.

## 4. Format acceptance

- [ ] exactly one H1, heading levels do not jump;
- [ ] H2/H3 that need numbering are continuous and consistent with the parent;
- [ ] no bolded paragraph lead used in place of a heading;
- [ ] current state, target state, and history are not mixed;
- [ ] the same fact, list, or table has only one complete source;
- [ ] links of added or renumbered sections are synced;
- [ ] authoritative documents have complete boundary metadata, and deprecated documents add no contract facts;
- [ ] no absolute-path links, no secrets or passwords;
- [ ] `canonwrit verify` and `git diff --check` pass.
