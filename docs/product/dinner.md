# Dinner

> Recorded: 2026-12-21 · Module: `asso-dinner` · Status: implemented 2026-12-22

## Decisions

### Di-D1 — Same behaviour as v2 and v3; improvements later (DECIDED, refined by Di-D2)

### Di-D2 — v3's flow, with its weak spots fixed (DECIDED 2026-12-22, implemented)

1. The admin starts a poll with every restaurant that is on. One poll at a time.
2. **Voting** (30 minutes by default): everyone ranks one to three restaurants, for 3, 2 and 1 points. The points and
   who voted for what are visible to all, also while voting.
3. When voting ends, the **two** restaurants with the most points are shortlisted. Chance decides between equals.
4. **Ordering** (30 minutes by default): everyone picks a shortlisted restaurant and writes down their order.
5. The orders are listed by restaurant, ready to phone in.

| In v3 | In the ASS |
|-------|------------|
| Without a vote you could not order, and "I don't want to order" was final | Anyone logged in can vote and order. A vote, an order and "I don't want food" can all be changed until the phase ends |
| Ordering closed seconds after the last order | It ends at its deadline, or when the admin ends it. The page says "5 of 6 ordered" and who is missing |
| The final table listed people, with the restaurant's internal id | Grouped by restaurant, with its name |
| The form was empty after a refresh | It shows what you answered |
| Who voted for what needed a mouse | Tap a restaurant |
| A new poll erased the last one | Past polls stay in the database (no screen yet) |
| The Discord summary left out restaurants the admin added | Every restaurant with points |

Rules:

- **Ending voting early** gives ordering its full time from that moment.
- **Nobody voted:** the poll closes without ordering.
- **"I don't want food"** while voting takes the vote back. While ordering it takes the order back; the vote already
  counted.
- **The first voter of a poll is remembered** (`dinner_poll.first_voter_id`), saved together with that vote. Changing the vote
  or answering "I don't want food" afterwards does not change who was first. The
  [achievements](./achievements.md#a-d1--the-admin-writes-achievements-as-a-sentence) count it. Not shown on the dinner page.
- **Hidden:** the admin can hide the poll. Players then do not see it, nobody can answer, and no message is sent when
  ordering opens. Its deadlines keep running.
- **The restaurants of a poll are fixed when it starts.** Switching one off or adding one applies to the next poll.
- **A banned player's** vote and order no longer count or show.
- **After an outage** the deadlines stand: a phase whose time passed ends at once, and no ordering opens whose time is
  already over.
- A dinner poll does not need a running event, and pausing the queues does not touch it.

### Di-D3 — Discord messages (DECIDED 2026-12-22, implemented)

- **Voting starts:** to everyone **seen** in the last 30 minutes ([glossary](../glossary.md)), so friends who are not
  there are left alone.
- **Ordering opens:** to everyone who voted, with the shortlist and the points.

Only to players who turned on Discord messages. The messages give a duration ("You have 30 minutes"), not a clock time:
the server does not know the reader's time zone. As for turns, a message that fails is lost.

### Di-D4 — Restaurants and times belong to the admin (DECIDED 2026-12-22, implemented)

A new installation has no restaurants. The admin adds them on the Dinner page: a name (1-80 characters, unique ignoring
case) and, optionally, a map link (a web address). They are switched off, never deleted: past dinners refer to them. The
two durations (1-180 minutes) are in Settings and apply from the next poll.

## Not included

Prices and who paid whom. That would be a feature of its own.

## Endpoints

| Who | Endpoint |
|-----|----------|
| Everyone | `GET /api/dinner`, `PUT /api/dinner/vote`, `/order`, `/opt-out` |
| Admin | `POST /api/admin/dinner/start`, `/close-voting`, `/close-ordering`; `PUT /api/admin/dinner/visibility` |
| Admin | `GET`, `POST /api/admin/restaurants`; `PUT /api/admin/restaurants/{id}` |
| Admin | `GET`, `PUT /api/admin/settings/dinner` |
