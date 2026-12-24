#!/usr/bin/env python3
"""Deep end-to-end test of the whole backend against a running stack (docker compose up).

Goes through every feature over HTTP, with one cookie jar per simulated player, in **real time** (no test
clock): timeouts, the courtesy cooldown, the pause and cycle counting run exactly as in production. Every
check is recorded and the run continues after a failure, so one problem does not hide the others. At the
end it runs the concurrent stress test (queue_e2e.py), checks database invariants with SQL and scans the
backend log for errors.

Standard library only. From the workspace root, with the stack running:

    python e2e/deep_e2e.py

It reads the admin credentials from .env. It ends any running session, restarts the backend container
once (to check that timers survive a restart), creates players and activities named d<run>..., switches
its activities off at the end and leaves the stack resumed with no session running. It runs with the default
queue settings (its waits assume them) and puts back the settings it found at the end. A run takes about
five minutes because of the real waits (the longest is the 2-minute turn-offer timeout).
"""

import http.cookiejar
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

# Docker Desktop's VM steps its wall clock by about 1 s at times (measured: two -1 s steps per minute).
# The backend measures time with the wall clock, so every real-time check keeps this margin.
CLOCK_MARGIN = 1.5
from pathlib import Path

import os
import shlex

# The stack under test. Defaults: the real one. For the test stack (e2e/compose.e2e.yml):
#   E2E_BASE_URL=http://localhost:18080 E2E_DASHBOARD_URL=http://localhost:8081 \
#   E2E_COMPOSE="-p ass-e2e -f docker-compose.yml -f e2e/compose.e2e.yml" python e2e/deep_e2e.py
BASE = os.environ.get("E2E_BASE_URL", "http://localhost:8080")
COMPOSE = ["docker", "compose", *shlex.split(os.environ.get("E2E_COMPOSE", ""))]
ROOT = Path(__file__).resolve().parent.parent
RUN = format(int(time.time()) % 36**6, "x")
PASSWORD = "deep-password"

results = []  # (section, check, passed, detail)
section_name = "setup"


def section(name):
    global section_name
    section_name = name
    print(f"\n== {name}")


def check(description, condition, detail=""):
    results.append((section_name, description, bool(condition), detail))
    print(f"  [{'PASS' if condition else 'FAIL'}] {description}" + ("" if condition else f"  -> {detail}"))
    return bool(condition)


class Response:
    def __init__(self, status, body, headers):
        self.status, self.body, self.headers = status, body, headers

    def set_cookies(self):
        return [value for key, value in self.headers if key.lower() == "set-cookie"]


class Client:
    """One browser with its own cookie jar."""

    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.user_id = None
        self.username = None

    def call(self, method, path, body=None, raw_body=None, headers=None, base=None):
        data = raw_body if raw_body is not None else (json.dumps(body).encode() if body is not None else None)
        request = urllib.request.Request((base or BASE) + path, data=data, method=method)
        if data is not None:
            request.add_header("Content-Type", "application/json")
        for key, value in (headers or {}).items():
            request.add_header(key, value)
        try:
            with self.opener.open(request, timeout=30) as response:
                raw = response.read()
                return Response(response.status, parse(raw, response.headers), list(response.headers.items()))
        except urllib.error.HTTPError as error:
            raw = error.read()
            return Response(error.code, parse(raw, error.headers), list(error.headers.items()))

    def cookie(self, name):
        return next((cookie.value for cookie in self.jar if cookie.name == name), None)


def anonymous(method, path, cookie_header=None):
    """A request without a cookie jar; optionally with a hand-made Cookie header."""
    request = urllib.request.Request(BASE + path, method=method, data=b"" if method == "POST" else None)
    if cookie_header:
        request.add_header("Cookie", cookie_header)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
            return Response(response.status, parse(raw, response.headers), list(response.headers.items()))
    except urllib.error.HTTPError as error:
        raw = error.read()
        return Response(error.code, parse(raw, error.headers), list(error.headers.items()))


def parse(raw, headers):
    if not raw:
        return None
    if "json" in (headers.get("Content-Type") or ""):
        return json.loads(raw)
    return raw.decode(errors="replace")


def instant(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def seconds_between(start, end):
    return (instant(end) - instant(start)).total_seconds()


def detail(response):
    return f"HTTP {response.status} {response.body}"


def names(players):
    return [player["username"] for player in players]


# ---------------------------------------------------------------- helpers bound to this run

def env_values():
    return dict(
        line.split("=", 1) for line in (ROOT / ".env").read_text().splitlines() if "=" in line and not line.startswith("#")
    )


def register(suffix, meta_game=True):
    client = Client()
    username = f"d{RUN}{suffix}"
    response = client.call("POST", "/api/authentication/register", {"username": username, "password": PASSWORD, "metaGameOptIn": meta_game})
    if response.status == 201:
        client.user_id, client.username = response.body["id"], username
    return client, response


def player(suffix):
    client, response = register(suffix)
    if response.status != 201:
        raise RuntimeError(f"could not register {suffix}: {detail(response)}")
    return client


def create_activity(admin, suffix, capacity=1, minimum=0):
    response = admin.call("POST", "/api/admin/activities", {"name": f"d{RUN}-{suffix}", "capacity": capacity, "minimumCycleSeconds": minimum})
    if response.status != 201:
        raise RuntimeError(f"could not create activity {suffix}: {detail(response)}")
    created_activities.append(response.body)
    return response.body


def update_activity(admin, activity, **changes):
    body = {key: activity[key] for key in ("name", "capacity", "minimumCycleSeconds", "enabled")}
    body.update(changes)
    return admin.call("PUT", f"/api/admin/activities/{activity['id']}", body)


def q(activity, action=None):
    return f"/api/activities/{activity['id']}/queue" + (f"/{action}" if action else "")


def admin_q(activity, action, user):
    return f"/api/admin/activities/{activity['id']}/queue/{action}/{user.user_id}"


def queue_of(client, activity):
    return client.call("GET", q(activity)).body


created_activities = []


# ---------------------------------------------------------------- sections

def platform():
    section("1. Platform: Swagger, OpenAPI, error format")
    docs = anonymous("GET", "/api-docs")
    check("OpenAPI document is public", docs.status == 200, detail(docs))
    paths = set(docs.body.get("paths", {})) if isinstance(docs.body, dict) else set()
    expected = {
        "/api/authentication/register", "/api/authentication/login", "/api/authentication/refresh",
        "/api/authentication/logout", "/api/users/me", "/api/activities", "/api/admin/activities",
        "/api/admin/activities/{id}", "/api/activities/{activityId}/queue",
        "/api/activities/{activityId}/queue/join", "/api/activities/{activityId}/queue/accept",
        "/api/activities/{activityId}/queue/skip", "/api/activities/{activityId}/queue/leave",
        "/api/activities/{activityId}/queue/done", "/api/queue/status", "/api/admin/queue/pause",
        "/api/admin/queue/resume", "/api/admin/activities/{activityId}/queue/kick/{userId}",
        "/api/admin/activities/{activityId}/queue/add/{userId}",
        "/api/admin/activities/{activityId}/queue/set-playing/{userId}",
        "/api/admin/activities/{activityId}/queue/prioritize/{userId}", "/api/admin/users",
        "/api/admin/sessions/start", "/api/admin/sessions/end", "/api/sessions", "/api/sessions/current",
        "/api/sessions/{sessionId}", "/api/board", "/api/branding", "/api/admin/branding",
        "/api/admin/branding/logo", "/api/admin/branding/player-address", "/api/admin/backup", "/api/images/{id}",
        "/api/achievements", "/api/admin/achievements",
        "/api/admin/achievements/{id}", "/api/admin/achievements/preview", "/api/admin/achievements/{id}/preview",
        "/api/achievements/prestige", "/api/admin/settings/achievements",
        "/api/achievements/leaderboard", "/api/achievements/players/{userId}",
        "/api/admin/achievements/{id}/candidates", "/api/admin/achievements/{id}/give",
        "/api/achievements/unseen", "/api/achievements/seen", "/api/admin/users/{userId}/coins",
        "/api/admin/users/{userId}/free-pulls", "/api/admin/users/{userId}/creations",
        "/api/gacha/gifts/unseen", "/api/gacha/gifts/seen",
        "/api/achievements/prestige-leaderboard", "/api/gacha/leaderboard", "/api/gacha/players/{userId}",
        "/api/admin/gacha/rarities", "/api/admin/gacha/rarities/{rarityId}/items", "/api/admin/gacha/items",
        "/api/admin/gacha/items/{id}", "/api/admin/gacha/items/{id}/image",
    }
    check("OpenAPI lists every endpoint", expected <= paths, f"missing: {sorted(expected - paths)}")
    swagger = anonymous("GET", "/swagger")
    check("Swagger UI is served", swagger.status == 200, f"HTTP {swagger.status}")
    unauthorized = anonymous("GET", "/api/users/me")
    check(
        "a protected endpoint answers 401 as a problem detail",
        unauthorized.status == 401 and isinstance(unauthorized.body, dict) and unauthorized.body.get("status") == 401,
        detail(unauthorized),
    )


def authentication(admin_username, admin_password):
    section("2. Authentication")
    client, response = register("auth1")
    check("register answers 201 with the user", response.status == 201 and response.body.get("role") == "PLAYER", detail(response))
    cookies = response.set_cookies()
    access = next((c for c in cookies if c.startswith("access_token=")), "")
    refresh = next((c for c in cookies if c.startswith("refresh_token=")), "")
    check("access cookie: HttpOnly, SameSite=Lax, Path=/, not Secure (LAN)",
          "HttpOnly" in access and "SameSite=Lax" in access and "Path=/;" in access and "Secure" not in access, access)
    check("refresh cookie is limited to /api/authentication", "Path=/api/authentication" in refresh, refresh)
    me = client.call("GET", "/api/users/me")
    check("the access cookie authenticates /me", me.status == 200 and me.body.get("username") == client.username, detail(me))

    for label, body, expected in [
        ("missing meta-game choice", {"username": f"d{RUN}x1", "password": PASSWORD}, 400),
        ("username too short", {"username": "ab", "password": PASSWORD, "metaGameOptIn": True}, 400),
        ("username with a space", {"username": "has space", "password": PASSWORD, "metaGameOptIn": True}, 400),
        ("username too long", {"username": "x" * 33, "password": PASSWORD, "metaGameOptIn": True}, 400),
        ("password of 7 characters", {"username": f"d{RUN}x2", "password": "1234567", "metaGameOptIn": True}, 400),
        ("password over 72 bytes", {"username": f"d{RUN}x3", "password": "€" * 25, "metaGameOptIn": True}, 400),
        ("username taken in another case", {"username": client.username.upper(), "password": PASSWORD, "metaGameOptIn": True}, 409),
    ]:
        response = Client().call("POST", "/api/authentication/register", body)
        check(f"register refuses: {label} ({expected})", response.status == expected, detail(response))

    login = Client()
    response = login.call("POST", "/api/authentication/login", {"username": client.username.upper(), "password": PASSWORD})
    check("login is case-insensitive on the username", response.status == 200, detail(response))
    wrong = Client().call("POST", "/api/authentication/login", {"username": client.username, "password": "wrong-password"})
    unknown = Client().call("POST", "/api/authentication/login", {"username": f"d{RUN}nobody", "password": "wrong-password"})
    check("wrong password and unknown user get the same 401 answer",
          wrong.status == unknown.status == 401 and wrong.body.get("detail") == unknown.body.get("detail"),
          f"{detail(wrong)} / {detail(unknown)}")

    refreshed = login.call("POST", "/api/authentication/refresh")
    check("refresh issues a new pair of cookies",
          refreshed.status == 200 and len(refreshed.set_cookies()) == 2, detail(refreshed))
    misuse = anonymous("GET", "/api/users/me", f"access_token={login.cookie('refresh_token')}")
    check("a refresh token is refused as an access token", misuse.status == 401, detail(misuse))
    tampered_token = (login.cookie("access_token") or "x")[:-3] + "abc"
    tampered = anonymous("GET", "/api/users/me", f"access_token={tampered_token}")
    check("a tampered token is refused", tampered.status == 401, detail(tampered))
    logout = login.call("POST", "/api/authentication/logout")
    check("logout answers 204", logout.status == 204, detail(logout))
    after = login.call("GET", "/api/users/me")
    check("after logout, /me is refused", after.status == 401, detail(after))
    no_refresh = login.call("POST", "/api/authentication/refresh")
    check("after logout, refresh is refused", no_refresh.status == 401, detail(no_refresh))

    admin = Client()
    response = admin.call("POST", "/api/authentication/login", {"username": admin_username, "password": admin_password})
    check("the bootstrap admin logs in with role ADMIN", response.status == 200 and response.body.get("role") == "ADMIN", detail(response))
    return admin


def activities(admin):
    section("3. Activities (admin) and what players see")
    viewer = player("view")
    response = admin.call("POST", "/api/admin/activities", {"name": f"  d{RUN}-alpha ", "capacity": 2, "minimumCycleSeconds": 60})
    check("create answers 201, trims the name, starts on",
          response.status == 201 and response.body["name"] == f"d{RUN}-alpha" and response.body["enabled"] is True, detail(response))
    alpha = response.body
    created_activities.append(alpha)
    for label, body in [
        ("an empty name", {"name": "  ", "capacity": 1, "minimumCycleSeconds": 0}),
        ("a 51-character name", {"name": "n" * 51, "capacity": 1, "minimumCycleSeconds": 0}),
        ("capacity 0", {"name": f"d{RUN}-v1", "capacity": 0, "minimumCycleSeconds": 0}),
        ("capacity 101", {"name": f"d{RUN}-v2", "capacity": 101, "minimumCycleSeconds": 0}),
        ("minimum cycle -1", {"name": f"d{RUN}-v3", "capacity": 1, "minimumCycleSeconds": -1}),
        ("minimum cycle 3601", {"name": f"d{RUN}-v4", "capacity": 1, "minimumCycleSeconds": 3601}),
        ("a missing field", {"name": f"d{RUN}-v5", "capacity": 1}),
    ]:
        response = admin.call("POST", "/api/admin/activities", body)
        check(f"create refuses {label} (400)", response.status == 400, detail(response))
    duplicate = admin.call("POST", "/api/admin/activities", {"name": f"D{RUN}-ALPHA", "capacity": 1, "minimumCycleSeconds": 0})
    check("create refuses a name taken in another case (409)", duplicate.status == 409, detail(duplicate))
    beta = create_activity(admin, "beta")
    rename_own = update_activity(admin, alpha, name=f"D{RUN}-Alpha")
    check("an activity may change the case of its own name", rename_own.status == 200, detail(rename_own))
    alpha = rename_own.body
    take_other = update_activity(admin, alpha, name=beta["name"])
    check("an activity may not take another's name (409)", take_other.status == 409, detail(take_other))
    unknown = admin.call("GET", "/api/admin/activities/999999999")
    check("an unknown activity is 404", unknown.status == 404, detail(unknown))
    one = admin.call("GET", f"/api/admin/activities/{alpha['id']}")
    check("admin reads one activity with all fields", one.status == 200 and one.body.get("minimumCycleSeconds") == 60, detail(one))

    off = update_activity(admin, alpha, enabled=False)
    listed = viewer.call("GET", "/api/activities").body
    ours = [a for a in listed if a["name"].lower().startswith(f"d{RUN}")]
    check("players see only activities that are on", off.status == 200 and [a["name"] for a in ours] == [beta["name"]], ours)
    check("players see only id, name, playing and capacity",
          bool(ours) and set(ours[0]) == {"id", "name", "playing", "capacity"}, ours[:1])
    admin_list = [a for a in admin.call("GET", "/api/admin/activities").body if a["name"].lower().startswith(f"d{RUN}")]
    check("admins see every activity, sorted by name", [a["name"] for a in admin_list] == sorted([alpha["name"], beta["name"]], key=str.lower), admin_list)
    on = update_activity(admin, off.body, enabled=True)
    check("an activity can be switched on again", on.status == 200 and on.body["enabled"] is True, detail(on))
    delete = admin.call("DELETE", f"/api/admin/activities/{alpha['id']}")
    check("activities cannot be deleted (405)", delete.status == 405, detail(delete))
    forbidden = viewer.call("POST", "/api/admin/activities", {"name": f"d{RUN}-hack", "capacity": 1, "minimumCycleSeconds": 0})
    check("a player on an admin endpoint gets 403", forbidden.status == 403, detail(forbidden))
    check("anonymous users cannot list activities", anonymous("GET", "/api/activities").status == 401)
    update_activity(admin, on.body, enabled=False)  # keep the shared list clean for the next sections
    update_activity(admin, beta, enabled=False)


def sessions_before_start(admin):
    section("4. Sessions: closed queues without a session, one at a time")
    walker = player("walk")
    gamma = create_activity(admin, "gamma")
    blocked = walker.call("POST", q(gamma, "join"))
    check("without a session, join is refused", blocked.status == 409 and blocked.body.get("detail") == "No session is running", detail(blocked))
    admin_add = admin.call("POST", admin_q(gamma, "add", walker))
    check("without a session, admin add is refused", admin_add.status == 409, detail(admin_add))
    edit = update_activity(admin, gamma, capacity=2)
    check("without a session, activities can still be edited", edit.status == 200, detail(edit))
    current = walker.call("GET", "/api/sessions/current")
    check("without a session, the current session is 404", current.status == 404, detail(current))
    ended = admin.call("POST", "/api/admin/sessions/end")
    check("ending without a session is refused (409)", ended.status == 409, detail(ended))
    started = admin.call("POST", "/api/admin/sessions/start")
    check("start answers a running session", started.status == 200 and started.body.get("running") is True, detail(started))
    again = admin.call("POST", "/api/admin/sessions/start")
    check("a second start is refused (409)", again.status == 409, detail(again))
    forbidden = walker.call("POST", "/api/admin/sessions/start")
    check("players cannot start sessions (403)", forbidden.status == 403, detail(forbidden))
    update_activity(admin, edit.body, enabled=False)
    return started.body


def queue_core(admin):
    section("5. Queue: offers, accept, skip, leave, done, seats, switching")
    a1 = create_activity(admin, "q-one", capacity=1)
    a2 = create_activity(admin, "q-two", capacity=2)
    p1, p2, p3 = player("q1"), player("q2"), player("q3")

    view = p1.call("POST", q(a1, "join"))
    check("joining a free activity offers the seat at once",
          view.status == 200 and names(view.body["offered"]) == [p1.username] and view.body["offered"][0]["offerExpiresAt"], detail(view))
    check("the queue view carries the server time and no pause", view.body.get("now") and view.body.get("pausedSince") is None, view.body)
    view = p2.call("POST", q(a1, "join"))
    check("a later player waits", names(view.body["waiting"]) == [p2.username], view.body)
    twice = p2.call("POST", q(a1, "join"))
    check("joining twice is refused", twice.status == 409 and twice.body.get("detail") == "You are already in this queue", detail(twice))
    no_offer = p2.call("POST", q(a1, "accept"))
    check("accepting without an offer is refused", no_offer.status == 409, detail(no_offer))
    view = p1.call("POST", q(a1, "accept"))
    check("accept starts the play", names(view.body["playing"]) == [p1.username] and view.body["playing"][0]["playStartedAt"], view.body)
    listing = next(a for a in p3.call("GET", "/api/activities").body if a["id"] == a1["id"])
    check("the activity list shows m/n = 1/1", listing["playing"] == 1 and listing["capacity"] == 1, listing)
    leave_playing = p1.call("POST", q(a1, "leave"))
    check("leaving while playing is refused", leave_playing.status == 409, detail(leave_playing))
    p3.call("POST", q(a1, "join"))
    view = p1.call("POST", q(a1, "done"))
    check("done offers the seat to the next player", names(view.body["offered"]) == [p2.username] and not view.body["playing"], view.body)
    view = p2.call("POST", q(a1, "skip"))
    check("skip puts the player behind the next one, skip counter +1",
          names(view.body["offered"]) == [p3.username] and names(view.body["waiting"]) == [p2.username]
          and view.body["waiting"][0]["skipCount"] == 1, view.body)
    view = p3.call("POST", q(a1, "leave"))
    check("declining an offer passes it on", names(view.body["offered"]) == [p2.username], view.body)
    view = p2.call("POST", q(a1, "accept"))
    check("accepting resets the skip counter", view.body["playing"][0]["skipCount"] == 0, view.body)
    p2.call("POST", q(a1, "done"))
    alone = player("q4")
    alone.call("POST", q(a1, "join"))
    view = alone.call("POST", q(a1, "skip"))
    check("skipping with nobody else waiting leaves the queue", not view.body["offered"] and not view.body["waiting"], view.body)

    view = None
    for client in (p1, p2, p3):
        view = client.call("POST", q(a2, "join")).body
    check("two seats are offered at the same time", names(view["offered"]) == [p1.username, p2.username] and names(view["waiting"]) == [p3.username], view)

    # An offer holder is passed over elsewhere (one offer at a time), and becomes eligible after accepting.
    b1 = create_activity(admin, "q-hold", capacity=1)
    view = p1.call("POST", q(b1, "join")).body
    check("a player holding an offer elsewhere is passed over", not view["offered"] and names(view["waiting"]) == [p1.username], view)
    p1.call("POST", q(a2, "accept"))
    view = queue_of(p1, b1)
    check("after accepting, the seat they waited for is offered to them (accept re-offers)",
          names(view["offered"]) == [p1.username], view)
    deadline = seconds_between(view["now"], view["offered"][0]["offerExpiresAt"])
    check("an offer to a player playing elsewhere lasts 30 s", 30 - CLOCK_MARGIN <= deadline <= 30 + CLOCK_MARGIN, deadline)
    p3_wait = player("q5")
    p3_wait.call("POST", q(a2, "join"))
    view = p1.call("POST", q(b1, "accept")).body
    check("accepting while playing elsewhere switches activity", names(view["playing"]) == [p1.username], view)
    other = queue_of(p2, a2)
    check("the seat left behind goes to the next player", p1.username not in names(other["playing"]) and p3.username in names(other["offered"]), other)
    for activity in (a1, a2, b1):
        update_activity(admin, activity, enabled=False)


def fair_queue(admin):
    section("5b. Fair queue: fewest cycles first, forgiven cycles, admin priority")
    fair = create_activity(admin, "fair", capacity=1)
    ann, bob = player("fa"), player("fb")
    # Ann and Bob take turns until each has 5 cycles. Someone is always waiting, so no cooldown starts.
    ann.call("POST", q(fair, "join"))
    ann.call("POST", q(fair, "accept"))
    bob.call("POST", q(fair, "join"))
    current, other = ann, bob
    for _ in range(9):
        current.call("POST", q(fair, "done"))
        other.call("POST", q(fair, "accept"))
        current.call("POST", q(fair, "join"))
        current, other = other, current
    view = queue_of(ann, fair)
    counts = {entry["username"]: entry["cycles"] for entry in view["playing"] + view["waiting"]}
    check("two players taking turns: 5 and 4 cycles, the one with 4 is on the seat",
          counts == {ann.username: 5, bob.username: 4} and names(view["playing"]) == [bob.username], view)

    first, second = player("ff1"), player("ff2")
    view = first.call("POST", q(fair, "join")).body
    check("a late arrival goes first, with the gap beyond 1 below the pace (5) forgiven",
          names(view["waiting"]) == [first.username, ann.username]
          and view["waiting"][0]["cycles"] == 0 and view["waiting"][0]["forgivenCycles"] == 4
          and view["waiting"][0]["catchUps"] == 1, view)
    view = second.call("POST", q(fair, "join")).body
    check("a friend arriving right after is forgiven the same and goes behind the first (order of arrival)",
          names(view["waiting"]) == [first.username, second.username, ann.username]
          and [entry["forgivenCycles"] for entry in view["waiting"]] == [4, 4, 0], view)
    view = admin.call("POST", admin_q(fair, "prioritize", ann)).body
    check("the admin prioritizes Ann: front of the waiting order, marked",
          names(view["waiting"]) == [ann.username, first.username, second.username]
          and [entry["prioritized"] for entry in view["waiting"]] == [True, False, False], view)
    refused = admin.call("POST", admin_q(fair, "prioritize", bob))
    check("a player on the seat cannot be prioritized",
          refused.status == 409 and refused.body.get("detail") == "Only a waiting player can be prioritized", detail(refused))
    forbidden = ann.call("POST", admin_q(fair, "prioritize", ann))
    check("players cannot prioritize (403)", forbidden.status == 403, detail(forbidden))
    view = bob.call("POST", q(fair, "done")).body
    check("the prioritized player gets the next turn", names(view["offered"]) == [ann.username], view)
    view = ann.call("POST", q(fair, "accept")).body
    check("starting to play ends the priority",
          names(view["playing"]) == [ann.username] and view["playing"][0]["prioritized"] is False, view)
    update_activity(admin, fair, enabled=False)


def multipart_file(filename, data):
    """A multipart/form-data body with one part named "file"."""
    boundary = f"----deep{RUN}"
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
            f"Content-Type: application/octet-stream\r\n\r\n").encode() + data + f"\r\n--{boundary}--\r\n".encode()
    return body, {"Content-Type": f"multipart/form-data; boundary={boundary}"}


def raw_get(url):
    """Status, headers and raw bytes (images are not text)."""
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            return response.status, response.headers, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers, error.read()


SETTINGS = "/api/admin/settings/queue"
DEFAULT_QUEUE_SETTINGS = {"turnOfferSeconds": 120, "crossActivityTurnOfferSeconds": 30,
                          "courtesyCooldownSeconds": 10, "maxCatchUpCycles": 1, "coinsPerCycle": 100}


def queue_settings(admin):
    section("5d. Queue settings (admin)")
    viewer = player("settings")
    check("anonymous visitors cannot read the queue settings", anonymous("GET", SETTINGS).status == 401)
    check("players cannot read the queue settings", viewer.call("GET", SETTINGS).status == 403)
    check("players cannot change the queue settings", viewer.call("PUT", SETTINGS, DEFAULT_QUEUE_SETTINGS).status == 403)
    check("the admin reads the queue settings", admin.call("GET", SETTINGS).body == DEFAULT_QUEUE_SETTINGS)
    for body, reason in [
        (dict(DEFAULT_QUEUE_SETTINGS, turnOfferSeconds=29), "between 30 and 600 seconds"),
        (dict(DEFAULT_QUEUE_SETTINGS, turnOfferSeconds=40, crossActivityTurnOfferSeconds=50), "cannot be longer"),
        (dict(DEFAULT_QUEUE_SETTINGS, courtesyCooldownSeconds=301), "between 0 and 300 seconds"),
        (dict(DEFAULT_QUEUE_SETTINGS, maxCatchUpCycles=11), "between 0 and 10 cycles"),
    ]:
        refused = admin.call("PUT", SETTINGS, body)
        check(f"refused: {reason}", refused.status == 400 and reason in refused.body.get("detail", ""), detail(refused))
    incomplete = admin.call("PUT", SETTINGS, {"turnOfferSeconds": 60})
    check("an incomplete body is refused", incomplete.status == 400, detail(incomplete))
    check("refusals stored nothing", admin.call("GET", SETTINGS).body == DEFAULT_QUEUE_SETTINGS)

    changed = {"turnOfferSeconds": 45, "crossActivityTurnOfferSeconds": 15,
               "courtesyCooldownSeconds": 0, "maxCatchUpCycles": 2, "coinsPerCycle": 250}
    saved = admin.call("PUT", SETTINGS, changed)
    check("the admin saves valid settings", saved.status == 200 and saved.body == changed, detail(saved))
    check("players get them with the board", viewer.call("GET", "/api/board").body.get("queueSettings") == changed)
    a1 = create_activity(admin, "settings", capacity=1)
    viewer.call("POST", q(a1, "join"))
    view = queue_of(viewer, a1)
    offer = seconds_between(view["now"], view["offered"][0]["offerExpiresAt"])
    check("the next offer uses the new time to accept", 45 - CLOCK_MARGIN <= offer <= 45 + CLOCK_MARGIN, offer)
    viewer.call("POST", q(a1, "accept"))
    viewer.call("POST", q(a1, "done"))
    again = viewer.call("POST", q(a1, "join"))
    check("a cooldown of 0 lets the player rejoin at once", again.status == 200, detail(again))
    viewer.call("POST", q(a1, "leave"))
    admin.call("PUT", SETTINGS, DEFAULT_QUEUE_SETTINGS)
    update_activity(admin, a1, enabled=False)


def board_branding_dashboard(admin):
    section("5c. Board, branding, images and the dashboard")
    dashboard = os.environ.get("E2E_DASHBOARD_URL") or f"http://localhost:{env_values().get('DASHBOARD_PORT', '80') or '80'}"
    # The board: one consistent read of every activity that is on.
    b1 = create_activity(admin, "board-one", capacity=1)
    b2 = create_activity(admin, "board-two", capacity=2)
    p1, p2 = player("b1"), player("b2")
    p1.call("POST", q(b1, "join"))
    p1.call("POST", q(b1, "accept"))
    p2.call("POST", q(b1, "join"))
    board = p2.call("GET", "/api/board")
    check("the board answers players", board.status == 200, detail(board))
    names_on_board = [activity["name"] for activity in board.body["activities"]]
    check("the board lists only activities that are on, sorted by name",
          names_on_board == sorted(names_on_board, key=str.lower) and b1["name"] in names_on_board
          and all(a["name"] in names_on_board for a in [b1, b2]), names_on_board)
    entry = next(a for a in board.body["activities"] if a["id"] == b1["id"])
    view = queue_of(p2, b1)
    check("an activity on the board shows the same queue as its own queue view",
          names(entry["playing"]) == names(view["playing"]) == [p1.username]
          and names(entry["waiting"]) == names(view["waiting"]) == [p2.username]
          and entry["capacity"] == 1, (entry, view))
    check("the board carries the session and the server time",
          board.body["session"] and board.body["session"]["running"] and board.body.get("now"), board.body)
    check("anonymous visitors cannot read the board", anonymous("GET", "/api/board").status == 401)

    # Branding: public to read, admin to change.
    original = anonymous("GET", "/api/branding").body
    # A logo the installation already has is put back at the end (with a new URL, same bytes).
    original_logo = raw_get(BASE + original["logoUrl"])[2] if isinstance(original, dict) and original.get("logoUrl") else None
    check("anyone can read the branding", isinstance(original, dict) and "primaryColor" in original, original)
    try:
        changed = admin.call("PUT", "/api/admin/branding",
                             {"name": f"Deep {RUN}", "primaryColor": "#F97316", "secondaryColor": "#0EA5E9", "currencyName": "burgers"})
        check("the admin changes the name and both colours (stored in lower case)",
              changed.status == 200 and changed.body["name"] == f"Deep {RUN}" and changed.body["primaryColor"] == "#f97316"
              and changed.body["secondaryColor"] == "#0ea5e9", detail(changed))
        bad = admin.call("PUT", "/api/admin/branding", {"name": "x", "primaryColor": "orange", "secondaryColor": "#000000", "currencyName": "x"})
        check("a colour that is not #rrggbb is refused", bad.status == 400, detail(bad))
        check("players cannot change the branding",
              p1.call("PUT", "/api/admin/branding", {"name": "x", "primaryColor": "#000000", "secondaryColor": "#000000", "currencyName": "x"}).status == 403)

        png = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A]) + b"\x00\x00\x00\x0dIHDR" + bytes(20)
        body, headers = multipart_file("logo.png", png)
        uploaded = admin.call("PUT", "/api/admin/branding/logo", raw_body=body, headers=headers)
        logo_url = (uploaded.body or {}).get("logoUrl") if isinstance(uploaded.body, dict) else None
        check("the admin uploads a PNG logo", uploaded.status == 200 and logo_url, detail(uploaded))
        status, image_headers, data = raw_get(BASE + logo_url)
        check("the logo is served as image/png with its exact bytes",
              status == 200 and image_headers.get("Content-Type") == "image/png" and data == png, (status, image_headers.get("Content-Type")))
        check("the logo may be cached for a year (its bytes never change)",
              "immutable" in (image_headers.get("Cache-Control") or "") and "max-age=31536000" in image_headers.get("Cache-Control", ""),
              image_headers.get("Cache-Control"))
        body, headers = multipart_file("logo.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>')
        svg = admin.call("PUT", "/api/admin/branding/logo", raw_body=body, headers=headers)
        check("an SVG logo is refused", svg.status == 400 and "PNG, JPEG and WebP" in str(svg.body), detail(svg))
        body, headers = multipart_file("big.png", png + bytes(5 * 1024 * 1024))
        too_large = admin.call("PUT", "/api/admin/branding/logo", raw_body=body, headers=headers)
        check("a logo over 5 MB is refused with 413 and a clear message",
              too_large.status == 413 and "at most 5 MB" in str(too_large.body), detail(too_large))
        body, headers = multipart_file("huge.png", png + bytes(int(6.5 * 1024 * 1024)))
        huge = admin.call("PUT", "/api/admin/branding/logo", raw_body=body, headers=headers)
        check("an upload over the server's multipart limit (6 MB) is refused with 413 before it is read",
              huge.status == 413, detail(huge))
        body, headers = multipart_file("logo2.png", png + b"second")
        replaced = admin.call("PUT", "/api/admin/branding/logo", raw_body=body, headers=headers)
        check("replacing the logo gives a new URL and deletes the old image",
              replaced.status == 200 and replaced.body["logoUrl"] != logo_url and raw_get(BASE + logo_url)[0] == 404,
              detail(replaced))

        # The dashboard: the app on DASHBOARD_PORT, forwarding /api to the backend.
        status, page_headers, page = raw_get(dashboard + "/")
        check("the dashboard serves the app", status == 200 and b'<div id="root">' in page, status)
        check("the dashboard sends its security headers and never caches the page",
              page_headers.get("X-Content-Type-Options") == "nosniff" and page_headers.get("X-Frame-Options") == "DENY"
              and page_headers.get("Cache-Control") == "no-cache", dict(page_headers))
        status, _, deep_page = raw_get(dashboard + "/admin/branding")
        check("any screen's address serves the app (single-page fallback)", status == 200 and b'<div id="root">' in deep_page, status)
        via_dashboard = json.loads(raw_get(dashboard + "/api/branding")[2])
        check("the dashboard forwards /api to the backend", via_dashboard.get("name") == f"Deep {RUN}", via_dashboard)
        logged_in = Client()
        login = logged_in.call("POST", "/api/authentication/login", {"username": p1.username, "password": PASSWORD}, base=dashboard)
        me = logged_in.call("GET", "/api/users/me", base=dashboard)
        check("logging in through the dashboard works (cookies on the dashboard's origin)",
              login.status == 200 and me.status == 200 and me.body["username"] == p1.username, (detail(login), detail(me)))
        body, headers = multipart_file("over-nginx.png", png + bytes(int(8.5 * 1024 * 1024)))
        over_nginx = admin.call("PUT", "/api/admin/branding/logo", raw_body=body, headers=headers, base=dashboard)
        check("an upload over 8 MB is stopped by the dashboard's proxy (413)", over_nginx.status == 413, detail(over_nginx))
    finally:
        if original_logo is not None:
            body, headers = multipart_file("logo", original_logo)
            admin.call("PUT", "/api/admin/branding/logo", raw_body=body, headers=headers)
        else:
            admin.call("DELETE", "/api/admin/branding/logo")
        admin.call("PUT", "/api/admin/branding", {"name": original["name"], "primaryColor": original["primaryColor"],
                                                  "secondaryColor": original["secondaryColor"],
                                                  "currencyName": original["currencyName"]})
    restored = anonymous("GET", "/api/branding").body
    check("the branding is restored to what it was", restored["name"] == original["name"]
          and restored["primaryColor"] == original["primaryColor"]
          and restored["secondaryColor"] == original["secondaryColor"], restored)
    update_activity(admin, b1, enabled=False)
    update_activity(admin, b2, enabled=False)


def real_time(admin):
    section("6. Real time: cooldown, cross-activity expiry, cycles, pause")
    c1 = create_activity(admin, "rt-cool", capacity=1)
    c2 = create_activity(admin, "rt-other", capacity=1)
    cooler = player("rt1")
    cooler.call("POST", q(c1, "join"))
    cooler.call("POST", q(c1, "accept"))
    cooler.call("POST", q(c1, "done"))
    blocked = cooler.call("POST", q(c1, "join"))
    check("after done with nobody waiting, rejoining is blocked by the cooldown",
          blocked.status == 409 and blocked.body.get("detail", "").startswith("Courtesy cooldown: "), detail(blocked))
    other = cooler.call("POST", q(c2, "join"))
    check("the cooldown is per activity", other.status == 200, detail(other))
    cooler.call("POST", q(c2, "leave"))
    time.sleep(10 + CLOCK_MARGIN)
    rejoin = cooler.call("POST", q(c1, "join"))
    check("after 10 s the player can rejoin", rejoin.status == 200, detail(rejoin))
    cooler.call("POST", q(c1, "leave"))

    # Cross-activity offer ignored for 30 s: the scheduler skips it, the current play goes on.
    x_play = create_activity(admin, "rt-play", capacity=1)
    x_offer = create_activity(admin, "rt-offer", capacity=1)
    busy, next_one = player("rt2"), player("rt3")
    busy.call("POST", q(x_play, "join"))
    busy.call("POST", q(x_play, "accept"))
    busy.call("POST", q(x_offer, "join"))
    next_one.call("POST", q(x_offer, "join"))
    time.sleep(30 + 2 * CLOCK_MARGIN)
    view = queue_of(next_one, x_offer)
    check("an ignored cross-activity offer expires after 30 s and moves on",
          names(view["offered"]) == [next_one.username] and names(view["waiting"]) == [busy.username], view)
    check("…and the player's current play goes on", names(queue_of(busy, x_play)["playing"]) == [busy.username])

    # Cycles: a play shorter than the minimum does not count; a longer one does. Margins stay above 1 s:
    # the backend measures plays with the wall clock, and Docker Desktop's VM steps it by about 1 s at times.
    timed = create_activity(admin, "rt-cycle", capacity=1, minimum=3)
    gamer = player("rt4")
    for label, action, pause_after in [
        ("join", "join", 0), ("accept", "accept", 1.5), ("done after 1.5 s", "done", 10 + CLOCK_MARGIN),
        ("join again after the cooldown", "join", 0), ("accept again", "accept", 6), ("done after 6 s", "done", 0),
    ]:
        response = gamer.call("POST", q(timed, action))
        check(f"cycle test step: {label}", response.status == 200, detail(response))
        time.sleep(pause_after)
    totals = [t for t in gamer.call("GET", "/api/sessions/current").body["totals"]
              if t["userId"] == gamer.user_id and t["activityId"] == timed["id"]]
    check("only the play that reached the 3 s minimum counts (1 cycle, about 6 s)",
          len(totals) == 1 and totals[0]["cycles"] == 1 and 6 - CLOCK_MARGIN <= totals[0]["playedSeconds"] <= 6 + CLOCK_MARGIN, totals)

    # Pause: actions refused, deadlines and play time stand still.
    paused_activity = create_activity(admin, "rt-pause", capacity=1)
    waiting_activity = create_activity(admin, "rt-pause2", capacity=1)
    holder, pauser, extra = player("rt5"), player("rt6"), player("rt7")
    pauser.call("POST", q(paused_activity, "join"))
    pauser.call("POST", q(paused_activity, "accept"))
    holder.call("POST", q(waiting_activity, "join"))
    extra.call("POST", q(waiting_activity, "join"))
    before = queue_of(holder, waiting_activity)["offered"][0]["offerExpiresAt"]
    time.sleep(2)
    pause = admin.call("POST", "/api/admin/queue/pause")
    check("pause answers paused", pause.status == 200 and pause.body.get("paused") is True, detail(pause))
    again = admin.call("POST", "/api/admin/queue/pause")
    check("pausing twice keeps the first pause time", again.body.get("pausedSince") == pause.body.get("pausedSince"), detail(again))
    for action in ("join", "leave", "accept", "skip", "done"):
        response = extra.call("POST", q(waiting_activity, action))
        check(f"while paused, {action} is refused", response.status == 409 and response.body.get("detail") == "The queues are paused", detail(response))
    for action in ("kick", "add", "set-playing"):
        response = admin.call("POST", admin_q(waiting_activity, action, extra))
        check(f"while paused, admin {action} is refused", response.status == 409, detail(response))
    edit = update_activity(admin, waiting_activity, capacity=2)
    check("while paused, activity edits are refused", edit.status == 409, detail(edit))
    create = admin.call("POST", "/api/admin/activities", {"name": f"d{RUN}-rt-new", "capacity": 1, "minimumCycleSeconds": 0})
    check("while paused, creating an activity stays possible", create.status == 201, detail(create))
    if create.status == 201:
        created_activities.append(create.body)
    status = extra.call("GET", "/api/queue/status").body
    view = queue_of(extra, waiting_activity)
    check("players see the pause (status and queue view)", status.get("paused") is True and view.get("pausedSince"), (status, view.get("pausedSince")))
    forbidden = extra.call("POST", "/api/admin/queue/resume")
    check("players cannot resume (403)", forbidden.status == 403, detail(forbidden))
    time.sleep(6)
    resume = admin.call("POST", "/api/admin/queue/resume")
    check("resume answers running", resume.status == 200 and resume.body.get("paused") is False, detail(resume))
    twice = admin.call("POST", "/api/admin/queue/resume")
    check("resuming while running changes nothing", twice.status == 200 and twice.body.get("paused") is False, detail(twice))
    after = queue_of(holder, waiting_activity)["offered"][0]["offerExpiresAt"]
    shift = seconds_between(before, after)
    check("the offer deadline moved later by the pause (about 6-7 s)", 6 - CLOCK_MARGIN <= shift <= 8 + CLOCK_MARGIN, shift)
    time.sleep(2)
    pauser.call("POST", q(paused_activity, "done"))
    totals = [t for t in pauser.call("GET", "/api/sessions/current").body["totals"]
              if t["userId"] == pauser.user_id and t["activityId"] == paused_activity["id"]]
    check("time spent paused does not count as play time (about 4 s, not 10)",
          len(totals) == 1 and 4 - CLOCK_MARGIN <= totals[0]["playedSeconds"] <= 4 + CLOCK_MARGIN, totals)
    for activity in (c1, c2, x_play, x_offer, timed, paused_activity, waiting_activity):
        update_activity(admin, activity, enabled=False)


def admin_actions(admin):
    section("7. Admin actions, switch-off and capacity")
    users = admin.call("GET", "/api/admin/users")
    check("admins list users sorted by username", users.status == 200 and users.body == sorted(users.body, key=lambda u: u["username"].lower()), detail(users)[:200])
    k1 = create_activity(admin, "ad-one", capacity=1, minimum=1)
    a, b, c = player("ad1"), player("ad2"), player("ad3")
    check("players cannot list users (403)", a.call("GET", "/api/admin/users").status == 403)
    view = admin.call("POST", admin_q(k1, "add", a)).body
    check("admin add puts the player in and offers the free seat", names(view["offered"]) == [a.username], view)
    dup = admin.call("POST", admin_q(k1, "add", a))
    check("adding someone already in the queue is refused", dup.status == 409, detail(dup))
    ghost = admin.call("POST", f"/api/admin/activities/{k1['id']}/queue/add/999999999")
    check("adding an unknown user is 404", ghost.status == 404, detail(ghost))
    admin.call("POST", admin_q(k1, "add", b))
    view = admin.call("POST", admin_q(k1, "set-playing", a)).body
    check("set-playing turns the player's offer into a play", names(view["playing"]) == [a.username], view)
    full = admin.call("POST", admin_q(k1, "set-playing", c))
    check("set-playing without a free seat is refused", full.status == 409 and full.body.get("detail") == "No free seat: kick someone first", detail(full))
    already = admin.call("POST", admin_q(k1, "set-playing", a))
    check("set-playing someone already playing there is refused", already.status == 409, detail(already))
    time.sleep(1 + 2 * CLOCK_MARGIN)  # the kicked play must clearly reach the 1 s minimum
    view = admin.call("POST", admin_q(k1, "kick", a)).body
    check("kicking a player ends the play and offers the seat to the next", not view["playing"] and names(view["offered"]) == [b.username], view)
    view = admin.call("POST", admin_q(k1, "kick", b)).body
    check("kicking an offer holder removes them", not view["offered"], view)
    missing = admin.call("POST", admin_q(k1, "kick", b))
    check("kicking someone not in the queue is refused", missing.status == 409, detail(missing))
    kicked = [t for t in a.call("GET", "/api/sessions/current").body["totals"] if t["userId"] == a.user_id and t["activityId"] == k1["id"]]
    check("a kicked play that reached the minimum counts", len(kicked) == 1 and kicked[0]["cycles"] == 1, kicked)

    k2 = create_activity(admin, "ad-two", capacity=1)
    c.call("POST", q(k2, "join"))
    c.call("POST", q(k2, "accept"))
    view = admin.call("POST", admin_q(k1, "set-playing", c)).body
    check("set-playing someone who plays elsewhere switches them", names(view["playing"]) == [c.username] and not queue_of(c, k2)["playing"], view)

    # Switch-off ends plays and empties the queue; capacity changes.
    s1 = create_activity(admin, "ad-seats", capacity=2)
    d, e, f = player("ad4"), player("ad5"), player("ad6")
    for client in (d, e):
        client.call("POST", q(s1, "join"))
        client.call("POST", q(s1, "accept"))
    f.call("POST", q(s1, "join"))
    lowered = update_activity(admin, s1, capacity=1)
    view = queue_of(f, s1)
    check("lowering the capacity keeps current players", lowered.status == 200 and len(view["playing"]) == 2 and not view["offered"], view)
    d.call("POST", q(s1, "done"))
    view = queue_of(f, s1)
    check("…and offers nothing until enough seats are free", len(view["playing"]) == 1 and not view["offered"], view)
    raised = update_activity(admin, lowered.body, capacity=3)
    view = queue_of(f, s1)
    check("raising the capacity offers the new seats at once", raised.status == 200 and names(view["offered"]) == [f.username], view)
    switched_off = update_activity(admin, raised.body, enabled=False)
    gone = f.call("GET", q(s1))
    check("switching an activity off empties its queue and hides it", switched_off.status == 200 and gone.status == 404, detail(gone))
    for activity in (k1, k2):
        update_activity(admin, activity, enabled=False)


def session_end_and_history(admin, session):
    section("8. Session end and history")
    h1 = create_activity(admin, "hist", capacity=1)
    h2 = create_activity(admin, "hist2", capacity=2)
    stay, wait, hold = player("h1"), player("h2"), player("h3")
    stay.call("POST", q(h1, "join"))
    stay.call("POST", q(h1, "accept"))
    wait.call("POST", q(h1, "join"))
    hold.call("POST", q(h2, "join"))
    time.sleep(2)
    pause = admin.call("POST", "/api/admin/queue/pause")
    time.sleep(3)
    ended = admin.call("POST", "/api/admin/sessions/end")
    check("ending a session (even while paused) answers the ended session", ended.status == 200 and ended.body.get("running") is False and pause.status == 200, detail(ended))
    check("ending clears the pause", admin.call("GET", "/api/queue/status").body.get("paused") is False)
    for activity in (h1, h2):
        view = queue_of(stay, activity)
        check(f"after the end, {activity['name']} is empty", not view["playing"] and not view["offered"] and not view["waiting"], view)
    refused = wait.call("POST", q(h1, "join"))
    check("after the end, queues are closed", refused.status == 409 and refused.body.get("detail") == "No session is running", detail(refused))
    history = stay.call("GET", f"/api/sessions/{session['id']}").body
    ended_play = [t for t in history["totals"] if t["userId"] == stay.user_id and t["activityId"] == h1["id"]]
    check("the play ended by the session end counts only up to the pause (about 2 s)",
          len(ended_play) == 1 and 2 - CLOCK_MARGIN <= ended_play[0]["playedSeconds"] <= 2 + CLOCK_MARGIN, ended_play)
    ours = [t for t in history["totals"] if t["username"].startswith(f"d{RUN}")]
    check("the history is sorted by username, then activity",
          ours == sorted(ours, key=lambda t: (t["username"].lower(), t["activityName"].lower())), ours[:3])
    check("the history only holds counted plays (every total has at least 1 cycle)", all(t["cycles"] >= 1 for t in history["totals"]))
    listing = stay.call("GET", "/api/sessions").body
    check("the session list is newest first and holds this session", listing and listing[0]["id"] == session["id"], listing[:2])
    current = stay.call("GET", "/api/sessions/current")
    check("after the end there is no current session", current.status == 404, detail(current))
    restarted = admin.call("POST", "/api/admin/sessions/start").body
    fresh = stay.call("GET", "/api/sessions/current").body
    check("a new session starts at zero", fresh["session"]["id"] == restarted["id"] and fresh["totals"] == [], fresh)
    update_activity(admin, h1, enabled=False)
    update_activity(admin, h2, enabled=False)


def timeout_across_restart(admin):
    section("9. Turn-offer timeout (120 s) across a backend restart")
    t1 = create_activity(admin, "timeout", capacity=1)
    first, second = player("t1"), player("t2")
    first.call("POST", q(t1, "join"))
    second.call("POST", q(t1, "join"))
    view = queue_of(first, t1)
    deadline = seconds_between(view["now"], view["offered"][0]["offerExpiresAt"])
    check("a normal offer lasts 120 s", 120 - CLOCK_MARGIN <= deadline <= 120 + CLOCK_MARGIN, deadline)
    started = time.monotonic()
    check_settings_after_restart = settings_across_restart(admin)
    time.sleep(10)
    subprocess.run([*COMPOSE, "restart", "orchestrator"], cwd=ROOT, check=True, capture_output=True)
    while True:
        try:
            if urllib.request.urlopen(BASE + "/api-docs", timeout=2).status == 200:
                break
        except Exception:
            time.sleep(1)
    print(f"  backend restarted ({time.monotonic() - started:.0f} s in)")
    check("logins survive the restart", first.call("GET", "/api/users/me").status == 200)
    check_settings_after_restart()
    time.sleep(max(0, 120 - 4 * CLOCK_MARGIN - (time.monotonic() - started)))
    check("shortly before 120 s the offer is still open", names(queue_of(second, t1)["offered"]) == [first.username])
    time.sleep(max(0, 120 + 4 * CLOCK_MARGIN - (time.monotonic() - started)))
    view = queue_of(second, t1)
    check("shortly after 120 s the expired offer moved on (scheduler, after a restart)",
          names(view["offered"]) == [second.username] and names(view["waiting"]) == [first.username] and view["waiting"][0]["skipCount"] == 1, view)
    update_activity(admin, t1, enabled=False)


def settings_across_restart(admin):
    """Called while the backend restarts in section 9: a changed setting is read back from the database."""
    changed = dict(DEFAULT_QUEUE_SETTINGS, courtesyCooldownSeconds=7)
    admin.call("PUT", SETTINGS, changed)
    return lambda: (
        check("queue settings survive a backend restart", admin.call("GET", SETTINGS).body == changed),
        admin.call("PUT", SETTINGS, DEFAULT_QUEUE_SETTINGS),
    )


def stress_and_database():
    section("10. HTTP stress, database invariants and backend log")
    run = subprocess.run([sys.executable, "-I", str(ROOT / "e2e" / "queue_e2e.py"), "--base-url", BASE,
                          "--players", "40", "--actions-per-player", "200"],
                         cwd=ROOT, capture_output=True, text=True)
    print("  " + run.stdout.strip().replace("\n", "\n  "))
    check("queue_e2e.py (functional + 40-player stress) passes", run.returncode == 0 and "E2E: PASSED" in run.stdout, run.stdout[-300:] + run.stderr[-300:])

    def sql(query):
        out = subprocess.run([*COMPOSE, "exec", "-T", "db", "psql", "-U", "arcade", "-d", "arcade", "-tAc", query],
                             cwd=ROOT, capture_output=True, text=True)
        return out.stdout.strip()

    for label, query in [
        ("nobody plays on two activities", "SELECT count(*) FROM (SELECT user_id FROM queue_entry WHERE status='PLAYING' GROUP BY 1 HAVING count(*)>1) x"),
        ("nobody holds two offers", "SELECT count(*) FROM (SELECT user_id FROM queue_entry WHERE status='OFFERED' GROUP BY 1 HAVING count(*)>1) x"),
        ("no activity over capacity", "SELECT count(*) FROM queue_activity a WHERE (SELECT count(*) FROM queue_entry e WHERE e.activity_id=a.id AND e.status<>'WAITING') > a.capacity"),
        ("no duplicate queue entries", "SELECT count(*) FROM (SELECT activity_id, user_id FROM queue_entry GROUP BY 1,2 HAVING count(*)>1) x"),
        ("no duplicate cooldowns", "SELECT count(*) FROM (SELECT user_id, activity_id FROM queue_cooldown GROUP BY 1,2 HAVING count(*)>1) x"),
        ("at most one running session", "SELECT GREATEST(count(*) - 1, 0) FROM queue_arcade_session WHERE ended_at IS NULL"),
        ("no entries in switched-off activities", "SELECT count(*) FROM queue_entry e JOIN queue_activity a ON a.id = e.activity_id WHERE NOT a.enabled"),
        ("every play of this run has a session", f"SELECT count(*) FROM queue_play p JOIN app_user u ON u.id = p.user_id WHERE p.session_id IS NULL AND u.username LIKE 'd{RUN}%'"),
        ("no play longer than its own start-to-end span", "SELECT count(*) FROM queue_play WHERE played_seconds > EXTRACT(EPOCH FROM ended_at - started_at) + 1"),
        ("no duplicate fairness credits", "SELECT count(*) FROM (SELECT session_id, user_id, activity_id FROM queue_fairness_credit GROUP BY 1,2,3 HAVING count(*)>1) x"),
        ("nobody playing is marked prioritized", "SELECT count(*) FROM queue_entry WHERE prioritized AND status = 'PLAYING'"),
        ("forgiven cycles and catch-ups never negative", "SELECT count(*) FROM queue_fairness_credit WHERE forgiven_cycles < 0 OR catch_ups < 0"),
        ("exactly one branding row", "SELECT abs(count(*) - 1) FROM branding"),
        ("no image left behind without a reference", "SELECT count(*) FROM image i WHERE NOT EXISTS (SELECT 1 FROM branding b WHERE b.logo_image_id = i.id)"),
    ]:
        value = sql(query)
        check(f"database: {label}", value == "0", f"{value} violations")
    reasons = sql(f"SELECT string_agg(DISTINCT end_reason, ',') FROM queue_play p JOIN app_user u ON u.id = p.user_id WHERE u.username LIKE 'd{RUN}%'")
    expected = {"DONE", "KICKED", "SWITCHED_ACTIVITY", "ACTIVITY_SWITCHED_OFF", "SESSION_ENDED"}
    check("every way a play can end was exercised", expected <= set(reasons.split(",")), reasons)
    logs = subprocess.run([*COMPOSE, "logs", "--since", "20m", "orchestrator"], cwd=ROOT, capture_output=True, text=True).stdout
    errors = [line for line in logs.splitlines() if " ERROR " in line or "Exception" in line]
    check("the backend logged no errors or exceptions", not errors, errors[:3])


def main():
    values = env_values()
    print(f"Deep E2E run {RUN} against {BASE}")
    admin = Client()
    response = admin.call("POST", "/api/authentication/login", {"username": values["ADMIN_USERNAME"], "password": values["ADMIN_PASSWORD"]})
    if response.status != 200:
        print(f"cannot log in as admin: {detail(response)}")
        return 2
    admin.call("POST", "/api/admin/queue/resume")
    admin.call("POST", "/api/admin/sessions/end")  # start from "no session running"
    # The waits below assume the default queue settings: run with them, put back what was found at the end.
    original_settings = admin.call("GET", SETTINGS).body
    admin.call("PUT", SETTINGS, DEFAULT_QUEUE_SETTINGS)
    try:
        platform()
        admin = authentication(values["ADMIN_USERNAME"], values["ADMIN_PASSWORD"]) or admin
        activities(admin)
        session = sessions_before_start(admin)
        queue_core(admin)
        fair_queue(admin)
        queue_settings(admin)
        board_branding_dashboard(admin)
        real_time(admin)
        admin_actions(admin)
        session_end_and_history(admin, session)
        timeout_across_restart(admin)
        admin.call("POST", "/api/admin/sessions/end")
        stress_and_database()
    except Exception as exc:  # a crash in the script itself is reported, not hidden
        check("the deep E2E script ran to the end", False, f"{type(exc).__name__}: {exc}")
    finally:
        admin.call("POST", "/api/admin/queue/resume")
        admin.call("POST", "/api/admin/sessions/end")
        restored = admin.call("PUT", SETTINGS, original_settings)
        if restored.status != 200:
            print(f"  WARNING: the queue settings could not be put back: {detail(restored)}")
        for activity in created_activities:
            body = {key: activity[key] for key in ("name", "capacity", "minimumCycleSeconds")}
            body["enabled"] = False
            admin.call("PUT", f"/api/admin/activities/{activity['id']}", body)

    failed = [r for r in results if not r[2]]
    print(f"\n== Summary: {len(results) - len(failed)}/{len(results)} checks passed")
    for section_title, description, _, failure in failed:
        print(f"  FAIL [{section_title}] {description}: {failure}")
    print("DEEP E2E:", "PASSED" if not failed else "FAILED")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
