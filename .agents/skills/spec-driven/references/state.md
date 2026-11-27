# STATE, Status, Pause and Resume

**File:** `specs/STATE.md`. Template: [STATE.md](../assets/templates/STATE.md).

`STATE.md` is the only place that answers "what was done and what comes next". It holds progress, never requirements, design or evidence — those live in the PRD, the plan and the validation.

## Sections

| Section | Lifecycle | Content |
| --- | --- | --- |
| `## Snapshot` | replaced | Phase (`init`, `planning`, `implementing`, `validating`, `idle`), current feature, branch, running session, updated date |
| `## Current` | replaced | At most one feature: status, plan and validation links, next step, blockers |
| `## Completed` | appended | One row per validated feature: risk, verdict, date, links |
| `## Next` | replaced | Exactly one feature: why, scope, dependencies |
| `## Backlog` | reordered | Ordered ideas not yet planned |
| `## Handoff` | replaced | In-flight detail git and `plan.md` cannot tell, including the next session brief path and the launch tool |

`## Sessions` is not a section: session progress lives in `Snapshot`, `Handoff` and the feature's `sessions/` folder.

Feature status vocabulary: `planned`, `in-progress`, `blocked`, `validating`, `validated`, `dropped`.

### Example

```markdown
# STATE

## Snapshot
- **Phase**: implementing
- **Current feature**: coupon-expiry
- **Branch**: feat/coupon-expiry
- **Session**: 02-implement — claude 4f2a9c (running)
- **Updated**: 2026-11-26

## Current
### coupon-expiry
- **Status**: in-progress
- **Plan**: specs/features/coupon-expiry/plan.md
- **Validation**: —
- **Next step**: T3 — enforce redemption limit at the DB boundary
- **Blockers**: none

## Completed
| Feature | Risk | Verdict | Validated | Plan | Validation |
| --- | --- | --- | --- | --- | --- |
| tenant-rls | HIGH | PASS | 2026-11-20 | [plan](features/tenant-rls/plan.md) | [validation](features/tenant-rls/validation.md) |

## Next
- **Feature**: coupon-expiry
- **Why**: unblocks the checkout launch
- **Scope**: expiry + per-order redemption limit
- **Depends on**: tenant-rls (done)

## Backlog
| # | Feature | Value | Notes |
| --- | --- | --- | --- |
| 1 | referral-codes | medium | after coupons |

## Handoff
- **In progress**: `src/coupons/validate.ts:88` — limit check written, test failing on UTC
- **Uncommitted**: `src/coupons/validate.ts`, `src/coupons/validate.test.ts`
- **Next session brief**: `specs/features/coupon-expiry/sessions/02-implement.md`
- **Sessions**: claude · per phase · 2026-11-26
- **Open decisions**: ADR-004 proposed
- **Updated**: 2026-11-26
```

## Section-scoped writes

Replace or append only between a section's `##` header and the next `##` header or end of file. Never rewrite the whole file: a whole-file write during a pause destroys the completed log, and a decision append that touches `Handoff` corrupts in-flight state.

## Record (after PASS)

1. Append the feature to `## Completed` with its links.
2. Clear `## Current` (or set `Status: validated` until the next feature starts).
3. Set `## Next` to the next feature; if none, take the first `Backlog` item; if empty, write "none — propose a feature".
4. Replace `## Handoff` with the new state; remove the stale next-brief line.
5. Update `## Snapshot`: `Phase: idle`, `Session: none`, date.
6. Confirm the feature's `sessions/` has the plan, implement and validate reports, and commit them with the docs.
7. Commit the docs with the feature. Then pause; the next feature starts in a new orchestrator session.

## Status (read-only)

Triggered by "status", "where are we", "what's next". It never edits or commits.

1. Read `STATE.md`; run `specs.py digest <slug>` for the reports. Open `plan.md` or `validation.md` only for a detail the digest does not show.
2. Reconcile against git: branch, `git status --porcelain`, recent commits.
3. Report drift, do not fix it:

```
Phase: implementing · Feature: coupon-expiry (in-progress)
Session: 02-implement — report missing
Done: T1, T2 (4e1c2aa, 9a1f0c2) · Next: T3 — DB redemption limit
Drift: plan says T2 pending but commit 9a1f0c2 exists
Next feature: referral-codes
```

## Pause

Triggered by "pause", "stop for today", "end session".

1. Finish or safely park the current step; leave nothing half-applied that you cannot describe.
2. If a phase session is running in the background, stop it and record its id. Never leave an unattended session spending tokens.
3. Ensure `plan.md` task statuses are current (`[~]` for the task in progress).
4. Replace `## Handoff` and `## Snapshot`, including `Session: none` and the next brief path.
5. Ask whether to make a WIP commit of uncommitted work; do not decide alone.
6. Say in one line where things stand and what comes next.

## Resume

Triggered by "resume", "continue", "where were we", or a new session with an active handoff.

1. Read `STATE.md` (Current, Next, Handoff) and run `specs.py digest <slug>`.
2. Treat the handoff as a hypothesis. Reconcile with `git status`, `git log`, task statuses.
3. If the handoff names a session that was in flight, check its report first:
   - report exists → the phase finished; integrate and continue with the next phase;
   - report missing → resume **that same phase only** (`claude --resume`, `opencode --continue`), or relaunch a fresh session for it.
4. Resolve with evidence:
   - committed task still open → mark done with the SHA; do not redo it;
   - uncommitted work matching the in-progress task → keep it, re-run its gate, continue;
   - uncommitted work that maps to nothing → stop and ask; never discard;
   - stale handoff → rebuild the next step from git plus `plan.md`.
5. Check open amendments, blockers and proposed ADRs.
6. Propose the next step in one or two lines and continue when confirmed (or immediately after "continue").

## Session hygiene

- **One feature per orchestrator session.** After `Record`, pause. The next feature starts fresh and reconstructs from `STATE.md`.
- **Never resume across phases.** `--resume` and `--continue` are for finishing the interrupted phase, never for starting the next one.
- **Reports, not transcripts.** The orchestrator reads `sessions/NN-<phase>.report.md` and `specs.py digest`. If it needs the transcript, the report was badly written.
- **If the window is filling anyway**, split the feature — do not compact and keep working.
- **Deleting session files is not cleanup.** They are the audit trail; keep them with the feature.
