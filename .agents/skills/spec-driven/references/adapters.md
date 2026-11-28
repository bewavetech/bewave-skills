# Launch Adapters

The session model is harness-agnostic: a brief file goes in, a report file comes out. Only the launcher changes.

## Preflight (once per feature)

1. **Detect the launcher.** `command -v claude`, `command -v opencode`, `<other-cli> --help`. Prefer a non-interactive mode (`-p`, `run`) that writes the final message to stdout.
2. **Confirm the mode once.** "Each phase runs in its own session: plan → implement → validate. I'll launch `<command>` with the brief; only the report comes back. Accept?" LOW may proceed with one line; HIGH and CRITICAL wait for the answer.
3. **Record it.** `STATE.md → Handoff`: `- **Sessions**: <tool> · per phase · <date>` and `- **Models**: <launcher> · plan/validate/review = <model> · implement/integrate = <model>` plus any deviation (manual, sub-agent). Generate briefs with the matching `--launcher` so `specs/models.json` is read from the right block.
4. **Check the working tree.** `git status --porcelain` clean, or the uncommitted work understood and preserved.
5. **Count the cost.** Minimum three sessions per feature, two more per fix round, plus one per parallel task. Say the number.

Never put secrets, tokens or environment values in a brief. It references files, never values.

## Permissions

Each phase writes something, so every writing phase needs edit permission. Enforce scope with the brief **and** a scope check after the session — not with a mode that blocks the phase's own artifact.

| Phase | Writes allowed | Permission mode | Scope check after |
| --- | --- | --- | --- |
| plan | `plan.md`, proposed ADR | `acceptEdits` | only `specs/features/<slug>/` and `specs/ADRs/` changed |
| implement | code, tests, local commits | `acceptEdits` | paths ⊆ plan `Touches`; no push, no deploy |
| validate | `validation.md` | `acceptEdits` | only `validation.md` changed in the real tree |
| review | report only | `acceptEdits` | only the report changed |

Rules for every adapter:

- **Never** `--permission-mode bypassPermissions` unless the user explicitly approved a sandbox for this run.
- Approving a plan authorizes local edits and local commits, never push, deploy or shared data.
- If a permission prompt can block a headless run, run the session in the foreground instead of background, or pre-authorize the project's commands in the harness config.

## Scope check (after every session)

```bash
git status --porcelain
git diff --stat
```

Compare with the paths the phase may touch. Out-of-scope changes: revert them before the next phase and record the violation in `STATE.md → Handoff`.

## Claude Code adapter

Verified with `claude --help` on 2.1.x. Flags move between versions: re-check `claude --help` when a command fails.

```bash
cd <project-root>
claude -p "$(cat specs/features/<slug>/sessions/02-implement.md)" \
  --add-dir . \
  --permission-mode acceptEdits \
  --allowedTools "Read,Edit,Write,Bash(git add:*),Bash(git commit:*),Bash(pnpm:*)" \
  --output-format text \
  > specs/features/<slug>/sessions/02-implement.report.md
```

- `-p` / `--print` runs headless and prints the final message; the brief also writes the report file, so a truncated stdout is survivable.
- **`--allowedTools` is not optional for a phase that runs gates.** A headless run has nobody to answer a permission prompt; an unlisted `Bash` command is denied and the phase stalls. `specs.py session` prints a command pre-filled with the plan's gate binaries and the safe `git` verbs. Add any extra tool the task needs, nothing more.
- `--add-dir .` keeps the project in scope when the session starts elsewhere.
- `--model <alias>` comes from `specs/models.json` ([SKILL.md → Model policy](../SKILL.md#model-policy)): strongest for plan, validate and review; intermediate for implement and integrate. `specs.py session` prints the command with the right flag; do not retype it by hand.
- `--append-system-prompt "You are a phase session. Follow <brief path>."` only if the prompt wrapper needs it.
- **Long phases:** run the command as a background process in the harness and wait for its completion notification; do not poll. `claude --bg -p ...` prints a session id usable with `claude logs <id>`, `claude attach`, `claude stop`.
- **Crash/timeout:** `claude --resume <session-id> -p "Continue the brief. Write the report."` — same phase only.
- `--session-id <uuid>` pins the id when the harness needs to resume deterministically.
- `--output-format json` only when the orchestrator needs token counts; it is heavier to read than the report file.
- For precise scoping, put path rules in the project's `.claude/settings.json` (`permissions.allow`) instead of widening `--allowedTools`. The brief's `Do not` list and the post-session scope check remain the guarantee.

## OpenCode adapter

```bash
cd <project-root>
opencode run "$(cat specs/features/<slug>/sessions/02-implement.md)" \
  --model <provider/model> \
  > specs/features/<slug>/sessions/02-implement.report.md
```

- Verify the flags with `opencode run --help` in the installed version (`--model`, `--agent`, `--session`, `--continue`, `--format` vary by release).
- `--model` needs a real `provider/model` id; the tier names are not portable across providers. Resolve `strongest` and `intermediate` once at preflight (`opencode models`) and store the ids in `specs/models.json`.
- `opencode run` uses the project's configured permissions. A headless run can stall on an unanswered prompt: run it in the foreground, or pre-authorize the commands the plan's gates use.
- To continue an interrupted phase: the same command with `--continue` or `--session <id>`, same phase only.
- In the desktop app without a CLI on `PATH`, use the manual adapter.

## Generic adapter

If the harness has a non-interactive mode:

```bash
<cli> -p "$(cat <brief>)" > <report>
```

If it has sessions but no CLI, start one programmatically or use the manual adapter. If neither, use the sub-agent fallback ([agents.md](agents.md#sub-agent-mode-fallback)).

## Manual adapter

Always available, and the correct choice in a chat UI without processes.

1. Generate the brief: `specs.py session <slug> <phase>`.
2. Print, verbatim:

   ```
   New session needed: <phase> (session <NN>)
   Open a new session in <project-root> and say:
   "Read specs/features/<slug>/sessions/02-implement.md and execute it."
   ```

3. The brief requires the phase session to write the report file, so the user only needs to say when it finished.
4. If the user pastes the final message instead, write it to the report path yourself.
5. Continue only when the report exists or the user pasted it.

Slowest path, but the context stays correct: the new session reads the artifact, not your history.

## Sub-agent fallback

When the harness spawns sub-agents but no separate process, use the sub-agent tool with the same brief and require the same report file. Differences:

- The report still comes back inline; keep it under 15 lines and do not echo tool output.
- The parent's window grows by the report only, so the orchestrator must not also read the artifact.
- Independence is preserved only if the validator sub-agent is a different instance from the implementer.

See [agents.md](agents.md#sub-agent-mode-fallback).

## Launch checklist

Before every launch:

- [ ] Brief exists and names the repo-relative report path (resolved from the project root).
- [ ] Phase-specific permission mode; no `bypassPermissions`.
- [ ] Working directory = project root; correct branch and worktree.
- [ ] Fresh session: no `--resume` or `--continue` from another phase.
- [ ] Risk tier and model chosen from `specs/models.json`; cost one-liner given to the user.

After every launch:

- [ ] Report file exists and parses (`Phase`, `Feature`, `Status`).
- [ ] `git status --porcelain` matches the allowed scope.
- [ ] `STATE.md` `Snapshot` and `Handoff` updated by the orchestrator only.
- [ ] The finished session is not reused for the next phase.
