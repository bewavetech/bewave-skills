# {{FEATURE}} — Validation

**Verdict**: PASS
**Risk**: <LOW | MEDIUM | HIGH | CRITICAL>
**Validator**: independent agent
**Diff range**: `<base>..<head>`
**Date**: {{DATE}}

<!--
Written only by the validator. Never by the implementer.
PASS requires every AC with file:line evidence and no surviving mutant for the tier.
-->

## Gate

- **Command**: <full gate from plan.md>
- **Result**: <N> passed, <N> failed, <N> skipped @ `<sha>`
- **Test count**: <before> → <after>
- **Skips**: none | <test — reason>

## Acceptance Criteria Evidence

| AC | Plan-defined outcome | Evidence (`file:line` — assertion) | Origin | Result |
| --- | --- | --- | --- | --- |
| F-01 | <precise outcome> | `<path>:<line>` — `<assertion expression>` | SPEC | ✅ |
| F-02 | <precise outcome> | — (searched `<pattern>` in `<dir>`, no match) | — | ❌ gap |

## Invariants

<!-- HIGH and CRITICAL. Delete otherwise. -->

| Invariant | Evidence (`file:line`) | Breaking mutation attempted | Result |
| --- | --- | --- | --- |
| INV-01 | `<path>:<line>` — `<assertion>` | <mutation> | ✅ held |

## Discrimination

| # | Location | Mutation | Killed |
| --- | --- | --- | --- |
| 1 | `<path>:<line>` | `<a > b>` → `<a >= b>` | ✅ |
| 2 | `<path>:<line>` | removed `<side effect>` | ❌ survived |

**Result**: <N> injected · <N> killed · <N> survived
**Isolation**: scratch copy/worktree; real-tree `git status --porcelain` unchanged.

## Change Review

- Scope matches plan In scope: ✅
- No drive-by changes, debug leftovers, secrets or disabled tests: ✅
- Follows project patterns and active ADRs: ✅
- Tests necessary and anchored: ✅
- No overengineering (single-use abstraction, speculative option, unrequested layer): ✅

## ADRs

| ADR | Status | Conforms | Note |
| --- | --- | --- | --- |
| ADR-NNN | accepted | ✅ | — |

<!-- New hard-to-reverse decisions found in the diff must become ADRs before PASS. -->

## Findings

<!-- Ranked by severity, or "No findings". -->

1. <finding> — <evidence> — <severity>

## Fix Tasks

<!-- On FAIL: one line per gap, mirrored as F<n> tasks in plan.md. -->

1. <gap> — <AC> — <evidence or "no evidence"> → F1

## UAT

<!-- HIGH/CRITICAL and user-facing only. Delete otherwise. -->

| # | Check | Result | Notes |
| --- | --- | --- | --- |
| 1 | <check> | ✅ pass | — |

## Sign-off

<!-- CRITICAL only. Delete otherwise. -->

**Human sign-off**: pending | approved by <name> on <YYYY-MM-DD>
