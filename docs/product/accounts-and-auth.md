# Accounts and Authentication

> Recorded: 2026-12-21 · Lives in `asso-core` (users), `asso-security` (HTTP security) and `asso-rest` (endpoints) — see [architecture](../../ass-orchestrator/docs/architecture.md)

## Decisions

### Au-D1 — Same as v2 (DECIDED)

v2 behaviour, from `app/routes/auth.py`, `app/routes/admin.py` and `app/database.py`:

| Feature | v2 detail |
|---------|-----------|
| Register / login / logout | Username + password. bcrypt hash. Persistent session token in a cookie |
| Forgot password | The player requests a reset. The **admin approves or denies** it. Approval produces a reset link. **Replaced by Au-D5** |
| Ban / unban | Admin. **Implemented** (Au-D6) |
| Delete user | Admin. **Dropped** (decided 2026-12-22): banning archives a player instead |
| Discord user ID | Optional, set by the player, used for DMs. **Implemented** ([queue Q-D15](./queue.md#q-d15--its-your-turn-as-a-discord-message-decided-2026-12-22-implemented)) |

### Au-D2 — One opt-in to the meta-game at registration (DECIDED)

At registration the player chooses whether to take part in the **meta-game**: the gacha and the
achievements **together, as one choice** (decided 2026-12-21; originally two separate opt-ins). The
choice is **required** in the registration request, with no silent default (implemented in step 1
as `metaGameOptIn`). It can be changed later (Au-D7).

### Au-D3 — Login session: signed token in an HttpOnly cookie, adapted for a LAN (DECIDED 2026-12-21)

The reference project's pattern: a signed JWT (HS256) in **HttpOnly** cookies, a short-lived access
token plus a refresh token. It works with Server-Sent Events, because the browser sends cookies
automatically and `EventSource` cannot set headers.

**Adaptation (KNOWN constraint):** a home arcade is usually reached over plain HTTP
(`http://192.168.x.x`). Browsers refuse cookies marked `Secure` over plain HTTP, and `SameSite=None`
requires `Secure`. Copying the reference project's cookie flags as they are would make login
impossible. So:

- Dashboard and API are served from **one origin**: the dashboard proxies `/api`. No CORS is needed.
- Cookies use `SameSite=Lax`. `Secure` is a deployment setting: off by default for LAN HTTP, on when
  the installation is served over HTTPS.
- With `SameSite=Lax`, cross-site `POST`/`PUT`/`DELETE` requests carry no cookie. That is the CSRF
  protection, so state-changing endpoints must never use `GET`.

Details (endpoints, lifetimes) live in the backend:
[ADR-006](../../ass-orchestrator/docs/decisions/ADR-006-authentication.md).

### Au-D4 — First admin from environment variables (DECIDED 2026-12-21)

On startup, if `ADMIN_USERNAME` / `ADMIN_PASSWORD` are set and no user with that username exists,
the orchestrator creates it with the `ADMIN` role. Nothing is overwritten if the user already
exists.

### Au-D5 — Passwords (DECIDED 2026-12-22, implemented)

- **Changing it:** a player, with their current password and the new one typed twice (on the Account page).
- **Forgotten:** the player asks the admin **in person**, which is what proves who they are. The admin creates a **reset
  code** on the Players page and sends it privately. The player enters it under "Forgot your password?" with a new
  password, and is logged in.
- **A code, not a link:** a link needs the PC's address, and one made on `localhost` would not work on a phone.
- The code works **once**, even when sent several times at once, for **one hour**. A newer code or a password change makes it stop working.
- **Other devices stay logged in** after a change or a reset: logging them out was not worth the extra code.
- **Not for admins** (decided 2026-12-22): an admin owns the PC, and their password is the one in `.env` (Au-D4). It
  cannot be changed or reset in the app, so `.env` always says the right one. `.env` is only read when the account is
  first created: editing it later does not change the password either.

### Au-D6 — Banning (DECIDED 2026-12-22, implemented)

An admin bans a player on the Players page, and can unban them. Accounts are never deleted.

- **The player leaves every queue at once.** A play ends as with a kick (`KICKED`, counted if it reached the minimum
  cycle time), and the seat is offered to the next player.
- **They are logged out on every device** and cannot log in. After the right password the login page says "This account
  is banned". A reset code does not get them in either.
- **They are hidden** from the player picker, and listed under "Banned" on the Players page.
- **Everything is kept:** their past plays, and their username, which nobody else can take.
- **Banning always works**, also while the queues are paused (the free seat is then offered when they resume) or no
  session runs.
- **After an unban** they log in with the same password. They do not get their old places back.
- **An admin cannot be banned:** the only one could then not be unbanned.

### Au-D7 — Switching the meta-game on or off (DECIDED 2026-12-22, implemented)

Everyone, admins too, can change their choice later: "Meta-game" on the Account page (`PUT /api/users/me/meta-game`).

- **Off:** no achievements or gacha, no new unlocks, no coins, not on the leaderboards. Nothing is deleted.
- **On again:** everything is back, and what they played in between counts for achievements. The coins for those cycles
  are never paid ([gacha G-D7](./gacha.md#g-d7--coins-implemented)).

## Changes from v2

### Au-P1 — Admin is a role, not the username `admin` (DECIDED 2026-12-21, implemented)

v2 treats the user named `admin` (case-insensitive) as admin. For other installations (goal G4), the
admin should be a role. That also allows more than one admin.
