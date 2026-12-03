# canonwrit

[简体中文](README.md) · **English**

**canonwrit** (canon + writ) is a development-governance toolkit for teams working across many repositories. It keeps development standards, documentation rules, and automated checks in a single platform repository, then distributes them to every product repository with one command. Every repository follows the same rule set and declares only its own differences.

## What problem it solves

As repositories multiply, standards start to drift: each repo copies its own check scripts, invents its own document format, and relies on discipline for commit hygiene. canonwrit pulls the rules back into one place —

- There is only one authoritative copy of each standard document, and it lives in the platform repository; product repositories keep no duplicates.
- Each product repository declares its differences with a single `canonwrit.toml`: excluded directories, time zone, document manifest, and so on.
- After a platform update, one `canonwrit sync` refreshes the distributed content without touching anything the product repository wrote itself.

## Core features

- **One-command standard-document generation**: `canonwrit init` creates the standard templates for development standards, architecture decision records (ADRs), the change log, and the AI agent entry files (`AGENTS.md` / `CLAUDE.md`) in the target repository.
- **One-command rule updates**: `canonwrit sync` refreshes platform-maintained documents and hooks to the latest version and prints the per-item difference; your own prose is left untouched.
- **12 automated checks**: mechanically decidable rules — document structure and numbering, ADR reference format, environment-variable key registration, commit splitting, time and time-zone conventions, and more — are enforced automatically.
- **Three-stage Git hook gate**: built on the [pre-commit](https://pre-commit.com/) framework, guarding the whole commit-and-push path:

  ```text
  git commit ──► commit-msg (message) ──► pre-commit (staged quick check) ──► git push ──► pre-push (full verification)
  ```

- **AI agent workflow**: gives agents such as Claude Code an entry specification, hard constraints, and three layered review commands — `/backend-review`, `/frontend-review`, and `/doc-review`.
- **Zero third-party runtime dependencies**: Python 3.11+ standard library only; checkers automate only the mechanically decidable rules and do not replace human judgment on product semantics.

## How it works

```mermaid
flowchart TB
    subgraph repo["Your product repositories"]
        D["Standard documents + AI agent entry"]
        F["canonwrit.toml<br/>declare only local differences"]
        H["git hooks<br/>commit-msg / pre-commit / pre-push"]
    end
    subgraph platform["canonwrit platform repository"]
        P["Rule text + distribution manifest<br/>policy/"]
        K["Tech-stack templates<br/>packs/"]
        C["12 checkers<br/>governance_lib/"]
    end
    P -- "written by init / sync" --> D
    K -- "drafts config at init" --> F
    H -- "invoked on commit / push" --> C
```

There is one copy of the rules, and it lives in the platform repository. Product repositories do not copy rule text; they declare differences through `canonwrit.toml` (which directories to exclude, what the business time zone is, and so on). Toolchain and directory defaults come from a tech-stack profile; three are built in: `python-service`, `python-vue`, and `ts-monorepo`.

## Quick start

Dependencies: Python 3.11+, git, [pre-commit](https://pre-commit.com/).

```bash
# 1. Install (from a local checkout)
pip install -e /path/to/canonwrit

# 2. Initialize the target repository
canonwrit init --repo /path/to/your-repo

# 3. Enter the target repository and install git hooks
cd /path/to/your-repo
pre-commit install
pre-commit install --hook-type commit-msg --hook-type pre-push

# 4. Run a full check once manually
canonwrit verify
```

`init` generates a draft `canonwrit.toml`, the standard document templates, and `.pre-commit-config.yaml`; the document templates can be freely rewritten as the project needs, and the configuration adjusted as required. To onboard an existing repository in one step, use `canonwrit adopt` (initialize + merge existing hooks + rebuild the entry). After a platform update, run `canonwrit sync --repo /path/to/your-repo` to refresh.

## Commands

| Command | Purpose |
|---|---|
| `canonwrit init --repo <repo>` | Initialize: standard document templates + agent entry + draft config |
| `canonwrit sync --repo <repo>` | Sync the latest platform rules without touching what you wrote |
| `canonwrit adopt --repo <repo>` | One-step onboarding for an existing repo: init + merge existing hooks + rebuild entry |
| `canonwrit check --staged --fast` | Staged quick check (invoked automatically by pre-commit) |
| `canonwrit verify` | Full check (invoked automatically by pre-push / CI) |
| `canonwrit commit-msg <file>` | Commit-message check (invoked automatically by commit-msg) |
| `canonwrit hooks` | Print the pre-commit hook configuration |

## Repository layout

```text
policy/           Rule text and distribution manifest — the single source of all rules
packs/            Tech-stack templates: python-service / python-vue / ts-monorepo
governance_lib/   Command-line tool and the 12 checkers
hooks/            Git write-operation guard hook (distributed by init)
docs/             The platform's own documentation center
tests/            Acceptance tests
```

## Documentation

- [Architecture](docs/tech/architecture.md): layering, component responsibilities, and the hook model
- [Configuration contract](docs/contracts/governance-toml.md): semantics and defaults of every `canonwrit.toml` key
- [Development guide](docs/guides/DEVELOPMENT.md): the platform's own development environment and verification matrix
- [Decision records](docs/decisions/README.md): index of ADRs for important trade-offs
- [Change log](docs/CHANGELOG.md)
- [Documentation center](docs/README.md): index and reading order for all documents
