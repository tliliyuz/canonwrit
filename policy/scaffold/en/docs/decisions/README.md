# Decision index

| Scope | This repository's important architecture decisions and their status |
| Out of scope | Detailed records of business implementation; implementation history goes into CHANGELOG |

## ADR change types

The judgment and archival action for amend / supersede / clarify are defined once in [DOCUMENT_FORMAT §3.2](../guides/document-format.md); a matched trigger does not necessarily require a new number. This section does not restate them; that guide is the single authority.

## Trigger list

Changing, overturning, or bypassing an `accepted` decision; changing system boundaries, public contracts, data, or security; selecting a long-term solution for a core
mechanism or key dependency among two or more viable options; introducing irreversibility that is hard to roll back safely; needing to change two or more authoritative
specifications that jointly depend on one design trade-off; forming a long-term exception—when any item genuinely matches, produce an ADR candidate first.
Backward-compatible field extensions match only when they form a new long-term constraint; a normal feature syncing several documents does not automatically match the cross-specification item.
When several items match one core design trade-off, assign one decision family and prefer amending the ADR that carries that topic.

## Decision families and carriers

Before adding, amending, or superseding an ADR, register its decision family and current carrier ADR; renumbering, merging, or rewriting history is not required.

| Decision family | Current carrier ADR | Current effective scope |
|---|---|---|
| Governance baseline | [ADR-0001](adr-0001-governance-baseline.md) | This repository's governance baseline |

## Non-triggering scope

An existing specification uniquely determines the implementation; local, replaceable, low-cost, reversible implementation details; refactoring or performance optimization
that does not change external behavior; a bug fix that brings the implementation back in line with an existing specification; copy, comment, link, and format fixes; short-term experiments.
When an item satisfies both an exclusion and a trigger, the trigger prevails and the owner decides.

## Record structure

Every ADR must fill all four columns: what was chosen, what was given up, why, and **what the cost is**. Structural, irreversible, or cross-batch changes must also state
samples, metrics, and cost definitions under "Verification"; the rest write "not applicable" with a reason.

## Arbitration and records

When a match occurs, produce an ADR candidate first (title, matched item, open question, at least two options, long-term impact) and pause specification and implementation
until the owner rules. The candidate and check result must answer: which decision family it belongs to, which ADR currently carries it, and why amending that ADR is insufficient.
A new ADR must declare one of two things: which existing ADR's core premise it replaces; or that this is a new decision family that no existing ADR carries, approved by the owner.
An implementation plan, migration batch, status transition, or temporary compromise is not by itself a reason to create a new ADR.

On a non-match, record `ADR check 1–8: no`; writing only "no ADR needed" does not satisfy the review requirement; record it in the relevant
specification or the current CHANGELOG entry. Block progression to acceptance-test design when a specification review lacks an ADR check result. Review must not merely check
whether an ADR exists; verify the archival action per `DOCUMENT_FORMAT` §3.2: an amendment updates the original ADR and keeps a dated revision record; a supersession names the core
premise being replaced, states the target state in the new ADR, marks the old ADR `superseded`, and cross-links both ADRs and the index; a clarification only updates specifications,
fixes implementation, or records CHANGELOG without incorrectly creating a new number. Raise a blocker when an obvious matched item has no ADR or exemption record, or the archival action is invalid.

## Current index

| Number | Title | Status |
|---|---|---|
| [ADR-0001](adr-0001-governance-baseline.md) | Governance baseline | accepted |
