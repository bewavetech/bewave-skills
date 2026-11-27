# Phase Sessions

**One phase, one fresh session.** Planning, implementation and validation each run in their own top-level session, with their own context window. The artifacts under `specs/features/<slug>/` are the only channel between them. No phase inherits another phase's transcript.

## Why

- **Context is the scarce resource.** A plan, a diff, test logs and an agent's reasoning fill a window fast. Three phases in one window guarantee compaction in the middle of a feature — and compaction loses detail silently.
- **Independence.** A validator cannot inherit the implementer's assumptions if they never shared a window. This is stronger than a sub-agent, which returns its work into the parent's context.
- **Reproducibility.** Each phase starts from files that are committed and reviewable, not from a conversation that is not.
- **Cost.** Reloading a plan and the touched files is cheaper than re-sending a 150k-token history on every turn.
- **Failure isolation.** A confused phase session is discarded, not inherited by the next phase.

## Session model

```
            ┌────────────── orchestrator session (thin) ──────────────┐
            │  triage · brief · launch · read report · STATE.md · talk │
            └────┬──────────────────┬──────────────────┬──────────────┘
                 │ brief 01         │ brief 02         │ brief 03
                 ▼                  ▼                  ▼
           ┌──────────┐      ┌──────────────┐    ┌───────────┐
           │ planner  │      │ implementer  │    │ validator │
           │ session  │      │   session    │    │  session  │
           └────┬─────┘      └──────┬───────┘    └─────┬─────┘
                │ plan.md           │ commits          │ validation.md
                └───────────────────┴──────────────────┘
                          files, never conversation
```

Rules:

1. **A phase never starts in the session that ran the previous phase.** Plan, implement and validate are three sessions; each fix round adds two more.
2. **A session is never resumed into a different phase.** `--resume` (or `continue`) is only for finishing the *same* interrupted phase.
3. **The orchestrator reads the report file, not the transcript.** At launch it reads `STATE.md` and the digest; it opens a full artifact only to diagnose a failure.
4. **Validation is always a session that did not write the code.** If the harness forces the same session, the feature is not independently validated and `validation.md` must say so.
5. **The orchestrator does the work only in the documented fallback.** Otherwise it dispatches, integrates, records and talks to the user.

## Phases and sessions

| Phase | Session | Reads | Writes | Ends with |
| --- | --- | --- | --- | --- |
| **Plan** | `01-plan` | brief, PRD/ARCH sections, ADRs, repo area | `plan.md` | report + `specs.py validate` |
| **Implement** | `02-implement` (one per task or wave) | brief, `plan.md`, `Touches`, ADRs | code, tests, local commits | report |
| **Validate** | `03-validate` (fresh, never the implementer's) | brief, `plan.md`, diff, tests in scope | `validation.md` | report + verdict |
| **Fix** | `04-implement`, `05-validate` … | brief with the gaps, `plan.md` | code, then `validation.md` | reports |
| **Integrate** | only for parallel waves | wave branches, reports | merged tree | report |
| **Review** | CRITICAL only, fresh | invariants, diff, rollback | report only | findings |
| **Record** | orchestrator | reports, `STATE.md` | `STATE.md`, `ARCHITECTURE.md`, git | — |

## Session artifacts

```
specs/features/<slug>/sessions/
├── 01-plan.md                  # brief given to the planner session
├── 01-plan.report.md           # its compact return value
├── 02-implement.md
├── 02-implement.report.md
├── 03-validate.md
├── 03-validate.report.md
└── 04-implement.md             # fix round 1, fresh session
```

**Generate the brief, never hand-write it** with one of:

```bash
python3 <skill-dir>/scripts/specs.py session <slug> plan --request "<verbatim>"
python3 <skill-dir>/scripts/specs.py session <slug> implement                # all pending
python3 <skill-dir>/scripts/specs.py session <slug> implement --task T3      # one task
python3 <skill-dir>/scripts/specs.py session <slug> validate --diff main..HEAD
python3 <skill-dir>/scripts/specs.py session <slug> integrate
python3 <skill-dir>/scripts/specs.py session <slug> review --diff main..HEAD
```

It embeds the plan's real ACs, tasks, risk and gates, so the brief cannot drift from the contract.

- **The brief is the prompt.** It carries paths and rules, never copies of the artifacts.
- **The report is the return value.** ≤ 15 lines with a fixed header. The orchestrator reads it instead of the session.
- **Never overwrite.** Fix rounds increment the number; history stays as the audit trail.
- **Commit both.** They are small and answer "what exactly was this session told?".

Templates: [session-brief.md](../assets/templates/session-brief.md), [session-report.md](../assets/templates/session-report.md).

## Brief contract

Every brief has the same eight blocks:

1. **Header** — phase, slug, project root, session number, repo-relative report path.
2. **Read, in this order** — pointers, with "only the section that matters" where it applies.
3. **Do** — the phase procedure, numbered.
4. **Do not** — the independence and blast-radius line for this role.
5. **Facts from plan.md** — risk, AC IDs, tasks, quick and full gates.
6. **Done when** — the artifact that must exist and the gate that must pass.
7. **Report** — the exact fields, echoed to the report file and the final message.
8. **Session boundary** — "You are a fresh session. Do not ask for the previous phase's conversation; it does not exist for you."

Limits: ≤ 60 lines, ≤ 300 words of prose. If the brief is longer, the plan is too big — split the feature.

## Report contract

The report is not a summary of reasoning. It is the data the orchestrator needs to update `STATE.md` and decide the next launch.

```
Phase: implement | Feature: coupon-expiry | Session: 02 | Status: done
Tasks: T1–T4 done (4/4)
Gate: quick 34 passed, 0 failed @ 4e1c2aa
Commits: 9a1f0c2, 41b7d10
Artifacts: <paths>
Deviations: none
Next: validation session
```

Rules:

- Fixed field names, one line each, no prose paragraphs.
- Numbers and SHAs, not "all tests pass".
- `Status` is one of `done`, `blocked`, `pass`, `fail`.
- If the report file is missing when the session ends, the phase did not finish: check `git status` before doing anything else.

## Context budget

| Who | Loads | Never loads | Budget |
| --- | --- | --- | --- |
| Orchestrator | `STATE.md`, `specs.py digest`, the new report | full plan, diff, test logs, previous transcripts | < 2k tokens per handoff |
| Planner | brief, the PRD capability, the affected ARCHITECTURE headings, active ADRs, the touched repo area | git history, old plans, source files outside the area | plan ≤ 8k tokens, ≤ 8 tasks |
| Implementer | brief, `plan.md`, `Touches`, ADRs, the task's tests | other features, validation history, chat | one task at a time |
| Validator | brief, `plan.md`, the diff, tests in scope | implementer report and reasoning, chat | diff + evidence table |
| Fix implementer | brief with ranked gaps, `plan.md` | the failed validator's transcript | the gaps only |

Enforcement that costs nothing:

- Read sections by heading (`## Acceptance Criteria`, `## Tasks`), not whole files.
- Prefer `git diff --stat` and the report before any `git diff`.
- One feature per orchestrator session. After `Record`, pause and start the next feature in a new session.
- If a session's output exceeds the budget, stop and split the feature; do not compact and continue.

## Handoff protocol

Between any two sessions, exactly four things move:

1. **Artifact** — `plan.md`, commits, or `validation.md`.
2. **Report** — `sessions/NN-<phase>.report.md`.
3. **State** — `STATE.md` `Current`, `Snapshot`, `Handoff` updated by the orchestrator only.
4. **Next brief** — `sessions/NN+1-<phase>.md`, generated from the artifact.

Nothing else. Not a summary of the conversation, not "here is what we tried". A new session that needs more than these four is a sign the artifact is incomplete — fix the artifact.

## Failure handling

| Signal | Meaning | Action |
| --- | --- | --- |
| report file missing, exit 0 | session ended early or the brief was ignored | read `git status`; relaunch a fresh session for the same phase |
| exit non-zero / killed | crash, timeout, permission denial | record the session id; `--resume` **only this phase** once; then a fresh session with the last report |
| report says `blocked` | missing decision or broken precondition | resolve in the orchestrator, amend the plan if needed, new session |
| report contradicts git | the session misreported | git wins; fix `plan.md` statuses, then continue |
| validator `fail` | gaps | orchestrator writes fix tasks; new implement session, then new validate session |
| a phase edits outside its scope | scope violation | revert the out-of-scope paths, keep the valid work, relaunch the phase |

Fix loop cap: three implement → validate rounds per feature. Then escalate with the remaining gaps and evidence.

## Parallel sessions

For tasks in the same wave with disjoint `Touches` ([agents.md](agents.md#parallel-waves)):

1. One worktree and one implement session per task: `git worktree add ../<repo>-T3 -b sda/<feature>/T3`.
2. One brief per task: `specs.py session <slug> implement --task T3`.
3. Run the sessions concurrently only if the harness can run background processes.
4. The orchestrator (or an `integrate` session for a large merge) merges in task-ID order and runs the full gate.

Correctness never depends on parallelism: without worktrees or background processes, run the tasks sequentially, one session each.

## Fallbacks

In this order:

1. **Phase session** (default) — separate CLI process, own window.
2. **Sub-agent** — fresh context, report returns into the parent. Use when the harness spawns agents but no CLI process ([agents.md](agents.md#sub-agent-mode-fallback)).
3. **Manual session** — the skill prints the brief path; the user opens a new session and runs it. Works in any chat UI ([adapters.md](adapters.md#manual-adapter)).
4. **Context reset** — same session, compacted, artifacts re-read. Declare it in `validation.md` and never call it independent.

## Anti-patterns

- Orchestrator reads the whole plan "just to check" before implementing — the context budget is gone on step one.
- One long session plays planner, implementer and validator — the failure this skill exists to prevent.
- Resuming the implementer's session to validate — independence lost, even if the instruction says "be critical".
- Pasting the diff or test logs into the next brief — the next session can read them from the repo.
- A brief that explains the solution — the planner designs, the implementer builds, the validator judges; briefs carry constraints, not answers.
