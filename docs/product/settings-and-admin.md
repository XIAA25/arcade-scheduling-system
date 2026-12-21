# Settings and Administration

> Recorded: 2026-12-21

## Decisions

### S-D1 — Existing settings stay (DECIDED)

### S-D2 — More admin-configurable settings, including UI customisation (DECIDED)

The system must be usable by other home arcade owners (goal G4). Admins get more settings, including
customising the UI and configuring content such as achievements. The exact list is decided during
implementation.

### S-D3 — Branding: name, main colour and logo (DECIDED 2026-12-21, implemented)

The admin brands the installation from the dashboard (Branding screen); every screen follows it, including the
login screen.

| Setting | Rule | Default |
|---------|------|---------|
| Name | 1-40 characters, trimmed. Shown in the header and as the browser tab title | Arcade Scheduling System |
| Main colour | `#rrggbb`. Every other shade is derived from it; text on it is black or white, whichever contrasts more | `#2563eb` (blue) |
| Logo | PNG, JPEG or WebP, at most 1 MB, type checked from the file's bytes. **No SVG** (an SVG can carry scripts). Shown in the header, on the login screen and as the tab icon | none |

- Anyone can read the branding (`GET /api/branding`): the login screen needs it before anyone is logged in.
- Only admins change it. A replaced or removed logo is deleted. Images are stored in the database (ADR-004).
- A second colour and dark/light themes may come later (DECIDED: later).
- How the dashboard applies it: [ADR-008](../decisions/ADR-008-dashboard-stack-and-theming.md).

## Inventory of v2 settings (all hard-coded in v2)

Source: v2 `app/config.py` and `app/gacha_config.py`. Each item needs a decision: **runtime admin
setting** (stored in the database, editable in the dashboard) or **deployment setting** (environment
variable in docker compose).

| v2 constant | Meaning | Proposed home |
|-------------|---------|---------------|
| `GAME_NAMES` | Activity list | **Implemented:** admin-managed activities (name, capacity, minimum cycle time, on/off). See [queue Q-D5](./queue.md#q-d5--activities-are-configured-by-the-admin-decided-2026-12-21-implemented) |
| `TURN_TIMEOUT_SECONDS` | Time to accept a turn | Admin setting. Implemented as configuration (`ass.queue.turn-offer-timeout`, 120 s) until settings exist |
| `CROSS_GAME_TURN_TIMEOUT_SECONDS` (v3 only) | Time to accept an offer while playing elsewhere | Admin setting. Implemented as configuration (`ass.queue.cross-activity-turn-offer-timeout`, 30 s) until settings exist |
| `COURTESY_COOLDOWN_SECONDS` | Rejoin cooldown | Admin setting. Implemented as configuration (`ass.queue.courtesy-cooldown`, 10 s) until settings exist |
| `GACHA_MINUTES_PER_PULL` | Pull earning rate | Admin setting (the earning model changes; see gacha) |
| `GACHA_RARITY_WEIGHTS` | Rarity drop weights | Admin setting |
| Scrap values / pull cost / non-scrappable rarities | Economy | Admin setting |
| `PRESENCE_ACTIVE_WINDOW_SECONDS` | "Active" window | Admin setting |
| `DINNER_VOTING_WINDOW_SECONDS`, `DINNER_ORDERING_WINDOW_SECONDS` | Dinner deadlines | Admin setting |
| `DINNER_OPTIONS`, `DINNER_RANK_FIELDS` | Restaurants | Admin setting |
| `APP_TIMEZONE` | Display timezone | Deployment setting (env) |
| `BASE_URL` / QR URL | Public URL for QR code | Deployment setting (env) |
| `DISCORD_BOT_TOKEN` | Discord bot secret | Deployment setting (env). **Never** stored in DB settings or committed |
| `SERVER_PORT` | Port | Deployment setting (env) |

## Already in Queueing-System-v3 (the real predecessor)

v3 already stores most of these settings in the database, editable by the admin (`turnTimeoutSeconds`,
`courtesyCooldownSeconds`, `gachaSecondsPerPull`, `presenceActiveWindowSeconds`, the dinner windows,
**`appName`**, `crossGameTurnTimeoutSeconds`, the shard configuration, restaurants, games). Its admin can
also **gift pulls and shards** to a player. These are assumed to stay.

## New in this version (DECIDED in principle, list OPEN)

- Currency display name ("home-arcade-dollars")
- Achievement definitions, prestige threshold, bonus and stack limit
- UI customisation: **implemented** for name, main colour and logo (S-D3); more later
- Gacha base set upload and character management
- **Per-player** preference: the order activities are listed in ([queue Q-D6](./queue.md#q-d6--each-player-chooses-the-order-of-activities-decided-2026-12-21-later))

## Open questions

- ~~Which UI elements are customisable?~~ Name, main colour and logo for now (S-D3).
- Do settings changes apply immediately to running queues (for example, a capacity change while
  players are playing)?
