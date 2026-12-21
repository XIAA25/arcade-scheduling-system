# Arcade Scheduling System — workspace

## Instruction priority

Follow explicit user instructions first, then the nearest AGENTS.md (a repository's own AGENTS.md
takes precedence inside that repository), then relevant skills and global defaults. Keep
non-conflicting rules and platform/tool constraints.

Home arcade queueing system, called **the ASS** (Arcade Scheduling System). Successor of Queueing-System-v3,
which itself followed the Python `queueing-system-home-arcade-v2`. One
installation per arcade.

- `ass-orchestrator/` — backend repository. **Its own [AGENTS.md](ass-orchestrator/AGENTS.md) holds
  the backend rules** (Java contract, architecture, technical decisions).
- `ass-dashboard/` — frontend repository. **Its own [AGENTS.md](ass-dashboard/AGENTS.md) holds the frontend
  rules** (stack, API types, branding and colour rules).
- `docs/` — product specs, glossary, open questions, workspace-level decisions. Start at
  [docs/index.md](docs/index.md).
- `docker-compose.yml` — starts the database, the orchestrator and the dashboard. Configuration comes
  from an uncommitted `.env`; `.env.example` is the template.

## Ownership first

This project exists because v2 was vibe coded and its owner could not maintain it. Every change must
be explainable line by line. Propose the approach before implementing non-trivial work. Work in small,
independently testable increments. Do not build on anything marked OPEN, PROPOSED or ASSUMED without
confirming it first.

## Required references by task

- Backend work (Java, SQL/Flyway, Maven, module boundaries): follow
  [ass-orchestrator/AGENTS.md](ass-orchestrator/AGENTS.md).
- Frontend work (React, TypeScript, styling, branding): follow [ass-dashboard/AGENTS.md](ass-dashboard/AGENTS.md).
- Before implementing a feature, read its spec in `docs/product/` and its rows in
  [open questions](docs/open-questions.md).
- Use the [glossary](docs/glossary.md) terms in code and docs. Add a new concept there before naming it.
- When a decision is made, record it in the owning spec or ADR, and mark the open question resolved.
- For documentation-only changes, check affected content, links and `git diff --check`.
