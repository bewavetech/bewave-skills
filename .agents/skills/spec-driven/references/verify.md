# Validate

**Goal:** evidence, not belief, that the implementation does what the plan says and that the tests would notice if it stopped. The validator always runs in a fresh session that did not write the code.

Template: [validation.md](../assets/templates/validation.md).

## 1. Independence rules

- **Fresh session, not the implementer's.** Launch `03-validate` after the implement session ends; never `--resume` the implementer's session.
- Receives: `plan.md`, diff range, test files in scope, gate commands. Never the implementer's report, reasoning or chat history.
- May write only `validation.md`. Mutations run in an isolated scratch worktree or a temporary copy.
- Never fixes code or tests. Returns gaps; the orchestrator turns them into fix tasks.
- The orchestrator must not brief it with a summary of the implementation. Pointers only.
- If the harness forces the same session, do a context-reset pass and write `**Validator**: same session, context-reset (not independent)`.
- After the session, the orchestrator runs the scope check: the real tree changed only `validation.md`.

## 2. Validator session brief

```bash
python3 <skill-dir>/scripts/specs.py session <slug> validate --diff <base>..<head>
```

```
Role: validator. You did not write this code. Do not fix it.

Feature: <slug>
Plan: specs/features/<slug>/plan.md
Diff: <base>..<head>
Project root: <path>
Gates: <quick and full commands from the plan>

Read: the plan's ACs, design, test strategy and gates; the diff; the tests.
Do not read the implementer's notes or the chat history.

Produce:
1. Completion check — every task [x] or dropped with a reason; no open amendment.
2. Gate — run the full gate at HEAD; record passed/failed/skipped and test count.
3. AC evidence — for each AC, cite file:line and the assertion. No citation = not covered.
4. Mutations — inject the tier's mutations in a scratch; record killed/survived.
5. Change review — scope, patterns, secrets, debug leftovers, disabled tests, overengineering.
6. ADR check — implementation conforms to active ADRs; flag decisions that need one.
7. Verdict — PASS or FAIL with ranked gaps. Write specs/features/<slug>/validation.md.

Never weaken a test, never edit code, never mark PASS with a surviving mutant.
Write 03-validate.report.md: verdict, ACs with evidence, gate counts, mutations, top gaps.
```

## 3. Steps

1. **Completion.** Every task in `plan.md` is `[x]` or `[-] dropped (reason)`; no amendment is `proposed`.
2. **Gate.** Run the full gate at `HEAD`. Record `N passed, N failed, N skipped` and the SHA. Every skip needs a reason. Compare the test count with the plan's baseline.
3. **AC evidence.** For every AC:

   | AC | Plan-defined outcome | Evidence (`file:line` — assertion) | Origin | Result |
   | --- | --- | --- | --- | --- |
   | F-01 | 422 `COUPON_EXPIRED` | `src/checkout/apply-coupon.test.ts:48` — `expect(res.body.code).toBe('COUPON_EXPIRED')` | SPEC | ✅ |

   - Search before declaring a gap; show the search pattern and directory.
   - The assertion must target the AC's exact outcome and every field it names.
   - A vague AC is a **plan-precision gap** (⚠️), not a pass. Amend the plan.
   - No evidence = ❌ gap.

4. **Discrimination.** Inject mutations in a scratch copy ([agents.md](agents.md#mutation-isolation)):

   | Level | Mutations |
   | --- | --- |
   | LOW | none |
   | MEDIUM | 1–3 on new logic |
   | HIGH | 3–5 |
   | CRITICAL | ≥5 or tooling; zero survivors |

   Record location, mutation and killed/survived. A survivor is a gap: the test does not discriminate.

5. **Change review.** One pass over the whole diff: matches In scope; no drive-by changes; follows project patterns; no secrets, debug leftovers or disabled tests; tests necessary and anchored; no single-use abstraction or speculative option.

6. **ADRs.** Implementation conforms to active ADRs. A new hard-to-reverse decision found in the diff must be recorded before PASS.

7. **UAT** when the feature is user-facing and risk is HIGH or CRITICAL: list the checks and their results.

8. **Verdict.** Write `validation.md`, then run `python3 <skill-dir>/scripts/specs.py validate`.

## 4. PASS criteria

All of:

- full gate green at `HEAD`;
- every AC ✅ with `file:line` evidence;
- no surviving mutant for the tier;
- no open blocker, amendment or major UAT issue;
- active ADRs respected;
- CRITICAL: invariants proven and human sign-off recorded.

Anything else is **FAIL**, even if the code "looks right".

## 5. Fix loop

On FAIL the validator writes ranked gaps in its report. The orchestrator:

1. Diagnoses the root cause (not the symptom), reading only the failing section.
2. Adds `### F1 — …` fix tasks to `plan.md` with `Covers` = failing AC, tests, gate.
3. Generates `04-implement` and launches a **fresh** implement session.
4. Generates `05-validate` and launches a **fresh** validate session. Never the same instance that failed, never the implementer's session.

Cap: three fix → re-verify rounds and three diagnosis attempts per issue. Then escalate with the remaining gaps, evidence and why they persist.

## 6. Record

After PASS the orchestrator ([state.md](state.md#record-after-pass)):

- moves the feature to `Completed` in `STATE.md`;
- sets `Next` and refreshes `Handoff`;
- applies `ARCHITECTURE_UPDATE_REQUIRED` if the plan flagged it;
- confirms or creates ADRs for the decisions made;
- verifies the real tree changed only `validation.md` during the session;
- commits the docs and the session reports.

Then pause. The next feature starts in a new orchestrator session.

## 7. Chat summary

```
## Validation: coupon-expiry — PASS ✅ (MEDIUM, session 03, independent)
ACs: 5/5 with evidence · Gate: full @ 4e1c2aa, 212 passed · Mutations: 3/3 killed
Report: specs/features/coupon-expiry/sessions/03-validate.report.md
```

On FAIL, add ranked gaps: `1. F-07 — no assertion on the retry count (src/...:0)`. After PASS, state what is ready locally and what still needs the user's go-ahead (push, PR, deploy).
