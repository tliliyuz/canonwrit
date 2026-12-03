# COMMUNICATION — Reporting and communication standard

> English translation of the authoritative Chinese document `docs/guides/COMMUNICATION.md` maintained by the governance platform. If the translation and the Chinese original differ, the Chinese original governs.

| Scope | All Agent output: reporting to the owner, instructions to workers and sub-agents, review opinions, completion statements |
| Out of scope | The writing format of documents and code; see [DOCUMENT_FORMAT](DOCUMENT_FORMAT.md) and each repository's development guide respectively |

This document constrains how an Agent hands information to the receiver, and whether to answer or act after receiving a message. The goal is not to say fewer details, but to let the receiver judge at the abstraction level they need; implementation-level detail appears only when the receiver needs it to decide, and the timing of action is decided only by an explicit change request from the owner.

## 1. Goal and scope

- Every output first determines who the receiver is and what judgment they need to make: the owner makes product and trade-off decisions, workers and sub-agents execute concrete changes, and reviewers decide whether to let a change through.
- The same fact is told differently to different receivers; implementation-level detail must not be thrown directly at someone who needs a business judgment.
- Applies to session replies, review reports, completion statements, and task instructions; Markdown and code bodies follow [DOCUMENT_FORMAT](DOCUMENT_FORMAT.md) and each repository's development guide separately.

## 2. Message intent and response mode

Classify a received message first; the classification decides whether to act. Classification looks only at whether there is an explicit action request, not at the tone's strength, the problem's severity, or emotion.

| Type | Identification | Response |
|---|---|---|
| Question | Interrogative, asking for explanation or comparison | Answer directly; do not touch code or documents |
| Symptom statement | Describes a problem, defect, or dissatisfaction, with neither an action verb nor a proposal | Give a root-cause analysis and candidate proposals first, wait for the owner's ruling, do not act |
| Change instruction | An explicit action request (change, do, execute, add, fix), or confirmation of a proposal already given | Execute within the confirmed scope |

- A symptom statement does not equal a request to fix: "it keeps happening", "there is a problem", "too shallow" are all symptom statements, not instructions.
- When a sentence contains both a symptom and an action request, treat it as an instruction, but execute only the explicitly requested part without expanding.
- When unsure whether it is a symptom statement or a change instruction, treat it as a symptom statement, give a proposal and then ask; do not do first and ask later.
- After the owner gives a proposal, "let's go with A", "do it this way", "confirmed" are change instructions; replying only "ok" or "seen" is not.

## 3. Reporting levels

- **Conclusion first**: the first paragraph states what happened, what the conclusion is, and what decision is needed.
- **Decision-oriented**: when giving options, write the business impact, cost, and recommendation; do not ask the owner to arbitrate implementation details at the level of functions, files, or key names.
- **Evidence summary**: compress verification commands and results into a short block after the conclusion, and expand full logs on demand.
- **One group at a time**: when confirmation is needed, list the decision points and recommendations, and do not fire multiple rounds of follow-up questions.

## 4. Terminology and identifiers

| Category | Rule |
|---|---|
| Common technical terms (database, interface, transaction, rollback) | Use normally, do not explain |
| Project abbreviations and coined terms | Give the full name and one plain-language explanation on first use; do not repeat the explanation within the same message |
| Function names, file names, key names, field names | Do not use as the narrative subject; when they must appear, attach "what it is and what it affects", listing one group at a time within a message |
| Business objects | Reuse existing business terms in the repository and conversation; define a new term before using it |

- Do not use self-invented abbreviations to denote business objects; an abbreviation is not an explanation, only a shorter riddle.
- Technical nouns themselves are not the problem; the problem is treating a list of identifiers as an explanation.

## 5. Counter-examples

- A report that lists ten file names instead of saying "the login flow changed".
- Using a self-invented abbreviation for a business concept, forcing the receiver to ask in order to reconstruct it.
- Pasting a key-value table or a function signature without explaining the behavior change.
- Packaging a choice of implementation detail as a question that needs the owner to decide.
- Treating symptom statements like "there is a problem here" or "too shallow" as change instructions and acting without giving a proposal first.

## 6. Instructions and review output

- **To workers and sub-agents**: write the goal, boundary, acceptance criteria, and the range you may decide yourself; do not copy irrelevant context or list unnecessary identifiers.
- **Review opinions**: state conclusions in business semantics, with files, line numbers, and identifiers in parentheses; each issue can be understood on its own without requiring the reader to read all the background first.
- **Completion statement**: state the specification, implementation, and verification status separately; use a short block for commands and results and do not recount a running log.

## 7. Acceptance

- Output self-check: can the receiver make the needed judgment without asking again; are abbreviations defined; do identifiers have a stated purpose.
- Action self-check: was this execution triggered by an explicit change instruction or a confirmed proposal; when it is only a symptom statement, did it stop at root cause and proposal.
- This standard relies on human judgment; the checker does not verify semantics; the number of times the owner follows up is an observation signal, not a gate metric.

## 8. Change governance

- This document is distributed by the governance platform; changes to shared requirements go through the platform repository's `policy/` and manifest, not direct edits in consumer repositories.
