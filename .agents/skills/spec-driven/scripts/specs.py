#!/usr/bin/env python3
"""Deterministic gates and scaffolds for the spec-driven skill.

Usage:
    python3 specs.py validate [--root PATH]
    python3 specs.py new-feature <slug> [--root PATH]
    python3 specs.py session <slug> <plan|implement|validate|integrate|review>
                        [--task T3] [--round N] [--risk LEVEL] [--diff RANGE]
                        [--request TEXT] [--force] [--root PATH]
    python3 specs.py digest [slug] [--root PATH]
    python3 specs.py new-adr "<title>" [--root PATH]
    python3 specs.py models [init|set] [--plan M] [--implement M]
                        [--validate M] [--review M] [--integrate M] [--root PATH]
    python3 specs.py status [--root PATH]

Exit codes: 0 ok, 1 errors (warnings do not fail).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL_DIR / "assets" / "templates"

STATE_SECTIONS = ("Snapshot", "Current", "Completed", "Next", "Backlog", "Handoff")
PLAN_SECTIONS = (
    "Problem",
    "Scope",
    "Acceptance Criteria",
    "Design",
    "Verification Commands",
    "Tasks",
)
PRD_SECTIONS = ("Problem", "Users", "Goals", "Capabilities")
ARCH_SECTIONS = ("Overview", "Modules", "Data Flow")
VALIDATION_SECTIONS = ("Gate", "Acceptance Criteria Evidence", "Discrimination", "Findings")
ADR_SECTIONS = ("Context", "Decision", "Consequences")
SESSION_PHASES = ("plan", "implement", "validate", "integrate", "review")

# Model tiers per phase: the plan is the contract, so planning and judging it
# get the strongest model available; implementation follows a fixed contract
# and runs on an intermediate model. See SKILL.md → Model policy.
MODEL_TIERS = {
    "plan": "strongest",
    "implement": "intermediate",
    "validate": "strongest",
    "review": "strongest",
    "integrate": "intermediate",
}
DEFAULT_CLAUDE_MODELS = {
    "plan": "opus",
    "implement": "sonnet",
    "validate": "opus",
    "review": "opus",
    "integrate": "sonnet",
}

ADR_RE = re.compile(r"^ADR-(\d{3})-([a-z0-9]+(?:-[a-z0-9]+)*)\.md$")
AC_RE = re.compile(r"^\|\s*(F-\d{2,})\s*\|", re.MULTILINE)
FEATURE_LINK_RE = re.compile(r"features/([a-z0-9][a-z0-9-]*)/")
VERDICT_RE = re.compile(r"\*\*Verdict\*\*:\s*(PASS|FAIL)\b")
STATUS_RE = re.compile(r"\*\*Status\*\*:\s*(.+)")
RISK_RE = re.compile(r"\*\*Risk\*\*:\s*(.+)")
GATE_ROW_RE = re.compile(r"^\|\s*(quick|full)\s*\|\s*`([^`]+)`", re.MULTILINE)
TASK_HEAD_RE = re.compile(r"^###\s+(T\d+)\s+[—-]\s+(.+)$", re.MULTILINE)
PLACEHOLDERS = ("{{", "<slug>", "<Feature", "<feature", "<title>", "<level>")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")


def has_section(text: str, name: str) -> bool:
    return re.search(rf"^##\s+{re.escape(name)}\s*$", text, re.MULTILINE) is not None


def section(text: str, name: str) -> str:
    match = re.search(
        rf"^##\s+{re.escape(name)}\s*$(.*?)(?=^##\s+|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    return match.group(1) if match else ""


def placeholders(text: str) -> list[str]:
    return [p for p in PLACEHOLDERS if p in text]


def render(template: Path, **values: str) -> str:
    text = read(template)
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def specs_root(root: Path) -> Path:
    return root / "specs"


def feature_path(root: Path, slug: str) -> Path:
    return specs_root(root) / "features" / slug


def detect_launcher() -> str | None:
    for name in ("claude", "opencode"):
        if shutil.which(name):
            return name
    return None


def models_path(root: Path) -> Path:
    return specs_root(root) / "models.json"


def read_models_file(root: Path) -> dict:
    path = models_path(root)
    if not path.is_file():
        return {}
    try:
        data = json.loads(read(path))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"WARN: {path.relative_to(root)} is not valid JSON ({exc}).")
        return {}
    return data if isinstance(data, dict) else {}


def model_block(data: dict, launcher: str | None) -> dict[str, str]:
    """Tier → model for one launcher; a flat file acts as the default block."""
    launchers = data.get("launchers")
    if isinstance(launchers, dict):
        block = launchers.get(launcher) if launcher else None
        if not isinstance(block, dict):
            block = launchers.get("default") or {}
    elif "models" in data or any(tier in data for tier in MODEL_TIERS):
        block = data.get("models", data)
    else:
        block = {}
    if not isinstance(block, dict):
        return {}
    return {
        tier: value.strip()
        for tier, value in block.items()
        if tier in MODEL_TIERS and isinstance(value, str) and value.strip()
    }


def load_models(root: Path, launcher: str | None = None) -> dict[str, str]:
    """Tier → model for the launcher, falling back to the default block."""
    return model_block(read_models_file(root), launcher)


def write_models(root: Path, mapping: dict[str, str], launcher: str | None) -> int:
    path = models_path(root)
    data = read_models_file(root)
    if not isinstance(data.get("launchers"), dict):
        flat = model_block(data, None)
        data = {"launchers": {}}
        if flat:
            data["launchers"]["default"] = flat
    launchers = data["launchers"]
    key = launcher or "default"
    block = launchers.get(key)
    merged = dict(block) if isinstance(block, dict) else {}
    merged.update(mapping)
    launchers[key] = {tier: merged[tier] for tier in MODEL_TIERS if merged.get(tier)}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {path.relative_to(root)} ({key})")
    return 0


def models_command(
    root: Path, action: str | None, overrides: dict[str, str], launcher: str | None
) -> int:
    path = models_path(root)
    data = read_models_file(root)
    target = launcher or detect_launcher()

    if action in ("init", "set") or (overrides and action is None):
        current = model_block(data, target)
        if action == "init" and not current and (target or "claude") == "claude":
            current = dict(DEFAULT_CLAUDE_MODELS)
        current.update(overrides)
        if not current:
            print(
                "ERROR: no model to record. Pass --launcher and "
                "--plan/--implement/--validate/--review/--integrate."
            )
            return 1
        return write_models(root, current, target)

    if action not in (None, "show"):
        print("ERROR: models takes 'init', 'set' or nothing to show the mapping.")
        return 1

    blocks = data.get("launchers")
    if isinstance(blocks, dict) and blocks:
        for name, block in blocks.items():
            if not isinstance(block, dict):
                continue
            print(f"[{name}]")
            for tier, intent in MODEL_TIERS.items():
                print(f"  {tier:<10} {intent:<13} {block.get(tier, '(launcher default)')}")
        return 0

    current = model_block(data, None)
    if not current:
        print(f"No {path.relative_to(root)}. Run `specs.py models init`.")
        return 1
    for tier, intent in MODEL_TIERS.items():
        print(f"{tier:<10} {intent:<13} {current.get(tier, '(launcher default)')}")
    return 0


def plan_facts(text: str) -> dict:
    risk = RISK_RE.search(text)
    status = STATUS_RE.search(text)
    gates = {}
    for name, command in GATE_ROW_RE.findall(text):
        gates.setdefault(name, command.strip())
    tasks = []
    for block in re.split(r"^###\s+", text, flags=re.MULTILINE)[1:]:
        head = TASK_HEAD_RE.match("### " + block.splitlines()[0]) if block.splitlines() else None
        if not head:
            continue
        task_status = STATUS_RE.search(block)
        tasks.append(
            {
                "id": head.group(1),
                "title": head.group(2).strip(),
                "status": task_status.group(1).strip() if task_status else "?",
            }
        )
    return {
        "risk": risk.group(1).strip() if risk else "not set",
        "status": status.group(1).strip() if status else "not set",
        "acs": AC_RE.findall(section(text, "Acceptance Criteria") or text),
        "gates": gates,
        "tasks": tasks,
    }


def briefs(feature: Path) -> list[Path]:
    directory = feature / "sessions"
    if not directory.is_dir():
        return []
    return sorted(p for p in directory.glob("*.md") if not p.name.endswith(".report.md"))


def report_for(brief: Path) -> Path:
    return brief.with_name(brief.stem + ".report.md")


def session_number(feature: Path) -> int:
    return len(briefs(feature)) + 1


SHELL_SPLIT_RE = re.compile(r"&&|\|\||[;|]")
ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
SKIP_BINS = {"cd", "echo", "export", "set", "source", "true", "false", "[", "test"}
GIT_RULES = (
    "Bash(git add:*)",
    "Bash(git commit:*)",
    "Bash(git status:*)",
    "Bash(git diff:*)",
    "Bash(git log:*)",
    "Bash(git show:*)",
    "Bash(git stash:*)",
    "Bash(git switch:*)",
    "Bash(git checkout:*)",
    "Bash(git worktree:*)",
)


def gate_binaries(gates: dict) -> list[str]:
    found: list[str] = []
    for command in gates.values():
        for part in SHELL_SPLIT_RE.split(command):
            tokens = part.strip().split()
            while tokens and ENV_ASSIGN_RE.match(tokens[0]):
                tokens.pop(0)
            if not tokens:
                continue
            binary = tokens[0]
            if binary in SKIP_BINS or binary.startswith("<") or binary in found:
                continue
            found.append(binary)
    return found


def allowed_tools(gates: dict) -> str:
    rules = ["Read", "Edit", "Write", "Bash(python3:*)", "Bash(python:*)", *GIT_RULES]
    rules.extend(f"Bash({binary}:*)" for binary in gate_binaries(gates))
    return ",".join(dict.fromkeys(rules))


def validate(root: Path) -> int:
    specs = specs_root(root)
    errors: list[str] = []
    warnings: list[str] = []

    if not specs.is_dir():
        print("ERROR: specs/ not found. Run init first.")
        return 1

    for name in ("PRD.md", "ARCHITECTURE.md", "STATE.md"):
        path = specs / name
        if not path.is_file():
            errors.append(f"missing {path.relative_to(root)}")
        elif not read(path).strip():
            errors.append(f"empty {path.relative_to(root)}")

    for name in ("features", "ADRs"):
        if not (specs / name).is_dir():
            errors.append(f"missing directory specs/{name}/")

    if not models_path(root).is_file():
        warnings.append(
            "specs/models.json missing: phases fall back to the launcher default "
            "(run `specs.py models init`)"
        )
    else:
        data = read_models_file(root)
        blocks = data.get("launchers")
        if isinstance(blocks, dict) and blocks:
            for name, block in blocks.items():
                mapped = model_block(data, name)
                missing = [tier for tier in MODEL_TIERS if not mapped.get(tier)]
                if missing:
                    warnings.append(
                        f"specs/models.json [{name}]: no model for {', '.join(missing)}"
                    )
        else:
            mapped = model_block(data, None)
            missing = [tier for tier in MODEL_TIERS if not mapped.get(tier)]
            if missing:
                warnings.append(f"specs/models.json: no model for {', '.join(missing)}")

    # Project documents: structure and placeholders.
    doc_sections = {
        "PRD.md": PRD_SECTIONS,
        "ARCHITECTURE.md": ARCH_SECTIONS,
        "STATE.md": STATE_SECTIONS,
    }
    for name, required in doc_sections.items():
        path = specs / name
        if not path.is_file():
            continue
        text = read(path)
        for heading in required:
            if not has_section(text, heading):
                target = errors if name == "STATE.md" else warnings
                target.append(f"{path.relative_to(root)}: missing '## {heading}'")
        for placeholder in placeholders(text):
            errors.append(f"{path.relative_to(root)}: template placeholder {placeholder!r} left")

    # STATE.md: current and next feature must be resolvable.
    state_path = specs / "STATE.md"
    completed_slugs: set[str] = set()
    if state_path.is_file():
        text = read(state_path)
        completed = section(text, "Completed")
        completed_slugs = set(FEATURE_LINK_RE.findall(completed))
        for slug in completed_slugs:
            if not (specs / "features" / slug).is_dir():
                warnings.append(f"STATE.md: completed feature '{slug}' has no specs/features/{slug}/")
        current = section(text, "Current")
        for slug in FEATURE_LINK_RE.findall(current):
            if not (specs / "features" / slug).is_dir():
                warnings.append(f"STATE.md: current feature '{slug}' has no specs/features/{slug}/")

    # Features.
    features_dir = specs / "features"
    feature_dirs = sorted(p for p in features_dir.iterdir() if p.is_dir()) if features_dir.is_dir() else []
    for feature in feature_dirs:
        slug = feature.name
        plan_path = feature / "plan.md"
        validation_path = feature / "validation.md"

        if not plan_path.is_file():
            errors.append(f"features/{slug}: missing plan.md")
        else:
            plan = read(plan_path)
            for heading in PLAN_SECTIONS:
                if not has_section(plan, heading):
                    errors.append(f"features/{slug}/plan.md: missing '## {heading}'")
            if not STATUS_RE.search(plan):
                errors.append(f"features/{slug}/plan.md: missing '**Status**:'")
            if not RISK_RE.search(plan):
                errors.append(f"features/{slug}/plan.md: missing '**Risk**:'")
            acs = AC_RE.findall(plan)
            if not acs:
                errors.append(f"features/{slug}/plan.md: no acceptance criteria (F-01, F-02, ...)")
            for placeholder in placeholders(plan):
                errors.append(f"features/{slug}/plan.md: template placeholder {placeholder!r} left")

        # Phase sessions: a brief without a report means the phase did not finish.
        sessions_dir = feature / "sessions"
        if sessions_dir.is_dir():
            for brief in briefs(feature):
                if not report_for(brief).is_file():
                    warnings.append(
                        f"features/{slug}/sessions/{brief.name}: no report yet (phase unfinished)"
                    )

        if not validation_path.is_file():
            if slug in completed_slugs:
                errors.append(f"features/{slug}: completed but validation.md is missing")
            else:
                warnings.append(f"features/{slug}: validation.md not written yet")
            continue

        validation = read(validation_path)
        verdict_match = VERDICT_RE.search(validation)
        if not verdict_match:
            errors.append(f"features/{slug}/validation.md: missing '**Verdict**: PASS|FAIL'")
        for heading in VALIDATION_SECTIONS:
            if not has_section(validation, heading):
                errors.append(f"features/{slug}/validation.md: missing '## {heading}'")
        for placeholder in placeholders(validation):
            errors.append(f"features/{slug}/validation.md: template placeholder {placeholder!r} left")
        if verdict_match and verdict_match.group(1) == "FAIL":
            if slug in completed_slugs:
                errors.append(f"features/{slug}: listed as completed but verdict is FAIL")
            else:
                warnings.append(f"features/{slug}: verdict FAIL (fix loop pending)")

    # ADRs.
    adr_dir = specs / "ADRs"
    seen_numbers: dict[str, str] = {}
    adr_count = 0
    if adr_dir.is_dir():
        for adr in sorted(adr_dir.glob("*.md")):
            if adr.name.startswith("."):
                continue
            match = ADR_RE.match(adr.name)
            if not match:
                errors.append(f"ADRs/{adr.name}: expected ADR-NNN-kebab-title.md")
                continue
            adr_count += 1
            number = match.group(1)
            if number in seen_numbers:
                errors.append(f"ADRs/{adr.name}: duplicate number {number} (also {seen_numbers[number]})")
            seen_numbers[number] = adr.name
            text = read(adr)
            if not STATUS_RE.search(text):
                errors.append(f"ADRs/{adr.name}: missing '**Status**:'")
            for heading in ADR_SECTIONS:
                if not has_section(text, heading):
                    errors.append(f"ADRs/{adr.name}: missing '## {heading}'")
            for placeholder in placeholders(text):
                errors.append(f"ADRs/{adr.name}: template placeholder {placeholder!r} left")

    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print(f"\nFAIL: {len(errors)} error(s), {len(warnings)} warning(s).")
        return 1

    print(f"OK: {len(feature_dirs)} feature(s), {adr_count} ADR(s), {len(warnings)} warning(s).")
    return 0


def new_feature(root: Path, name: str) -> int:
    slug = slugify(name)
    if not slug:
        print("ERROR: feature name must contain letters or digits.")
        return 1
    specs = specs_root(root)
    if not (specs / "STATE.md").is_file():
        print("ERROR: specs/STATE.md not found. Run init first.")
        return 1
    dest = specs / "features" / slug
    if dest.exists():
        print(f"ERROR: {dest.relative_to(root)} already exists.")
        return 1
    dest.mkdir(parents=True)
    title = " ".join(word.capitalize() for word in slug.split("-"))
    plan = render(TEMPLATES / "plan.md", FEATURE=title, SLUG=slug, DATE=date.today().isoformat())
    (dest / "plan.md").write_text(plan, encoding="utf-8")
    print(f"Created {dest.relative_to(root)}/plan.md")
    print("Next: python3 <skill-dir>/scripts/specs.py session <slug> plan, then launch the brief in a fresh session.")
    return 0


def create_session(
    root: Path,
    slug: str,
    phase: str,
    task: str | None = None,
    round_no: int | None = None,
    risk: str | None = None,
    diff: str | None = None,
    request: str | None = None,
    force: bool = False,
    launcher: str | None = None,
) -> int:
    if phase not in SESSION_PHASES:
        print(f"ERROR: phase must be one of {', '.join(SESSION_PHASES)}.")
        return 1
    feature = feature_path(root, slug)
    plan_path = feature / "plan.md"
    if not plan_path.is_file():
        print(f"ERROR: {plan_path.relative_to(root)} not found. Plan the feature first.")
        return 1

    text = read(plan_path)
    facts = plan_facts(text)
    if risk:
        facts["risk"] = risk
    if phase in ("implement", "validate", "review") and "draft" in facts["status"].lower():
        print("WARN: plan status is Draft. Get approval before implementing or validating.")

    seq = round_no or session_number(feature)
    name = f"{seq:02d}-{phase}" + (f"-{task.upper()}" if task else "")
    sessions_dir = feature / "sessions"
    sessions_dir.mkdir(parents=True, exist_ok=True)
    brief_path = sessions_dir / f"{name}.md"
    report_path = report_for(brief_path)
    if brief_path.exists() and not force:
        print(f"ERROR: {brief_path.relative_to(root)} exists. Use --round or --force.")
        return 1
    if report_path.exists():
        print(
            f"WARN: {report_path.relative_to(root)} already exists. "
            "Move it aside if it is not the result of this session."
        )

    task_line = ", ".join(f"{t['id']} {t['status']}" for t in facts["tasks"]) or "none yet"
    ac_list = ", ".join(facts["acs"]) or "none yet"
    quick = facts["gates"].get("quick", "not declared")
    full = facts["gates"].get("full", "not declared")
    diff_range = diff or "<base>..HEAD"
    slug_path = f"specs/features/{slug}"
    report_rel = report_path.relative_to(root)

    launcher = launcher or detect_launcher()
    model = load_models(root, launcher).get(phase, "")
    tier = MODEL_TIERS[phase]
    where = f"{tier} tier, {launcher}" if launcher else f"{tier} tier"
    model_label = f"{model} ({where})" if model else f"launcher default ({where})"

    if phase == "plan":
        role = "planner — decide what to build; you will not implement or validate"
        title = "Plan"
        reads = f"""1. `specs/PRD.md` — only the capability this feature serves.
2. `specs/ARCHITECTURE.md` — only the headings for the affected area.
3. `specs/STATE.md` — Current, Next, Backlog, Handoff.
4. `specs/ADRs/*.md` — active decisions.
5. The repository area this feature touches — enough to cite real paths."""
        steps = f"""Request (verbatim): {request or "not provided — use the plan's Problem statement and STATE.md → Next."}

1. Restate the problem and the In/Out of scope in `plan.md`.
2. Set `**Risk**` to {facts['risk']} and record the triggering factors in one line.
3. Write observable ACs `F-01`, `F-02`…, each with a test origin and the exact assertion a validator will search for.
4. Write atomic tasks with `Covers`, `Touches`, `Tests`, `Done when`, `Gate`, `Status`.
5. Fill Design, Decisions, Test Plan and Verification Commands with real paths and commands.
6. Propose an ADR for every hard-to-reverse decision.
7. Run `python3 <skill-dir>/scripts/specs.py validate` and fix every ERROR."""
        dont = """Do not write code, tests, `STATE.md`, `validation.md` or another feature's files.
Do not invent paths, APIs or commands. Do not read any implementation or validation history."""
        done_when = """`plan.md` is complete and consistent, `specs.py validate` exits 0, and the report exists."""
        report_fields = f"""Phase: plan | Feature: {slug} | Session: {seq:02d} | Status: ready | blocked
ACs: <n> | Tasks: <n> | Waves: <n>
Gates: quick=<command> · full=<command>
Risk: {facts['risk']} | ADR: <ADR-NNN proposed | none>
Artifacts: {slug_path}/plan.md
Open questions: none | <one line>"""
    elif phase == "implement":
        role = "implementer — build only the assigned tasks, tests first"
        title = "Implement"
        focus = f"\n\n**Focus: only {task.upper()}.** Do not touch other tasks." if task else ""
        reads = f"""1. `{slug_path}/plan.md` — ACs, design, the assigned tasks, gates.
2. `specs/ADRs/*.md` — active decisions.
3. The files listed in each task's `Touches`, plus their direct tests.{focus}"""
        steps = """1. Read the task's ACs and tests.
2. Write or extend the test first when the project does so; otherwise add it with the change.
3. Implement the smallest change that satisfies the ACs.
4. Run the task's quick gate. Fix until green.
5. Re-read your diff: scope, no debug leftovers, no secrets, no disabled tests.
6. Commit with a conventional message that names the behavior."""
        dont = """Do not edit `plan.md`, `STATE.md`, ADRs or `validation.md`.
Do not push, deploy, add unrequested dependencies, or weaken a test to get green.
Do not expand scope: a new idea goes in the report, not in the diff."""
        done_when = """Every assigned task is `[x]` with a commit SHA, the quick gate is green, and the report exists."""
        report_fields = f"""Phase: implement | Feature: {slug} | Session: {seq:02d} | Status: done | blocked
Tasks: <T1–Tn done (n/n)> | Assigned: {task.upper() if task else "all pending"}
Gate: quick <n> passed, <n> failed @ <sha>
Commits: <sha, sha | none>
Artifacts: <paths>
Deviations: none | <what and why>
Next: validation session"""
    elif phase == "validate":
        role = "validator — you did not write this code; judge it and do not fix it"
        title = "Validate"
        reads = f"""1. `{slug_path}/plan.md` — ACs, design, test strategy, gates.
2. The diff `{diff_range}` and the tests in scope.
3. `specs/ADRs/*.md` — conformance check."""
        steps = f"""1. Completion check — every task `[x]` or dropped with a reason; no open amendment.
2. Run the full gate at HEAD: `{full}`. Record passed/failed/skipped and the test count.
3. AC evidence — for each AC, cite `file:line` and the assertion. No citation = not covered.
4. Mutations — inject the tier's mutations in a scratch copy and record killed/survived.
5. Change review — scope, patterns, secrets, debug leftovers, disabled tests, overengineering.
6. ADR check — flag any hard-to-reverse decision the diff introduces.
7. Verdict — write `{slug_path}/validation.md` with PASS or FAIL and ranked gaps."""
        dont = """Do not read the implementer's report, notes or the chat history.
Do not fix code or tests. Do not weaken a test. Write only `validation.md`.
Mutate only in a scratch copy; the real tree must end unchanged except `validation.md`."""
        done_when = """`validation.md` is written with evidence for every AC, `specs.py validate` exits 0, and the report exists."""
        report_fields = f"""Phase: validate | Feature: {slug} | Session: {seq:02d} | Status: pass | fail
ACs: <n>/<n> with evidence
Gate: full <n> passed, <n> failed @ <sha>
Mutations: <n> injected, <n> killed
Artifacts: {slug_path}/validation.md
Gaps: none | <ranked, one line>
Next: record | fix round"""
    elif phase == "integrate":
        role = "integrator — merge finished tasks; do not add behavior"
        title = "Integrate"
        reads = f"""1. `{slug_path}/plan.md` — waves, `Touches`, gates.
2. The task reports in `{slug_path}/sessions/`.
3. The wave branches and worktrees."""
        steps = """1. Merge or cherry-pick in task-ID order.
2. Resolve only trivial conflicts; anything semantic stops the integration.
3. Run the full gate on the integrated tree.
4. Mark tasks done with the integrated SHAs and remove the worktrees."""
        dont = """Do not add behavior, rewrite history, push or deploy.
Do not merge a task whose report is missing or blocked."""
        done_when = """The integrated tree passes the full gate and the report exists."""
        report_fields = f"""Phase: integrate | Feature: {slug} | Session: {seq:02d} | Status: done | blocked
Merged: <T1, T2 | none>
Gate: full <n> passed, <n> failed @ <sha>
Commits: <sha, sha | none>
Conflicts: none | <what and how resolved>
Next: validation session"""
    else:
        role = "adversarial reviewer — find where the plan can fail; do not fix"
        title = "Review"
        reads = f"""1. `{slug_path}/plan.md` — invariants, failure modes, rollback.
2. The full diff `{diff_range}`.
3. The tests and the active ADRs."""
        steps = """1. Try to break every invariant with a concrete scenario.
2. Check timeout, duplicate, partial-success and crash-mid-way paths.
3. Check the rollback story against the actual change.
4. Rank findings by severity with evidence."""
        dont = """Do not fix code, tests or the plan. Do not write any file except the report."""
        done_when = """Every invariant has a verdict, findings are ranked, and the report exists."""
        report_fields = f"""Phase: review | Feature: {slug} | Session: {seq:02d} | Status: done | blocked
Invariants: <n> checked, <n> at risk
Findings: none | <ranked, one line each>
Artifacts: {report_rel}
Next: fix round | record"""

    content = render(
        TEMPLATES / "session-brief.md",
        PHASE_TITLE=title,
        ROLE=role,
        FEATURE=slug.replace("-", " ").title(),
        SLUG=slug,
        ROOT=str(root),
        SEQ=f"{seq:02d}",
        MODEL=model_label,
        REPORT=str(report_rel),
        READS=reads,
        STEPS=steps,
        DONT=dont,
        RISK=facts["risk"],
        PLAN_STATUS=facts["status"],
        AC_COUNT=str(len(facts["acs"])),
        AC_LIST=ac_list,
        TASKS=task_line,
        QUICK=quick,
        FULL=full,
        DONE=done_when,
        REPORT_FIELDS=report_fields,
        DATE=date.today().isoformat(),
    )
    brief_path.write_text(content, encoding="utf-8")

    print(f"Created {brief_path.relative_to(root)} (session {seq:02d})")
    print(f"Report expected: {report_rel}")
    print(f"Model: {model_label}")
    if not model:
        name = launcher or "default"
        print(
            f"WARN: specs/models.json has no '{phase}' model for [{name}]; "
            "the launcher default applies. Run `specs.py models init` to pin the tiers."
        )
    mode = "acceptEdits"
    allowed = allowed_tools(facts["gates"])
    model_flag = f"--model {model} " if model else ""
    if launcher == "claude":
        print("\nLaunch (Claude Code, fresh session):")
        print(
            f'claude -p "$(cat {brief_path.relative_to(root)})" --add-dir . '
            f'{model_flag}--permission-mode {mode} --allowedTools "{allowed}" '
            f"--output-format text > {report_rel}"
        )
    elif launcher == "opencode":
        print("\nLaunch (OpenCode, fresh session):")
        print(f'opencode run "$(cat {brief_path.relative_to(root)})" {model_flag}> {report_rel}')
    else:
        print("\nNo CLI detected. Open a new session in the project and execute the brief.")
    print("Announce the launch in one line; read only the report when it finishes.")
    return 0


def digest(root: Path, slug: str | None = None) -> int:
    specs = specs_root(root)
    state_path = specs / "STATE.md"
    if not state_path.is_file():
        print("ERROR: specs/STATE.md not found. Run init first.")
        return 1
    text = read(state_path)

    if not slug:
        current = section(text, "Current")
        found = FEATURE_LINK_RE.findall(current)
        if found:
            slug = found[0]
        else:
            heading = re.search(r"^###\s+([a-z0-9][a-z0-9-]*)\s*$", current, re.MULTILINE)
            slug = heading.group(1) if heading else None

    print("# Digest" + (f" — {slug}" if slug else ""))
    for name in ("Snapshot", "Current"):
        body = section(text, name).strip()
        if body:
            print(f"\n## {name}\n{body}")

    if not slug:
        print("\nNo current feature. Set STATE.md → Current or pass a slug.")
        return 0

    feature = feature_path(root, slug)
    plan_path = feature / "plan.md"
    if not plan_path.is_file():
        print(f"\nNo plan at {plan_path.relative_to(root)}.")
        return 0

    facts = plan_facts(read(plan_path))
    done = [t for t in facts["tasks"] if t["status"].startswith("[x]")]
    pending = [t["id"] for t in facts["tasks"] if not t["status"].startswith("[x]")]
    print(
        f"\n## Plan\nStatus: {facts['status']} · Risk: {facts['risk']} · "
        f"ACs: {len(facts['acs'])} ({', '.join(facts['acs']) or 'none'})"
    )
    print(f"Tasks: {len(done)}/{len(facts['tasks'])} done · pending: {', '.join(pending) or 'none'}")
    print(
        f"Gates: quick=`{facts['gates'].get('quick', 'not declared')}` · "
        f"full=`{facts['gates'].get('full', 'not declared')}`"
    )

    sessions_dir = feature / "sessions"
    reports = sorted(sessions_dir.glob("*.report.md")) if sessions_dir.is_dir() else []
    if not reports:
        print("\nNo session reports yet.")
        return 0
    for report in reports:
        print(f"\n## Report {report.name}\n{read(report).strip()}")
    return 0


def new_adr(root: Path, title: str) -> int:
    specs = specs_root(root)
    if not (specs / "STATE.md").is_file():
        print("ERROR: specs/STATE.md not found. Run init first.")
        return 1
    adr_dir = specs / "ADRs"
    adr_dir.mkdir(parents=True, exist_ok=True)
    numbers = []
    for path in adr_dir.glob("ADR-*.md"):
        match = ADR_RE.match(path.name)
        if match:
            numbers.append(int(match.group(1)))
    number = max(numbers, default=0) + 1
    slug = slugify(title) or "decision"
    dest = adr_dir / f"ADR-{number:03d}-{slug}.md"
    if dest.exists():
        print(f"ERROR: {dest.relative_to(root)} already exists.")
        return 1
    text = render(
        TEMPLATES / "ADR.md",
        NUMBER=f"{number:03d}",
        TITLE=title.strip(),
        DATE=date.today().isoformat(),
    )
    dest.write_text(text, encoding="utf-8")
    print(f"Created {dest.relative_to(root)}")
    print("Next: fill Context, Decision and Consequences; set Status to accepted when approved.")
    return 0


def status(root: Path) -> int:
    specs = specs_root(root)
    state_path = specs / "STATE.md"
    if not state_path.is_file():
        print("No specs/STATE.md. Run init first.")
        return 1
    text = read(state_path)
    print(f"Specs: {specs.relative_to(root)}")
    for name in ("Snapshot", "Current", "Next"):
        body = section(text, name).strip()
        if body:
            print(f"\n[{name}]\n{body}")

    completed = section(text, "Completed")
    completed_slugs = set(FEATURE_LINK_RE.findall(completed))
    print(f"\nCompleted features: {len(completed_slugs)}")

    features_dir = specs / "features"
    feature_dirs = sorted(p for p in features_dir.iterdir() if p.is_dir()) if features_dir.is_dir() else []
    if feature_dirs:
        print("Feature folders:")
    for feature in feature_dirs:
        plan = "plan" if (feature / "plan.md").is_file() else "NO PLAN"
        validation = feature / "validation.md"
        if not validation.is_file():
            verdict = "unvalidated"
        else:
            match = VERDICT_RE.search(read(validation))
            verdict = match.group(1) if match else "invalid"
        print(f"  - {feature.name}: {plan}, {verdict}")
        sessions_dir = feature / "sessions"
        if sessions_dir.is_dir():
            brief_count = len(briefs(feature))
            reports = sorted(sessions_dir.glob("*.report.md"))
            latest = reports[-1].name if reports else "none"
            print(f"    sessions: {brief_count} brief(s), {len(reports)} report(s), latest {latest}")

    adr_dir = specs / "ADRs"
    adrs = sorted(adr_dir.glob("ADR-*.md")) if adr_dir.is_dir() else []
    proposed = []
    for adr in adrs:
        match = STATUS_RE.search(read(adr))
        if match and match.group(1).strip().lower().startswith("proposed"):
            proposed.append(adr.name)
    print(f"\nADRs: {len(adrs)}" + (f" ({len(proposed)} proposed)" if proposed else ""))
    for name in proposed:
        print(f"  - proposed: {name}")
    print("\nRun 'validate' for structural checks.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="specs.py", description=__doc__)
    parser.add_argument(
        "command",
        choices=("validate", "new-feature", "new-adr", "session", "digest", "models", "status"),
    )
    parser.add_argument("value", nargs="?", help="feature slug, phase or ADR title")
    parser.add_argument("value2", nargs="?", help="phase for 'session'")
    parser.add_argument("--task", help="single task ID for an implement brief, e.g. T3")
    parser.add_argument("--round", dest="round_no", type=int, help="session round number")
    parser.add_argument("--risk", help="risk level to embed in a plan brief")
    parser.add_argument("--diff", help="diff range for a validate/review brief")
    parser.add_argument("--request", help="verbatim feature request for a plan brief")
    parser.add_argument("--force", action="store_true", help="overwrite an existing brief")
    parser.add_argument(
        "--launcher",
        help="launch tool whose model mapping to use (claude, opencode, ...); default: detect",
    )
    parser.add_argument("--plan", help="model for the plan phase (specs.py models)")
    parser.add_argument("--implement", help="model for the implement phase (specs.py models)")
    parser.add_argument("--validate", help="model for the validate phase (specs.py models)")
    parser.add_argument("--review", help="model for the review phase (specs.py models)")
    parser.add_argument("--integrate", help="model for the integrate phase (specs.py models)")
    parser.add_argument("--root", default=".", help="project root (default: current directory)")
    args = parser.parse_args()
    root = Path(args.root).resolve()

    if args.command == "validate":
        return validate(root)
    if args.command == "new-feature":
        if not args.value:
            parser.error("new-feature requires a slug")
        return new_feature(root, args.value)
    if args.command == "session":
        if not args.value or not args.value2:
            parser.error("session requires <slug> <phase>")
        return create_session(
            root,
            args.value,
            args.value2,
            task=args.task,
            round_no=args.round_no,
            risk=args.risk,
            diff=args.diff,
            request=args.request,
            force=args.force,
            launcher=args.launcher,
        )
    if args.command == "digest":
        return digest(root, args.value)
    if args.command == "new-adr":
        if not args.value:
            parser.error("new-adr requires a title")
        return new_adr(root, args.value)
    if args.command == "models":
        overrides = {tier: getattr(args, tier) for tier in MODEL_TIERS if getattr(args, tier)}
        return models_command(root, args.value, overrides, args.launcher)
    return status(root)


if __name__ == "__main__":
    sys.exit(main())
