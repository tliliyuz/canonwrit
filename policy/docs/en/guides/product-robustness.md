# PRODUCT ROBUSTNESS — Product robustness and foolproofing baseline

> English translation of the authoritative Chinese document `docs/guides/product-robustness.md` maintained by the governance platform. If the translation and the Chinese original differ, the Chinese original governs.

| Scope | Foolproofing design across all consumer repositories: input and data validation, API error, recovery, and response value semantics (stable keys and explicit null), permission and access boundaries, idempotency and deduplication, transactions and data integrity, fail-fast configuration and environment, background task and import/export validation |
| Out of scope | Frontend interaction behavior (feedback, confirmation, state coverage, etc., see [FRONTEND_INTERACTION](frontend-interaction.md)); validation library and framework selection; visual style and copy |

This document defines the product-level foolproofing floor: the behavioral invariants the system must hold under wrong input, wrong operations, wrong environments, and partial failures. Clauses are organized as "requirement / criterion / counterexample", each decidable as "pass / issue / not applicable". Thresholds are default floors: project conventions may tighten them; loosening must record its reason in the repository's authoritative document and obtain the owner's ruling. This file is distributed uniformly by the governance platform; cross-repo textual identity does not reduce its binding force here. Criteria cite mature standards instead of copying them: input validation and business logic per OWASP ASVS (V5 validation and encoding, V2 authentication clauses as applicable), error semantics per RFC 9457 (problem details) and RFC 9110 (status code semantics), contracts per OpenAPI 3.1 and JSON Schema, accessibility per WCAG 2.2 AA, native form constraints per HTML constraint validation. Concrete validation libraries are selected per repository stack and registered in the repository's authoritative documents; this file does not prescribe implementations.

## 1. Input and data validation

- Every external input (user input, third-party callbacks, imported files, queue messages) must be validated for type, range, format, and required fields before entering business logic or storage. Criterion: the server performs a second validation independent of client-side validation; client validation is only a UX optimization and neither replaces the other. Counterexample: relying only on frontend `required` or only on database constraints.
- Validation failure must reject with field-level reasons; do not silently truncate, silently fix, or swallow illegal values and continue.
- Numeric boundaries (caps, precision, negatives) and text length are enforced server-side. Counterexample: negative amounts only disabled in the UI.
- Enums and status values are validated against a whitelist; unregistered values are rejected. Adding an enum value is an explicit change, not a default pass.

## 2. API error, recovery, and response value semantics

- Error responses use a uniform problem-details structure (RFC 9457 `problem+json` or the project-registered equivalent) with a machine-readable type, a human-readable explanation, and a next-step action; do not return stack traces, raw exceptions, or internal identifiers to clients.
- Status code semantics follow RFC 9110: validation failure 4xx (e.g. 422), unauthenticated 401, unauthorized 403, conflict 409, server fault 5xx; do not wrap errors in a uniform 200.
- Partially failing batch operations return per-item success and failure details; failed items can be retried or exported; do not fail wholesale nor silently drop failures.
- Timeouts and unavailability give a retry hint and preserve submitted content or provide a recovery entry.
- A response must include every key declared by the contract; a missing value is expressed as an explicit `null` meaning "known empty or not applicable in this scenario", and a missing key must not express absence. Counterexample: dropping null-valued fields during serialization, so the client cannot distinguish "no value" from "the field does not exist".
- An empty collection is `[]` and empty text is `""`, distinguished from `null`; `null` is only for fields the contract declares nullable. Do not use an empty string, numeric 0, or `false` to impersonate `null`, and do not use `null` to mean "not loaded".
- Do not transmit `undefined`, `NaN`, or other non-JSON values, and do not stringify `null` / `undefined` / `NaN` as normal values; the serializer must fail on non-serializable values rather than silently convert (including silently turning `NaN` / `Infinity` into `null` or text).
- Response objects are constructed at a single DTO / serialization boundary; do not return storage rows, ORM objects, or raw driver values directly; map each nullable field explicitly and assign `null` explicitly. Counterexample: returning database rows directly, letting driver differences produce `Decimal('NaN')`, `undefined`, or missing keys.
- External contracts (OpenAPI / JSON Schema) declare field nullability and key requiredness; contract tests assert "required keys exist" and "null is legal" as a regression gate. Null values must not express errors; errors use the problem-details structure.

## 3. Permission and access boundaries

- Every write operation validates the caller's permission and object ownership server-side; hiding the UI entry is not access control.
- Unauthorized access returns 403 or 404 (per the project-registered convention) without leaking object existence.
- Admin-plane and user-plane operation boundaries are explicitly declared; cross-boundary calls require an authorization basis, not implicit trust from the same network segment or process.

## 4. Idempotency and deduplication

- Write operations with external side effects or repeatable submissions must declare an idempotency key or an equivalent mechanism (unique constraint + conflict handling). Criterion: replaying the same request twice leaves the final state identical to executing once. Counterexample: a double-click creating two orders.
- The idempotency window and the conflict response (return the existing result, or 409) are declared in the contract.
- Scheduled and retry paths deduplicate on the same idempotency key; retries must not amplify side effects.

## 5. Transactions and data integrity

- Cross-object writes complete in a single transaction or provide an identifiable compensation path; no un-detected half-committed state.
- Deletion and cascade behavior is explicit (restrict / cascade / soft delete); the pre-deletion impact notice matches the actual scope.
- Uniqueness, foreign keys, and business invariants are backed by database constraints; application-layer validation is not the only line of defense.

## 6. Configuration and environment fail-fast

- Missing or illegal required configuration fails at startup and names the missing item; do not continue silently with defaults or empty values until the config is used.
- Secrets are injected only via `.env` and fail fast the same way when missing; error messages do not echo sensitive values.
- Default values of optional configuration are declared explicitly and recorded in the environment-variable authoritative document.

## 7. Background tasks, retries, and timeouts

- Background tasks declare a timeout, a maximum retry count, and a dead-letter (or equivalent failure-terminal) destination; no infinite retries and no silent disappearance.
- At-least-once delivery deduplicates on the consumer side by idempotency key (see §4).
- Task failures are visible in the admin surface or logs with reason and last execution time; do not keep them only in process-local state.

## 8. Import and export validation

- Imports are validated row by row with line numbers and field-level errors; support one of two declared conventions — reject all, or skip errored rows plus a detail report; do not partially commit without a report.
- Import files have size and row limits; over-limit is rejected explicitly; parsing untrusted files happens inside an isolation boundary.
- Exports declare data scope and truncation behavior; large exports run as async tasks with completion and failure feedback.

## 9. Acceptance test scenarios and registry

### 9.1 Dimensions and clause sources

Foolproofing acceptance covers the following ten dimensions. IDs, dimension names, and baseline batches are fixed by the platform; consumer repositories only add the acceptance scenario, the RED criterion, the acceptance test entry, the status, and the notes.

| ID | Dimension | Clause source |
|---|---|---|
| R1 | Input and data validation | §1 |
| R2 | API error and recovery semantics | §2 |
| R3 | Feedback and state coverage | [FRONTEND_INTERACTION](frontend-interaction.md) §1, §8 |
| R4 | Data capacity and pagination | [FRONTEND_INTERACTION](frontend-interaction.md) §5 |
| R5 | Permission and access boundaries | §3 |
| R6 | Idempotency and deduplication | §4 |
| R7 | Transactions and data integrity | §5 |
| R8 | Configuration and environment fail-fast | §6 |
| R9 | Background task retry and timeout | §7 |
| R10 | Import and export validation | §8 |

### 9.2 Scenario registry

Every dimension lands at least one executable acceptance test scenario, registered in the repository's `tests/acceptance/robustness.md`; a scenario must be able to create a business RED under wrong input, wrong operations, a wrong environment, or partial failure. The file is generated once by `init` for a new repository; for existing repositories the platform maintainer adds it during distribution, because `sync` does not create one-time scaffolds.

- Status takes exactly one of "Pending / Covered / Not applicable": "Pending" when the scenario and RED criterion are written but the acceptance test is not implemented yet; "Covered" when the test has landed and its entry points at a file that really exists in the repository; "Not applicable" when the repository genuinely has no such failure surface, with the reason written in the notes.
- The acceptance test entry holds a repository path, optionally with a test name (e.g. `tests/test_x.py::test_y`); when marked "Covered", that path must really exist, otherwise it counts as uncovered.
- Dimension IDs, dimension names, and baseline batches must not be rewritten or removed; the scenario and the RED criterion are always required, and phrases like "already handled" or "already validated" do not replace an operation that can produce a RED.
- Frontend interaction scenarios (feedback, confirmation, capacity, state coverage) follow [FRONTEND_INTERACTION](frontend-interaction.md) §12; neither substitutes the other.

### 9.3 Mechanical checks

- `robustness_coverage` checks at full verification that the registry exists, that the ten dimensions are complete with unchanged IDs, names, and batches, that statuses are legal, that "Covered" entries exist in the repository, and that "Not applicable" carries a reason; the staged check does not require existing repositories to add the registry beforehand.
- `browser_dialogs` scans business source for native `alert` / `confirm` / `prompt` calls; test, build, and vendor directories are exempt by default, and an inline exemption marker applies when a call must be kept. The exemption semantics are confirmed by the owner; calls must not be hidden just to pass the check.

## 10. Change governance

- Write routing: this document owns the fact class of foolproofing invariants — the behavior the system must preserve under wrong input, wrong operations, a wrong environment, and partial failure, together with its criteria and counterexamples. It also owns the key completeness and nullability transfer of API response values (§2); a field's concrete value domain, naming, and endpoint shape belong to each repository's `docs/contracts/`. Interaction behavior (feedback, confirmation, state coverage, field-level null display, data capacity and containers) belongs to [FRONTEND_INTERACTION](frontend-interaction.md); visuals, copy, and component selection belong to each repository's frontend authoritative document; validation libraries, frameworks, and implementation choices belong to each repository's stack documents; external contract shapes belong to each repository's `docs/contracts/`. Those fact classes must not be written here, and clauses here must not be copied into those documents.
- This file is distributed by the governance platform; changes to the general requirements go through the platform repository's `policy/` and the manifest, not through direct edits in consumer repositories.
- When a consumer repository tightens a threshold or adds repository-specific conventions, it records them in its own authoritative document with the owner's ruling and does not modify this file.
