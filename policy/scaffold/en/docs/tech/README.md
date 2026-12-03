# Technical architecture (tech/)

This directory defines this repository's **technical architecture, time, and environment definitions**.

| Document | Content |
|---|---|
| [architecture.md](architecture.md) | System layering, component responsibilities, and key mechanisms |
| [ENVIRONMENT.md](ENVIRONMENT.md) | Environment variables: key names, readers, and failure semantics |
| [TIME_CONVENTIONS.md](TIME_CONVENTIONS.md) | Time and time zones: storage, parsing, and display definitions |
| [ENVIRONMENT_CONVENTIONS.md](ENVIRONMENT_CONVENTIONS.md) | Environment variables and secrets: key registration, on-disk storage, and by-name reference |

## Reading order

Read [architecture](architecture.md) first for the overall picture; for time storage, parsing, and display read
[TIME_CONVENTIONS](TIME_CONVENTIONS.md), for environment keys and failure semantics read
[ENVIRONMENT](ENVIRONMENT.md), and for sensitive values such as secrets read
[ENVIRONMENT_CONVENTIONS](ENVIRONMENT_CONVENTIONS.md); for the rationale behind decisions see [`../decisions/`](../decisions/README.md).
