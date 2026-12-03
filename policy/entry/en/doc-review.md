## Document review checklist

The review scope defaults to changes on the current branch or a document set the user specifies; first determine the single authoritative source by document type, then check the format, governance, and whether the specification itself is reasonable. DOCUMENT_FORMAT and DOCUMENT_GOVERNANCE are the format and ownership criteria; this command does not redefine them.

- Ownership and status: each fact has a single authoritative source; non-authoritative documents keep only a summary and links; current state, target state, and history are not mixed; status words stay within the allowed set.
- Boundary metadata: authoritative documents declare "Scope" and "Out of scope" within the first 40 lines of the body; title, status, last update, and related decisions are complete.
- Structure and format: exactly one H1 with a conforming name; H2 uses continuous numbering; heading levels do not jump; templates, lists, tables, and code blocks follow DOCUMENT_FORMAT.
- Links and references: in-repository references use relative paths; reverse links are updated after section renumbering or file moves; do not copy whole authoritative definitions.
- Entry and managed content: AGENTS.md and CLAUDE.md are byte-for-byte identical; managed blocks have not drifted; repository-authoritative documents are registered in `canonwrit.toml`'s `[[doc_matrix]]` and `authority_docs`; the entry is within budget.
- Fact consistency: document claims are consistent with code, contracts, tests, and recent commits; report implementation deviations from the specification as defects; when implementation leads the specification, mark it `observed` and pause expansion; do not choose the side convenient to the implementation.
- Specification quality (counter-intuitive review): the behavior a specification describes follows general interaction conventions, platform conventions, and first principles; counter-intuitive requirements must have a reason, scope, and exit condition. Documents must not fix temporary compatibility, a past incident, personal habit, or an implementation limit as a long-term rule; report a specification defect as soon as one is found, with an alternative, and do not treat it as correct just because it is already written down.
- History and evidence: CHANGELOG records only changes that happened and actual verification; ADRs record trade-offs and costs; specification bodies keep no discussion process or per-commit log.
- Verifiability: acceptance criteria can be turned into automated tests; there is no TBD, TODO, open-ended temporary state, or unverifiable description.
- Verification: report the actual results of `canonwrit verify`, format checks, and `git diff --check`; state the reason for items not run and do not write them as passed.

When documents conflict, produce a document arbitration candidate (format in DOCUMENT_GOVERNANCE §6) and modify only after the owner's valid ruling.
