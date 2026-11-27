# {{FEATURE}} — Plan

**Status**: Draft
**Risk**: MEDIUM
**Created**: {{DATE}}
**Feature**: `specs/features/{{SLUG}}/`
**Approval**: pending

<!--
The contract for this feature. Written by the planner agent.
Risk: set during Discover; never below the computed level.
Delete sections the risk level does not require.
-->

## Problem

<What is wrong or missing, in behavior terms, and for whom.>

## Scope

### In scope

- <Behavior this feature delivers.>

### Out of scope

- <Adjacent behavior explicitly excluded, with the reason.>

## Acceptance Criteria

<!-- Observable, numbered, each checkable from the diff and tests. -->

| ID | Criterion (observable) | Test origin |
| --- | --- | --- |
| F-01 | <precise outcome: status, stored value, event, error code> | SPEC |
| F-02 | <failure or boundary outcome> | SPEC |

## Invariants

<!-- HIGH and CRITICAL only. Delete otherwise. -->

- **INV-01**: <property that must always hold>

## Design

### Reuse

| Existing | Location | Use |
| --- | --- | --- |
| <component or pattern> | `<path>` | extend / call / mirror |

### Components and interfaces

- **<Component>** (`<path>`): <purpose>. `<signature>`. Depends on <x>.

### Data

<Fields, constraints, indexes, migration shape. Delete if no data changes.>

### Error handling

| Failure (AC) | Handling | Caller / user sees |
| --- | --- | --- |
| F-02 | <how> | <what> |

### Architecture impact

**Architecture impact**: none | ARCHITECTURE_UPDATE_REQUIRED — <what changes in specs/ARCHITECTURE.md>

## Decisions

| Decision | Choice | Rationale | ADR |
| --- | --- | --- | --- |
| <decision> | <choice> | <why> | — |
| <hard-to-reverse decision> | <choice> | <why> | ADR-NNN |

## Alternatives Considered

<!-- HIGH and CRITICAL. Recommendation first. Delete otherwise. -->

| Option | Trade-offs | Verdict |
| --- | --- | --- |
| <recommended> | <+/-> | Chosen |
| <alternative> | <+/-> | Rejected: <why> |

## Failure Modes

<!-- CRITICAL. One row per external call, write path and concurrent path. -->

| Path | Timeout | Duplicate | Partial success | Crash mid-way | Covered by |
| --- | --- | --- | --- | --- | --- |
| <path> | <behavior> | <behavior> | <behavior> | <behavior> | <AC / INV> |

## Test Plan

| Layer | Test type | Origins | Location pattern |
| --- | --- | --- | --- |
| <domain> | unit | SPEC, INVARIANT | `<glob>` |
| <API> | integration | SPEC, CONTRACT | `<glob>` |

## Verification Commands

| Gate | Command | When |
| --- | --- | --- |
| quick | `<affected tests + typecheck>` | after each task |
| full | `<all tests + lint + typecheck + build>` | after each wave, before validation |

## Tasks

### T1 — <observable behavior that becomes true>

- **Covers**: F-01, F-02
- **Depends on**: none
- **Risk**: inherit
- **Touches**: `<path>`, `<path>`
- **Change**: <what changes, in behavior terms>
- **Tests**:
  - SPEC F-01 · unit — <input> → <precise expected outcome>
  - SPEC F-02 · unit — <failure input> → <precise error>
- **Done when**: tests above pass; quick gate green
- **Gate**: quick
- **Status**: [ ] pending

### T2 — <observable behavior>

- **Covers**: F-03
- **Depends on**: T1
- **Risk**: inherit
- **Touches**: `<path>`
- **Change**: <what changes>
- **Tests**:
  - SPEC F-03 · integration — <input> → <outcome>
- **Done when**: tests above pass; quick gate green
- **Gate**: quick
- **Status**: [ ] pending

## Waves

- **Wave 1**: T1
- **Wave 2**: T2

## Deferred

| Item | Reason | Where it goes |
| --- | --- | --- |
| <idea or bug found> | <why not now> | new feature / issue / never |
