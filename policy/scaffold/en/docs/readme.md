# Documentation center

This directory is layered into "contracts, decisions, guides, plans, and tech". To find constraints, read the contracts and guides first; to find history, read the decisions and
change log; to find implementation plans, read plans. The root entry is [AGENTS.md](../AGENTS.md).

## Documentation layers

| Directory or file | Responsibility | Content rules |
|---|---|---|
| [`contracts/`](contracts/readme.md) | External contracts | Platform contracts and interface definitions this repository depends on |
| [`decisions/`](decisions/readme.md) | Architecture decision records | Alternatives and consequences of important choices; cannot replace the current specification |
| [`guides/`](guides/readme.md) | Operating guides and general standards | SDD, document format, document governance, development guide |
| [`plans/`](plans/readme.md) | Implementation plans | Cross-batch implementation plans; not a long-term truth source |
| [`tech/`](tech/readme.md) | Technical architecture | Layering, component responsibilities, and time definitions |
| [`changelog.md`](changelog.md) | Change log | Records only reviewable behavior changes that happened and actual verification |

## Reading order

To find system constraints, read [`tech/architecture.md`](tech/architecture.md) and [`contracts/`](contracts/readme.md) first;
to execute development and documentation changes, follow [`guides/`](guides/readme.md); to judge whether a feature is implemented, use
[`changelog.md`](changelog.md).
