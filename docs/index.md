# Arcade Scheduling System — Documentation Index

> Started: 2026-12-21. **The ASS** (Arcade Scheduling System), successor of Queueing-System-v3 (which followed the Python `queueing-system-home-arcade-v2`; see [predecessor](./product/vision-and-scope.md#predecessor)). One installation per arcade; fresh start (no data migration).

This folder is the single source of truth for **what** we are building and **why** it changed since
v2. **How** the backend is written lives in the backend repository (`ass-orchestrator/docs/`). Code
that contradicts these documents is a bug in either the code or the document. Fix one of them in the
same change.

## Workspace layout

```
arcade-scheduling-system/          # workspace root: docker compose + product documentation
├── docs/                          # you are here: product, glossary, open questions, workspace ADRs
├── ass-orchestrator/              # backend repository (Java / Spring Boot, Maven multi-module, com.ass)
│   ├── AGENTS.md                  # backend rules entry point
│   └── docs/                      # Java contract, architecture, backend ADRs
├── ass-dashboard/                 # frontend repository (React / TypeScript / Vite)
│   └── AGENTS.md                  # frontend rules entry point
├── docker-compose.yml             # starts database + orchestrator + dashboard
├── .env.example                   # configuration template; copy to .env (never committed)
├── AGENTS.md                      # workspace-level rules for AI agents
└── CLAUDE.md                      # imports AGENTS.md
```

## Reading order

1. [Vision and scope](./product/vision-and-scope.md): why the ASS exists, its predecessor, goals, non-goals, changes from the previous versions
2. [Glossary](./glossary.md): **session** (the evening), **cycle** (a turn), **activity** (what you queue for). Read before naming anything
3. [Open questions](./open-questions.md): everything not decided yet. Check before implementing a feature
4. Feature specifications
   - [Queue](./product/queue.md)
   - [Gacha](./product/gacha.md)
   - [Achievements](./product/achievements.md)
   - [Dinner](./product/dinner.md)
   - [Accounts and authentication](./product/accounts-and-auth.md)
   - [Settings and administration](./product/settings-and-admin.md)
5. Backend (in `ass-orchestrator`)
   - [Backend rules entry point](../ass-orchestrator/AGENTS.md)
   - [Backend architecture](../ass-orchestrator/docs/architecture.md): modules, dependency rules, extraction path, deployment
   - [Java implementation and review contract](../ass-orchestrator/docs/java-contract.md): the coding rules (adapted from the reference project)
6. Frontend (in `ass-dashboard`)
   - [Frontend rules entry point](../ass-dashboard/AGENTS.md): stack, API types, branding and colour rules
7. [Architecture decision records](./decisions/README.md) (workspace and backend)

## Status labels used in these documents

| Label | Meaning |
|-------|---------|
| **DECIDED** | Guillaume stated it. Change only with a new decision. |
| **PROPOSED** | Recommended by the assistant, not yet confirmed. Listed in [open questions](./open-questions.md). |
| **ASSUMED** | Carried over from v2 because nothing said otherwise. Confirm before building on it. |
| **OPEN** | Explicitly undecided ("for later"). |
