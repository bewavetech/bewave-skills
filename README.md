# Bewave Skills

Agent skills for Claude Code, Codex, and other agents supported by the [`skills`](https://www.npmjs.com/package/skills) CLI.

| Skill | What it does |
| --- | --- |
| [`rn-performance`](.agents/skills/rn-performance/SKILL.md) | Audits, diagnoses, and fixes React Native and Expo performance (startup/TTI, dropped frames, re-renders, lists, memory, animations, bundle size) using profiling evidence and before/after measurements. Based on an adaptation of Callstack's *Ultimate Guide to React Native Optimization 2026* (not an official Callstack skill). |
| [`adaptive-spec-driven`](.agents/skills/adaptive-spec-driven/SKILL.md) | Spec-driven development that scales rigor to risk. Classifies each change as LOW, MEDIUM, HIGH, or CRITICAL, then sizes the spec, plan, tests, and verification to match, taking a feature from discovery to verified, committed code. |
| [`spec-driven`](.agents/skills/spec-driven/SKILL.md) | Spec-driven development with one fresh session per phase: planning, implementation and validation never share a context window. A thin orchestrator dispatches briefs and owns `specs/STATE.md`; each feature gets a `plan.md`, an independent `validation.md`, and decisions live in ADRs. |

## Installation

Requires Node.js. No need to clone this repository.

```bash
# All projects (Claude Code)
npx skills add bewavetech/bewave-skills --skill rn-performance --agent claude-code --global --yes
npx skills add bewavetech/bewave-skills --skill adaptive-spec-driven --agent claude-code --global --yes
npx skills add bewavetech/bewave-skills --skill spec-driven --agent claude-code --global --yes
```

- **One project only:** drop `--global` and run from the project root (the skill can then be committed with the repo).
- **Other agents:** change `--agent`, e.g. `--agent codex`.
- **Update:** run the same command again.

Restart the agent, then type `/` (Claude Code) or `$` (Codex) to confirm the skill is listed.

## Usage

The agent loads a skill automatically when the request matches it. You can also call it explicitly: `/skill-name <request>` in Claude Code, `$skill-name <request>` in Codex.

### rn-performance

Run it from the root of a React Native or Expo app. It works in three modes, picked from your wording:

| Mode | What it does | Changes code? |
| --- | --- | --- |
| **audit** (default) | Prioritized findings (`PERF-001`, ...) from source, config, and traces | No |
| **fix** | Implements one finding, then runs the available checks | Yes |
| **verify** | Compares baseline vs. candidate measurements | No |

```text
/rn-performance audit why the product list stutters when scrolling on Android
/rn-performance fix PERF-001 and verify the same interaction
/rn-performance compare baseline.json and candidate.json
```

Give it the symptom, platform/device, build mode, and any traces you have. Without a device or trace it still runs static analysis, but won't claim gains as proven. Metrics helpers (`scripts/`, Python 3) are documented in the skill.

### adaptive-spec-driven

Run it from the root of any project.

```text
/adaptive-spec-driven init                     # optional: writes .specs/PROJECT.md and ARCHITECTURE.md
/adaptive-spec-driven add CSV export to the reports page
/adaptive-spec-driven status                   # read-only progress and next step
/adaptive-spec-driven pause | resume
```

For each change it runs discover → specify → plan → execute → verify. LOW-risk work stays inline in the chat; higher risk produces `spec.md`, `plan.md`, and `validation.md` under `.specs/features/<feature>/` and asks for approval before building. Approval covers local edits and commits only; push, deploy, and other irreversible actions always need explicit confirmation.

### spec-driven

Run it from the root of any project.

```text
/spec-driven init                              # writes specs/PRD.md, ARCHITECTURE.md and STATE.md
/spec-driven plan CSV export on the reports page
/spec-driven status                            # read-only progress and next step
/spec-driven record an ADR for choosing Postgres
```

Each phase runs in its own fresh top-level session — planner, implementer, validator — so no phase inherits another's transcript and the context window stays small. Phases also run on different models, pinned per launcher in `specs/models.json`: the strongest model for plan, validate and review, an intermediate one for implement and integrate. `specs.py models init` writes the mapping and `specs.py session` puts the right `--model` in the launch command, so Claude Code (`opus`/`sonnet`) and OpenCode (`provider/model` ids) each use their own. A thin orchestrator keeps `specs/STATE.md` current and launches the session briefs; the validator is a session that never wrote the code. Everything lives in `specs/`: product in `PRD.md`, system in `ARCHITECTURE.md`, progress in `STATE.md`, and per feature a `plan.md`, an independent `validation.md` and the session briefs/reports under `features/<slug>/`. Approving a plan authorizes local edits and commits; push, deploy, shared data and anything irreversible need an explicit go-ahead.
