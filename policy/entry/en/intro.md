This file is the Agent entry point: it keeps only core rules, hard constraints, and the
authoritative document matrix. Shared rules are maintained by canonwrit: `AGENTS.md` and
`CLAUDE.md` must be byte-for-byte identical, managed blocks are written by
`canonwrit sync`, and the "Repository-specific" section outside those blocks belongs to
this repository; entry line counts and the structure outside the blocks are enforced by
checks.
