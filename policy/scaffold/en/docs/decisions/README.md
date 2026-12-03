# Decision index

| Scope | This repository's important architecture decisions and their status |
| Out of scope | Detailed records of business implementation; implementation history goes into CHANGELOG |

## Creation gate

For new features, bug fixes, behavior changes, and architecture adjustments, run the ADR check first; until a matched item clears the gate, do not proceed to
specification, tests, or implementation. A matched check item does not necessarily mean a new number is required: first decide whether the archival action is revising an
existing ADR or creating a new ADR—only "supersede" assigns a new number; clarification and implementation correction must not create a new ADR.

## Trigger list

Changing, overturning, or bypassing an `accepted` decision; changing system boundaries, public contracts, data, or security; selecting a long-term solution for a core
mechanism or key dependency among two or more viable options; introducing irreversibility that is hard to roll back safely; needing to change two or more authoritative
specifications that jointly depend on one design trade-off; forming a long-term exception—when any item genuinely matches, produce an ADR candidate first.
Backward-compatible field extensions match only when they form a new long-term constraint; a normal feature syncing several documents does not automatically match the cross-specification item.

## Non-triggering scope

An existing specification uniquely determines the implementation; local, replaceable, low-cost, reversible implementation details; refactoring or performance optimization
that does not change external behavior; a bug fix that brings the implementation back in line with an existing specification; copy, comment, link, and format fixes; short-term experiments.
When an item satisfies both an exclusion and a trigger, the trigger prevails and the owner decides.

## Record structure

Every ADR must fill all four columns: what was chosen, what was given up, why, and **what the cost is**. Structural, irreversible, or cross-batch changes must also state
samples, metrics, and cost definitions under "Verification"; the rest write "not applicable" with a reason.

## Arbitration and records

When a match occurs, produce an ADR candidate first (title, matched item, open question, at least two options, long-term impact) and pause specification and implementation
until the owner rules. On a non-match, record `ADR check 1–8: no`; writing only "no ADR needed" does not satisfy the review requirement; record it in the relevant
specification or the current CHANGELOG entry. Block progression to acceptance-test design when a specification review lacks an ADR check result; raise it as a blocker when
a review finds an obvious matched item but no ADR or exemption record.

## Current index

| Number | Title | Status |
|---|---|---|
| [ADR-0001](ADR-0001-governance-baseline.md) | Governance baseline | accepted |
