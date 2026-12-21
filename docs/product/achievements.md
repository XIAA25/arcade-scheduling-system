# Achievements

> Recorded: 2026-12-21 · Module: `asso-achievements` · Part of the meta-game: one opt-in at registration covers gacha and achievements. Replaces the idle game.

## Purpose

Reward playing, and in particular reward playing **different** activities. When players spread
across activities, everyone waits less. This replaces v2's idle game (Crystal Mine), which was popular
but kept people on their phones instead of socialising.

## Decisions

### A-D1 — Two kinds of achievements (DECIDED)

| Kind | Behaviour |
|------|-----------|
| **Permanent** | Unlocked once, kept forever |
| **Repeatable** | Belongs to the current **run**. Reset when the player prestiges |

### A-D2 — Repeatable achievements are tiered per activity (DECIDED)

Example: "Play 1 cycle of maimai", "Play 3 cycles of maimai", "Play 10 cycles of maimai", and the same
for the other activities (other kinds of repeatable achievements may come later). Low tiers are easy.
High tiers take time.

**Why:** players are pushed to play several activities, not only their favourite, which lowers queue
times for everyone.

### A-D3 — Prestige loop (DECIDED)

```
play activities → unlock repeatable achievements → after X of them, prestige becomes available
     ▲                                                              │
     └──────────── repeatable achievements reset (new run) ◄────────┘
                       + currency ("home-arcade-dollars", name configurable) to buy pulls
                       + a permanent bonus, stackable up to a configured limit
```

Prestige is something the player **can** do once eligible. **ASSUMED:** it is optional, not automatic.

### A-D4 — Achievements are admin-configurable (DECIDED)

Admins can add achievements (and more) through admin settings, instead of having them hard-coded.

## Design note (PROPOSED, to validate when this module is designed)

Compute achievement progress from durable facts, mainly the recorded cycles, instead of
keeping independent counters that are incremented by events. **Why:** admins will add or change
achievements while the system is running. If progress is derived from stored facts, it can be
recalculated, and a missed or failed event cannot corrupt it.

Trade-off: if `asso-achievements` is later extracted into a microservice, it can no longer read the
queue tables. It would then need the cycle-completed events or an API. See
[architecture → cross-feature communication](../../ass-orchestrator/docs/architecture.md#cross-feature-communication).

## Open questions

See [open questions → Achievements](../open-questions.md#achievements). Summary:

- What is X (repeatable achievements needed to prestige)? Is it a global setting?
- What is the permanent bonus? (Currency multiplier? Better gacha odds? Something else?)
- Do permanent achievements give rewards?
- Which metrics can an achievement condition use besides cycles per activity?
- When an admin adds an achievement, does it count past activity retroactively?
- Are achievements and prestige levels visible to other players (leaderboard, profile)?
