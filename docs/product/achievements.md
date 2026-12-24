# Achievements

> Recorded: 2026-12-21 · Designed and approved: 2026-12-22 · Module: `asso-achievements` · Part of the meta-game: one opt-in covers gacha and achievements. Replaces the idle game.
>
> Status: all [steps](#steps) are implemented.

## Purpose

Reward playing, and in particular reward playing **different** activities. When players spread
across activities, everyone waits less. This replaces v2's idle game (Crystal Mine), which was popular
but kept people on their phones instead of socialising.

## The unit

**One achievement = one level, on one activity.** "Cycles on any activity reach 1 / 3 / 10" with six activities is 18
achievements. Unlocks, rewards, the leaderboard, prestige and secrets all count in this unit.

## Decisions (all DECIDED 2026-12-22)

### A-D1 — The admin writes achievements as a sentence

**[statistic]** on **[where]** reaches **[one or more levels]**, with a **[reward per level]**. The statistics are a
fixed list in code; a new kind needs code.

| Where | Meaning |
|-------|---------|
| **One activity** | "1000 hours in maimai" |
| **Any activity** | Each activity separately: one rule instead of one per game. A new activity gets it automatically |
| **All activities together** | One total: "1000 hours overall" |

| Statistic | Where | Notes |
|-----------|-------|-------|
| Cycles | all three | Only plays that counted |
| Total hours | all three | Only plays that counted; whole hours |
| Different activities played | — | |
| First voter in a dinner poll | — | In how many polls they voted before anybody else ([Di-D2](./dinner.md)). Older polls have none |
| Times prestiged | — | Always permanent |
| Given by the admin | — | No statistic: the admin gives it by hand ([A-D11](#a-d11--given-by-the-admin-decided-2026-12-23)). Always permanent |

In code, what the admin writes is an **achievement rule** (`AchievementRule`): one rule makes one achievement per level,
and per activity with "any activity". Limits: a name of 1 to 80 characters, 1 to 20 levels that each reach a different
number, and thresholds and rewards from 1 to 1,000,000. A rule may be about an activity that is off.

Dropped: anything about the length or average time of a single play.

### A-D2 — "Resets after prestige"

One kind of achievement, with a flag:

- **Off (permanent):** counts the all-time total, past plays included. Each level is unlocked once, ever.
- **On (repeatable):** counts only since the player's last prestige. Each level can be unlocked once per
  [run](../glossary.md#achievements).

### A-D3 — Rewards

Every level pays a reward in the [currency](#a-d8--the-currency). Hundreds work better than units: the prestige bonus was
first going to be rounded, which would make 1% invisible on a reward of 5.

### A-D4 — Prestige

- Possible after a number of repeatable unlocks in the current run: an admin setting, **8** by default (1 to 1000).
  Optional, never automatic, and it asks first: it can't be undone.
- It pays a currency reward (an admin setting, **500** by default, 1 to 1,000,000) and starts a new run.
  Permanent achievements, currency and the collection stay. Progress carries over between sessions.
- **Aim:** a casual player with some variety gets there about once per session, twice at most. With levels 1 / 3 / 10,
  the fewest cycles needed are:

| Activities played | 6 unlocks | **8 unlocks** | 10 unlocks |
|---|---|---|---|
| 3 | 9 | **23** | impossible |
| 4 | 8 | **12** | 26 |
| 6 | 6 | **10** | 14 |
| 8 | 6 | **8** | 12 |

  The guess of 10-15 cycles per evening is **ASSUMED**: check it after a real event. Every repeatable achievement
  added makes prestige easier, so the settings screen says how many a run offers and warns when that is below the
  threshold.
- **The permanent bonus:** duplicates in the gacha pay +1% per prestige, up to 200 prestiges
  ([gacha G-D10](./gacha.md#g-d10--prestige-bonus-implemented)).
- **Prestiging first unlocks and pays what the run still had coming,** so a cycle that ended a moment earlier isn't lost.
- **A player's first run starts with their first play ever.** A repeatable achievement therefore counts all past plays of
  a player who never prestiged, and may let them prestige at once.
- Lowering or raising the number applies at once, also to runs that already started.

### A-D5 — Leaderboards (changed 2026-12-23)

Three of them, each with its own number: **permanent achievements**, **prestiges** and **items** of the gacha. Before, one
leaderboard sorted by achievements and then prestiges.

- **Equal numbers: whoever got there first is higher.** That is the moment they got the last one that counts. Only players
  who got there at exactly the same moment share a rank, for example when a new achievement unlocks for several at once.
- **Only permanent achievements count.** The others start over after a prestige, so counting them would punish prestiging.
- **Not on them:** banned players, players without the meta-game, and players who have none of what it counts.
- **When the admin deletes an item,** whoever had it drops by one, and got there with the latest item they still have.
- **Where:** the achievements page has two tabs, "Mine" and "Leaderboard"; the second has a choice of three.
- Choosing a player, on any of them, shows their achievements and their items
  ([G-D9](./gacha.md#g-d9--what-players-see)).
- **A player's page** (a popup over the leaderboard) shows, of achievements, what they have now: permanent ones, and the
  repeatable ones of their current run. It shows no totals or progress: those are the player's own, and could hint at a
  secret level.

### A-D6 — Secret achievements

Permanent ones only. On someone else's page, a player who does not have it sees "Secret achievement". On their own page
they see how many secret ones are left. Whoever has it sees everything. **The server leaves the details out** (id,
name, sentence, activity, date, reward); hiding them in the browser is not enough.

- **Secret goes per achievement, so per level.** Whoever has level 1 of a secret rule sees its name and level 1, and only
  that there are more secrets left, not that this rule has a level 2.
- **They count on the leaderboard** like any permanent achievement.
- **One that is off is not "left to find"**: it can't be unlocked.

### A-D7 — Changing achievements

- **Creating or changing one can unlock it for many players at once and pays them all.** Payments cannot be taken back,
  so the form first shows, from the server, how many achievements it unlocks, for how many players, for how much. For an
  achievement that is off, it shows what switching it on would unlock.
- **Once someone has it,** the admin can still change the name, whether it is secret, on/off, add levels, and change
  rewards (for future unlocks only). The statistic, the activity, "resets after prestige" and the levels someone has
  are fixed. For a wrong rule: switch it off and make a new one.
- **Switching one on** unlocks and pays it at once for everyone who already reached it, without asking first. Nobody is
  paid again for what they already have.
- **An achievement that is off** can't be unlocked. Whoever has it keeps it, and it still counts. Never deleted.
- **An activity that is off:** its past plays still count, but it is no longer listed as something to do. Otherwise the
  play that ends when the admin switches the activity off could never count.

### A-D8 — The currency

- One currency for cycles, rewards, prestige, pulls and duplicates ([gacha G-D7](./gacha.md#g-d7--coins-implemented)). The admin sets its name on the Branding screen
  ([S-D3](./settings-and-admin.md#s-d3--branding-name-two-colours-and-logo-decided-2026-12-21-implemented)); until then
  it is "coins".
- **It lives in `asso-core`, as a list of transactions** (player, amount, reason); the balance is their sum. The
  achievements add to it and the gacha spends from it, without depending on each other. A stored balance would be
  faster, but could not explain itself and could drift from the unlocks.

### A-D9 — Progress comes from the recorded plays

There are no counters. One method, "check these players", reads their totals, compares them with the levels, and stores
and pays what is missing. Running it twice changes nothing. It runs after a counted cycle or a first dinner vote; when an
achievement is created, changed or switched on; when a player prestiges or switches the meta-game on; and for everyone
at startup. A check that fails loses nothing: the next one finds the same plays.

- **Each unlock is stored with the reward it paid,** so later changes by the admin never take it away.
- **One lock for every meta-game change,** as for the queues and the dinner: two simultaneous requests never unlock,
  pay or prestige twice.
- **After the play is saved, in the background:** it never slows down or breaks the queue.
- **Accepted limit:** a play that ends within the same few milliseconds as that player's prestige may count for neither
  run. Permanent totals are not affected.
- **When extracted into a microservice**, this module needs the totals over an API: it already gets them only through
  `QueueFacade` and `DinnerFacade`.

### A-D10 — What players see

- **Achievements page** (redesigned 2026-12-24): how far they are towards a prestige, then two sections, "This run" (what a
  prestige starts over) and "Permanent". Each achievement shows its progress to the next level and what that pays; the
  levels, and which they have, open with a tap. Each section is sorted on its own (closest to unlocking, recently
  unlocked, biggest next reward, name). The balance is at the top.
- **"Any activity" shows one line per activity,** with the progress to the next level ("maimai: 2 of 3 cycles"), not one
  line per level.
- **The admin's page** is in the sidebar, under "Admin"; on a phone, under Account.
- **An unlock is announced clearly on screen,** naming the achievements unlocked. No Discord message.
  See [A-D12](#a-d12--announcing-an-unlock-decided-2026-12-23).
- **Without the meta-game:** no menu link; the page's address shows one line and a way to switch it on. Not on the
  leaderboard, and the server refuses the rest
  ([Au-D7](./accounts-and-auth.md#au-d7--switching-the-meta-game-on-or-off-decided-2026-12-22-implemented)).

### A-D11 — Given by the admin (DECIDED 2026-12-23)

- **One level, with a reward, once per player.** For something that happens again, make another achievement: "Won the
  tournament on 12 March". It is always permanent and can be secret.
- **Giving asks first,** naming the player and what it pays. It can't be taken back: the player keeps it and the currency.
- **Who can get it:** players with the meta-game who don't have it and are not banned. One that is off can't be given.
- "Give" is in the list on the Manage page.

### A-D12 — Announcing an unlock (DECIDED 2026-12-23)

- **One line at the top of every page** says what the player unlocked and what it paid in all (since 2026-12-24; a box
  before). Tapping it opens the details: each achievement, what they did for it and what it paid. It never opens by
  itself: that could cover "It's your turn".
- **Within a few seconds,** on whatever page is open; otherwise on the next visit.
- **It stays until the player opens or closes it,** and is then gone on their other devices too
  (`achievement_unlock.seen_at`). One that is unlocked while they read it is still announced.
- **Unlocks from before the notice existed count as seen.**
- **Without the meta-game:** no notice. What was not closed yet shows again once it is back on.

## Steps

1. **Meta-game switch** — done.
2. **Create and manage achievements** — done: cycles, hours, different activities.
3. **Unlock and pay** — done: the currency and its name, the lock, the check, the preview, the limits of
   [A-D7](#a-d7--changing-achievements), the player's own page.
4. **Prestige** — done: "resets after prestige", its settings, times prestiged.
5. **Other players** — done: leaderboard, player pages, secrets.
6. **First dinner voter, and given by the admin** — done.
7. **Announcing an unlock on screen** — done.
