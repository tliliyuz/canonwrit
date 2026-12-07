# Architecture

| Scope | This repository's system topology, component responsibilities, and key mechanisms |
| Out of scope | Shared governance specifications; see the managed blocks in AGENTS.md |

This section is the architecture baseline after `init`; content requirements are in `docs/guides/architecture-baseline.md`.
Do not start feature implementation before the baseline is complete. Write current facts in each section, not placeholders.

## 1. System boundary and non-goals

Upstream and downstream systems, call direction, and explicit non-goals.

## 2. Module breakdown and dependencies

One sentence of responsibility per module; module dependencies must be one-way; draw the dependency graph.

## 3. Data and persistence

Storage choice, schema ownership, migration method, and data lifecycle.

## 4. Interfaces and wiring

Location of external contracts; the full path from the frontend or caller to the real interface.

## 5. Quality-attribute assumptions

Performance targets, concurrency and capacity assumptions, availability, and failure semantics.

## 6. Extension points

Reserved extension points and their trigger conditions; write "none" if there are none.

## 7. Key mechanisms

Fill in according to this repository's actual situation.
