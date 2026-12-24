# Open Questions

> Started: 2026-12-21. When a question is answered, move the answer into the relevant spec or ADR,
> mark the row **Resolved** with a link, and keep the row so history stays traceable.

"Blocks" says what cannot start until the question is answered.

## Workspace

| # | Question | Blocks | Proposal | Status |
|---|----------|--------|----------|--------|
| W1 | Is the workspace root (`arcade-scheduling-system/`, compose + docs) its own git repository? | Version control of these docs | Yes: a small "workspace" repo | **Resolved 2026-12-21:** yes, as a stack repo with `ass-orchestrator` and `ass-dashboard` as submodules; all three public on GitHub (`XIAA25`), MIT licence ([ADR-001](./decisions/ADR-001-separate-repositories.md#consequences)) |
| W2 | Where do the backend rules live? | First backend commit | — | **Resolved 2026-12-21:** inside `ass-orchestrator` ([ADR-001](./decisions/ADR-001-separate-repositories.md#consequences)) |
| W3 | Migrate v2 data (users, gacha collections, stats) or start fresh? | Schema design | — | **Resolved 2026-12-21:** start fresh ([vision](./product/vision-and-scope.md#non-goals-for-now)) |

## Terminology

| # | Question | Blocks | Proposal | Status |
|---|----------|--------|----------|--------|
| T1 | Name for the evening vs a turn | All naming | — | **Resolved 2026-12-21:** **session** = the evening, **cycle** = a turn ([glossary](./glossary.md)) |
| T2 | Name for "what people queue for" | All naming | — | **Resolved 2026-12-21:** **activity** ("perhaps"; cheap to rename until code exists) |
| T3 | Is an achievement "cycle" the same as a turn? | Achievements | — | **Resolved 2026-12-21:** yes, by T1 |
| T4 | Code name for a session: `ArcadeSession` / `arcade_session` (plain `Session` collides with `org.hibernate.Session`, `HttpSession` and the login session) | Queue schema | As proposed | **Resolved 2026-12-21:** accepted |
| T5 | The real predecessor is called Queueing-System-**v3**, and these documents also call the new system "v3". Rename the new system (for example "v4") and turn the "v2" references into "v3"? | Clarity of every document | — | **Resolved 2026-12-21:** the new system is called **the ASS** (no v4). \"v3\" means the predecessor; \"v2\" references stay, since they cite Python v2 code |

## Architecture

| # | Question | Blocks | Proposal | Status |
|---|----------|--------|----------|--------|
| AR1 | Database: PostgreSQL (vs MS SQL Server) | Skeleton | PostgreSQL, see [ADR-003](../ass-orchestrator/docs/decisions/ADR-003-postgresql.md) | **Resolved 2026-12-21:** PostgreSQL |
| AR2 | Root Java package | Skeleton | — | **Resolved 2026-12-21:** `com.ass` |
| AR3 | Separate `asso-security` module, or security config in `asso-rest`? | Auth | `asso-security` | **Resolved 2026-12-21:** new module `asso-security` |
| AR4 | Authentication: login session in a cookie, or JWT (reference project: raw JWT in `Authorization`)? | Auth, real-time | Linked to AR5: SSE's `EventSource` cannot send headers, which favours an HttpOnly cookie | **Resolved 2026-12-21:** JWT in HttpOnly cookies, same origin, `SameSite=Lax`, `Secure` configurable ([accounts](./product/accounts-and-auth.md#au-d3--login-session-signed-token-in-an-httponly-cookie-adapted-for-a-lan-decided-2026-12-21)) |
| AR5 | Real-time push: SSE or WebSocket? | Queue UI | SSE (one-way is enough, v2 proved it) | **Resolved 2026-12-22:** neither. The dashboard keeps polling `GET /api/board` every 2 seconds: simpler, and no need for a push was found. If the delay or the load becomes a real problem at an event, SSE ([architecture](../ass-orchestrator/docs/architecture.md#real-time-updates-polling-decided-2026-12-22)) |
| AR6 | Facade naming `<Feature>Facade` / `<Feature>FacadeImpl` | First feature | As proposed | **Resolved 2026-12-21:** applied with `QueueFacade` / `QueueFacadeImpl` |
| AR7 | Which module owns the currency wallet (gacha, or core because gacha and achievements both change it)? | Gacha, achievements | — | **Resolved 2026-12-22:** core, as a list of transactions ([achievements A-D8](./product/achievements.md#a-d8--the-currency)) |
| AR8 | Frontend technology for `ass-dashboard` | Dashboard | Not part of this task | **Resolved 2026-12-21:** React + TypeScript + Vite + Tailwind + TanStack Query, as in the reference project ([ADR-008](./decisions/ADR-008-dashboard-stack-and-theming.md)) |
| AR9 | Multi-tenant (one server, many arcades) or one installation per arcade? | Everything (tenant id in every table or not) | One installation per arcade | **Resolved 2026-12-21:** one installation per arcade, no tenant id |

## Backend rules

| # | Question | Blocks | Proposal | Status |
|---|----------|--------|----------|--------|
| BR1 | Keep "no `UNIQUE` constraints" strictly, or allow an exception for identity invariants such as usernames? | Users schema | The assistant recommends allowing it for usernames: an application-only check is a race unless it is serialised. Rule kept as written until decided | **Resolved 2026-12-21:** `UNIQUE` allowed for identity invariants ([contract 15.3](../ass-orchestrator/docs/java-contract.md#153-guardrails-kept-from-the-reference-project)) |
| BR2 | Keep "migrations in a separate PR/branch" on a solo project? | Workflow | — | **Resolved 2026-12-21:** no, migrations ship with their code |
| BR3 | Java 21 (same as reference project) or 25? | Skeleton | 21 | **Resolved 2026-12-21:** 21 ([ADR-005](../ass-orchestrator/docs/decisions/ADR-005-reference-conventions.md)) |

## Product

| # | Question | Blocks | Status |
|---|----------|--------|--------|
| P1 | Confirm the v2 behaviours assumed to stay (listed in [vision](./product/vision-and-scope.md#kept-from-v2-decided-2026-12-21)): turn timeout, skip, one-activity-at-a-time, cooldown, pause, Discord, presence, password-reset flow, QR code | Several features | **Resolved 2026-12-21:** all kept. Implemented |
| P2 | v3's admin could reset the statistics. Does the ASS need that? | Nothing | **Resolved 2026-12-24:** no. Achievements and leaderboards are calculated from the recorded plays, so a reset would break them |

## Queue

| # | Question | Status |
|---|----------|--------|
| Q1 | Fairness scope: per activity or across all activities? | **Resolved 2026-12-21:** per activity ([queue Q-D13](./product/queue.md#q-d13--fair-queue-fewest-cycles-first-with-limited-catch-up-decided-2026-12-21-implemented)) |
| Q2 | How does a session start and end (admin action, calendar day, inactivity)? | **Resolved 2026-12-21:** the admin starts and ends sessions; no session running works like a pause ([queue Q-D12](./product/queue.md#q-d12--sessions-start-end-and-history-decided-2026-12-21-implemented)) |
| Q3 | Starvation: how to stop a late arrival (0 sessions) from taking many consecutive turns? | **Resolved 2026-12-21:** forgiven cycles bound a catch-up to the maximum catch-up K (default 1), measured against the activity's pace for the session ([queue Q-D13](./product/queue.md#q-d13--fair-queue-fewest-cycles-first-with-limited-catch-up-decided-2026-12-21-implemented)) |
| Q4 | Multi-seat activities: individual join and seat filling, or group join? How does a shared cycle count? | **Resolved 2026-12-21 (step 2b):** players join individually and fill free seats; each player's cycle counts for them |
| Q5 | Does a cycle count on accept (v2) or on finish? | **Resolved 2026-12-21 (step 2b):** when the play ends, if it reached the minimum cycle time |
| Q6 | Does the admin priority flag expire after one turn? | **Resolved 2026-12-21:** yes; it moves a waiting player to the front for their next turn ([queue Q-D4](./product/queue.md#q-d4--admin-queue-tools-decided)) |
| Q7 | Fairness algorithm itself | **Resolved 2026-12-21:** fewest cycles first, with limited catch-up ([queue Q-D13](./product/queue.md#q-d13--fair-queue-fewest-cycles-first-with-limited-catch-up-decided-2026-12-21-implemented)) |
| Q8 | What happens to waiting/playing players when an activity is switched off, or its capacity is lowered below the number playing? | **Resolved 2026-12-21:** switch-off ends plays (as if kicked) and empties the queue; a lower capacity only stops new offers ([queue Q-D8](./product/queue.md#q-d8--switching-an-activity-off-decided-2026-12-21-implemented)) |

## Gacha

| # | Question | Status |
|---|----------|--------|
| G1 | How are pulls earned now (cycles, currency only, achievements)? | **Resolved 2026-12-23:** with coins: cycles, achievements, prestiges and duplicates pay them, and a pull costs them ([G-D7](./product/gacha.md#g-d7--coins-implemented)) |
| G2 | Base roll on a rarity with no characters yet: forced extend, or re-roll? | **Resolved 2026-12-23:** always a creation ([G-D3](./product/gacha.md#g-d3--rarities-and-the-creation-chance)) |
| G3 | Moderation of player-created characters: approval step? Admin edit/remove? | **Resolved 2026-12-23:** no approval; the admin edits and deletes ([G-D8](./product/gacha.md#g-d8--what-the-admin-can-do)) |
| G4 | Can an extend be deferred? Until when? | **Resolved 2026-12-23:** yes, without a time limit, but 10 waiting creations stop a player from pulling ([G-D4](./product/gacha.md#g-d4--creations-are-banked)) |
| G5 | Image limits (size, formats, aspect ratio) | **Resolved 2026-12-23:** PNG, JPEG or WebP, at most 10 MB, stored at 800 pixels ([G-D6](./product/gacha.md#g-d6--images-are-stored-in-the-database-2026-12-21)) |
| G6 | Same currency for scrap and prestige? | **Resolved 2026-12-22:** yes, one currency ([achievements A-D8](./product/achievements.md#a-d8--the-currency)) |
| G7 | Adaptive base/extend formula | **Resolved 2026-12-23:** maximum × discovered ÷ existing, per rarity ([G-D3](./product/gacha.md#g-d3--rarities-and-the-creation-chance)) |
| G8 | Base-set upload format (zip with manifest? one by one in the dashboard? v2 folder layout import?) | **Resolved 2026-12-23:** none for now: Guillaume adds the first set after everything is built ([G-D1](./product/gacha.md#g-d1--items)) |

## Achievements

| # | Question | Status |
|---|----------|--------|
| A1 | Prestige threshold X: global or per achievement set? | **Resolved 2026-12-22:** global, an admin setting, 8 by default ([A-D4](./product/achievements.md#a-d4--prestige)) |
| A2 | What is the permanent prestige bonus? | **Resolved 2026-12-22:** +1% on what duplicates pay, per prestige, up to 200; both are settings ([gacha G-D10](./product/gacha.md#g-d10--prestige-bonus-implemented)) |
| A3 | Do permanent achievements give rewards? | **Resolved 2026-12-22:** yes, every level does ([A-D3](./product/achievements.md#a-d3--rewards)) |
| A4 | Which metrics can conditions use besides cycles per activity? | **Resolved 2026-12-22:** a fixed list ([A-D1](./product/achievements.md#a-d1--the-admin-writes-achievements-as-a-sentence)) |
| A5 | Retroactive progress when an admin adds an achievement? | **Resolved 2026-12-22:** yes: all-time for permanent ones, since the last prestige for repeatable ones ([A-D2](./product/achievements.md#a-d2--resets-after-prestige)) |
| A6 | Visibility to other players (leaderboard, profiles)? | **Resolved 2026-12-22:** both, with secret achievements ([A-D5](./product/achievements.md#a-d5--leaderboards-changed-2026-12-23), [A-D6](./product/achievements.md#a-d6--secret-achievements)) |

## Accounts

| # | Question | Status |
|---|----------|--------|
| AC1 | Can the meta-game opt-in be changed after registration? | **Resolved 2026-12-22:** yes, at any time ([accounts Au-D7](./product/accounts-and-auth.md#au-d7--switching-the-meta-game-on-or-off-decided-2026-12-22-implemented)) |
| AC2 | What do opted-out players see? | **Resolved 2026-12-22:** no menu link; the page offers to switch it on ([A-D10](./product/achievements.md#a-d10--what-players-see)) |
| AC3 | How is the first admin created on a fresh installation? | **Resolved 2026-12-21:** `ADMIN_USERNAME` / `ADMIN_PASSWORD` environment variables at startup |
| AC4 | Admin as a role instead of username `admin` | **Resolved 2026-12-21 (step 1):** implemented (roles `ADMIN`, `PLAYER`) |
