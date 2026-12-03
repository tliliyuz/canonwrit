# TIME_CONVENTIONS — Time and time-zone conventions

> English translation of the authoritative Chinese document `docs/tech/TIME_CONVENTIONS.md` maintained by the governance platform. If the translation and the Chinese original differ, the Chinese original governs.

| Scope | The storage, parsing, and display of time and the business-timezone definition |
| Out of scope | Business run cycles and idempotency keys; see each repository's business documents |

This document defines two axes of time handling: storage and interfaces use UTC absolute instants, and business and display format uniformly by the repository-declared `business_timezone`. Configuration keys are in the [governance configuration contract](../contracts/governance-toml.md), and document conventions are in [DOCUMENT_GOVERNANCE](../guides/DOCUMENT_GOVERNANCE.md).

## 1. Storage and interfaces

- Storage and interfaces always use absolute instants, uniformly UTC ISO 8601 (ending with `Z`).
- Time columns use a timezone-aware type; do not carry an absolute instant in a timezone-less string.
- External contract field-name prefixes follow this repository's conventions, but the semantics must be a UTC absolute instant.

## 2. Business timezone

- Each repository declares a single business timezone in `[time] business_timezone` of `canonwrit.toml`, using an IANA name (for example, `America/New_York`) or `UTC`.
- Business-day splitting, reports, and UI display are all converted to that timezone before formatting.
- When `business_timezone` is not declared the `time_conventions` check is skipped entirely, easing gradual onboarding; the UTC definition of storage and interfaces still applies.

## 3. Display

- Display must go through an explicit-timezone formatting function (for example, the frontend passes `timeZone` and the backend converts explicitly).
- Do not display a UTC string by directly truncating the clock characters or replacing `T` with a space.
- Do not, in the display layer, infer the business timezone from the process or browser local timezone.

## 4. Parsing and construction

- Do not construct "now" without a timezone; specify the timezone explicitly or use UTC.
- Do not parse a bare time string by the process timezone; external input must carry a timezone or be interpreted explicitly by the business timezone.
- Test code may use simplified construction and does not participate in the production-path checks.

## 5. Checks and exemptions

- The built-in forbidden rules cover timezone-less construction, parsing a bare time string by the process timezone, truncating ISO clock characters, and bare DATETIME rendering; on a hit, `time_conventions` fails and reports the file and line.
- `[time] allow_paths` appends exemption prefixes or globs, for rule-definition files or historically compatible code.
- `[[time.forbid]]` appends repository-specific forbidden rules, with fields `pattern`, `globs`, and `message`.
- An exemption must state its reason and exit condition and must not become an open-ended bypass.

## 6. Acceptance

- Run `canonwrit verify` for time-related changes and confirm `time_conventions` passes.
- When adding a display path, check whether the business timezone is passed explicitly.
- When adding a parsing path, check whether the input carries a timezone or is interpreted explicitly by the business timezone.
