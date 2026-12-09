# Technical architecture (tech/)

This directory defines this repository's **technical architecture, time, and environment definitions**.

| Document | Content |
|---|---|
| [architecture.md](architecture.md) | System layering, component responsibilities, and key mechanisms |
| [environment.md](environment.md) | Environment variables: key names, readers, and failure semantics |
| [time-conventions.md](time-conventions.md) | Time and time zones: storage, parsing, and display definitions |
| [environment-conventions.md](environment-conventions.md) | Environment variables and secrets: key registration, on-disk storage, and by-name reference |

## Reading order

Read [architecture](architecture.md) first for the overall picture; for time storage, parsing, and display read
[TIME_CONVENTIONS](time-conventions.md), for environment keys and failure semantics read
[ENVIRONMENT](environment.md), and for sensitive values such as secrets read
[ENVIRONMENT_CONVENTIONS](environment-conventions.md); for the rationale behind decisions see [`../decisions/`](../decisions/README.md).
