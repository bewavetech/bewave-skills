# Discover

**Goal:** decide which feature comes next and how much rigor it deserves, before any plan is written.

Triggered by "next feature", "what should we build", "what risk is this", or the start of any new feature.

## 1. Read in this order

1. `specs/STATE.md` — `Current`, `Next`, `Backlog`, `Handoff`. Never start a second feature while `Current` is open.
2. `specs/PRD.md` — the capability the feature serves.
3. `specs/ARCHITECTURE.md` — only the sections the feature touches.
4. `specs/ADRs/*.md` — active decisions. Conform or plan a superseding ADR.
5. The repository area the feature touches.

Facts are discovered; product decisions are asked. Never ask what the repository can answer.

## 2. Select the feature

| Priority | Source |
| --- | --- |
| 1 | The user's explicit request |
| 2 | `STATE.md → Next` |
| 3 | The highest-value `Backlog` item that is unblocked |
| 4 | Ask the user, proposing two or three options with value and cost |

If the request is larger than one feature, split it and propose the first slice. A feature should fit one plan (~8 tasks, ~8k tokens).

## 3. Classify risk

Rate each factor `none`, `low`, `medium` or `high` **for this change**, not for the system. Base every rating on evidence found in the repository, and write the evidence down.

| Key | Factor | low | medium | high |
| --- | --- | --- | --- | --- |
| `ambiguity` | Ambiguity | one reasonable reading | several user-visible behaviors undecided | problem or success criteria unclear |
| `criticality` | Business criticality | internal or rare path | common feature, degraded UX on failure | revenue, onboarding, core flow, SLA, compliance |
| `blast_radius` | Blast radius | one module, few callers | shared component, several call sites | platform-wide, public API or event contract |
| `novelty` | Architectural novelty | follows an existing pattern | adapts a pattern or adds a dependency | new pattern, framework or service boundary |
| `irreversibility` | Irreversibility | revert the commit | revert needs data cleanup or coordinated rollout | cannot be undone: deletes data, sends messages, publishes contracts |
| `integrations` | External integrations | read-only, tolerant of failure | writes with retries | side effects where duplicates or loss matter |
| `state` | Persistence / state | reads existing data | new fields or records, conventional | state machines, cache invalidation, multi-store consistency |
| `auth` | Authn / authz | UI-only role display | bounded permission check | login, sessions, tokens, tenancy, authorization model |
| `concurrency` | Concurrency | single-user, sequential | parallel requests on same records | ordering guarantees, locks, distributed coordination |
| `migrations` | Migrations | additive, backward-compatible | backfill, rename with dual-write | destructive or long-running on production data |
| `security` | Security | no untrusted input | untrusted input parsed or rendered | crypto, secrets, injection, PII, sandbox boundaries |
| `data_integrity` | Financial / data integrity | derived or cosmetic | business records correctable by hand | money, balances, ledgers, inventory, system of record |

### Level

```
CRITICAL  any of {irreversibility, auth, security, data_integrity} is high
          or 3+ factors are high
HIGH      any factor is high
          or any of {irreversibility, auth, security, data_integrity, migrations, concurrency} is medium
          or 3+ factors are medium
MEDIUM    any factor is medium
LOW       otherwise
```

Raising the level is free. Lowering it needs a written `Override:` line in the plan explaining why the triggering factor does not carry its usual weight. When in doubt, choose the higher level.

Re-classify when new evidence appears: a hidden external call, a shared table, a diff touching surfaces outside `Touches`, or a failure mode the plan did not anticipate. When the level rises, apply the new depth to the remaining work and backfill what is missing; do not redo work that already meets the bar.

## 4. Decide the approval tier

| Risk | Approval |
| --- | --- |
| LOW | the request is the approval |
| MEDIUM | one checkpoint for plan + implementation |
| HIGH | approve the plan before implementing |
| CRITICAL | approve the plan, then each irreversible step |

## 5. Output

One triage line, then proceed to Plan:

```
Risk: HIGH — migrations=medium, auth=medium → approve the plan before implementing
Feature: coupon-expiry (specs/features/coupon-expiry/)
```

Do not write a spec file. The plan is the contract. If the feature needs discovery on an unfamiliar API or library, do that research inside Plan and cite the sources in the plan.
