# Documentation center

This directory is layered into "contracts, decisions, guides, plans, and tech". To find constraints, read the contracts and guides first; to find history, read the decisions and
change log; to find implementation plans, read plans. The root entry is [AGENTS.md](../AGENTS.md).

## Documentation layers

| Directory or file | Responsibility | Content rules |
|---|---|---|
| [`contracts/`](contracts/README.md) | External contracts | Platform contracts and interface definitions this repository depends on |
| [`decisions/`](decisions/README.md) | Architecture decision records | Alternatives and consequences of important choices; cannot replace the current specification |
| [`guides/`](guides/README.md) | Operating guides and general standards | SDD, document format, document governance, development guide |
| [`plans/`](plans/README.md) | Implementation plans | Cross-batch implementation plans; not a long-term truth source |
| [`tech/`](tech/README.md) | Technical architecture | Layering, component responsibilities, and time definitions |
| [`CHANGELOG.md`](CHANGELOG.md) | Change log | Records only reviewable behavior changes that happened and actual verification |

## Reading order

To find system constraints, read [`tech/architecture.md`](tech/architecture.md) and [`contracts/`](contracts/README.md) first;
to execute development and documentation changes, follow [`guides/`](guides/README.md); to judge whether a feature is implemented, use
[`CHANGELOG.md`](CHANGELOG.md).
