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

<!-- canonwrit:section:decision-families begin -->
<!-- canonwrit:section:decision-families end -->

| Decision family | Current carrier ADR | Current effective scope |
|---|---|---|
| Governance baseline | [ADR-0001](adr-0001-governance-baseline.md) | This repository's governance baseline |

## Non-triggering scope

An existing specification uniquely determines the implementation; local, replaceable, low-cost, reversible implementation details; refactoring or performance optimization
that does not change external behavior; a bug fix that brings the implementation back in line with an existing specification; copy, comment, link, and format fixes; short-term experiments.
When an item satisfies both an exclusion and a trigger, the trigger prevails and the owner decides.

<!-- canonwrit:section:decision-process begin -->
<!-- canonwrit:section:decision-process end -->

## Current index

| Number | Title | Status |
|---|---|---|
| [ADR-0001](adr-0001-governance-baseline.md) | Governance baseline | accepted |
