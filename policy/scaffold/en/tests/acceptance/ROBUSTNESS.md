# Robustness acceptance scenario registry

| Scope | How this repository implements the foolproofing baseline: one acceptance scenario, RED criterion, and acceptance test per dimension |
| Out of scope | The foolproofing clauses themselves (see [PRODUCT_ROBUSTNESS](../../docs/guides/PRODUCT_ROBUSTNESS.md)); frontend interaction scenarios (see [FRONTEND_INTERACTION](../../docs/guides/FRONTEND_INTERACTION.md)) |

This file is written once by `canonwrit init` as a scaffold and belongs to the repository owner: dimensions, batches, and status values are defined by the governance platform, while scenarios, criteria, and acceptance test entries are filled in locally. See [PRODUCT_ROBUSTNESS](../../docs/guides/PRODUCT_ROBUSTNESS.md) for the baseline and [FRONTEND_INTERACTION](../../docs/guides/FRONTEND_INTERACTION.md) for frontend interaction scenarios.

## 1. Scenario registry

<!-- canonwrit:robustness begin -->
| ID | Dimension | Batch | Scenario | RED criterion | Acceptance test | Status | Notes |
|---|---|---|---|---|---|---|---|
| R1 | Input and data validation | Batch 1 | Submitting input with a missing field, out-of-range value, or unregistered enum is rejected server-side with field-level reasons | Without server-side revalidation the invalid value is accepted, silently corrected, or caught only by client-side validation |  | Pending | Per PRODUCT_ROBUSTNESS §1 |
| R2 | API error and recovery semantics | Batch 1 | A failing endpoint returns a uniform problem-details body and a semantically correct status code | Errors are wrapped in 200, or the response leaks stack traces, raw exceptions, or internal identifiers |  | Pending | Per PRODUCT_ROBUSTNESS §2 |
| R3 | Feedback and state coverage | Batch 1 | Failures plus loading, empty, and disabled states all produce visible feedback | A failure shows no message, or a state is missing, so the user cannot tell whether the action took effect |  | Pending | Per FRONTEND_INTERACTION §12 |
| R4 | Data capacity and pagination | Batch 1 | Data beyond one page is returned per the declared pagination with a total count | Data is silently truncated, or the endpoint declares no pagination parameters so only the first page is reachable |  | Pending | Per FRONTEND_INTERACTION §5 |
| R5 | Permission and access boundaries | Batch 2 | An unauthorized write returns 403 or 404 without leaking object existence | The entry point is hidden in the UI only, with no server-side permission or ownership check |  | Pending | Per PRODUCT_ROBUSTNESS §3 |
| R6 | Idempotency and deduplication | Batch 2 | Replaying the same write request leaves the final state identical to running it once | A repeated submission creates two records or triggers the side effect twice |  | Pending | Per PRODUCT_ROBUSTNESS §4 |
| R7 | Transactions and data integrity | Batch 2 | A cross-object write that fails midway leaves no half-committed state | Part of the write is persisted with no compensation path, and the failure leaves no trace |  | Pending | Per PRODUCT_ROBUSTNESS §5 |
| R8 | Configuration and environment fail-fast | Batch 2 | A missing required configuration fails at startup and names the missing item | The failure surfaces only when the setting is first used, or execution continues with an empty value |  | Pending | Per PRODUCT_ROBUSTNESS §6 |
| R9 | Background tasks, retries, and timeouts | Batch 2 | A failed background task is visible in the admin surface or logs with its reason and last run time | The failure stays in process-local state, with unbounded retries and no failure-terminal destination |  | Pending | Per PRODUCT_ROBUSTNESS §7 |
| R10 | Import and export validation | Batch 2 | An import with errored rows follows the declared convention and reports line numbers with field-level errors | Rows are partially committed with no detail report, or an oversized file is silently accepted |  | Pending | Per PRODUCT_ROBUSTNESS §8 |
<!-- canonwrit:robustness end -->

## 2. How to fill this in

- Status takes exactly one of "Pending", "Covered", and "Not applicable": use "Pending" when the scenario and criterion are written but the acceptance test is not implemented yet; use "Covered" when the acceptance test exists and its entry points at a file that really exists in this repository; use "Not applicable" when the repository genuinely has no such failure surface, and state the reason in Notes.
- The acceptance test entry holds an in-repository path, optionally with the test name (for example `tests/test_x.py::test_y`); when the status is "Covered" that path must exist, otherwise the dimension counts as uncovered.
- Dimension IDs, dimension names, and batches are defined by the platform: do not rewrite or delete rows. Local additions only fill the last four columns.
- A scenario must be able to create a business RED under wrong input, wrong operations, a wrong environment, or partial failure; "handled" or "validated" alone is not a scenario.
