# STATE

<!--
The single memory of the project. Section-scoped writes only.
Completed: append. Current / Next / Snapshot / Handoff: replace. Backlog: reorder.
Never rewrite the whole file. A new phase session reconstructs from this file plus
the feature artifacts; if it cannot, Handoff is incomplete.
-->

## Snapshot

- **Phase**: init | planning | implementing | validating | idle
- **Current feature**: none | <slug>
- **Branch**: <branch>
- **Session**: none | <NN>-<phase> — <tool> <id|manual> (running | done)
- **Updated**: {{DATE}}

## Current

<!-- At most one feature. Delete the body when idle. -->

### <slug>

- **Status**: planned | in-progress | blocked | validating
- **Plan**: `specs/features/<slug>/plan.md`
- **Validation**: — | `specs/features/<slug>/validation.md`
- **Next step**: <one sentence>
- **Blockers**: none | <description>

## Completed

<!-- One row per validated feature. Append only. -->

| Feature | Risk | Verdict | Validated | Plan | Validation |
| --- | --- | --- | --- | --- | --- |
| <slug> | LOW / MEDIUM / HIGH / CRITICAL | PASS | {{DATE}} | [plan](features/<slug>/plan.md) | [validation](features/<slug>/validation.md) |

## Next

<!-- Exactly one feature. -->

- **Feature**: <slug | none — propose a feature>
- **Why**: <value or dependency>
- **Scope**: <one or two lines>
- **Depends on**: <features or none>

## Backlog

| # | Feature | Value | Notes |
| --- | --- | --- | --- |
| 1 | <slug> | high / medium / low | <context> |

## Handoff

- **In progress**: none | `<file:line>` — <state>
- **Uncommitted**: none | <files>
- **Next session brief**: none | `specs/features/<slug>/sessions/<NN>-<phase>.md`
- **Sessions**: <tool> · per phase | manual | sub-agent · {{DATE}}
- **Open decisions**: none | ADR-NNN proposed
- **Blockers**: none | <description>
- **Updated**: {{DATE}}
