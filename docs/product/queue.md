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

The exact algorithm is **OPEN** ("for later"). This decision records the intent and the scenario it
must solve.

**Reference scenario** (every algorithm proposal must handle it):

1. A, B, C and D have each had 3 cycles.
2. C leaves the queue to talk with E. A, B and D keep playing until each has 5.
3. C joins the queue again.
4. **v2 behaviour:** C goes to the back and waits a full round of the queue, although C has clearly played less.
   C's only workaround was to stay in the queue and press "skip" each time their turn came.
5. **v3 behaviour:** the system sees that C is behind (3 vs 5) and puts C in priority.

**Why:** a player who stepped away to socialise should not be punished for it. This matches goal G5.

### Q-D2 — Fairness counts cycles, not play time (DECIDED)

v2 tracked play time. v3 counts cycles. Play time may still be recorded for statistics.

### Q-D3 — Activities can have several simultaneous players (DECIDED)

Some activities, games or activities let several people play at once. An activity has a **capacity**.
v2 faked this with separate "games" (`Neuro & Evil Stream Seat 1/2/3`). v3 models it directly.

### Q-D4 — Admin queue tools (DECIDED)

The admin can:

| Action | Notes |
|--------|-------|
| Kick a player from a queue | — |
| Kick a player from the activity they are currently playing | Frees the seat; the next player is offered the turn |
| Add a player to a queue | — |
| Set a player as currently playing | Bypasses the queue |
| Set a player as priority | So they don't wait a full round of the queue (e.g. after a technical issue) |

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
- Until per-player ordering exists (Q-D6), lists are sorted alphabetically.

### Q-D6 — Each player chooses the order of activities (DECIDED 2026-12-21, later)

The order activities are listed in is a **per-player preference**, in each player's settings. It is not
an admin setting. It will be built in a later step.

## Carried over from v2 (ASSUMED — confirm)

Source: v2 `docs/queue-system.md` and `app/services/queue_service.py`.

| Behaviour | v2 detail |
|-----------|-----------|
| Turn offer with timeout | Player must accept within a timeout (v2: 2 min, configurable) or is skipped |
| Skip | Skipper goes behind the next available player. If nobody else is waiting, they leave the queue |
| Skip counter | Shown as a badge. Reset when the player accepts a turn |
| One active activity per player | A player who is playing elsewhere is passed over but keeps their place |
| Re-check on finish | When a player finishes, other queues re-check whether that player can now be offered a turn |
| Courtesy cooldown | After finishing with an empty queue, a short cooldown before the same player can rejoin (v2: 10 s) |
| Global pause | Admin pauses all queues: no advancement, timeouts frozen, play timers adjusted on resume |
| Turn notification | Full-screen overlay. Optional Discord DM |

## Open questions

See [open questions → Queue](../open-questions.md#queue). Summary:

- Fairness scope: per activity, or across all activities? (Is C "behind" on maimai only, or in total?)
- How is a session started and ended? (Admin action? Calendar day as in v2's "active today"?)
- **Starvation risk (raised by the assistant):** if priority depends only on cycle count, a player
  who arrives late (0 cycles vs 10) could take many consecutive turns and block everyone else. The
  algorithm likely needs a bound, for example compare only to the slowest active player, or cap
  consecutive priority turns.
- Multi-seat activities: do players join individually and fill free seats, or can a group join
  together? Does a shared cycle count as one cycle for each participant?
- When does a cycle count: on accept (v2 incremented on accept) or on finish?
- Does the admin "priority" flag expire after one turn?
- Which of the carried-over behaviours above stay?
- What happens to players who are waiting or playing when the admin switches an activity off, or
  lowers its capacity below the number currently playing? (Needed for the joining step.)
