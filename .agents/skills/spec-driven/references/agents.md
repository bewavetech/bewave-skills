# Agents, Sessions and Parallel Work

Independence is the skill's core guarantee. Each phase runs in a session with deliberately narrow context, and the orchestrator integrates the results. The default is a **fresh top-level session per phase** ([sessions.md](sessions.md)); the sub-agent is the fallback.

## Why narrow context

A validator that reads the implementer's reasoning inherits its assumptions and stops being a check. A planner that also implements starts designing for the code it already wrote. A single session that runs all three phases accumulates all of it and eventually compacts — losing the very detail that made the work correct.

| Role | Receives | Never receives |
| --- | --- | --- |
| Planner | brief, request, risk, PRD/ARCH excerpts, active ADRs, repo area | implementation notes, chat history |
| Implementer | brief, `plan.md`, ADRs, the files in `Touches`, gates | validator findings from other features, chat history |
| Validator | brief, `plan.md`, diff range, tests in scope, gates | implementer report, reasoning, chat history |
| Reviewer (CRITICAL) | invariants, failure modes, diff, rollback | implementer report |
| Integrator | wave branches, task reports, gates | phase transcripts |

## Phase session vs sub-agent

| | Phase session (default) | Sub-agent (fallback) |
| --- | --- | --- |
| Context | own window, nothing shared | own window, report returns inline |
| Orchestrator growth | report file only | report, plus anything the harness echoes |
| Independence | strongest: separate process, separate window | strong, if a different instance |
| Resumable | yes, same phase only | per harness |
| Parallelism | separate processes + worktrees | harness scheduler |
| Availability | needs a CLI or a manual new session | needs a sub-agent tool |

Prefer the phase session. It is the only mode where the orchestrator provably never sees the phase's working context.

## Dispatch

1. **Create the brief** with `specs.py session <slug> <phase>`. It embeds the plan's ACs, tasks and gates; do not hand-write it.
2. **Pick the adapter** ([adapters.md](adapters.md)): Claude Code, OpenCode, generic CLI, or manual.
3. **Launch a fresh session** with a phase-appropriate permission mode. Never `bypassPermissions` without explicit approval.
4. **Wait for the report file**, not the transcript. `specs.py digest <slug>` prints the reports without opening the artifacts.
5. **Scope check**: `git status --porcelain` matches what the phase may touch. Revert anything else.
6. **Integrate and record.** The orchestrator updates `plan.md` statuses, `STATE.md` and ADRs; the session does not.

**Consent.** Ask once per feature with a concrete proposal: how many sessions, which tool, which model tier. LOW may proceed with a one-line notice. HIGH and CRITICAL wait for the answer.

**Cost.** Three sessions minimum per feature; two more per fix round; one per parallel task. State the estimate when proposing.

## Sub-agent mode (fallback)

Use only when the harness spawns sub-agents but cannot start a separate process, or when the user asks for it.

1. Use the same brief and the same report path; spawn with `Agent`, `Task` or `subagent`.
2. The role comes from the brief, not the agent's name; use the general-purpose type unless a specialized one fits.
3. The report must still be ≤ 15 lines and written to `sessions/NN-<phase>.report.md`. Do not echo raw logs or file dumps.
4. The validator must be a different instance from the implementer. A fresh sub-agent that reads the plan and the diff is acceptable; the implementer re-checking its own work is not.
5. The orchestrator must not read the artifact after the report, or the context saving is lost — the sub-agent's context was never the problem, the parent's is.

If no sub-agents either, use the manual session ([adapters.md](adapters.md#manual-adapter)). Same-session with a context reset is the last resort and goes into `validation.md` as non-independent.

## Parallel waves

Run tasks concurrently only when all hold:

- same wave in `plan.md`;
- disjoint `Touches`;
- no shared contract, schema or generated file;
- no dependency between them.

Procedure:

1. From the integrated `HEAD`, create one worktree per task:
   `git worktree add ../<repo>-T3 -b sda/<feature>/T3`
2. One brief per task: `specs.py session <slug> implement --task T3`.
3. One implement session per worktree. Each runs the full task cycle: tests, code, quick gate, commits.
4. Each writes its report.
5. The orchestrator — or an `integrate` session for a large merge — merges in task-ID order, resolves trivial conflicts and marks tasks done with SHAs.
6. Run the full gate on the integrated tree before the next wave.
7. Remove worktrees and temporary branches.

A non-trivial conflict means the parallel-safety judgment was wrong: stop, re-run the conflicting task sequentially on the integrated tree.

Without worktrees or background processes, run the wave sequentially, one session per task. Correctness never depends on parallelism.

## Failures

- A blocked task does not stop independent siblings, but the next wave waits until every task is done or re-planned.
- An amendment raised by an implementer is decided by the orchestrator before merging.
- A validator FAIL returns gaps; the orchestrator writes fix tasks and launches a **fresh** implement session, then a **fresh** validate session.
- Cap the loop at three rounds, then escalate with evidence.
- A crash or timeout resumes **only the same phase** (`claude --resume <id>`, `opencode --continue`). Never resume an implement session to run validation.

## Mutation isolation

Mutations exist to test the tests, never the real tree.

1. Copy the repo (or create a scratch worktree) at `HEAD`.
2. Inject one mutation at a time: flip a comparison, remove a side effect, hardcode a return, skip a branch.
3. Run the covering tests. Killed = the suite failed as expected. Survived = the test does not discriminate.
4. Restore between mutations.
5. Confirm the real tree's `git status --porcelain` shows only `validation.md` before writing the report.

The validator session runs in the real tree for reading and in a scratch copy for mutating. A validator that edits real code has failed its role, even if the edit is reverted.

## Model tier

Read from `specs/models.json`, resolved once per project at preflight:

- plan, validate and review: the strongest model available;
- implement and integrate: an intermediate model;
- sub-agent fallback: same tier as the phase it replaces, passed as the sub-agent's `model`.

No gate depends on the model choice. A deviation (e.g. the strongest model is rate-limited) goes in the launch line and in `STATE.md → Handoff`.

## Anti-patterns

- One session plays planner, implementer and validator — the failure this skill exists to prevent.
- Resuming the implementer's session to validate — independence lost, even with "be critical" in the prompt.
- The orchestrator reads the whole plan and diff "to be safe" — the context budget is gone on step one.
- The orchestrator writes the plan "to save a session" — independence lost.
- The validator reads the implementer's report — assumptions inherited.
- The implementer edits `plan.md` or `validation.md` — the contract is now self-graded.
- The validator fixes the code — no independent check remains.
- Pasting artifacts into the next brief — the next session can read them from the repo.
