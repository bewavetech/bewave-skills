# Init

**Goal:** create `specs/` with the four project-level documents and the two work folders, filled with facts discovered from the repository — never invented.

Triggered by "init", "bootstrap", "setup spec driven", "start project".

Init is project-level. It never starts a feature.

## 1. Detect the mode

| Mode | Signal |
| --- | --- |
| **Existing project** | Source files, package manifest or build config exist |
| **New / empty project** | Only scaffolding: empty dir, README stub, license, `.gitignore` |
| **Re-init** | `specs/PRD.md`, `specs/ARCHITECTURE.md` or `specs/STATE.md` already exists |

Init is idempotent: read existing files, compare with the repository, propose section-scoped updates. Never overwrite silently.

## 2. Discover (existing project)

Evidence order: **code > configuration > documentation > inference**. Cite paths.

| Area | Where to look |
| --- | --- |
| Stack and versions | `package.json`, lockfiles, `pyproject.toml`, `go.mod`, `Cargo.toml`, `Gemfile`, `Podfile`, `app.json` |
| Structure | top-level and source dirs, workspace config (`pnpm-workspace.yaml`, `turbo.json`, `nx.json`) |
| Architecture | entry points, routing, state, API layer, module boundaries, DI |
| Quality commands | manifest scripts, `Makefile`, CI workflows. Copy the real commands |
| Tests | configs, directories, naming, fixtures, coverage thresholds, 2–3 representative tests |
| Data | schemas, ORM models, migrations, caches |
| Auth | providers, middleware, guards, token/session handling |
| Integrations | SDK and HTTP clients, webhooks, queues |
| Documentation | `README`, `docs/`, existing ADRs, `AGENTS.md`, `CLAUDE.md` |

Exclude generated and vendored trees. Never read secret values.

## 3. Ask only for what discovery cannot answer

For a new project, one compact message:

- product or problem, and primary users;
- main capabilities;
- stack, if already decided;
- hard constraints (platform, compliance, deadline, budget);
- deployment expectations.

Do not run a questionnaire. Undecided technologies are not written down. No speculative architecture.

## 4. Write the files

Order: `ARCHITECTURE.md` → `PRD.md` → `STATE.md`.

| File | Owns | Template |
| --- | --- | --- |
| `specs/PRD.md` | Users, problems, goals, capabilities, non-goals, success metrics, constraints | [PRD.md](../assets/templates/PRD.md) |
| `specs/ARCHITECTURE.md` | Modules, data flow, persistence, auth, integrations, conventions | [ARCHITECTURE.md](../assets/templates/ARCHITECTURE.md) |
| `specs/STATE.md` | Progress: current, completed, next, backlog, handoff | [STATE.md](../assets/templates/STATE.md) |
| `specs/models.json` | Model per phase tier, per launcher: strongest for plan/validate/review, intermediate for implement/integrate | `specs.py models init` |

Also create empty `specs/features/` and `specs/ADRs/` (keep them with a `.gitkeep` only if the project tracks empty dirs). Each feature gets `sessions/` on demand via `specs.py session`.

Run `python3 <skill-dir>/scripts/specs.py models init`, show the mapping and confirm it with the user. It writes the block for the detected launcher; add another with `specs.py models set --launcher <tool> --plan …`. The tier names must be real models for their launcher.

Rules:

- Delete template sections that do not apply. Empty filler is worse than no section.
- `PRD.md` records the product, not the implementation.
- `ARCHITECTURE.md` records what exists. A new project gets `## Current Architecture` ("not implemented yet") and `## Planned Architecture` listing only explicit decisions.
- `STATE.md` starts with an empty `## Current`, empty `## Completed`, `## Next` = "start a feature", empty `## Backlog` and a fresh `## Handoff`.
- Do not invent ADRs during init. Create one only for a real project-level decision made during the questions.

## 5. Re-init: propose, never destroy

Compare each existing file with the repository. Report material drift as a short list:

- stack or version changes, added or removed modules;
- quality commands that no longer exist;
- new databases, auth mechanisms or integrations;
- documentation drift;
- planned architecture that is now implemented.

Apply only the affected sections after the user agrees. No drift → say "up to date" and change nothing.

## 6. Validate

```bash
python3 <skill-dir>/scripts/specs.py validate
```

It checks structure only. Fix every ERROR.

## 7. Report

```
Spec Driven Agents initialized.

Project
✓ Existing React Native app (Expo SDK 52, TypeScript)
✓ Jest · ESLint · tsc

Created
✓ specs/PRD.md
✓ specs/ARCHITECTURE.md
✓ specs/STATE.md
✓ specs/features/
✓ specs/ADRs/

Drift
! README describes Redux; code uses Zustand (recorded in ARCHITECTURE.md)

Next: plan the first feature (it runs in its own session).
```

## Using the files later

- **Plan** reads `PRD.md` for the capability, `ARCHITECTURE.md` for the affected area and active ADRs.
- **Sessions** — plan, implement and validate each run in a fresh session; briefs and reports live in `specs/features/<slug>/sessions/` ([sessions.md](sessions.md)).
- **Validate** checks the plan's ACs, not the PRD.
- **Record** updates `STATE.md` and, when flagged, the affected `ARCHITECTURE.md` sections.
- Missing project files never block a feature: proceed and suggest `init` once.
