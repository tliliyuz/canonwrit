# ARCHITECTURE LAYERING — Choosing an architecture layering mode

> English translation of the authoritative Chinese document `docs/guides/ARCHITECTURE_LAYERING.md` maintained by the governance platform. If the translation and the Chinese original differ, the Chinese original governs.

| Scope | The packaging and layering modes of every consumer repository's source directory: options, selection criteria, and declaration |
| Out of scope | The minimal-implementation boundary and architecture-baseline content (see [ARCHITECTURE_BASELINE](ARCHITECTURE_BASELINE.md)); concrete business modules and interface fields (see each repository's specs and `docs/contracts/`) |

This document defines the **layering modes** available when a consumer repository organizes its source directories, the shape and cost of each mode, the selection criteria, and how a consumer repository declares its choice. It only provides options and criteria and does not decide for any consumer repository; the choice and its rationale belong to each repository's owner. It is orthogonal to [ARCHITECTURE_BASELINE](ARCHITECTURE_BASELINE.md): the latter governs what the architecture baseline contains and how far a minimal implementation goes, while this document governs how source directories and packages are split.

## 1. Goal and scope

- Unify the names, shapes, and costs of packaging modes: by technical layer, by capability domain, monorepo, microservices, so repositories discuss directory structure in the same language.
- Constrain only the **source organization form**, not languages, frameworks, or concrete directory names; a different technology stack does not change this document's requirements.
- Set no default mode and judge no mode as better; the selection is decided by the consumer repository's owner per the criteria (§3).
- After `init` and before the first feature enters implementation, a new repository selects a mode per this document and registers it in the architecture baseline (§5); an existing repository registers it at the next architecture change or baseline revision.

## 2. Mode list

| Mode | Top-level split | Typical examples |
|---|---|---|
| Package by technical layer | Controller / service / data access / model | Traditional Java three-layer, RuoYi-style systems |
| Capability domain + in-domain layering | Domain as the first layer, split inside into interface / service / storage | Spring Modulith, DDD bounded contexts, Go `internal/<domain>` |
| Monorepo with processes or packages as domains | Processes and shared libraries separated, packages as domains | Frontend/backend monorepo (`apps/*` + `packages/*`) |
| Microservices | One service per domain, deployed independently | A service-oriented system in any language |

### 2.1 Package by technical layer

- Shape: the top level is directories for controller, service, data access, model, and so on; all business at the same layer sits together and is distinguished by naming; entry files, configuration mappings, and dependency injection are usually placed together with the entry.
- Suits: small teams, few services, simple business, a monolith deployed all at once.
- Strength: uniform structure and a fast start, consistent with most framework scaffolds and code generators.
- Cost: as business grows, **domain boundaries rely only on naming conventions**, and it easily grows into a big ball of mud where "all business is stuffed into the same layer directories"; changing one requirement often crosses layers and touches other business in the same layer.

### 2.2 Capability domain + in-domain layering

- Shape: the top level is business capabilities (for example, leads, orders, billing as separate domains), each split inside into interface, service, storage, model; cross-cutting pieces (configuration, infrastructure, middleware, unified dependency injection) form their own layer.
- Suits: more business, many people working in parallel, a monolith that keeps expanding.
- Strength: changing one requirement touches only one domain, one-way dependencies can be enforced between domains, and seams are left for splitting services later.
- Cost: requires **domain-boundary discipline**—a domain must be a business capability and the boundary must be enforceable (separate packages or compile-time dependency checks); otherwise it just cuts the big ball of mud into several small ones. Not layering inside a domain triggers the anti-pattern in §4.

### 2.3 Monorepo with processes or packages as domains

- Shape: processes (`apps/*`) are separated from shared libraries (`packages/*`), packages are domains, and cross-package use must be an explicit reference; interface shells, data access, and shared schemas each form a package.
- Suits: frontend/backend separation, multiple processes (interface, background tasks, frontend), and physical boundaries that must enforce isolation.
- Strength: domain boundaries are enforced by **physical package and process boundaries**, least prone to degradation, and shared contracts are maintained centrally.
- Cost: heavier build and dependency management, requiring a monorepo toolchain; over-engineering for early small projects.

### 2.4 Microservices

- Shape: each service is one capability domain, deployed independently with independent storage; services communicate only through contract interfaces.
- Suits: when deployment boundaries, scaling needs, or team size already require independent releases.
- Strength: domain boundaries are enforced by deployment units, and failures and releases do not affect each other.
- Cost: the highest operations, observability, and contract-management cost; introducing it while a monolith suffices is over-engineering.

### 2.5 Cross-cutting concerns for Agent projects

An Agent project (a repository whose core capabilities are tool calls, memory, and multi-turn sessions) should, in addition to the chosen mode, **converge shared capabilities into cross-cutting concerns**: whenever a class of capability is shared by multiple call paths (externally exposed tools, sessions and long-term memory, context assembly, call auditing, and so on), provide a single facade or unified registration point rather than defining the same logic in many places. The list above is neither complete nor a cap; which capabilities to converge and into how many layers is decided by each repository in the architecture baseline per that criterion. Two common examples are a unified tool registry and a unified memory layer.

These requirements are cross-cutting criteria, not a separate mode; whether by layer or by domain, they apply to Agent projects.

## 3. Selection criteria

Decide the selection along the dimensions below and register it in §5 after answering each; this document does not give conclusions like "most choose X".

| Dimension | Question | Points to |
|---|---|---|
| Business scale | Has the number of domains exceeded what one person can grasp as a whole | Many domains → by domain or monorepo |
| Team parallelism | Will many people conflict frequently in the same directory | High parallelism → by domain or monorepo |
| Deployment boundary | Is there a need for independent deployment or scaling | Yes → microservices or monorepo |
| Change coupling | How many directories does changing one requirement touch | Cross-layer, cross-business → by domain |
| Ecosystem inertia | The mainstream packaging model of the language ecosystem | Java tends to start by layer; Go tends to by domain; frontend is naturally a monorepo |
| Future split | Is splitting out an independent service expected | Yes → by domain, with boundaries reserved along service seams |

## 4. Anti-patterns

The following forms do not hold in any mode; review handles them per [SDD](SDD.md) and [DOCUMENT_GOVERNANCE](DOCUMENT_GOVERNANCE.md) §5:

- **Neither here nor there**: the top level is flat by domain, there is no layering inside domains, and technical infrastructure (background processes, message pipelines, protocol exits) is mixed into the domain list at the same level as business capabilities. There is neither the regularity of layering nor the isolation of domains.
- **By-domain without in-domain layering**: only the first layer of "by domain" is done, and interface, service, and storage inside a domain are all flat, so following a request path runs into implementations that should not be at this layer.
- **By-domain with unenforceable boundaries**: domain boundaries are only folder conventions, cross-domain references have no checks, and inter-domain dependencies grow arbitrarily over time.
- **Duplicated source of truth**: the same fact (table structure, contract, configuration key) has two definitions that need manual syncing.
- **Runtime data at the same level as source**: knowledge-base data, build artifacts, evaluation scripts, or local artifacts are placed at the same level as source, so readers cannot tell what the entry points are.

## 5. Declaration

- A consumer repository registers in the architecture baseline of `docs/tech/architecture.md`: **the chosen mode, the criteria answers (one conclusion per §3 dimension), and the rationale**; when multiple processes use different modes, register per process.
- This registration is the owner's semantic arbitration, not mechanically checked by the platform; the checker does not judge "whether the choice is right".
- Switching modes midway runs the ADR process per each repository's [decision index](../decisions/README.md) and updates the registration in the baseline in sync.

## 6. Change governance

- This document is distributed by the governance platform; changes to the mode list, criteria, and anti-patterns go through the platform repository's `policy/` and manifest, and consumer repositories must not directly rewrite managed content.
- When a consumer repository adds repository-specific conventions, write them into its own architecture baseline and do not modify this document.
