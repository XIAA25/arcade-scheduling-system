# Glossary

Use these terms in code (class, table, endpoint names) and in documentation. If a concept needs a
new word, add it here first.

> **Terminology decided 2026-12-21.** The original brief used "session" for both the evening and a
> turn. Resolved: **session** = the evening, **cycle** = a turn, **activity** = what people queue for. A session
> is called an **event** on screen (decided later the same day: it may be an afternoon).
> In older wording, "wait a full cycle" meant a full round of the queue. That is now written
> **"a full round of the queue"**, because "cycle" means one turn only.

## General

**The ASS** (Arcade Scheduling System) is the name of the system itself (decided 2026-12-21). "v3" means its predecessor, Queueing-System-v3; "v2" means the earlier Python version.

| Term | Definition | Code name | Status |
|------|-----------|-----------|--------|
| **Session** | One gathering at a home arcade, often an evening. Fairness counters are scoped to it. **On screen it is an "event"** ("Start the event"), never an "evening": it may be an afternoon. | `ArcadeSession` / table `queue_arcade_session` (owned by the queue feature). Plain `Session` collides with `org.hibernate.Session`, `HttpSession` and the login session | DECIDED |
| **Activity** | Anything people queue for: an arcade cabinet, a game, a seat, a non-arcade activity. It has a **capacity** (how many players take part at the same time), a minimum cycle time and an on/off flag. Never deleted, only switched off. v2 called this a "game". | `Activity` / `queue_activity` | DECIDED |
| **Cycle** | One turn of one or more players on an activity, from accepting the turn to finishing. The unit the fairness queue counts and that achievements count ("play 3 cycles of maimai"). | `Play` / `queue_play`: every play, of which the ones with `counted` are cycles | DECIDED |
| **Player** | A registered user who takes part in queues. | `Player` | — |
| **Admin** | A user with the admin role on this installation. | role `ADMIN` | DECIDED |
| **Branding** | How an installation presents itself: the arcade's name, primary and secondary colours and logo, set by the admin. Code: `Branding` / `/api/branding`. |
| **Address for phones** | Where players open the dashboard, set by the admin for the QR code. Code: `Branding.playerAddress`. |
| **Backup** | One file with the whole database, downloaded by the admin. Code: `DatabaseExporter` / `GET /api/admin/backup`. |
| **Queue settings** | The queue's admin settings: time to accept a turn, time to accept while playing elsewhere, courtesy cooldown, maximum catch-up. Code: `QueueSettings` / `/api/admin/settings/queue`. |
| **Theme** | Light or dark, chosen by each player for their own device (or following the device). Not part of the branding. |
| **Installation** | One running copy of the system: one arcade owner's docker compose. There is exactly one arcade per installation (no tenants). | — | DECIDED |
| **Meta-game** | The gacha and the achievements together. A player opts in or out of both with **one** choice at registration, and can change it later. | `metaGameOptIn` / `meta_game_opt_in` | DECIDED |
| **Login session** | A player's authenticated login. Never just "session". | — | DECIDED (consequence of "session" = evening) |
| **Reset code** | What the admin gives a player who forgot their password: works once, for an hour. Code: `PasswordResetCode`. |
| **Ban** | An admin locks a player's account: out of every queue, logged out and hidden, with everything kept until an unban. Code: `BanService`, `bannedAt`. |

## Queue

| Term | Definition |
|------|-----------|
| **Board** | Everything the main screen shows, read at one moment: every activity that is on with its queue, the pause, the session and the server's time. Code: `Board` / `GET /api/board`. |
| **Queue** | The waiting line of one activity. |
| **Round of the queue** | Everyone currently waiting gets one cycle. "Waiting a full round" is what the fairness queue tries to spare a player who played less. |
| **Priority** | Precedence a player gets in a queue. It comes either from the fairness rules (a lower fairness count) or from an admin override (**prioritized**: front of the waiting order for the player's next turn). |
| **Fairness count** | What the fair queue orders by, per player, activity and session: **cycles + forgiven cycles**. Lower goes first; equal counts keep first-in, first-out. |
| **Pace** | Per activity and session: the highest fairness count any player reached on it this session, whether or not they are on it now. "Nobody joins more than K behind the evening's pace." |
| **Forgiven cycles** | Cycles the system adds to a player's fairness count when they join more than the maximum catch-up behind the activity's **pace**. They are never played back. Only go up during a session. Code: `forgivenCycles`. |
| **Maximum catch-up** | *K*: how many cycles behind the pace a joining player can be counted. Bounds a catch-up to about K extra turns. Default 1, an admin setting. Code: `QueueSettings.maxCatchUpCycles`. |
| **Fairness credit** | What the fair queue stores per player, activity and session besides the cycles: the forgiven cycles and the catch-up counter. Code: `FairnessCredit` / table `queue_fairness_credit`. |
| **Catch-up** | Joining in front of at least one waiting player because of a lower fairness count. Counted per player and shown for transparency; the queue never uses the counter. Code: `catchUps`. |
| **Turn offer** | The moment a player is invited to play and must accept within the timeout (v2: "pending"). |

## Gacha

| Term | Definition |
|------|-----------|
| **Item** | What players collect: a name, an image, a description and a rarity. Called "character" in v2. |
| **Pool** | All items that exist on the installation. |
| **Rarity** | A tier of the gacha, set by the admin: a name, a colour with an effect, a pull chance, a maximum creation chance and what a duplicate pays. An installation starts with eleven, from common to transcendental. |
| **Ideal number** | How many items a rarity needs to take as long to complete as the rarest one with an item, or with a planned number. Advice for the admin. Code: `idealNumbers`. |
| **Pull** | One gacha draw: roll a rarity, then an existing item or a **creation**. |
| **Free pull** | A pull the player doesn't pay for, given by the admin. Used before the currency. Code: `freePulls` / table `gacha_free_pull`. |
| **Gift** | What the admin gives one player: currency, free pulls or creations. The player gets a notice. Code: `Gift` / table `gacha_gift`. |
| **Creation** | The right to create one item of a rarity, from a pull or given by the admin. Called "extend" before 2026-12-23. |
| **Bank** | A player's waiting creations. |
| **Picture suggestion** | A picture found on the web with an item's name, to choose from while making the item. Code: `PictureSuggestion`. |
| **Author** | Who created an item from a creation. An item added by the admin has none. |
| **Discovered** | An item that at least one player owns. |
| **Collection** | The items a player owns. Each at most once. |
| **Duplicate** | A pulled item the player already has. Sold at once for coins; there is no other scrapping. |
| **Coins per cycle** | What a counted cycle pays: the activity's own amount, or the default. Code: `coinsPerCycle`. |
| **Currency** | The spendable resource. Its display name is configurable ("home-arcade-dollars"). One currency for cycles, rewards, prestige, duplicates and pulls. Its balance is the sum of its transactions, with two decimals that only the prestige bonus uses. |

## Achievements

| Term | Definition |
|------|-----------|
| **Achievement** | One level of an achievement rule, on one activity: the unit everything counts in. "Cycles on any activity reach 1 / 3 / 10" with six activities is 18 achievements. |
| **Achievement rule** | What the admin writes: a statistic, where it counts, and one or more levels. It makes one achievement per level (and per activity, with "any activity"). On screen simply "achievement". Code: `AchievementRule` / `achievement_rule`. |
| **Statistic** | What an achievement counts: cycles, total hours, different activities played… A fixed list in code. |
| **Level** | A number the statistic must reach, with its reward. |
| **Any activity** | Each activity separately. **All activities together** is one total over all of them. |
| **Unlock** | A player getting an achievement. Stored with the reward it paid. |
| **Permanent achievement** | Counts the all-time total. Unlocked once, kept forever. |
| **Repeatable achievement** | "Resets after prestige": counts since the last prestige, unlockable once per **run**. |
| **Secret achievement** | A permanent achievement whose details only those who have it can see. |
| **Run** | The period between two prestiges. Unrelated to sessions: a run spans as many sessions as it takes. The first one starts with the player's first play. |
| **Prestige** | An optional action, available after unlocking a configured number of repeatable achievements. It grants currency, then resets repeatable achievements and starts a new run. Every prestige also makes duplicates pay more. |

## Dinner

| Term | Definition |
|------|-----------|
| **Dinner poll** | One dinner: a voting phase, then an ordering phase. At most one runs at a time. |
| **Restaurant** | Somewhere to order from, managed by the admin. Switched off, never deleted. |
| **Shortlist** | The (at most) two restaurants with the most points when voting ends. People order from these. |
| **Seen** | Having had the page open while logged in. Kept per user as the last time, to about a minute. "Seen in the last 30 minutes" is how the dinner poll knows who is around (v2: "active", "presence"). |

## Architecture

| Term | Definition |
|------|-----------|
| **Orchestrator** | The single backend deployable (`ass-orchestrator`). All backend modules run inside it. |
| **Dashboard** | The frontend (`ass-dashboard`). |
| **Feature module** | A backend module that owns one business capability (`asso-queue`, `asso-gacha`, `asso-dinner`, `asso-achievements`). It is a candidate for later extraction into a microservice. |
| **Facade** | An interface declared in `asso-core` through which the rest of the system uses a feature module. See [architecture](../ass-orchestrator/docs/architecture.md#feature-facades). |
| **Port** | An interface declared in `asso-core` and implemented by an adapter module. Persistence ports are named `*CoreRepository`. |
