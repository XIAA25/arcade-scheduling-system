# The ASS: Arcade Scheduling System

A queueing system for home arcades: players join activity queues from their phones, and the system
decides fairly who plays next. Optional meta-games (a gacha that players add their own items to, achievements with prestige)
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
  (port `DASHBOARD_PORT` in `.env`, 80 by default). Fill that address in under Settings, and "Join by QR code" on the
  Account page shows a code phones can scan. The admin brands the dashboard (name, colour, logo) on its Branding
  screen.
- API and Swagger UI: http://localhost:8080/swagger
- The first admin is created from `ADMIN_USERNAME` / `ADMIN_PASSWORD` in `.env`.
- Optional: with a `DISCORD_BOT_TOKEN` in `.env`, players can get "it's your turn" as a Discord message.
- While making a gacha item, players can choose from pictures found on the web, by a SearXNG container. The names they type go
  to search engines; an empty `PICTURE_SEARCH_URL=` in `.env` switches that off.
- Data lives in the `pgdata` Docker volume. `docker compose down -v` deletes it: make a backup first.

## Backup

**Making one:** log in as the admin and choose "Download a backup" under Settings. It is one file with the whole database,
item images included, and can be made during an event. Two things to know:

- It holds every account, with hashed passwords: keep it private.
- `.env` is not in it. Keep a copy of that file too.

**Restoring one** replaces everything in the database with what was in it when the backup was made. From the workspace
root, with the stack running and your own file name in the first line:

```bash
docker compose cp arcade-backup-2026-12-24-1530.dump db:/tmp/backup.dump
docker compose stop orchestrator
docker compose exec db sh /restore-backup.sh /tmp/backup.dump
docker compose start orchestrator
```

- If the third line fails, for example on a damaged file, nothing has changed.
- Use the same version of the ASS as the backup was made with, or a newer one: it updates the database when it starts.
- Passwords are the ones from the backup, the admin's too.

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

Goes through the accounts, the activities and the queue in real time (no test clock), with almost 200 checks. The
achievements, the gacha and the dinner poll are covered by the dashboard's tests below.
- authentication and cookie flags, and which addresses need a login or an admin;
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

It keeps going after a failure and prints a summary. It takes about 5 minutes, ends any running session,
restarts the backend container once, and leaves the stack resumed with no session running.

### Backup and restore test

```bash
ALLOW_RESTORE=1 python e2e/backup_e2e.py
```

Downloads a backup, restores it with the commands above and compares every table. It also tries a damaged file, and
restoring while the backend runs. It **replaces the whole database**, so it only runs with `ALLOW_RESTORE=1`: set that, and
the variables under "Test stack", for a test stack only. It takes about half a minute.

### Test stack

End-to-end tests are best run on a throwaway stack next to the real one, with its own database and ports, so an
installation in use (its branding, its running event) is never touched:

```bash
docker compose -p ass-e2e -f docker-compose.yml -f e2e/compose.e2e.yml up --build -d   # dashboard :8081, backend :18080
E2E_BASE_URL=http://localhost:18080 E2E_DASHBOARD_URL=http://localhost:8081 \
  E2E_COMPOSE="-p ass-e2e -f docker-compose.yml -f e2e/compose.e2e.yml" python e2e/deep_e2e.py
docker compose -p ass-e2e -f docker-compose.yml -f e2e/compose.e2e.yml down -v         # remove it, data included
```

### Dashboard end-to-end tests

```bash
cd ass-dashboard && npm install && npx playwright install chromium   # once
BASE_URL=http://localhost:8081 npm run e2e                           # on the test stack
```

Drive the dashboard in real browsers (Chromium), with one test per area: accounts and branding, the queue with three
players and the admin, activities, achievements and prestige, the leaderboards, the gacha, and the dinner poll. Each can run
on its own; the full list is under "Commands" in the dashboard's [AGENTS.md](ass-dashboard/AGENTS.md).

On an installation in use they put back the settings they found and switch their activities off, and they refuse to end a
running event. The dinner test messages real players on Discord, so it refuses to run on http://localhost. Accounts they
make stay, so the test stack is the better place.

## Documentation

Start at [docs/index.md](docs/index.md).

## License

MIT, see [LICENSE](LICENSE).
