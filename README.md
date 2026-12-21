# The ASS: Arcade Scheduling System

A queueing system for home arcades: players join activity queues from their phones, and the system
decides fairly who plays next. Optional meta-games (an extendable gacha, achievements with prestige)
and a dinner poll are included. Successor of Queueing-System-v3 (private repository), which followed
[queueing-system-home-arcade-v2](https://github.com/XIAA25/queueing-system-home-arcade-v2).

This is the **stack repository**. It pins compatible backend and frontend commits as Git submodules,
holds the product documentation, and starts everything with Docker Compose.

## Repository layout

```text
arcade-scheduling-system/
├── ass-orchestrator/   Git submodule: backend (Java / Spring Boot)
├── ass-dashboard/      Git submodule: frontend (React / TypeScript)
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

## Running it

Requires Docker with Docker Compose.

```bash
cp .env.example .env    # then fill in every value; .env is never committed
docker compose up --build
```

- **Dashboard:** http://localhost/ on this PC, and `http://<this PC's address>/` on phones on the same network
  (port `DASHBOARD_PORT` in `.env`, 80 by default). The admin brands it (name, colour, logo) on its Branding
  screen.
- API and Swagger UI: http://localhost:8080/swagger
- The first admin is created from `ADMIN_USERNAME` / `ADMIN_PASSWORD` in `.env`.
- Data lives in the `pgdata` Docker volume. `docker compose down -v` deletes it.

## End-to-end test

With the stack running (`docker compose up`), from the workspace root:

```bash
python e2e/queue_e2e.py
```

It drives the real backend over HTTP: a functional scenario of the queue, then a concurrent stress run
with invariant checks. It reads the admin credentials from `.env`. Standard library only, nothing to
install. It creates `e2e…` players and activities, and switches its activities off at the end. It
starts a fresh session (ending one that is running) and ends it when done.

### Deep end-to-end test

```bash
python e2e/deep_e2e.py
```

Goes through **every feature** in real time (no test clock), with 181 checks:
- authentication and cookie flags;
- activities;
- sessions;
- every queue action, seats and the activity switch;
- the fair queue: forgiven cycles, friends arriving together, admin priority;
- the board, branding and logo uploads (including the real size limits), and the dashboard's proxy and headers;
- cooldown, cross-activity expiry, cycles and pause;
- admin actions and switch-off;
- the session end and history;
- the 2-minute timeout across a backend restart;
- then the stress run above, database invariants and the backend log.

It keeps going after a failure and prints a summary. It takes about 6 minutes, ends any running session,
restarts the backend container once, and leaves the stack resumed with no session running.

### Dashboard end-to-end tests

```bash
cd ass-dashboard && npm install && npx playwright install chromium   # once
npm run e2e
```

Drive the dashboard in real browsers (Chromium) against the running stack:

- **foundation:** login, registration, admin-only screens, logout, staying logged in after the access cookie
  expires, and the branding (name, colour, contrast, preview, logo, tab icon, phone-sized login screen);
- **queue:** three players and the admin through an evening: joining, the "your turn" dialog, accepting, Done,
  skipping, the cooldown message, switching activity, fairness badges, pause, ending the evening.

They are safe on an installation in use: they put back the branding they found and switch their activities off,
and the queue test refuses to run while an evening is running.

## Documentation

Start at [docs/index.md](docs/index.md).

## License

MIT, see [LICENSE](LICENSE).
