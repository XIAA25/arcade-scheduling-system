# Gacha

> Recorded: 2026-12-21 · Designed and approved: 2026-12-23 · Module: `asso-gacha` · Part of the meta-game: one opt-in covers gacha and achievements.

## Purpose

A collection meta-game. Players pull **items**, and the pool grows as players create their own. The result is an
effectively infinite gacha, specific to the friend group.

**Why players create items:** Guillaume does not want to curate hundreds of items with images and descriptions alone.
When friends add their own, they own the game.

## Steps

| Step | What | Status |
|------|------|--------|
| 1 | Coins per cycle, and coins given by the admin (G-D7) | Implemented |
| 2 | Items: the module and the admin's "Manage items" page, configurable rarities, and what an activity pays on the board | Implemented |
| 2b | Item images are shrunk by the server (G-D6) | Implemented |
| 3 | Pulling: pulls, the collection, the bank and the settings | Implemented |
| 4 | Creating items from the bank | Implemented |
| 5 | Gifts: free pulls and creations | Implemented |
| 6a | Three leaderboards, and other players' collections | Implemented |
| 6b | The prestige bonus, with decimals | Implemented |
| 7a | Pictures from the web to choose from: the search (G-D13) | Implemented |
| 7b | The same, on the pages where an item is made | Implemented |
| 8 | The ideal number of items per rarity, and the pulls it takes to get everything (G-D14) | Implemented |

## Decisions

All decided by Guillaume on 2026-12-23, unless a date says otherwise.

### G-D1 — Items

- An item has a **name**, an **image**, a **description** and a **rarity**.
- Name: 1 to 60 characters. Description: 1 to 500. Image: PNG, JPEG or WebP, at most 10 MB, shown as a square.
- **The name is unique across all rarities**, ignoring capitals and spaces around it. Who enters a name that exists is
  told so. The database enforces it too, for two people saving the same name at once.
- **Author:** an item made from a pull shows its creator, also when that is the admin. An item the admin adds on the
  admin page has no author, and the admin doesn't own it.
- The admin can add items at any time. The first set is Guillaume's own work, after everything is built and tested.

### G-D2 — Pull = roll a rarity, then an item or a creation

```
pull
 ├─ roll the rarity (weighted)
 └─ roll ITEM or CREATION for that rarity
     ├─ ITEM     → a random existing item of that rarity
     │              ├─ new for the player → unlocked
     │              └─ already theirs     → sold at once (G-D5)
     └─ CREATION → banked: the player may create an item of that rarity (G-D4)
```

One request can pull many times, up to 1,000. The pulls happen one after the other, so an earlier one counts for the next.

**All or nothing (2026-12-23):** a player who can't afford every pull they ask for gets none of them, and is told how many
they can afford. The page offers one pull, a number of their choice, or as many as they can afford.

**Every pull is shown with an animation (2026-12-23)** that starts the same and builds up further the rarer it is, so
its length gives the suspense. Since 2026-12-24 it is a gacha capsule that falls, rocks, leaks light and opens. **Only the
pull chance decides how far it goes**, in five steps: rarities in the same step share the animation, and differ in the
colour it opens in. Several pulls play one by one. "Skip all" is there at any point and leads to a recap of the whole pull,
not only of what was left. The steps and their chances are in the dashboard's DESIGN.md, under "Gacha".

### G-D3 — Rarities and the creation chance

**The admin decides which rarities there are**, on the "Change the rarities" page: name, order, pull chance, maximum
creation chance, what a duplicate pays, colour and effect. They are saved together, because the pull chances must add up
to exactly 100%.

- 1 to 20 rarities. Names are unique, ignoring capitals. Chances have at most two decimals; 0% is allowed.
- Renaming and reordering are always safe: an item belongs to the rarity, not to its name or place.
- **A rarity can only be removed when it has no items**: they are moved or deleted first. Creations waiting for it don't
  block that: they are lost, without compensation. The page says how many before that happens.
- **Effect**, one per rarity, from a list fixed in code: none, **shine** (a streak of light now and then), **glow** (a soft
  pulse in its colour) or **rainbow** (shifting colours instead of its own). Shown on the rarity's name and around an
  item's image.
- **Ideal number of items (2026-12-30):** the page advises how many items each rarity should have, so that every rarity takes
  as long to complete. See [G-D14](#g-d14--ideal-number-of-items-2026-12-30).

These eleven are what an installation starts with. "Items to start with" is only advice for the first set: 300 items,
spread by the square root of the pull chance. The page's ideal numbers follow another rule (G-D14) and are higher for the
common rarities.

| Rarity | Pull chance | Items to start with | Maximum creation chance | Coins for a duplicate | Effect |
|---|---|---|---|---|---|
| Common | 38% | 74 | 20% | 5 | None |
| Uncommon | 26% | 61 | 19% | 8 | None |
| Rare | 17% | 50 | 18% | 15 | None |
| Epic | 9.5% | 37 | 17% | 25 | None |
| Legendary | 5% | 27 | 16% | 50 | Shine |
| Uber | 2.5% | 19 | 15% | 100 | Shine |
| Super uber | 1% | 12 | 14% | 200 | Glow |
| Ultra uber | 0.5% | 9 | 13% | 400 | Glow |
| Godlike | 0.25% | 6 | 12% | 800 | Glow |
| Godslayer | 0.15% | 5 | 11% | 1,500 | Glow |
| Transcendental | 0.1% | 0 | 10% | 3,000 | Rainbow |

- **Creation chance = maximum × (items somebody owns ÷ items that exist)**, per rarity. Players mostly discover what
  exists first, then add more; adding items lowers the chance until they are found.
- **A rarity without items always gives a creation.** Transcendental starts empty on purpose: the first one to roll it
  creates it.

### G-D4 — Creations are banked

- Nobody is expected to create an item on the spot, so a creation waits in the player's bank until they use it. There is
  no skipping.
- **With 10 or more waiting (a setting), the player can't pull** until they are below it. One big pull or a gift may go
  past the limit: 9 waiting, then a pull of 1,000 that gives 12 more, makes 21.
- The new item goes live at once, **without approval**, and its creator owns it at once.
- **Creating is a page of its own** (2026-12-24): the player fills in the item as it will look. Leaving it keeps the creation.
- **While typing a name, the player is told whether it exists** (2026-12-23), but nothing else about that item. This can
  give away that an item exists. Accepted: it is the only way to prevent doubles, and this is a system for friends.
- **Nobody is told about a new item** (2026-12-23). Players only see the number of items grow.

### G-D5 — No doubles

A player has an item or doesn't. A duplicate is sold at once for its rarity's coins, so there is no scrapping by hand.

- **Pulls must never pay for themselves.** With the defaults, a pull that is always a duplicate returns about 25 coins on
  average, and about 75 with the highest prestige bonus, for a price of 100. The settings page says this average and warns
  when it reaches the price. It counts the highest prestige bonus too (G-D10).

### G-D6 — Images are stored in the database (2026-12-21)

See [ADR-004](../../ass-orchestrator/docs/decisions/ADR-004-images-in-database.md).

**The server shrinks every item image** to sides of at most 800 pixels and keeps only that version (2026-12-23), so the
database, its backups and the pages on a phone stay light. Transparency is kept, a photo is turned upright, where it was
taken is removed, and an animation becomes a still image. The logo is stored as uploaded.

Item images get their own address,
which checks who asks: the admin has one, and players have one that only serves the items they own. The general address is
numbered, so anyone could look through unseen images: it only serves the logo.

### G-D7 — Coins (implemented)

- **A counted cycle pays coins:** the activity's own amount, or the default from the settings (100). So something less
  popular, like cleaning the kitchen, can pay more. 0 to 1,000,000; 0 pays nothing.
- **Only while the player's meta-game is on.** Unlike achievements, which do count plays from while it was off
  ([achievements A-D2](./achievements.md#a-d2--resets-after-prestige)), these coins are never paid later.
- **The board says what each activity pays**, to players with the meta-game on.
- Saved together with the play, so neither a crash nor a second request can lose or double them.
- **The admin can give a player coins**: see [G-D12](#g-d12--gifts-2026-12-23).
- **A pull costs 100 coins** (a setting). Free pulls are used first: with 3 of them, 10 pulls cost 700.

### G-D8 — What the admin can do

- Add, edit and delete items, on a page of its own: the admin plays too and shouldn't be spoiled. It shows the rarities
  with counts; opening one shows its items. Everywhere else, the admin sees what any player sees.
- **Deleting** removes the item from every collection. Nobody is paid for it; if needed, the admin gives coins.
- Give coins, free pulls, and creations of a chosen rarity ([G-D12](#g-d12--gifts-2026-12-23)).
- Players can't edit or delete items, not even their own.

### G-D9 — What players see

- Their own items, and how many there are: in total and per rarity ("12 of 74"). Nothing about the ones they miss.
- They can search their collection by name and description, and sort it by rarity, date or name (2026-12-23).
- Other players' collections, from the leaderboards ([A-D5](./achievements.md#a-d5--leaderboards-changed-2026-12-23)). An item
  they don't have themselves shows only its rarity: **the server leaves out the rest**.

### G-D10 — Prestige bonus (implemented)

Duplicates pay more for every prestige. Two settings, which apply from the next pull:

| Setting | Default | Range |
|---|---|---|
| Bonus per prestige | 1% | 0 to 100%, whole numbers |
| Prestiges that count | 200 | 0 to 1,000; more prestiges add no bonus |

Only what duplicates pay is raised: cycles, achievements, prestiges and gifts are not. The Gacha page tells a player their own
bonus, and the prestige confirmation says what it becomes, unless it no longer grows (2026-12-24).

**With decimals, not rounded (2026-12-23):** a duplicate of 5 coins pays 5.05 after one prestige. Rounded, the first nine
prestiges would give nothing on the most common items. Two decimals are always exact, because what a duplicate pays and
the bonus in percent are whole numbers. Prices, rewards and gifts stay whole numbers. An amount shows decimals only when it has them ("1,200", "1,205.05"), and
99.95 coins don't pay for a pull of 100.

### G-D12 — Gifts (2026-12-23)

From the Players page, the admin gives **one player at a time**:

| Gift | At once | What it does |
|---|---|---|
| Coins | 1 to 1,000,000 | Added to the balance |
| Free pulls | 1 to 1,000 | Pulls without paying, used before the coins |
| Creations of a chosen rarity | 1 to 100 | Added to the bank, also past its limit (G-D4) |

- Not to someone who is banned or has the meta-game off. A gift can't be undone.
- **The player is told**, in a notice on top of every page: "You got 5 Rare creations". Tapping it lists
  everything they got. It stays until they open or close it, on all their devices. Gifts from before this existed are not
  announced.
- If the admin removes a rarity, the creations of it are lost (G-D3), and so is a notice about them.
- No button to give something to everyone: with a group of friends, one at a time is quick enough.

### G-D13 — Pictures from the web to choose from (2026-12-29)

**Why:** finding a picture, saving it and uploading it is the most work of making an item.

- Whoever types an item's name gets **six pictures** found on the web with that name. "Other pictures" shows the next six.
- **The player picks**: nothing is chosen for them, because a name can mean several things. Their own picture stays possible.
- A picture that was picked or uploaded stays when the name changes: only the suggestions are new.
- **They choose the square**: a chosen picture, also an uploaded one, can be dragged and zoomed up to 3 times (2026-12-29). Only
  that square is stored, so another part needs the picture again.
- The admin gets the same when adding an item. When editing one, only after changing its name.
- **Licences don't matter** (Guillaume): the arcade is for private use. No picture is made by AI on purpose, but a search can
  find one: the player judges.
- **It may fail.** Search engines can refuse, and sites can keep a picture to themselves. Such a picture is skipped, and without
  any the page works as before.

**How:** [SearXNG](https://docs.searxng.org/), an open-source search engine in a container of its own, asks Bing, Google, Pinterest and
Wikimedia Commons. It needs no account, no key and no payment card. The names go to those search engines; an empty
`PICTURE_SEARCH_URL` in `.env` switches it off.

**Explicit pictures** (2026-12-29): the admin decides for the whole arcade whether suggestions may be NSFW, under Settings → Gacha,
because everyone can pull the item. Off by default: safe search is then at its strictest, otherwise it is off. It counts for new
searches and changes no existing item. Wikimedia Commons can't filter, so it is left out while they are not allowed
(`searxng/wikicommons_safesearch.py`). It is no guarantee: Pinterest can't filter either, and nothing checks a player's own
upload. SearXNG doesn't pass the level on to Bing, so the stack has a Bing source of its own that does
(`searxng/bing_images_safesearch.py`).

The browser only gets random ids: the server keeps the web addresses, downloads a picture itself, and never from an address
inside the arcade's own network. The browser gets it at 1600 pixels at most, twice what is stored, so zooming in stays sharp for
longer. It cuts out the square and uploads that like any other picture, so G-D6 applies to it.

Alternatives: a character database (AniList) knows no "Potato" and has small pictures, open collections (Wikipedia, Openverse)
lack most game and anime art, and paid search services want a payment card or run out.

### G-D14 — Ideal number of items (2026-12-30)

**Why:** with too few common items, players have them all long before the rare ones; with too many, they never finish them.

**Every rarity should take as long to complete.** The "Change the rarities" page shows, beside the items each rarity has, how
many it would need for that. It is advice: nothing enforces it, and nothing is stored.

- **Based on the rarest rarity that has an item**: the lowest chance to get an item, whatever the order of the list. That one keeps
  its number, the others follow.
- **Or on a planned number** for the rarest rarity of all, typed on the page to try it out. It isn't saved.
- **Why both:** the rarest rarity weighs heavily. With the defaults, 396 common items are ideal while Godslayer (5 items) is the
  rarest; the first transcendental makes that 70, the second 176. A player can cause that with a creation.
- **Pulls to complete a rarity** with n items: n × (1 + 1/2 + ... + 1/n) ÷ the chance to get an item of it. The sum is the
  effect of duplicates: the last missing item takes n times as many pulls as the first.
- **Creations count as pulls without an item**, at the rarity's maximum chance, as if every item was found. So the
  numbers of pulls are slightly high.
- **Pulls to get every item**, with the items there are now and with the ideal numbers: about 10,400 and 14,600 with the defaults.
  Rarities fill up side by side, so it is neither the sum of the rarities nor the longest one.
- All of it is an average for one player who starts with nothing, and ignores items added on the way. A rarity whose items
  can't be pulled (a chance of 0%) shows "–" and is left out.

The dashboard computes it (`src/gacha/completion.ts`), because it follows what the admin types before saving.

### G-D11 — Trading removed (2026-12-21)

**Why:** trading let some players grow their collection much faster than others.
