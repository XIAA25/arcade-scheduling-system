# ADR-001 — Separate frontend and backend repositories

- Status: Accepted
- Date: 2026-12-21

## Context

In v2, the frontend (Jinja templates, static JS/CSS) and the backend (FastAPI routes, services) live
in one repository and one process. Guillaume named both points as pains: one repository, and no
separation between frontend and backend.

## Decision

- `ass-orchestrator/` — backend repository. Java / Spring Boot, Maven multi-module. Exposes a REST
  API (plus a real-time channel; mechanism open). Owns its `Dockerfile`.
- `ass-dashboard/` — frontend repository. Talks to the backend only through its HTTP API.
- `arcade-scheduling-system/` (workspace root) — holds `docker-compose.yml`, which starts dashboard,
  database and orchestrator, plus this documentation.

## Alternatives considered

- **Monorepo with two separate apps.** Gives the runtime separation but not the repository
  separation that was asked for. Rejected.

## Consequences

- The API contract between the repositories must be explicit and versioned with care. A backend DTO
  change has to be checked against the dashboard's types in the same piece of work.
- **Documentation split (DECIDED 2026-12-21):** backend rules live **inside `ass-orchestrator`**
  (`AGENTS.md`, `docs/java-contract.md`, `docs/architecture.md`, `docs/decisions/` for backend ADRs),
  so someone who clones only the backend gets them. Product specs, glossary, open questions and
  workspace-level ADRs (like this one) stay at the workspace root `docs/`.
- Links between the two locations are relative paths that assume the workspace layout. They do not
  resolve when a repository is browsed alone on a git host.
- **Repository layout (DECIDED 2026-12-21)**, same pattern as an earlier stack repository Guillaume set up: three
  repositories. The workspace root `arcade-scheduling-system` is a **stack repository** (compose,
  product docs). It pins `ass-orchestrator` and `ass-dashboard` as **git submodules** with relative
  URLs (`../ass-orchestrator`, `../ass-dashboard`), so all three use the same host and credentials.
  A stack commit records the backend and frontend commits that are meant to run together. Clone
  with `--recurse-submodules`.
- **Hosting (DECIDED 2026-12-21):** public GitHub repositories under `XIAA25` (same as v2), MIT
  licence (same as v2). Anything committed is public: secrets only ever go in an uncommitted `.env`.
