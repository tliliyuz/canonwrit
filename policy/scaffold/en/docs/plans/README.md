# Implementation plans (plans/)

This directory records **cross-batch implementation plans**: batch breakdown, dependencies, rollback, and progress. Single-batch changes do not get a plan file;
cross-batch change specs are named by date and placed in the `spec/` subdirectory.
This directory is not a long-term truth source: conclusions settle into authoritative documents, and implementation history goes into [CHANGELOG](../CHANGELOG.md).

| Document | Content |
|---|---|
| [ROADMAP.md](ROADMAP.md) | Ideal schedule: rough direction and phase breakdown, no time commitment, not an admission gate |
| (none yet) | The rest are cross-batch implementation plans |

## Reading order

Judge current behavior by the authoritative documents and whether something is implemented by [CHANGELOG](../CHANGELOG.md);
read this directory only when you need the breakdown and progress of a particular cross-batch change.
