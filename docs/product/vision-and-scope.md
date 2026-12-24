# Vision and Scope — the ASS

> The new system is called **the ASS** (Arcade Scheduling System). "v3" always means its predecessor, Queueing-System-v3.

> Recorded: 2026-12-21

## Why a new version

v2 (`queueing-system-home-arcade-v2`, Python/FastAPI + Jinja templates + Postgres) was used a lot
in real home arcade sessions. That is exactly why it needs replacing. **DECIDED** pains:

1. **Frontend and backend live in one repository.**
2. **Frontend and backend are one application.** Server-rendered templates, routes and business
   logic are intertwined. There is no separate backend API and frontend client.
3. **The code is not maintainable by its owner.** It was vibe coded. It works, but Guillaume cannot
   confidently explain or change it. Now that people depend on it, it needs to become code he owns.

## Predecessor

**Correction (2026-12-21): the real predecessor is
[Queueing-System-v3](https://github.com/XIAA25/Queueing-System-v3)** (TypeScript, NestJS + Prisma +
React; private repository). The first documents were based on the earlier Python version
(`queueing-system-home-arcade-v2`). v3 mirrors v2 almost everywhere, so in these documents **"v2"
statements remain valid unless listed below**. Check done on 2026-12-21:

| Area | Queueing-System-v3 | Effect here |
|------|--------------------|-------------|
| Queue | Same as v2, plus a **cross-game switch**: a player playing elsewhere is offered a free seat with a 30 s deadline, and accepting ends their current play | Taken over: [queue Q-D9](./queue.md#q-d9--switching-activity-while-playing-decided-2026-12-21-implemented) |
| Settings | Already stored in the database and admin-editable: turn timeout, cooldown, gacha seconds per pull, presence window, dinner windows, **app name**, cross-game timeout, shard configuration, restaurants, games | Same direction as goal G4; listed in [settings](./settings-and-admin.md) |
| Admin | Also **gift pulls** and **gift shards** to a user, a separate "stop ordering" for dinner, a stats reset | Gifts: implemented ([gacha G-D12](./gacha.md#g-d12--gifts-2026-12-23)). Dinner: [Di-D2](./dinner.md). The stats reset is left out ([open question P2](../open-questions.md#product)) |
| Games | Admin creates and **deletes** games | Superseded: activities are never deleted, only switched off (queue Q-D5) |
| Gacha | **9 rarity tiers**: v2's 8 plus a hidden **F** tier (weight 0.001); about **1,000 characters** defined in code | Superseded: the admin decides the rarities ([gacha G-D3](./gacha.md#g-d3--rarities-and-the-creation-chance)) |

## Goals

| # | Goal | Status |
|---|------|--------|
| G1 | Separate backend (`ass-orchestrator`) and frontend (`ass-dashboard`) repositories and runtimes | DECIDED |
| G2 | Backend in Java + Spring Boot, structured like the reference project: one deployable ("orchestrator") made of modules, any of which can later become its own microservice | DECIDED |
| G3 | Every line explainable by its owner: small increments, documented decisions, enforced conventions | DECIDED |
| G4 | Usable by **other people for their own home arcades**, not only Guillaume's: anything that was hard-coded for one arcade becomes admin-configurable | DECIDED |
| G5 | Favour socialising during a home arcade session over screen time | DECIDED (drives the idle-game removal) |
| G6 | Database schema managed by Flyway; database also stores images | DECIDED |
| G7 | One `docker compose up` at the workspace root starts dashboard, database and backend | DECIDED |

## Non-goals (for now)

- **Microservices.** The system is too small. Modules stay in the orchestrator until one has a
  concrete reason to leave (DECIDED).
- **Multi-tenant hosting** (one server serving many arcades). **DECIDED:** one installation per
  arcade. Each owner runs their own docker compose, so there is no tenant id anywhere in the schema.
- **Migrating data from the previous version.** **DECIDED:** the ASS starts with a fresh database.
- Choosing the frontend technology. This is not part of the first task.

## Previous versions → ASS change summary

| Area | v2 behaviour (v3: same unless stated in [predecessor](#predecessor)) | ASS behaviour | Why | Status |
|------|-------------|--------------|-----|--------|
| Queue order | FIFO; skipping keeps your spot only by repeatedly pressing skip | **Fairness queue**: players who played fewer **cycles** this session get priority | Someone who went to socialise should not wait a full extra round of the queue | DECIDED, implemented |
| Fairness metric | Play **time** | Number of **cycles** (turns) | Cycles are what players perceive as "a turn" | DECIDED |
| Activity capacity | One player per game. Multi-seat activities were faked as several "games" (`Stream Seat 1/2/3`) | An activity can have **several simultaneous players** | Real multi-seat games and activities | DECIDED |
| Admin queue tools | Kick, remove, bump up/down, set playing, add to queue | Kick (from queue or from playing), add to queue, set as playing, **set priority** | Manual reordering is replaced by the fairness rules plus an explicit priority override | DECIDED |
| Player swap | Players could swap with someone below them | **Removed** | Conflicts with the fairness ordering | DECIDED |
| Gacha pool | Fixed and hand-curated (images + `gacha_config.py`) | The admin adds a **first set** of items. Players add their own with **creations** | Curating ~800 characters alone takes too long. A pool built by the friend group is something they own | DECIDED, implemented |
| Gacha trading | Two-sided trade flow | **Removed** | Trading let some players grow their collection too fast | DECIDED |
| Scrapping | Scrap duplicates for shards, buy pulls | **Automatic**: a duplicate is sold at once for coins, and coins buy pulls. The amounts are admin settings | Nobody has to scrap by hand | DECIDED, implemented |
| Idle game (Crystal Mine) | Mini-game that earned pulls | **Removed** | Very popular, but it pulled people into their phones instead of socialising | DECIDED |
| Achievements | None | **Permanent** and **repeatable (per run)** achievements, plus **prestige** | Replaces the idle game. Pushes players to try other games, which spreads the queues | DECIDED, implemented |
| Dinner poll | Voting + ordering | Same flow, with its weak spots fixed ([Di-D2](./dinner.md)) | — | DECIDED, implemented |
| Registration | Username + password | Same, plus **one opt-in to the meta-game** (gacha and achievements together) at registration | Not everyone wants the meta-game | DECIDED |
| Admin identity | Username `admin` (case-insensitive) | Role-based admin | Needed for other installations | DECIDED, implemented |
| Settings | Python constants in `config.py` | Admin-managed settings stored in the database, including UI customisation | G4 | DECIDED, implemented |

## Kept from v2 (DECIDED 2026-12-21)

All confirmed ([open question P1](../open-questions.md#product)) and implemented, unless the line says otherwise:

- Turn acceptance with a timeout, skip, skip counter
- "One active activity at a time per player": a player busy on one activity is passed over in other queues but keeps their place
- Courtesy cooldown after finishing when nobody is waiting
- Global pause of all queues
- Optional Discord DM when your turn starts, and for dinner reminders
- Presence tracking ("active today"), used by the dinner poll
- Password reset with a code from the admin, ban/unban (no delete)
- Screens that follow each change: by polling every 2 seconds instead of v2's push
  ([AR5](../open-questions.md#architecture))
- QR code to join from a phone ([S-D6](./settings-and-admin.md#s-d6--join-by-qr-code-decided-2026-12-24-implemented))
