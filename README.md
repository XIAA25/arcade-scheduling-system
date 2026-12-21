# Arcade Scheduling System

A queueing system for home arcades: players join activity queues from their phones, and the system
decides fairly who plays next. Optional meta-games (an extendable gacha, achievements with prestige)
and a dinner poll are included. Version 3 of
[queueing-system-home-arcade-v2](https://github.com/XIAA25/queueing-system-home-arcade-v2).

This is the **stack repository**. It pins compatible backend and frontend commits as Git submodules,
holds the product documentation, and (soon) starts everything with Docker Compose.

## Repository layout

```text
arcade-scheduling-system/
├── ass-orchestrator/   Git submodule: backend (Java / Spring Boot)
├── ass-dashboard/      Git submodule: frontend
└── docs/               Product specs, glossary, open questions, decisions
```

A commit here records which backend and frontend commits are meant to run together.

## Getting the code

```bash
git clone --recurse-submodules https://github.com/XIAA25/arcade-scheduling-system.git
```

If you already cloned without submodules:

```bash
git submodule update --init --recursive
```

## Documentation

Start at [docs/index.md](docs/index.md).

## License

MIT, see [LICENSE](LICENSE).
