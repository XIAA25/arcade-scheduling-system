# Settings and Administration

> Recorded: 2026-12-21

## Decisions

### S-D1 — Existing settings stay (DECIDED)

### S-D2 — More admin-configurable settings, including UI customisation (DECIDED)

The system must be usable by other home arcade owners (goal G4). Admins get more settings, including
customising the UI and configuring content such as achievements and the gacha. Each setting is described with its
feature.

### S-D3 — Branding: name, two colours and logo (DECIDED 2026-12-21, implemented)

The admin brands the installation from the dashboard (Branding screen, with live previews in both themes); every
screen follows it, including the login screen.

| Setting | Rule | Default |
|---------|------|---------|
| Name | 1-40 characters, trimmed. Shown in the header and as the browser tab title | Arcade Scheduling System |
| Primary colour | `#rrggbb`. What players act on: main buttons, "your turn", their status | `#2563eb` (blue) |
| Secondary colour | `#rrggbb`. Information accents: catch-ups, the player's own row, links | `#5b4bff` (indigo) |
| Currency name | 1-30 characters, trimmed. Shown after an amount ("300 coins"); see [achievements A-D8](./achievements.md#a-d8--the-currency) | coins |
| Logo | PNG, JPEG or WebP, at most **5 MB** (it stays in the installation's own database and network), type checked from the file's bytes. **No SVG** (an SVG can carry scripts). Shown in the sidebar, on the login screen and as the tab icon | a pixel alien in the main colour |

- Shades and the text colour on each brand colour are derived (black or white, whichever contrasts more), so any
  colour stays readable.
- Anyone can read the branding (`GET /api/branding`): the login screen needs it before anyone is logged in.
- Only admins change it. A replaced or removed logo is deleted. Images are stored in the database (ADR-004).
- How the dashboard applies it: [ADR-008](../decisions/ADR-008-dashboard-stack-and-theming.md) and
  `ass-dashboard/DESIGN.md`.

### S-D4 — Each player picks their theme (DECIDED 2026-12-21, implemented)

Light, dark, or **the same as their device** (the default), on their Account page. Kept on their
device only (`localStorage`); the backend never knows it. The brand colours are the same in both themes.

### S-D5 — Queue settings are admin settings (DECIDED 2026-12-22, implemented)

The admin changes five values on the dashboard's **Settings** page. They are stored in the database (one
row, table `queue_settings`), which is their only source: the former configuration properties are gone.

| Setting | Default | Allowed | Used by |
|---------|---------|---------|---------|
| Time to accept a turn | 120 s | 30–600 s | [Q-D7](./queue.md#q-d7--queue-with-turn-offers-seats-and-cycles-decided-2026-12-21-implemented) |
| Time to accept while playing elsewhere | 30 s | 10–300 s, never longer than the time to accept a turn | [Q-D9](./queue.md#q-d9--switching-activity-while-playing-decided-2026-12-21-implemented) |
| Courtesy cooldown | 10 s | 0–300 s (0 switches it off) | [Q-D11](./queue.md#q-d11--courtesy-cooldown-decided-2026-12-21-implemented) |
| Maximum catch-up (K) | 1 cycle | 0–10 (0: nobody catches up) | [Q-D13](./queue.md) |
| Reward per cycle | 100 coins | 0–1,000,000 | [Gacha G-D7](./gacha.md#g-d7--coins-implemented); an activity can have its own amount |

- **A change applies from the next turn offer, cooldown or join.** An offer already made keeps its deadline and a
  running cooldown keeps its end: players never see a deadline they are watching move.
- A change takes the queue lock, so it lands between two queue actions, never during one. It is allowed while
  paused and without a running event: it changes no queue state.
- The board sends the settings to every player, so the "your turn" countdown and the fair-queue explanation use
  the real values.
- Endpoints (admin only): `GET` and `PUT /api/admin/settings/queue`.

### S-D6 — Join by QR code (DECIDED 2026-12-24, implemented)

"Join by QR code" on the Account page shows a code that opens the dashboard on a phone, with the address under it. It is
for everyone, so a player can show it to a friend, and large enough for a TV.

- **The address in it** is the setting "Address for phones", or without one the address the page itself is open on.
- **Never localhost:** on a phone, that is the phone itself. The page then shows a warning instead of a code, and the
  setting refuses it.
- The setting keeps only `http` or `https`, the host and the port; `http://` is added when it is missing. It is stored with
  the branding (`player_address`) but saved on its own: `PUT /api/admin/branding/player-address`.
- **The code is drawn in the browser** (library `uqr`), so it needs no internet.

### S-D7 — Backup (DECIDED 2026-12-24, implemented)

"Download a backup" under Settings gives the admin one file with the whole database, item images included.

- **PostgreSQL's own tool makes it** (`pg_dump`, installed in the backend's image), from one snapshot: a backup made during
  an event is consistent, and nobody has to wait for it. The server keeps no copy.
- **Restoring is a few commands on the PC, not a button** ([README](../../README.md#backup)): it replaces everything. It is all
  or nothing, and refuses to start while the backend runs.
- **The file is private:** it holds every account, with hashed passwords. Only admins can download it, and the page says so.
- **Not in it:** `.env`.
- An end-to-end test (`e2e/backup_e2e.py`) restores a backup and compares every table.
- Endpoint: `GET /api/admin/backup`.

### S-D8 — Feedback (DECIDED 2026-12-24, implemented)

"Give feedback", at the bottom of the sidebar and on the Account page, opens a new issue in this repository on GitHub, in
a new tab. Only a link, to keep it simple: writing an issue needs a GitHub account, and issues are public.

## Inventory of v2 settings (all hard-coded in v2)

Source: v2 `app/config.py` and `app/gacha_config.py`. Each became a **runtime admin
setting** (stored in the database, editable in the dashboard) or a **deployment setting** (environment
variable in docker compose), unless the table says otherwise.

| v2 constant | Meaning | Proposed home |
|-------------|---------|---------------|
| `GAME_NAMES` | Activity list | **Implemented:** admin-managed activities (name, capacity, minimum cycle time, on/off). See [queue Q-D5](./queue.md#q-d5--activities-are-configured-by-the-admin-decided-2026-12-21-implemented) |
| `TURN_TIMEOUT_SECONDS` | Time to accept a turn | **Implemented:** admin setting (S-D5) |
| `CROSS_GAME_TURN_TIMEOUT_SECONDS` (v3 only) | Time to accept an offer while playing elsewhere | **Implemented:** admin setting (S-D5) |
| `COURTESY_COOLDOWN_SECONDS` | Rejoin cooldown | **Implemented:** admin setting (S-D5) |
| `GACHA_MINUTES_PER_PULL` | Pull earning rate | Replaced by coins per cycle and the price of a pull ([gacha G-D7](./gacha.md#g-d7--coins-implemented)) |
| `GACHA_RARITY_WEIGHTS` | Rarity drop weights | Implemented, with the rarities themselves ([gacha G-D3](./gacha.md#g-d3--rarities-and-the-creation-chance)) |
| Scrap values / pull cost / non-scrappable rarities | Economy | **Implemented:** what a duplicate pays, per rarity, and the price of a pull ([gacha](./gacha.md)). Every rarity's duplicates are sold |
| `PRESENCE_ACTIVE_WINDOW_SECONDS` | "Active" window | **Fixed** at 30 minutes; only used for the dinner message ([Di-D3](./dinner.md)) |
| `DINNER_VOTING_WINDOW_SECONDS`, `DINNER_ORDERING_WINDOW_SECONDS` | Dinner deadlines | **Implemented:** admin settings ([Di-D4](./dinner.md)) |
| `DINNER_OPTIONS`, `DINNER_RANK_FIELDS` | Restaurants | **Implemented:** managed by the admin on the Dinner page ([Di-D4](./dinner.md)) |
| `APP_TIMEZONE` | Display timezone | Deployment setting (env) |
| `BASE_URL` / QR URL | Public URL for QR code | **Implemented:** admin setting (S-D6) |
| `DISCORD_BOT_TOKEN` | Discord bot secret | **Implemented:** Deployment setting (env). **Never** stored in DB settings or committed |
| `SERVER_PORT` | Port | Deployment setting (env) |

## Already in Queueing-System-v3 (the real predecessor)

v3 already stores most of these settings in the database, editable by the admin (`turnTimeoutSeconds`,
`courtesyCooldownSeconds`, `gachaSecondsPerPull`, `presenceActiveWindowSeconds`, the dinner windows,
**`appName`**, `crossGameTurnTimeoutSeconds`, the shard configuration, restaurants, games). Its admin can
also **gift pulls and shards** to a player: here coins, free pulls and creations
([gacha G-D12](./gacha.md#g-d12--gifts-2026-12-23)).

## New in this version

- Currency display name ("home-arcade-dollars"): **implemented** (S-D3)
- Achievement definitions, prestige threshold and reward: **implemented** ([achievements A-D4](./achievements.md#a-d4--prestige)). The prestige bonus and its limit are on the Gacha card: **implemented** ([gacha G-D10](./gacha.md#g-d10--prestige-bonus-implemented))
- UI customisation: **implemented** for name, two colours and logo (S-D3), and each player's theme (S-D4)
- Gacha items and rarities: **implemented** ([gacha](./gacha.md)). The price of a pull and the limit on waiting creations: **implemented**, on the Gacha card
- **Per-player** preference: the order activities are listed in: **implemented** ([queue Q-D6](./queue.md#q-d6--each-player-chooses-the-order-of-activities-decided-2026-12-21-implemented))

## Open questions

- ~~Which UI elements are customisable?~~ Name, two colours and logo (S-D3); the theme per player (S-D4).
- ~~Do settings changes apply immediately to running queues?~~ Queue settings apply from the next offer,
  cooldown or join (S-D5). A capacity change while players are playing waits for seats to free up (queue Q-D5).
