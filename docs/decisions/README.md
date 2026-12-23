# Architecture Decision Records

Technical decisions that shape the codebase. Workspace-level ADRs live here. Backend ADRs live in
the backend repository, so that someone who clones only the backend still has them. Product decisions
(queue fairness, gacha creations, removing the idle game and trading, …) are recorded with an ID in the
feature documents under [`../product/`](../product/vision-and-scope.md).

| ADR | Title | Location | Status |
|-----|-------|----------|--------|
| [ADR-001](./ADR-001-separate-repositories.md) | Separate frontend and backend repositories; workspace root holds compose + product docs | workspace | Accepted |
| [ADR-002](../../ass-orchestrator/docs/decisions/ADR-002-modular-orchestrator.md) | One orchestrator made of extractable modules | backend | Accepted |
| [ADR-003](../../ass-orchestrator/docs/decisions/ADR-003-postgresql.md) | PostgreSQL as the database | backend | Accepted |
| [ADR-004](../../ass-orchestrator/docs/decisions/ADR-004-images-in-database.md) | Images stored in the database | backend | Accepted |
| [ADR-005](../../ass-orchestrator/docs/decisions/ADR-005-reference-conventions.md) | Java 21 / Spring Boot / Flyway, with the reference project conventions | backend | Accepted |
| [ADR-006](../../ass-orchestrator/docs/decisions/ADR-006-authentication.md) | Authentication: signed tokens in HttpOnly cookies, adapted for a LAN | backend | Accepted |
| [ADR-007](../../ass-orchestrator/docs/decisions/ADR-007-single-queue-lock.md) | One lock for all queue changes | backend | Accepted |
| [ADR-008](./ADR-008-dashboard-stack-and-theming.md) | Dashboard stack, polling the board, theming from the admin's branding | workspace | Accepted |

ADR numbers are global across both locations. Take the next free number.

## Template

```markdown
# ADR-NNN — Title

- Status: Proposed | Accepted | Superseded by ADR-XXX
- Date: YYYY-MM-DD

## Context
What forces are at play. Facts, labelled KNOWN / ASSUMED where it matters.

## Decision
What we do.

## Alternatives considered
Each with its pros and cons.

## Consequences
What becomes easier, what becomes harder, what we must watch.
```
