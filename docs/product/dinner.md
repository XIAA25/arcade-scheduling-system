# Dinner

> Recorded: 2026-12-21 · Module: `asso-dinner`

## Decision

### Di-D1 — Same behaviour as v2; improvements later (DECIDED)

## v2 behaviour to reproduce

Source: v2 `README.md`, `app/services/dinner_service.py` and `app/routes/dinner.py`.

1. The admin starts a dinner round. Participants are the players who are **active** (presence ping
   within a time window; v2: 30 min).
2. **Voting phase** (deadline; v2: 30 min): each participant ranks up to three restaurants or opts out.
3. When voting closes, scores are totalled and up to **two** restaurants are shortlisted.
4. **Ordering phase** (deadline; v2: 30 min): participants who still want food choose a shortlisted
   restaurant and enter their exact order.
5. The admin can stop the poll and hide or show the dinner section for non-admin players.
6. Optional Discord reminders.

## Changes required by goal G4 (ASSUMED)

v2 hard-codes the restaurant list (names, map links) and the ranking labels in `app/config.py`. They
are specific to Guillaume's area. For other arcades to use the system, restaurants and timing windows
must become **admin settings**. See [settings and administration](./settings-and-admin.md).

## Open questions

- Which improvements are planned? (Not needed now: "along the way".)
- Do Discord reminders stay?
