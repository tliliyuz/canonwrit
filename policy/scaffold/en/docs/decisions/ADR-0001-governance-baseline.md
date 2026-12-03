# ADR-0001 — Governance baseline

## Metadata

| Status | accepted |
|---|---|
| Date | undecided |

## Background

This repository onboards canonwrit and adopts the commit governance model of three-tier hooks and batch final verification.

## Decision

- Chosen: declare this repository's facts in `canonwrit.toml`; shared specifications are distributed by the platform and are not defined locally.
- Given up: maintaining a full set of independent governance specifications in this repository.
- Why: a single source of truth makes upgrades uniform and avoids rule drift across repositories.
- Cost: upgrades depend on platform sync; the room to express repository-specific rules is limited.

## Verification

Not applicable: the governance baseline is a mechanism choice whose benefit is measured by cross-repository rule consistency, with no separate experiment.
