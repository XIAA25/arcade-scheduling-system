# Queue

> Recorded: 2026-12-21 · Module: `asso-queue` · The queue is the core of the product.

## Purpose

Players join the queue of an activity from their phone, get told when it is their turn, play, and
finish. The system decides who plays next.

## Decisions

### Q-D1 — Fairness based on cycles, not FIFO (DECIDED)

Queue order is no longer purely first-come-first-served. During a session, the system counts
how many **cycles** each player has had. A player who played less gets priority over players
who played more.

The algorithm is decided in **Q-D13**. This decision records the intent and the scenario it must solve.

**Reference scenario** (every algorithm proposal must handle it):

1. A, B, C and D have each had 3 cycles.
2. C leaves the queue to talk with E. A, B and D keep playing until each has 5.
3. C joins the queue again.
4. **v2 behaviour:** C goes to the back and waits a full round of the queue, although C has clearly played less.
   C's only workaround was to stay in the queue and press "skip" each time their turn came.
5. **ASS behaviour:** the system sees that C is behind (3 vs 5) and puts C in priority.

**Why:** a player who stepped away to socialise should not be punished for it. This matches goal G5.

### Q-D2 — Fairness counts cycles, not play time (DECIDED)

v2 tracked play time. The ASS counts cycles. Play time may still be recorded for statistics.

### Q-D3 — Activities can have several simultaneous players (DECIDED)

Some activities, games or activities let several people play at once. An activity has a **capacity**.
v2 faked this with separate "games" (`Neuro & Evil Stream Seat 1/2/3`). The ASS models it directly.

### Q-D4 — Admin queue tools (DECIDED)

The admin can:

| Action | Notes |
|--------|-------|
| Kick a player from a queue | **Implemented** (one *kick* action for both rows): a waiting player, or one holding an offer, is removed |
| Kick a player from the activity they are currently playing | **Implemented:** the play ends, recorded as `KICKED` and counted if it reached the minimum cycle time; the next player is offered the seat |
| Add a player to a queue | **Implemented:** like a join (at the player's fair place, Q-D13), **ignoring the courtesy cooldown**; a free seat is offered right away (the player still accepts) |
| Set a player as currently playing | **Implemented:** on a free seat, or the seat they were offered. With no free seat it is refused ("kick someone first"), so an activity never has more players than seats. A play elsewhere ends as a switch (no cooldown) |
| Set a player as priority | **Implemented** (Q-D13): a waiting player moves to the front of the waiting order, behind players already prioritized, for their next turn. Players who join later are not placed in front of them. Skipping or starting to play ends it. Cycles and forgiven cycles don't change |

**Removed** (DECIDED): manual reordering (bump up / bump down) and player-to-player swapping.
**Why:** fairness rules and the explicit priority override replace manual ordering. Ad-hoc
reordering would fight the algorithm.

### Q-D5 — Activities are configured by the admin (DECIDED 2026-12-21, implemented)

| Field | Meaning | Rule |
|-------|---------|------|
| id | Database id. Later referenced by achievements and cycle history | Generated |
| Name | Display name | 1–50 characters, trimmed, **unique ignoring case** |
| Capacity | How many players take part at the same time (the *n* of "m/n") | 1–100 |
| Minimum cycle time | Seconds a turn must last before it counts as a cycle. Covers a turn accepted by mistake and left right away | 0–3600 seconds; 0 counts immediately |
| On/off | On: visible to players. Off: hidden. The admin can switch it as often as they like | New activities start **on** |

- **Activities are never deleted**, only switched off. Cycle history and achievements will reference
  their id.
- **Visibility:** logged-in players see only the activities that are on: id, name and capacity.
  Everything else (activities that are off, minimum cycle time, creating and editing) is admin-only.
- The current number of players (the *m* of "m/n") arrives with the joining step.
- The board shows them in each player's own order (Q-D6), sorted by name by default. Other lists are sorted by name.

### Q-D6 — Each player chooses the order of activities (DECIDED 2026-12-21, implemented)

The order activities are listed in is a **per-player preference**, not an admin setting. Decided 2026-12-22:

- **Saved with the account**, so it follows the player to every device.
- **Changed on the board**, next to what it changes ("Change the order"), not in a settings page as first pitched.
- **Default: sorted by name.** An activity without a place (a new one) comes last, sorted by name. One switched off and
  on again keeps its place, unless the player saved a new order meanwhile.
- **Display only.** When two seats free up at the same moment for a player waiting on both, they are offered the first
  activity by name, the same for everyone. A player's order never changes that.
- `PUT /api/activities/order` replaces the whole order (an empty list goes back to sorted by name), also while the
  queues are paused or no event runs. The board comes back in the player's order.

### Q-D7 — Queue with turn offers, seats and cycles (DECIDED 2026-12-21, implemented)

Where a joining player is placed is decided by the fair queue (Q-D13). When everyone has the same fairness
count, that is first-in, first-out, as in v2.

| Action | Rule |
|--------|------|
| Join | At the player's fair place (Q-D13). A free seat is offered right away; the player still has to accept |
| Turn offer | Every free seat goes to the first waiting player who doesn't already hold an offer elsewhere (a player holds at most one offer at a time and keeps their place meanwhile). A player **playing** elsewhere is offered the seat too: see Q-D9 |
| Accept | Within the accept timeout (global, 120 s by default; an admin setting, [S-D5](./settings-and-admin.md#s-d5--queue-settings-are-admin-settings-decided-2026-12-22-implemented)). Starts the play timer and resets the skip counter |
| Skip / timeout | Behind the next waiting player who can take the seat, skip counter +1. If nobody else can take it, the player leaves the queue. An expired offer is handled exactly like a skip |
| Leave | While waiting, or to decline an offer. Not while playing |
| Done | Ends the play. The player is out of the queue and rejoins themselves |

- **Seats:** an activity has *capacity* seats, taken by players holding an offer or playing. Lowering the
  capacity below the players on it changes nothing for them. It only stops new offers until enough seats
  are free (Q8).
- **Cycles and play time:** when a play ends, its duration is compared with the activity's minimum cycle
  time **as set at that moment**. A play that reaches it counts as one cycle and its time counts. A
  shorter play is kept in the history but counts for nothing. Every play is stored. Cycle counts and play
  time are derived from the plays that counted, so they can be grouped by session later.
- **Timing accuracy:** play time is measured with the server's wall clock, so it survives restarts and
  pauses. Under Docker Desktop on Windows, the VM's clock is corrected in steps of about 1 s (measured
  2026-12-21: two steps per minute), so a measured duration can be off by about ±1 s. With realistic
  minimum cycle times (30 s and more) this is negligible. On a Linux host, time corrections are smoothed
  and this does not occur.
- **Visibility:** every logged-in player sees, per activity that is on:
  - who plays, with their start time;
  - who holds an offer, with its deadline;
  - the waiting order, with skip counters;
  - the server's time, so phone timers are correct;
  - "m/n" in the activity list (m = players playing).
- **The board:** the dashboard reads everything at once from `GET /api/board`: every activity that is on with its
  queue (including each player's cycles, forgiven cycles, catch-ups and priority), the pause, the running session
  and the server's time. Its cost does not grow with the number of activities or players, so it can be polled.
- **Live updates:** the dashboard polls the board. A push channel was considered and left out (decided 2026-12-22, AR5).

### Q-D8 — Switching an activity off (DECIDED 2026-12-21, implemented)

Switching an activity off ends every play on it, as if the players were kicked: the play is recorded and
counts if it reached the minimum cycle time. Its waiting players and offers are removed from the queue.

### Q-D9 — Switching activity while playing (DECIDED 2026-12-21, implemented)

Taken over from Queueing-System-v3 (the real predecessor, see
[vision](./vision-and-scope.md#predecessor)): when a seat frees up on an activity you wait for while you're
playing another, **you are offered it**.

- The offer has a **shorter deadline**: 30 s by default (an admin setting, as in v3:
  [S-D5](./settings-and-admin.md#s-d5--queue-settings-are-admin-settings-decided-2026-12-22-implemented)), instead of
  the normal 120 s. The deadline is fixed when the offer is
  made.
- **Accepting switches activity:** your current play ends (recorded as `SWITCHED_ACTIVITY`, and counted
  if it reached that activity's minimum cycle time), the freed seat goes to the next player there, and
  your new play starts, all in one transaction.
- Ignoring or skipping the offer works like any skip, and your current play goes on.
- **Differences from v3 (deliberate):**
  - the server decides, so nobody can play two activities at once, whatever the client calls;
  - a player holds at most one turn offer at a time.

### Q-D10 — Global pause (DECIDED 2026-12-21, implemented)

The admin pauses and resumes every queue at once (two explicit actions: pausing twice keeps the first
pause time; resuming while running changes nothing).

- **While paused, every queue action is refused**, for admins too: join, leave, accept, skip, done, kick,
  add, set playing, and editing an activity (switching it off or resizing it changes queues). Creating a
  new activity stays possible. Turn offers don't expire.
- **Timers stand still:** on resume, every play start, turn-offer deadline and cooldown end moves later by
  the pause duration. A pause therefore changes nothing for cycles, play time or deadlines.
  *Difference from v3:* v3 shifted play timers only, so an offer open during a long pause expired right
  after resuming.
- Players see the pause (`GET /api/queue/status`, and `pausedSince` in each queue view) so screens can
  show a banner and freeze their timers.

### Q-D11 — Courtesy cooldown (DECIDED 2026-12-21, implemented)

As in v2 and v3: a player who finishes (done) or switches away while **nobody is waiting** for that
activity cannot rejoin it for 10 s by default (an admin setting, which 0 switches off:
[S-D5](./settings-and-admin.md#s-d5--queue-settings-are-admin-settings-decided-2026-12-22-implemented)), so others
get a chance first. It applies per activity: other activities can be joined at once. Kicks, skips, leaves
and switch-offs start no cooldown, and an admin add ignores it.

### Q-D12 — Sessions: start, end and history (DECIDED 2026-12-21, implemented)

The admin starts and ends each session (an "event" on screen, often an evening). The admin is always present at a home arcade
session.

- **No session running works like a pause:** every queue action (players' and admins') is refused, and
  turn offers don't expire. Creating and editing activities stays possible, so the admin can prepare them
  before the event. One session at a time.
- **Ending a session kicks everyone out and resets the queues for next time:** plays end (recorded as
  `SESSION_ENDED`, counted if they reached the minimum cycle time), waiting players and offer holders are
  removed, cooldowns and a pause are cleared. If the queues were paused, a play's time counts only up to
  the pause. *Why:* in v2, a player left in a queue when the PC was switched off came back next time with
  a lot of play time racked up, which broke the statistics.
- **History:** every play belongs to its session. Each session keeps, per player and activity, the number
  of cycles and the play time of the counted plays (`GET /api/sessions/{id}`; the running one at
  `/api/sessions/current`). These totals are calculated from the plays, not stored, so a new session
  starts at zero. Every logged-in player can read the history.
- The pause doesn't block starting or ending a session.

### Q-D13 — Fair queue: fewest cycles first, with limited catch-up (DECIDED 2026-12-21, implemented)

Answers Q1, Q3, Q6 and Q7. Designed with the scenarios below; each one is a test.

**Counters**, per player, **per activity** and per session (a new session starts everyone at zero):

| Counter | Meaning | Source |
|---------|---------|--------|
| Cycles | Plays that reached the minimum cycle time | Calculated from the plays |
| Forgiven cycles | Added when the player joined too far behind (below). Never played back; only go up | Stored (`queue_fairness_credit`) |
| Catch-ups | Times the player joined in front of someone because of a lower count. Display only | Stored |

The queue orders by the **fairness count** = cycles + forgiven cycles.

**On every join** (and admin add):

1. The activity's **pace** is the highest fairness count any player reached on it **this session, whether or
   not they are on it now**. If the player's count is more than **K** (maximum catch-up, **default 1**) below the
   pace, their forgiven cycles go up until they are exactly K below it. In one sentence: *nobody joins more
   than K behind the evening's pace.* K was 2 at first; 1 was decided 2026-12-21 after an outside review of the
   rule, to be tried on real evenings. It is an admin setting
   ([S-D5](./settings-and-admin.md#s-d5--queue-settings-are-admin-settings-decided-2026-12-22-implemented));
   0 means nobody catches up.
2. They go in front of the first waiting player with a **higher** count, but never in front of a prioritized
   player. With an equal count they go behind (first-in, first-out).

Everything else is unchanged: the waiting order is stored, and skips and the admin priority move players
after they joined.

**Why per activity (Q1):** someone who played Wacca alone all afternoon took nobody's turn; on maimai they
have played less than the maimai regulars and get priority there. A total count would push them back, and
would discourage spreading over several games, which the achievements encourage.

**Why the cap K (Q3):** with "fewest cycles first" alone, a player arriving at 22:00 with 0 cycles against
regulars at 10 would take 10 turns in a row. With K = 1 they are counted as 9: one catch-up turn, then normal
turns. The forgiven 9 are never played back.

**Why the evening's pace** (decided after two earlier versions, each found unfair in simulation; their numbers
use K = 2, the value at the time):

- *The lowest count among the players present* (first version): friends arriving together compare with each
  other's forgiven counts. With regulars at 10, the first is forgiven 8, the second 6 and the third 4, so they
  play in reverse order of arrival and the regulars wait 12 turns.
- *The highest count among the players present* (second version): fixed that, but how much is forgiven still
  depended on **who happened to be at the activity** when someone joined. With A and B at 20 gone home for a
  while, C and D start at 0 and play 10 each; when A and B come back, C and D get the catch-up (6 turns before
  A plays again), although A and B last played hours ago. And E, joining while only C and D are there, gets a
  catch-up against them and a second one when A and B come back.
- *The evening's pace* (decided): forgiveness depends only on the session so far. The same join always gives
  the same result, players arriving later than others never get priority over them for that reason alone,
  and whoever fell furthest behind the pace (stepping away to talk, or coming back after hours) gets the
  catch-up, at most K turns.

What this gives up, knowingly: "fewest *real* cycles first" when the leaders are away. C (5 cycles) and E
(0 cycles) alone are both far behind the pace, so they take turns in arrival order; and A and B coming back
with 20 real cycles go in front of C and D with 10. The forgiven counter in the queue view shows why.

**Scenarios** (one seat, K = 1):

- **Reference scenario (Q-D1):** A, B, D at 5, C comes back with 3. C is counted as 4 (1 forgiven) and goes
  first: C gets back one of the two missed turns without waiting a full round, then takes turns normally.
- **Late arrival:** regulars at 10, Nora joins with 0: 9 forgiven, one catch-up turn, then normal turns.
- **Leaving repeatedly:** C plays Wacca and comes back to maimai one cycle at a time. Each time C is behind,
  so C goes in front each time. What C gives up is the forgiven part: C is never paid back more than K at once.
- **Players who left still set the pace:** A and B reach 10 and leave; C (5) and D (5) come back and E joins
  with 0. All three are measured against the pace (10): C and D are counted as 9, E as 9, and they take turns
  in arrival order. When A and B come back, they are the ones behind the pace and get the catch-up; E gets no
  second one.
- **Several catch-ups in one event** are still possible, but only by falling behind the pace again (for
  example leaving repeatedly), each time at most K extra turns. K is the dial if this feels too generous or
  too strict after real evenings.

**Admin priority (Q6):** see Q-D4. It lasts for the player's next turn only.

**Transparency:** the queue view shows, for every player in it: cycles, forgiven cycles, catch-ups, and the
admin priority. The catch-up counter can exceed K: while a player catches up, the others keep playing, so the
player may jump ahead of someone on several joins.

**Known and accepted:** a play shorter than the minimum cycle time does not count, so a player who keeps
stopping just before the minimum keeps a low count. The minimum exists for mistakes; among friends the admin
kick covers abuse.

### Q-D14 — Queue screens (DECIDED 2026-12-21, redesigned 2026-12-24)

The dashboard's home screen is the board. Its look and rules are `ass-dashboard/DESIGN.md` (approved from
mockups); the product decisions are:

- **One row per activity that is on**, in the player's own order (Q-D6), always with the same structure and height: the
  activity, who plays with the time played (or who holds an offer, or the free seats), the queue on one line, one action.
  A long queue never wraps or grows the row: the player always sees themself with their real position, and "+9" counts
  who is not shown. Tapping the row opens the full queue in a popup.
- **On the board, only what changes a player's place**: "Caught up" and "Priority" chips. **Cycles tonight,
  forgiven cycles, catch-ups and skipped turns** are in the player's details (tap a player in the queue popup):
  numbers only.
- **"How is the order decided?"** in the queue popup explains the rule in four lines, with the maximum catch-up
  the board reports. Forgiven cycles are presented as what they are for the player: counted as played, so lost.
- **The status at the top shows one place**: the turn offer, else the activity being played, else the best place in
  line. In the other queues, the player finds themself in bold in the rows.
- **Buttons offer only what the player can do now**: Join the queue, Leave the queue, Accept my turn, Done
  playing. **Done asks for confirmation** (it ends the play and frees the seat); Leave does not.
- **"Your turn" popup** while the player holds an offer: a countdown, Accept my turn and Skip this turn, and
  "You are playing wacca: accepting ends that play" for a cross-activity offer. The phone vibrates once per offer
  where supported (Android), and the tab title flashes "Your turn!". Sound is later: browsers block it until the
  user has tapped the page.
- **Closed and paused**: a banner says the queues are closed (no event) or paused; actions are disabled; timers
  stand still at the pause.
- **The admin runs the event from the same screen**: an event bar (running since, players in queues) to start
  the event, pause and resume the queues, and end the event (confirmed). On screen it is an **event**, never an
  "evening": it may be an afternoon.
- **The admin acts on players in the queue popup** (decided 2026-12-22): a player's details hold the actions of Q-D4,
  worded Put first (prioritize), Set playing, Remove from the queue and End their play (both kick). Removing and
  ending a play ask first: the player loses their place, and adding them again may not restore it. "Add a player"
  opens a picker with every account and where they are now.
- **Set playing is shown only when it can work** (decided 2026-12-22): for a player offered a turn, or when a seat is
  free. A freed seat is offered at once to the next in line, so putting a chosen waiting player on takes three
  steps: Put first, End their play (whoever has the seat), Set playing. It also needs nobody else prioritized before
  them and no offer elsewhere. A single "play instead of" action was considered and left out until real events show
  the need.
- **Activities page** (decided 2026-12-22): the admin adds, edits and switches activities there. Switching off asks
  first only when someone is on the activity. While the queues are paused only adding is possible (Q-D10).
- **Polling**: every 2 seconds, also in a background tab, and right after every action.

### Q-D15 — "It's your turn" as a Discord message (DECIDED 2026-12-22, implemented)

A player who left their Discord user ID gets a direct message from the arcade's bot when they are offered a turn, which
also reaches a locked phone: *"It's your turn on maimai! You have 2 minutes to accept."*, with their real time to accept.

- **Set up as in v3**: one deployment setting (`DISCORD_BOT_TOKEN`), and each player pastes their own Discord user ID.
  Without a token no messages are sent and players do not see the option.
- **On the Account page** ("Discord messages"). Only the player can read their ID, not even the admin.
- **Not sent** when a player's own join gets them the turn at once: they are looking at the page. A player the admin
  adds does get it.
- **Never in the way of the queue**: sent in the background after the turn is saved. A failed message is logged and not
  retried.
- **No confirmation message** when a player saves their ID (decided): a mistyped ID goes unnoticed until the first turn.
- The bot can only message players it shares a server with, who allow messages from that server's members.

## Carried over from v2 (CONFIRMED 2026-12-21)

Source: v2 `docs/queue-system.md` and `app/services/queue_service.py`. All confirmed to stay. Turn offer,
skip, skip counter, one active activity per player and the re-check on finish are implemented (Q-D7).
Courtesy cooldown (Q-D11) and global pause (Q-D10) are implemented too. The Discord message is implemented (Q-D15).

| Behaviour | v2 detail |
|-----------|-----------|
| Turn offer with timeout | Player must accept within a timeout (v2: 2 min, configurable) or is skipped |
| Skip | Skipper goes behind the next available player. If nobody else is waiting, they leave the queue |
| Skip counter | Shown as a badge. Reset when the player accepts a turn |
| One active activity per player | A player who is playing elsewhere is passed over but keeps their place |
| Re-check on finish | When a player finishes, other queues re-check whether that player can now be offered a turn |
| Courtesy cooldown | After finishing with an empty queue, a short cooldown before the same player can rejoin (v2: 10 s) |
| Global pause | Admin pauses all queues: no advancement, timeouts frozen, play timers adjusted on resume |
| Turn notification | Full-screen overlay. Optional Discord DM (Q-D15) |

## Open questions

See [open questions → Queue](../open-questions.md#queue). Summary:

- ~~Fairness scope: per activity, or across all activities?~~ **Resolved:** per activity (Q-D13).
- ~~How is a session started and ended?~~ **Resolved:** Q-D12.
- ~~**Starvation risk:** a player arriving late could take many consecutive turns.~~ **Resolved:** the
  maximum catch-up K (Q-D13).
- ~~Multi-seat activities, and when a cycle counts~~ **Resolved:** Q-D7.
- ~~Does the admin "priority" flag expire after one turn?~~ **Resolved:** yes (Q-D4, Q-D13).
- ~~Which of the carried-over behaviours above stay?~~ **Resolved:** all (P1).
- ~~What happens when the admin switches an activity off or lowers its capacity?~~ **Resolved:** Q-D8,
  and the seats rule in Q-D7.
