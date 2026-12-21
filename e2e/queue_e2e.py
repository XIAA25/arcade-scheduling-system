#!/usr/bin/env python3
"""End-to-end test of the queue against a running stack (docker compose up).

Drives the real backend over HTTP, with one cookie jar per simulated player, like separate phones:

1. A functional scenario covering every queue action and its error answers.
2. An HTTP stress run: many players firing random actions at the same moment, plus an admin kicking,
   adding, setting players playing and pausing, while a checker polls the queues. Afterwards, with
   everything quiet, the cross-activity invariants are checked.

Standard library only. Usage, from the workspace root:

    python e2e/queue_e2e.py                      # http://localhost:8080, admin credentials from .env
    python e2e/queue_e2e.py --base-url http://192.168.1.10:8080

It creates players and activities named e2e<run>...; activities cannot be deleted, so it switches its own
activities off at the end. It starts a fresh session (ending one that is running) and ends it when done. The accept timeout (2 minutes) is not exercised here: the backend's integration
tests cover it with an adjustable clock.
"""

import argparse
import http.cookiejar
import json
import os
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path

PASSWORD = "e2e-password"
ACTIONS = ["join", "join", "leave", "accept", "accept", "skip", "done"]


class Client:
    """One browser: its own cookie jar, so each player stays logged in independently."""

    def __init__(self, base_url):
        self.base_url = base_url
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.base_url + path, data=data, method=method)
        if data is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with self.opener.open(request, timeout=30) as response:
                raw = response.read()
                return response.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as error:
            raw = error.read()
            return error.code, json.loads(raw) if raw else None


class Failure(Exception):
    pass


def expect(condition, message):
    if not condition:
        raise Failure(message)


def expect_status(result, status, what):
    expect(result[0] == status, f"{what}: expected HTTP {status}, got {result[0]} {result[1]}")
    return result[1]


def names(players):
    return [player["username"] for player in players]


def seconds_between(start, end):
    return (datetime.fromisoformat(end.replace("Z", "+00:00")) - datetime.fromisoformat(start.replace("Z", "+00:00"))).total_seconds()


def admin_credentials(args):
    username, password = args.admin_username, args.admin_password
    env_file = Path(__file__).resolve().parent.parent / ".env"
    if (not username or not password) and env_file.exists():
        values = dict(
            line.split("=", 1) for line in env_file.read_text().splitlines() if "=" in line and not line.startswith("#")
        )
        username = username or values.get("ADMIN_USERNAME", "").strip()
        password = password or values.get("ADMIN_PASSWORD", "").strip()
    expect(username and password, "admin credentials missing: pass --admin-username/--admin-password or set them in .env")
    return username, password


class Stack:
    def __init__(self, base_url, run):
        self.base_url = base_url
        self.run = run
        self.created_activities = []

    def admin(self, username, password):
        client = Client(self.base_url)
        expect_status(client.call("POST", "/api/authentication/login", {"username": username, "password": password}), 200, "admin login")
        return client

    def player(self, suffix):
        client = Client(self.base_url)
        username = f"e2e{self.run}{suffix}"
        expect_status(
            client.call("POST", "/api/authentication/register", {"username": username, "password": PASSWORD, "metaGameOptIn": False}),
            201,
            f"register {username}",
        )
        return client

    def activity(self, admin, suffix, capacity, minimum_cycle_seconds=0):
        body = {"name": f"e2e{self.run}-{suffix}", "capacity": capacity, "minimumCycleSeconds": minimum_cycle_seconds}
        activity = expect_status(admin.call("POST", "/api/admin/activities", body), 201, f"create activity {suffix}")
        self.created_activities.append(activity)
        return activity

    def switch_off_created_activities(self, admin):
        for activity in self.created_activities:
            body = {key: activity[key] for key in ("name", "capacity", "minimumCycleSeconds")}
            body["enabled"] = False
            admin.call("PUT", f"/api/admin/activities/{activity['id']}", body)


def queue_path(activity_id, action=None):
    return f"/api/activities/{activity_id}/queue" + (f"/{action}" if action else "")


def admin_queue_path(activity_id, action, user_id):
    return f"/api/admin/activities/{activity_id}/queue/{action}/{user_id}"


def functional_scenario(stack, admin):
    a = stack.activity(admin, "one-seat", 1)
    b = stack.activity(admin, "two-seats", 2)
    p1, p2, p3 = stack.player("f1"), stack.player("f2"), stack.player("f3")
    u1, u2, u3 = (f"e2e{stack.run}f{index}" for index in (1, 2, 3))

    queue = expect_status(p1.call("POST", queue_path(a["id"], "join")), 200, "p1 joins A")
    expect(names(queue["offered"]) == [u1], f"p1 should hold the seat offer: {queue}")
    queue = expect_status(p2.call("POST", queue_path(a["id"], "join")), 200, "p2 joins A")
    expect(names(queue["waiting"]) == [u2], f"p2 should wait: {queue}")

    queue = expect_status(p1.call("POST", queue_path(a["id"], "accept")), 200, "p1 accepts")
    expect(names(queue["playing"]) == [u1] and queue["playing"][0]["playStartedAt"], f"p1 should play: {queue}")
    listing = expect_status(p3.call("GET", "/api/activities"), 200, "activity list")
    entry = next(activity for activity in listing if activity["id"] == a["id"])
    expect(entry["playing"] == 1 and entry["capacity"] == 1, f"A should show 1/1: {entry}")

    expect_status(p3.call("POST", queue_path(a["id"], "join")), 200, "p3 joins A")
    queue = expect_status(p1.call("POST", queue_path(a["id"], "done")), 200, "p1 done")
    expect(names(queue["offered"]) == [u2] and names(queue["waiting"]) == [u3], f"p2 offered, p3 waiting: {queue}")

    queue = expect_status(p2.call("POST", queue_path(a["id"], "skip")), 200, "p2 skips")
    expect(names(queue["offered"]) == [u3], f"p3 should get the offer: {queue}")
    expect(names(queue["waiting"]) == [u2] and queue["waiting"][0]["skipCount"] == 1, f"p2 behind with 1 skip: {queue}")

    expect_status(p3.call("POST", queue_path(a["id"], "accept")), 200, "p3 accepts")
    queue = expect_status(p3.call("POST", queue_path(a["id"], "done")), 200, "p3 done")
    expect(names(queue["offered"]) == [u2], f"p2 offered again: {queue}")
    queue = expect_status(p2.call("POST", queue_path(a["id"], "leave")), 200, "p2 declines")
    expect(not queue["offered"] and not queue["waiting"] and not queue["playing"], f"A should be empty: {queue}")

    problem = expect_status(p1.call("POST", queue_path(a["id"], "accept")), 409, "accept without being in the queue")
    expect(problem["detail"] == "You are not in this queue", f"unexpected 409 detail: {problem}")
    expect_status(Client(stack.base_url).call("POST", queue_path(a["id"], "join")), 401, "anonymous join")
    expect_status(p1.call("GET", "/api/admin/activities"), 403, "player on an admin endpoint")

    for player in (p1, p2, p3):
        expect_status(player.call("POST", queue_path(b["id"], "join")), 200, "join B")
    queue = expect_status(p1.call("GET", queue_path(b["id"])), 200, "queue of B")
    expect(names(queue["offered"]) == [u1, u2] and names(queue["waiting"]) == [u3], f"two seats offered at once: {queue}")

    body = {"name": b["name"], "capacity": 2, "minimumCycleSeconds": 0, "enabled": False}
    expect_status(admin.call("PUT", f"/api/admin/activities/{b['id']}", body), 200, "switch B off")
    expect_status(p1.call("GET", queue_path(b["id"])), 404, "queue of an activity that is off")

    # Cross-activity switch: a player playing on C is offered a free seat on D, with the shorter deadline.
    c = stack.activity(admin, "switch-from", 1)
    d = stack.activity(admin, "switch-to", 1)
    expect_status(p1.call("POST", queue_path(c["id"], "join")), 200, "p1 joins C")
    expect_status(p1.call("POST", queue_path(c["id"], "accept")), 200, "p1 plays C")
    expect_status(p2.call("POST", queue_path(c["id"], "join")), 200, "p2 waits on C")
    queue = expect_status(p1.call("POST", queue_path(d["id"], "join")), 200, "p1 joins D while playing C")
    expect(names(queue["offered"]) == [u1], f"p1 should be offered D while playing C: {queue}")
    seconds_to_answer = seconds_between(queue["now"], queue["offered"][0]["offerExpiresAt"])
    expect(abs(seconds_to_answer - 30) < 1, f"cross-activity offer should last 30 s, got {seconds_to_answer}")
    queue = expect_status(p1.call("POST", queue_path(d["id"], "accept")), 200, "p1 switches to D")
    expect(names(queue["playing"]) == [u1], f"p1 should play D: {queue}")
    queue = expect_status(p2.call("GET", queue_path(c["id"])), 200, "queue of C")
    expect(not queue["playing"] and names(queue["offered"]) == [u2], f"C freed, offered to p2: {queue}")

    ids = {user["username"]: user["id"] for user in expect_status(admin.call("GET", "/api/admin/users"), 200, "user list")}

    # Courtesy cooldown: finishing with nobody waiting blocks rejoining; an admin add ignores it.
    e = stack.activity(admin, "cooldown", 1)
    expect_status(p3.call("POST", queue_path(e["id"], "join")), 200, "p3 joins E")
    expect_status(p3.call("POST", queue_path(e["id"], "accept")), 200, "p3 plays E")
    expect_status(p3.call("POST", queue_path(e["id"], "done")), 200, "p3 done on E")
    problem = expect_status(p3.call("POST", queue_path(e["id"], "join")), 409, "rejoin during the cooldown")
    expect(problem["detail"].startswith("Courtesy cooldown"), f"unexpected 409 detail: {problem}")
    queue = expect_status(admin.call("POST", admin_queue_path(e["id"], "add", ids[u3])), 200, "admin adds p3 anyway")
    expect(names(queue["offered"]) == [u3], f"admin add should offer the free seat: {queue}")
    expect_status(p3.call("POST", queue_path(e["id"], "leave")), 200, "p3 declines")

    # Admin set-playing and kick.
    f = stack.activity(admin, "admin", 1)
    queue = expect_status(admin.call("POST", admin_queue_path(f["id"], "set-playing", ids[u3])), 200, "set p3 playing")
    expect(names(queue["playing"]) == [u3], f"p3 should play F: {queue}")
    problem = expect_status(admin.call("POST", admin_queue_path(f["id"], "set-playing", ids[u2])), 409, "no free seat")
    expect(problem["detail"] == "No free seat: kick someone first", f"unexpected 409 detail: {problem}")
    queue = expect_status(admin.call("POST", admin_queue_path(f["id"], "kick", ids[u3])), 200, "kick p3")
    expect(not queue["playing"], f"F should be free after the kick: {queue}")

    # Global pause: every queue action is refused, for admins too, until resume.
    expect_status(admin.call("POST", "/api/admin/queue/pause"), 200, "pause")
    expect(expect_status(p3.call("GET", "/api/queue/status"), 200, "status")["paused"], "status should say paused")
    problem = expect_status(p3.call("POST", queue_path(f["id"], "join")), 409, "join while paused")
    expect(problem["detail"] == "The queues are paused", f"unexpected 409 detail: {problem}")
    expect_status(admin.call("POST", admin_queue_path(f["id"], "add", ids[u3])), 409, "admin add while paused")
    expect_status(admin.call("POST", "/api/admin/queue/resume"), 200, "resume")
    expect_status(p3.call("POST", queue_path(f["id"], "join")), 200, "join after resume")

    # Session: live totals, then ending it kicks everyone; the queues stay closed until the next start.
    current = expect_status(p1.call("GET", "/api/sessions/current"), 200, "current session")
    expect(current["session"]["running"] and current["totals"], f"the session should have totals: {current}")
    ended = expect_status(admin.call("POST", "/api/admin/sessions/end"), 200, "end the session")
    queue = expect_status(p3.call("GET", queue_path(f["id"])), 200, "queue of F after the end")
    expect(not queue["offered"] and not queue["waiting"] and not queue["playing"], f"F should be empty: {queue}")
    problem = expect_status(p3.call("POST", queue_path(f["id"], "join")), 409, "join without a session")
    expect(problem["detail"] == "No session is running", f"unexpected 409 detail: {problem}")
    history = expect_status(p3.call("GET", f"/api/sessions/{ended['id']}"), 200, "history of the ended session")
    expect(not history["session"]["running"] and history["totals"], f"history should keep the totals: {history}")
    expect_status(admin.call("POST", "/api/admin/sessions/start"), 200, "start the next session")
    print("  functional scenario: OK")


def check_queue_invariants(queue, capacity, label):
    seated = queue["offered"] + queue["playing"]
    everyone = names(queue["waiting"]) + names(seated)
    expect(len(seated) <= capacity, f"{label}: {len(seated)} seated for {capacity} seats: {queue}")
    expect(len(everyone) == len(set(everyone)), f"{label}: a player is in the queue twice: {queue}")


def stress(stack, admin, player_count, actions_per_player):
    activities = [stack.activity(admin, f"stress-{capacity}", capacity) for capacity in (1, 2, 3)]
    players = [stack.player(f"s{index}") for index in range(player_count)]
    statuses = Counter()
    unexpected = []
    violations = []
    stop = threading.Event()
    lock = threading.Lock()

    def play(client):
        for _ in range(actions_per_player):
            activity = random.choice(activities)
            action = random.choice(ACTIONS)
            status, body = client.call("POST", queue_path(activity["id"], action))
            with lock:
                statuses[(action, status)] += 1
                if status not in (200, 409):
                    unexpected.append((action, status, body))

    def check():
        checker = players[0]
        while not stop.is_set():
            for activity in activities:
                status, queue = checker.call("GET", queue_path(activity["id"]))
                try:
                    expect(status == 200, f"queue poll answered {status}")
                    check_queue_invariants(queue, activity["capacity"], activity["name"])
                except Failure as failure:
                    violations.append(str(failure))

    stress_ids = [
        user["id"]
        for user in admin.call("GET", "/api/admin/users")[1]
        if user["username"].startswith(f"e2e{stack.run}s")
    ]

    def administer():
        # Admin actions and short pauses racing the players: kicks, adds, set-playing, prioritize, pause + resume.
        for _ in range(actions_per_player):
            activity = random.choice(activities)
            user_id = random.choice(stress_ids)
            choice = random.randrange(20)
            if choice == 19:
                results = [admin.call("POST", "/api/admin/sessions/end"), admin.call("POST", "/api/admin/sessions/start")]
                action = "session"
            elif choice <= 1:
                results = [admin.call("POST", "/api/admin/queue/pause"), admin.call("POST", "/api/admin/queue/resume")]
                action = "pause"
            else:
                action = ("kick" if choice <= 6 else "add" if choice <= 11
                          else "set-playing" if choice <= 15 else "prioritize")
                results = [admin.call("POST", admin_queue_path(activity["id"], action, user_id))]
            with lock:
                for status, body in results:
                    statuses[(action, status)] += 1
                    if status not in (200, 409):
                        unexpected.append((action, status, body))

    threads = [threading.Thread(target=play, args=(client,)) for client in players]
    threads.append(threading.Thread(target=administer))
    checker_thread = threading.Thread(target=check)
    started = time.monotonic()
    checker_thread.start()
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    stop.set()
    checker_thread.join()
    elapsed = time.monotonic() - started

    # Quiet now: every queue reflects the same committed state, so cross-activity rules can be checked too.
    queues = {activity["id"]: players[0].call("GET", queue_path(activity["id"]))[1] for activity in activities}
    playing, offered = Counter(), Counter()
    for activity in activities:
        queue = queues[activity["id"]]
        check_queue_invariants(queue, activity["capacity"], activity["name"])
        playing.update(names(queue["playing"]))
        offered.update(names(queue["offered"]))
    expect(all(count == 1 for count in playing.values()), f"a player plays on two activities: {playing}")
    expect(all(count == 1 for count in offered.values()), f"a player holds two offers: {offered}")
    for activity in activities:
        queue = queues[activity["id"]]
        free_seats = activity["capacity"] - len(queue["offered"]) - len(queue["playing"])
        # Anyone waiting without an offer elsewhere could take a free seat (players playing elsewhere too).
        could_take_it = [player for player in names(queue["waiting"]) if offered[player] == 0]
        expect(free_seats <= 0 or not could_take_it, f"{activity['name']}: free seat while {could_take_it} wait")

    expect(not unexpected, f"unexpected answers: {unexpected[:5]}")
    expect(not violations, f"invariant violations during the run: {violations[:5]}")
    successes = Counter()
    for (action, status), count in statuses.items():
        if status == 200:
            successes[action] += count
    # Guards against a run where nothing happened. "add", "set-playing" and "prioritize" are left out: under
    # heavy load they are mostly refused (player already in the queue, no free seat, not waiting), and the
    # functional scenarios check that they work. Here they only have to never break an invariant.
    expected_actions = set(ACTIONS) | {"pause", "kick"}
    expect(all(successes[action] > 0 for action in expected_actions), f"some actions never succeeded: {successes}")
    total = sum(statuses.values())
    print(f"  stress: {total} requests from {player_count} players in {elapsed:.1f}s ({total / elapsed:.0f}/s), "
          f"successful: {dict(successes)}")
    print("  stress: no unexpected answers, invariants held during and after the run: OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default="http://localhost:8080")
    parser.add_argument("--admin-username", default=os.environ.get("ADMIN_USERNAME"))
    parser.add_argument("--admin-password", default=os.environ.get("ADMIN_PASSWORD"))
    parser.add_argument("--players", type=int, default=15)
    parser.add_argument("--actions-per-player", type=int, default=60)
    args = parser.parse_args()

    run = format(int(time.time()) % 36**6, "x")
    stack = Stack(args.base_url.rstrip("/"), run)
    admin = None
    try:
        admin = stack.admin(*admin_credentials(args))
        print(f"E2E run {run} against {stack.base_url}")
        # Queue actions need a running session: start a fresh one (ending one that may be running).
        admin.call("POST", "/api/admin/queue/resume")
        if admin.call("POST", "/api/admin/sessions/start")[0] == 409:
            admin.call("POST", "/api/admin/sessions/end")
            expect_status(admin.call("POST", "/api/admin/sessions/start"), 200, "start a session")
        functional_scenario(stack, admin)
        stress(stack, admin, args.players, args.actions_per_player)
        print("E2E: PASSED")
        return 0
    except Failure as failure:
        print(f"E2E: FAILED: {failure}")
        return 1
    finally:
        if admin is not None:
            # Never leave the stack paused or with a session running, whatever happened above.
            admin.call("POST", "/api/admin/queue/resume")
            admin.call("POST", "/api/admin/sessions/end")
            stack.switch_off_created_activities(admin)


if __name__ == "__main__":
    sys.exit(main())
