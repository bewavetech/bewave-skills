# ADRs — Architecture Decision Records

**Folder:** `specs/ADRs/`. Template: [ADR.md](../assets/templates/ADR.md). One decision per file.

An ADR records a decision that future features must follow or explicitly supersede. It is not a changelog and not a design document.

## When to write one

All three must hold:

1. **Hard to reverse.** Changing course later has a real cost.
2. **Surprising without context.** A future reader would ask "why this way?".
3. **A real trade-off.** There were genuine alternatives.

Typical triggers:

- architectural shape, module boundaries, ownership;
- technology with lock-in (database, queue, auth provider, framework);
- integration pattern (sync vs async, webhook vs polling, idempotency strategy);
- data model constraints (unique indexes, soft delete, tenancy);
- deliberate deviation from the obvious path;
- security or compliance boundary.

Feature-local choices (a helper's signature, a local naming choice) stay in the plan's Decisions table.

## Create

```bash
python3 <skill-dir>/scripts/specs.py new-adr "Unique constraint for coupon redemption"
```

Numbers are sequential and permanent: `ADR-001`, `ADR-002`, … Never renumber, never delete.

## Format

```markdown
# ADR-004 — Unique constraint for coupon redemption

- **Status**: accepted
- **Date**: 2026-11-26
- **Feature**: coupon-expiry
- **Deciders**: planner, user

## Context

Two checkout workers can redeem the same coupon concurrently. Application-level
checks race; only the database serializes reliably.

## Decision

Enforce per-order redemption with a unique constraint on `(coupon_id, order_id)`.

## Consequences

### Positive

- Correct under concurrency without a distributed lock.

### Negative / trade-offs

- Constraint violations surface as DB errors that the service must map to `COUPON_EXHAUSTED`.

## Alternatives considered

- Application-level `SELECT … FOR UPDATE` — rejected: holds a transaction open across the checkout flow.
- Redis counter — rejected: another source of truth to reconcile.

## References

- specs/features/coupon-expiry/plan.md
- src/coupons/validate.ts
```

## Lifecycle

| Status | Meaning |
| --- | --- |
| `proposed` | Written during planning; not yet binding |
| `accepted` | Binding for new work |
| `superseded by ADR-NNN` | Kept for history; the new ADR governs |

- A `proposed` ADR becomes `accepted` when the feature passes validation.
- To change a decision, write a new ADR and set the old one to `superseded by ADR-NNN`. Never edit the old reasoning.
- An active ADR is read at Plan and at Validate. Conform, or supersede explicitly. Silently ignoring it is a validation gap.

## Where decisions live

| Decision scope | Home |
| --- | --- |
| Project-level, hard to reverse | `specs/ADRs/ADR-NNN-*.md` |
| Feature-local, low cost to change | `plan.md → ## Decisions` |
| In-flight preference with no commitment | chat only, not written |
