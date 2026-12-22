# Gacha

> Recorded: 2026-12-21 · Module: `asso-gacha` · Part of the meta-game: one opt-in at registration covers gacha and achievements.

## Purpose

A collection meta-game. Players pull characters, and the pool grows as players add their own
characters. The result is an effectively infinite gacha specific to the friend group.

## Decisions

### G-D1 — Admin uploads a base set (DECIDED)

The admin uploads an initial set of roughly **100–300 characters** (image, name, description, rarity).
v2 shipped its pool as image folders per rarity plus `gacha_config.py`.

### G-D2 — Pull = roll rarity, then roll base or extend (DECIDED)

```
pull
 ├─ roll rarity (weighted)
 └─ roll BASE or EXTEND for that rarity
     ├─ BASE   → player receives a random existing character of that rarity
     └─ EXTEND → player must create a new character (image + name + description)
                  ├─ submitted → added to the pool permanently, for everyone;
                  │              creator owns it immediately
                  └─ skipped   → player receives nothing
```

**Why:** Guillaume does not want to curate hundreds of characters with images and descriptions by
himself. When friends add their own characters, they own the game and it becomes specific to their
group.

### G-D3 — Extend probability adapts to global discovery (DECIDED, formula OPEN)

The chance of rolling extend versus base changes over time, based on how many characters are
discovered across all players. The formula is OPEN.

### G-D4 — Trading removed (DECIDED)

**Why:** trading let some players grow their collection much faster than others.

### G-D5 — Scrapping kept; economy is an admin setting (DECIDED)

Players can still scrap characters for currency and spend currency on pulls. The scrap values, the
pull cost and the currency name are admin-managed settings, not constants.

v2 reference: `app/services/shard_service.py` (scrap value per rarity, some rarities not scrappable,
"scrap all duplicates", buy pull with shards).

### G-D6 — Character images are stored in the database (DECIDED)

See [ADR-004](../../ass-orchestrator/docs/decisions/ADR-004-images-in-database.md).

## Assumptions (confirm)

- The created character gets the **rolled** rarity. The creator does not choose it.
- "Discovered" means at least one player owns the character.
- Rarity tiers and weights stay configurable. v2 default: Common 40%, Uncommon 30%, Rare 17%, Epic 8%,
  Legendary 3%, Uber 1.25%, Godlike 0.5%, Godslayer 0.25%. **Queueing-System-v3 adds a ninth, hidden
  tier "F"** (weight 0.001, Common lowered to 39.999).
- Queueing-System-v3 defines **about 1,000 characters** in code (anime, Pokémon, Touhou, games…). The
  admin's base set (100–300) could be a selection from them. To decide in the gacha step.
- The admin can **gift pulls and shards** to a player (v2 and v3).
- Undiscovered characters stay hidden in the collection view (v2 showed "?").

## Open questions

See [open questions → Gacha](../open-questions.md#gacha). The most impactful:

- **How are pulls earned now?** v2 awarded one pull per 15 minutes of play time, plus idle-game pulls.
  Time is no longer the fairness metric and the idle game is gone. Sources could be cycles,
  prestige currency or scrapping.
- **Empty rarity:** if a rarity has no characters yet (likely for the top tiers right after setup),
  does a base roll become a forced extend, or is it re-rolled?
- **Moderation:** user-created characters are permanent and visible to everyone. Can the admin edit
  or remove them? Is there an approval step?
- **Deferral:** can a player postpone creating their character (for example, finish it at home), and
  for how long? v2 already persisted pending pulls (`gacha_pending_pulls`).
- Image constraints: maximum size, formats, aspect ratio.
- ~~Is the scrap currency the same as the prestige currency?~~ Yes ([achievements A-D8](./achievements.md#a-d8--the-currency)).
