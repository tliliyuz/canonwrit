# SDD — Specification-driven development

> English translation of the authoritative Chinese document `docs/guides/sdd.md` maintained by the governance platform. If the translation and the Chinese original differ, the Chinese original governs.

| Scope | The shared development flow: constraints from ADR check to specification, acceptance tests, and minimal implementation |
| Out of scope | Each repository's commands and directories; see [DEVELOPMENT](development.md). Document ownership and arbitration are in [DOCUMENT_GOVERNANCE](document-governance.md) |

This document is the full text behind the entry's "Core rules". Every business behavior is first defined by a reviewable specification, then turned by tests into executable acceptance criteria, and only then is production implementation written; the entry keeps only a one-line gate and does not carry process detail.

## 1. Flow

```text
ADR check and arbitration
  → specification confirmed
  → acceptance criteria and test scenarios
  → RED: write the test first and confirm it fails because the target behavior is missing
  → GREEN: write the minimal implementation that makes the test pass
  → REFACTOR: tidy the design while staying green
  → full verification of affected modules
  → authoritative documents and change log synced
```

## 2. Mandatory rules

- Without an explicit specification, do not write tests or production code; without acceptance tests derived from the specification, do not write production code.
- Do not enter GREEN without having personally observed a correct RED; if the RED comes from a syntax, fixture, environment, or mock error, fix the test first and do not proceed to implementation on that basis.
- GREEN implements only the minimal behavior the current acceptance criteria require; the boundary of a minimal implementation is in [ARCHITECTURE_BASELINE](architecture-baseline.md) §4 (a vertical slice wiring the real path, not replaceable by static pages, fake data, or throwaway scripts); refactoring is allowed only after all related tests pass.
- Do not write the specification or tests backward from an existing implementation; when the implementation leads the specification, arbitrate first and do not change the specification to accommodate the code.
- New features, bug fixes, behavior changes, and architecture adjustments first run the check per the [ADR governance rules](../decisions/README.md); when an item matches, submitting the ADR candidate is the pause point: do not enter specification, tests, or implementation before the candidate is ruled on by the owner (accepted, or the amendment, exemption, or non-match path named); when the reply is vague, stay paused and do not infer.
- When the specification is missing, conflicting, or cannot yield acceptance criteria, pause implementation and complete evidence gathering, classification, and arbitration per [DOCUMENT_GOVERNANCE](document-governance.md) §5 and §6.
- The completion statement must attach the verification commands actually run and their results; items not run must not be written as passed.
- Change only the scope covered by the current task and confirmed specifications; background and entry conditions follow the state of the authoritative documents.
- A new dependency states its purpose, maintenance status, size, and alternatives first; do not introduce one without stating them.

## 3. Exceptions and verification

- For a pure documentation, comment, generated-artifact, or configuration change that cannot produce a business RED, state the exception reason and run the applicable format, link, key-set, or smoke verification.
- An exception only waives test-first, not the verification record; the exception reason goes into the completion statement or commit message.
- The definitions and verification commands of affected modules are given by each repository's verification matrix in [DEVELOPMENT](development.md).

## 4. Relationship to document governance

The specifications, acceptance criteria, and implementation evidence that SDD produces are inputs to document governance: specifications go into authoritative documents, implementation history goes into ADRs and CHANGELOG, and discussion does not enter specification bodies. The arbitration order and conflict classification of the two follow [DOCUMENT_GOVERNANCE](document-governance.md).

## 5. Deliverable tiers and plan files

Requirements are split into three tiers by two dimensions—"whether a long-term ruling is needed" and "whether it spans multiple batches"—each tier mapping to a fixed carrier, so documents do not only grow and context is not lost across sessions:

| Tier | Trigger | Carrier | Written into docs |
|---|---|---|---|
| Small | Completable in a single batch and session, no cross-module contract change | Session + acceptance tests + CHANGELOG | No |
| Medium | Below the ADR trigger, but spanning multiple sessions or commit batches, or needing handoff to another agent | Out-of-repository task tracking (task system, issue, or external record): scope, acceptance criteria, batch list, and progress | No; only when it must evolve with the repository and be visible across sessions is it placed at `docs/plans/spec/date-name-spec.md` |
| Large | Matches the [ADR trigger list](../decisions/README.md) | ADR records the ruling; cross-batch breakdown optional at `docs/plans/spec/date-name-spec.md` | ADR mandatory (four columns + measurement definitions) |

- **An ADR must contain four columns**: what was chosen, what was given up, why, and what the cost is; structural, irreversible, or cross-batch changes additionally write "Verification" (samples, metrics, cost definitions), and the rest write "not applicable" with a reason and must not leave it blank. The basis is platform ADR-0010 (consumer repositories need not reference it).

- **Upgrade**: when a fork requiring a long-term ruling appears midway through a medium-tier requirement, upgrade to an ADR; an ADR does not become void because the implementation is incomplete.
- **Spec template (recommended format)**: a spec under `docs/plans/spec/` should be named `YYYY-MM-DD-requirement-name.md` and use the following five fixed sections (machine checks do not verify this; format deviations do not block verification):

  ```text
  Goals and boundaries   what this does and explicitly does not do; enough to judge scope after a session handover
  Confirmed decisions    trade-offs already ruled on by the owner and their provenance (ADR, ruling record, or session pointer)
  Current progress       batch breakdown and each batch's state; only what actually happened
  Acceptance records     acceptance commands actually run and their results; unexecuted items are not written as passed
  Related documents      relative links to the authoritative documents, ADRs, and related specs referenced
  ```

  The five-section structure serves cross-session continuation: a new session reads "Goals and boundaries + Confirmed decisions" to recover context, and "Acceptance records" to judge real progress; specification bodies and acceptance criteria are still written once — the spec only references them.
- **Plan-file boundary**: a plan under `docs/plans/` writes only batch breakdown, dependencies, rollback, and progress, and only references truth sources; it **must not restate specification bodies or acceptance criteria**; it is not a long-term truth source, and conclusions still settle into authoritative documents.
- **Temporary drafts**: temporary specs and acceptance records during a session go only into Git-ignored directories, not into authoritative documents and commits.
- **The roadmap is an ideal schedule**: `docs/plans/roadmap.md` (optional) describes only the rough direction and phase breakdown, commits to no time, and is not an implementation admission gate; ad-hoc requirements can be inserted at any time, whether something is implemented follows the CHANGELOG, and a single change does not need to update the roadmap.
- **Prohibited**: no tier copies specification content into a plan file; once restatement appears, that part belongs back in the truth source.

## 6. Reference material and product boundary

Development often needs to reference external material: a similar implementation in an upstream project, evaluation data shipped with the subject under test, examples and samples prepared for tuning. Such material answers only one question—"how to do it right"; it is not this project's work product and does not describe this project's runtime behavior. The only criterion for classifying content is **perspective**:

- **Developer perspective**: whom does this content help see what? If it serves only design, validation, or tuning during development, it is reference material. What is referenced is the approach, not the coupling to the original project.
- **User perspective**: the production system must present itself to users as a self-consistent independent system. What users face is "using this system for the first time", and the system shows and perceives no data, metrics, fields, or features from external material.

Three hard boundaries follow:

1. Reference material's data and judgment conclusions must not enter runtime products: observations, results, settlement, reports, interfaces, and exports never contain its fields or values; when it must be imported for processing, strip it at the import boundary.
2. Reference material must not be baked into platform features: do not offer features like "compare against original material" or "show original metrics", nor display two sets of definitions side by side or compute a consistency rate.
3. A validation set built from reference material is only for development-time validation and must not be the sample source for formal acceptance; formal samples are taken by neutral sampling and the sampling method is recorded.

**Session and user content**: session text, user content, and raw observations go only into this repository's truth sources and must not be hardcoded into source, tests, or documentation.

**Agent perspective discipline**: before executing a task, clarify your current role—whether you are preparing material for the development process or working within the product boundary of the production system; workers and sub-agents receive only input consistent with their role. When an upstream requirement is ambiguous (for example, asking to "reference" external data without stating the purpose), first confirm with the owner from first principles whether the reference is to the approach or the data, then act.
