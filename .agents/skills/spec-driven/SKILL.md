---
name: spec-driven
description: Spec-driven development where planning, implementation and validation each run in a separate fresh session, keeping the context window small. Stores product in specs/PRD.md, system in specs/ARCHITECTURE.md, progress in specs/STATE.md, each feature's plan, session briefs and validation in specs/features/<slug>/, and decisions in specs/ADRs/. Use to init a project, plan a feature, implement it in a new session, validate it in another, check status, resume work, or record an architecture decision.
license: CC-BY-4.0
metadata:
  version: 2.0.0
  derived-from: adaptive-spec-driven 1.3.0
---

# Spec Driven Agents

**One phase, one fresh session.** Planning, implementation and validation never share a context window. Each phase runs in its own top-level session; `plan.md`, the code and `validation.md` are the only things carried forward. A thin orchestrator dispatches, reads compact reports and owns `STATE.md`.

```
INIT      → specs/PRD.md · ARCHITECTURE.md · STATE.md · features/ · ADRs/
SESSION   → orchestrator: triage · brief · launch · report · STATE  (never does the work)
PLAN      → session 01: planner      → plan.md
IMPLEMENT → session 02: implementer  → code + commits
VALIDATE  → session 03: validator    → validation.md
FIX       → sessions 04+ (fresh each round) · RECORD → orchestrator
```

## Operating contract

1. **One phase, one session.** Plan, implement and validate run in different top-level sessions. No phase inherits another phase's transcript. `--resume` is only for finishing the same interrupted phase.
2. **Independent validation, always.** The validator is a fresh session that did not write the code. It receives the plan, the diff, the tests and the gates — never the implementer's report or reasoning. It never fixes code and never weakens a test. If the harness forces a shared session, declare it in `validation.md` and do not call it independent.
3. **The orchestrator is thin.** It reads `STATE.md` and the phase reports; it writes only `STATE.md`, ADRs, architecture updates and integrations. It opens a full artifact only to diagnose a failure. It never writes the plan, the code or the validation, except in the documented fallback.
4. **STATE.md is the single memory.** Every phase starts by reading it and the phase ends by the orchestrator updating it. A feature is not done until `STATE.md` says so.
5. **The plan is the contract.** Every AC in `plan.md` is what the validator checks. More than the ACs is scope creep; less is a gap. Changing an AC requires an explicit plan amendment.
6. **Evidence or it did not happen.** "Tests pass" without a command, a SHA and counts is not evidence. Every AC row in `validation.md` cites `file:line`.
7. **ADRs are permanent and append-only.** Any hard-to-reverse decision gets an ADR. Supersede, never delete or renumber.
8. **Specs define behavior; code defines reality.** When they disagree, stop: amend the plan, then the code. Never bend a test to match the code.
9. **Blast radius.** Approving a plan authorizes local edits and local commits. Push, deploy, shared or production data, external side effects and anything irreversible need an explicit go-ahead for that action.
10. **Lean changes.** Smallest change that satisfies the ACs, in the project's own style and idioms. No speculative abstraction, option or layer.
11. **One fact, one home.** PRD owns product, ARCHITECTURE owns the system, plan owns the feature, ADR owns a decision, STATE owns progress. Link, never copy.
12. **Context is a budget.** Briefs carry pointers, reports are ≤ 15 lines, the orchestrator reads the digest. If a phase would overflow its budget, split the feature — do not compact and continue.
13. **The skill never edits itself.**

## Directory contract

```
specs/
├── PRD.md                     # product: users, problems, scope, success
├── ARCHITECTURE.md            # system as it exists: modules, data, integrations
├── STATE.md                   # progress: current, completed, next, backlog, handoff
├── models.json                # model per phase tier and launcher (see Model policy)
├── features/
│   └── <slug>/
│       ├── plan.md            # spec + ACs + design + tasks + gates
│       ├── validation.md      # verdict + evidence + mutations + findings
│       └── sessions/          # brief + report per phase, append-only
│           ├── 01-plan.md
│           ├── 01-plan.report.md
│           ├── 02-implement.md
│           └── 02-implement.report.md
└── ADRs/
    └── ADR-001-<slug>.md      # one decision per file
```

- Create the feature folder at PLAN time, never earlier.
- Every feature in `STATE.md → Completed` has `plan.md`, `validation.md` and the plan/implement/validate reports.
- `validation.md` is written only by the validator, after the gate ran.
- Session briefs and reports are committed, never overwritten; fix rounds increment the number.
- ADR numbers are sequential, three digits, permanent.

## Roles

| Role | Runs in | Reads | Writes | Modifies code |
| --- | --- | --- | --- | --- |
| **Orchestrator** | main session, thin | `STATE.md`, digest, reports | `STATE.md`, ADRs, architecture, integration | Only integration |
| **Planner** | fresh session 01 | brief, PRD/ARCH sections, ADRs, repo area | `plan.md` | No |
| **Implementer** | fresh session 02, one per task/wave | brief, `plan.md`, `Touches`, ADRs | code, tests, local commits | Yes, only planned tasks |
| **Validator** | fresh session 03, never the implementer's | brief, `plan.md`, diff, tests, gates | `validation.md` | No (scratch only, for mutations) |
| **Adversarial reviewer** | fresh session, CRITICAL only | plan invariants, diff, rollback | report only | No |
| **Integrator** | fresh session, parallel waves only | wave branches, reports | merged tree | Merges only |

The orchestrator dispatches, integrates, records and talks to the user. Independence is the point: no session approves its own work.

## Model policy

Each phase runs on the cheapest model that can do the job, pinned in `specs/models.json`:

| Phase | Tier | Why |
| --- | --- | --- |
| **plan** | strongest | the plan is the contract; a weak plan poisons the code and the validation |
| **implement** | intermediate | executes a fixed contract, one task at a time |
| **validate** | strongest | must find what the implementer missed; never the cheapest |
| **review** | strongest | adversarial, CRITICAL only |
| **integrate** | intermediate | mechanical merges, no new behavior |

- The file is keyed by launcher, because model ids do not travel between tools:

  ```json
  {
    "launchers": {
      "claude":   { "plan": "opus", "implement": "sonnet", "validate": "opus", "review": "opus", "integrate": "sonnet" },
      "opencode": { "plan": "deepseek/deepseek-v4-pro", "implement": "deepseek/deepseek-flash", "validate": "deepseek/deepseek-v4-pro", "review": "deepseek/deepseek-v4-pro", "integrate": "deepseek/deepseek-flash" }
    }
  }
  ```

- `specs.py models init` writes the block for the detected launcher (Claude Code defaults: plan/validate/review = `opus`, implement/integrate = `sonnet`). `specs.py models set --launcher opencode --implement <model>` updates one tier; `specs.py models` prints every block.
- `specs.py session <slug> <phase> [--launcher <tool>]` uses that launcher's block (detected when omitted), embeds the model in the brief and in the printed launch command (`--model`). A launcher without a block falls back to `default`, with a warning. A flat `{"models": …}` file still works as the default block.
- Resolve the mapping once per project at preflight and record it in `STATE.md → Handoff`. Changing a tier mid-feature is a deviation: say it and record it.
- The tier is advisory to the harness, never to the process. A cheaper implementer changes cost, not the independence of the validator.

## Workflow

| Trigger | Phase | Reference |
| --- | --- | --- |
| "init", "bootstrap project" | Init | [init.md](references/init.md) |
| "status", "where are we", "what's next" | Status (read-only) | [state.md](references/state.md) |
| "next feature", "what risk is this" | Discover | [discover.md](references/discover.md) |
| "plan X", "specify", "design" | Plan session | [plan.md](references/plan.md) |
| "implement", "continue T3" | Implement session | [implement.md](references/implement.md) |
| "validate", "verify", "review the diff" | Validate session | [verify.md](references/verify.md) |
| "session", "separate sessions", "context budget" | Sessions | [sessions.md](references/sessions.md) |
| "launch", "which CLI", "permissions" | Adapters | [adapters.md](references/adapters.md) |
| Parallel work, sub-agent fallback | Agents | [agents.md](references/agents.md) |
| "record decision", "why did we choose" | ADR | [adr.md](references/adr.md) |
| "pause", "resume", "continue" | Session | [state.md](references/state.md) |

### Phase loop

1. **Discover (orchestrator).** Read `STATE.md` and `specs.py digest`. Pick the feature from `Next` or the request. Classify risk ([discover.md](references/discover.md)). Ask only product questions the repository cannot answer.
2. **Brief (orchestrator).** `python3 <skill-dir>/scripts/specs.py session <slug> plan --request "<verbatim>"`. The brief points at the PRD capability, the affected ARCHITECTURE headings, active ADRs and the repo area. No copies.
3. **Plan (session 01).** Launch the brief in a fresh session ([adapters.md](references/adapters.md)). It writes `plan.md` and `01-plan.report.md`. The orchestrator reads the report and runs `specs.py validate`.
4. **Approve.** LOW: the request is the approval. MEDIUM+: show the report's AC count, tasks and gates and wait.
5. **Implement (session 02).** Generate the brief from `plan.md`, launch, read only the report. Confirm tasks are `[x]` with SHAs and the scope check passes.
6. **Validate (session 03).** Fresh session, brief with the diff range and gates. It writes `validation.md` and returns PASS/FAIL with ranked gaps. The orchestrator never summarizes the implementation for it.
7. **Fix loop.** FAIL → the orchestrator adds fix tasks to `plan.md`, generates `04-implement` and `05-validate` briefs, launches a fresh pair. Maximum three rounds, then escalate.
8. **Record (orchestrator).** On PASS: confirm ADRs, apply `ARCHITECTURE_UPDATE_REQUIRED`, move the feature to `Completed`, set `Next`, update `Handoff`, commit the docs. Then pause — the next feature starts in a new session.

Never carry a phase's working context into the next phase. Never skip the validation session because "the diff is small".

## Risk and rigor

| Level | Typical shape | Plan depth | Validation depth | Sessions |
| --- | --- | --- | --- | --- |
| **LOW** | copy, style, safe config, isolated obvious fix | short plan, 1–3 ACs | independent validator, gate + AC table | 3 |
| **MEDIUM** | bounded new behavior, conventional persistence | full plan, ACs, tasks | + 1–3 mutations | 3 |
| **HIGH** | migrations, auth checks, integrations, concurrency | + alternatives, failure modes | + 3–5 mutations, independent verifier session | 3–4 |
| **CRITICAL** | money, auth core, irreversible data, system of record | + invariants, rollback | + invariant proofs, adversarial reviewer, human sign-off | 4–5 |

Risk changes depth, never independence. Re-classify when new evidence appears; lowering the computed level needs a written justification in the plan.

## Context budget

| Who | Loads | Budget |
| --- | --- | --- |
| Orchestrator | `STATE.md`, `specs.py digest`, the new report | < 2k tokens per handoff |
| Planner | brief, the PRD capability, affected ARCHITECTURE headings, active ADRs, repo area | plan ≤ 8k tokens, ≤ 8 tasks |
| Implementer | brief, `plan.md`, `Touches`, ADRs, the task's tests | one task at a time |
| Validator | brief, `plan.md`, diff, tests in scope | diff + evidence table |
| Fix round | brief with ranked gaps, `plan.md` | gaps only |

Rules of thumb: read sections by heading, never whole files; prefer `git diff --stat` and the report before any full diff; one feature per orchestrator session. Full contract in [sessions.md](references/sessions.md#context-budget).

## STATE.md contract

Sections, in this order: `## Snapshot`, `## Current`, `## Completed`, `## Next`, `## Backlog`, `## Handoff`. Section-scoped writes only; never rewrite the whole file.

- **Snapshot** — phase, current feature, branch, running session (`none | <NN>-<phase> — <tool> <id|manual>`), updated date.
- **Current** — at most one feature: status, plan and validation links, next step, blockers.
- **Completed** — one row per validated feature: risk, verdict, date, links.
- **Next** — exactly one feature, with why and scope.
- **Backlog** — ordered ideas not yet planned.
- **Handoff** — what a new session needs that git and `plan.md` cannot tell, including the next brief path and the launch tool.

A new session reconstructs everything from these sections plus the artifacts. If it cannot, `Handoff` is incomplete.

## Gates

Run from the project root: `python3 <skill-dir>/scripts/specs.py <command>`.

| When | Command |
| --- | --- |
| before presenting a plan, after writing validation | `validate` |
| starting a feature | `new-feature <slug>` |
| generating a phase brief | `session <slug> <phase>` |
| reading progress without opening artifacts | `digest <slug>` |
| recording a decision | `new-adr "<title>"` |
| pinning the phase models | `models init` · `models set --implement <model>` |
| status | `status` |

A non-zero exit means stop and fix. Without code execution, apply the same checks by reading the artifacts and say so.

## Fallbacks

Phase sessions first. If the harness has no CLI process but spawns agents, use a sub-agent with the same brief and report ([agents.md](references/agents.md#sub-agent-mode-fallback)). If it has neither, print the brief and ask the user to run it in a new session ([adapters.md](references/adapters.md#manual-adapter)). Same-session with a context reset is the last resort and must be declared in `validation.md`. Independence is never silently dropped.

## Output behavior

- Lead with one line of triage that names the sessions: `Risk: HIGH — auth boundary → plan, implement and validate in separate sessions, validator independent`.
- Announce a launch in one line: `Plan session launched (01-plan, claude -p, read-only scope)`. Do not narrate the phase, paste logs or echo artifacts.
- Do the work; do not narrate phases. Produce the artifact.
- Respond in the user's language. Follow the project's `AGENTS.md` / `CLAUDE.md` and preserve uncommitted work.
- In headless runs, treat approvals as granted, record assumptions in the plan and say so. Blast radius still holds.
- Verdict first, definitive language, short sentences. Keep context lean: only the active feature and the sections it needs.
