# Implement

**Goal:** execute the approved plan task by task in a fresh implementer session, with tests as the definition of done, and hand the validator a clean diff.

Triggered by "implement", "execute", "continue T3", "build it".

## 1. Preconditions

- `plan.md` exists and its `Status` is `Approved` or `In progress`.
- The ACs are numbered and testable.
- Active ADRs are read; the implementation conforms to them.
- The working tree is clean, or uncommitted work is understood and preserved.
- The previous phase's session is finished; its report exists.

If any precondition fails, stop and fix it in the plan before writing code.

## 2. Implementer session brief

```bash
python3 <skill-dir>/scripts/specs.py session <slug> implement            # all pending tasks
python3 <skill-dir>/scripts/specs.py session <slug> implement --task T3  # one task / parallel wave
```

Launch the brief as a fresh session ([adapters.md](adapters.md)). The brief contains exactly this payload:

```
Role: implementer. Implement only the tasks assigned. Do not edit the plan,
STATE.md, ADRs or validation.md.

Feature: <slug>
Plan: specs/features/<slug>/plan.md
Tasks: T1–T3 (or "all pending")
Project root: <path>

Read: the plan (ACs, design, tasks, gates), specs/ADRs/*.md, the files in Touches.
Follow the project's existing patterns and commands. Never invent a command.

Per task:
1. Read the task's ACs and tests.
2. Write or extend the test first when the project does so; otherwise add it with the change.
3. Implement the smallest change that satisfies the ACs.
4. Run the task's quick gate. Fix until green.
5. Re-read your diff: scope, no debug leftovers, no secrets, no disabled tests.
6. Commit with a conventional message that names the behavior.

If blocked, stop and report; do not improvise scope.
Write 02-implement.report.md and repeat it as your final message:
Tasks · Gate · Commits · Artifacts · Deviations · Next
```

The orchestrator never implements planned tasks itself. It reads the report and verifies the gate.

## 3. Task cycle

| Step | Action | Failure |
| --- | --- | --- |
| 1 | Read the task and its ACs | Missing AC → stop, amend the plan |
| 2 | Add the test | Cannot test it → the AC is not observable; amend |
| 3 | Implement the smallest change | New scope appears → new task, not a drive-by |
| 4 | Run the quick gate | Red → fix; never weaken the test |
| 5 | Self-review the diff | Out-of-scope change → revert it |
| 6 | Commit | Gate red → do not commit |

**Never:** skip, delete or weaken a test to get green; edit the plan to match the code; add an unrequested dependency; leave a `TODO` that hides a failing AC.

A genuinely wrong test needs a plan amendment approved by the orchestrator, with the reason recorded.

## 4. Order and parallelism

- Execute tasks in plan order. A task starts only when its dependencies are `[x]`.
- Tasks in the same wave with disjoint `Touches` and no shared contract may run in parallel worktrees, one session per task ([agents.md](agents.md#parallel-waves)).
- The orchestrator merges in task-ID order and runs the full gate after each wave.

## 5. Scope control

The plan is the boundary. If implementation reveals missing work:

- required by an AC → add a task to `plan.md` (orchestrator approves);
- a new idea or unrelated bug → `## Deferred` in the plan, never code;
- a wrong AC → amendment in `plan.md`, then code and test.

## 6. Handoff to validation

The implementer session ends and writes `02-implement.report.md`. The orchestrator:

1. Reads the report only.
2. Confirms every assigned task is `[x] done (<sha>)` in `plan.md` (digest shows the count).
3. Runs the scope check: `git status --porcelain` ⊆ `Touches`; no push.
4. Runs the full gate on the integrated tree (or cites the implementer's run at the same SHA).
5. Generates and launches `03-validate` as a **new session**. Never resumes the implementer's session.
6. Does not summarize the implementation for the validator. Independence depends on the validator reading the plan and the diff itself.

## 7. Report

```
## Implemented: coupon-expiry — 4/4 tasks · session 02
T1–T4 done · quick gate green each · full gate 212 passed @ 4e1c2aa
Commits: 9a1f0c2, 41b7d10, 0c9e3aa
Deviations: none
Report: specs/features/coupon-expiry/sessions/02-implement.report.md
Next: validation session (03), fresh context.
```
