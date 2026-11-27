# Plan

**Goal:** turn a request into a testable contract in `specs/features/<slug>/plan.md`, written in a fresh planner session that will not implement or validate it.

Triggered by "plan", "specify", "design", "break into tasks", "next feature".

## 1. Orchestrator prepares the brief

Read, in this order — sections, not whole files:

1. `specs/STATE.md` — `Current`, `Next`, `Backlog`, `Handoff`.
2. The PRD capability this feature serves.
3. The `ARCHITECTURE.md` headings for the affected area.
4. Active ADRs. Conform or propose a superseding ADR.
5. The repository area the feature touches — enough to name real paths.

Pick the feature: the user's request, else `STATE.md → Next`, else the highest-value `Backlog` item, else ask.

Classify risk (table in [SKILL.md](../SKILL.md#risk-and-rigor)) and record the triggered factors in one line.

Create the feature folder and the brief:

```bash
python3 <skill-dir>/scripts/specs.py new-feature <slug>
python3 <skill-dir>/scripts/specs.py session <slug> plan
```

`<slug>` is lowercase, hyphenated, stable: `coupon-expiry`, `tenant-rls`, `checkout-retry`.

The brief embeds the risk, the AC count so far (zero) and the real repo paths. If a critical fact is missing, add one line under `## Do` — never paste the PRD.

## 2. Planner session

Launch `specs/features/<slug>/sessions/01-plan.md` as a **fresh session** ([adapters.md](adapters.md)). The planner session:

```
Role: planner. Do not implement and do not validate.

Read: PRD capability · affected ARCHITECTURE headings · STATE Current/Next ·
active ADRs · the repository area this feature touches.

Write specs/features/<slug>/plan.md from the template. Rules:
- ACs are observable, numbered F-01, F-02…, each with a test origin.
- Every AC must be checkable by an independent session from the diff and tests.
- Tasks are atomic, ordered, and each has a gate command.
- Cite real paths and commands. Never invent APIs, files or commands.
- Flag ARCHITECTURE_UPDATE_REQUIRED only when the design changes documented architecture.
- Propose an ADR for every hard-to-reverse technical decision.

Write 01-plan.report.md: ACs, tasks, gates, ADR, open questions.
Do not edit code, tests, STATE.md or another feature.
```

The planner session writes the plan and its report. It does not touch code or `STATE.md`.

## 3. Plan quality rules

**Acceptance criteria**

- One observable outcome per AC. "Works correctly" is not an AC.
- Include failure and boundary ACs when the feature has them.
- Each AC names the assertion the validator will look for: status code, stored value, emitted event, error code.
- An AC that cannot be tested is a design gap, not a test gap.

**Tasks**

- One task = one observable behavior that becomes true.
- Ordered by dependency; independent tasks grouped into waves.
- Each task lists `Covers` (AC IDs), `Touches` (paths), `Tests`, `Done when`, `Gate`, `Status`.
- A task that cannot name its test is not ready.

**Design**

- Reuse table: what exists and how it is extended.
- Data changes: fields, constraints, indexes, migration shape.
- Errors: failure → handling → what the caller sees, mapped to an AC.
- Alternatives for HIGH and CRITICAL, recommendation first.
- Failure modes for CRITICAL: timeout, duplicate, partial success, crash mid-way.

**Decisions and ADRs**

Write an ADR when the decision is hard to reverse, surprising without context, and involved a real trade-off. Feature-local choices stay in the plan's Decisions table. ADR format: [adr.md](adr.md).

## 4. Orchestrator review (cheap)

After the plan session ends:

```bash
python3 <skill-dir>/scripts/specs.py validate
python3 <skill-dir>/scripts/specs.py digest <slug>
```

Read the report and the digest, not the whole plan. Check:

- scope: every task maps to an AC; no AC without a task (the digest shows counts; open the plan only if they disagree);
- size: split the feature if the plan exceeds ~8k tokens or ~8 tasks;
- ADR conformance: no active ADR is silently ignored;
- blast radius: any irreversible step is called out.

Open `plan.md` in full only when the digest raises a doubt. Then read the offending section.

## 5. Approval

| Risk | Checkpoint |
| --- | --- |
| LOW | The request is the approval; proceed. |
| MEDIUM | Show AC count, task count and gates from the report; one approval for plan + implementation. |
| HIGH | Approve the plan before the implement session. |
| CRITICAL | Approve the plan, then each irreversible step. |

## 6. Update STATE.md

Set `## Current` to the feature with `Status: planned` and the plan link. In `## Snapshot`, set `Phase: planning` and the session line. In `## Handoff`, point at the next brief (`sessions/02-implement.md`) once generated. Section-scoped edits only.

## 7. Report

```
## Plan: coupon-expiry — MEDIUM (5 ACs, 4 tasks) · session 01
Approach: extend the existing coupon validator; one migration; no new service.
Gates: quick = jest src/coupons · full = pnpm test && pnpm typecheck && pnpm lint
ADR: ADR-004 (unique constraint for redemption) — proposed
Report: specs/features/coupon-expiry/sessions/01-plan.report.md
```

Then generate the implement brief and launch session 02, or wait for approval at HIGH+.
