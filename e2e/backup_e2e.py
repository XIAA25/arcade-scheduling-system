#!/usr/bin/env python3
"""Makes a backup through the dashboard, restores it the way README.md says, and compares every table.

Restoring replaces the whole database, so it refuses to run unless ALLOW_RESTORE=1 says this is a test stack:

    ALLOW_RESTORE=1 E2E_BASE_URL=http://localhost:18080 E2E_DASHBOARD_URL=http://localhost:8081 \\
      E2E_COMPOSE="-p ass-e2e -f docker-compose.yml -f e2e/compose.e2e.yml" python e2e/backup_e2e.py

Standard library only. Takes about a minute, and stops the backend once.
"""

import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deep_e2e import BASE, COMPOSE, ROOT, Client, anonymous, check, detail, env_values, player, results  # noqa: E402

DASHBOARD = os.environ.get("E2E_DASHBOARD_URL", "http://localhost")

# One line per table with a hash of all its rows, whatever tables there are.
FINGERPRINT = """
SELECT table_name || ' ' || (xpath('/row/hash/text()', query_to_xml(format(
  $q$SELECT count(*) || '-' || md5(coalesce(string_agg(t::text, '|' ORDER BY t::text), '')) AS hash FROM public.%I t$q$,
  table_name), false, true, '')))[1]::text
FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name"""


def compose(*arguments):
    return subprocess.run([*COMPOSE, *arguments], cwd=ROOT, capture_output=True, text=True)


def sql(query):
    run = compose("exec", "-T", "db", "psql", "-U", "arcade", "-d", "arcade", "-v", "ON_ERROR_STOP=1", "-tAc", query)
    if run.returncode != 0:
        raise RuntimeError(run.stderr)
    return run.stdout.strip()


def fingerprint():
    return sql(FINGERPRINT).splitlines()


def differences(before, after):
    return sorted(set(before) ^ set(after))


def restore(file):
    compose("cp", str(file), "db:/tmp/backup.dump")
    return compose("exec", "-T", "db", "sh", "/restore-backup.sh", "/tmp/backup.dump")


def start_backend():
    compose("start", "orchestrator")
    for _ in range(90):
        try:
            urllib.request.urlopen(BASE + "/api/branding", timeout=2).read()
            return True
        except (urllib.error.URLError, OSError):
            time.sleep(1)
    return False


def log_in(username, password):
    client = Client()
    return client, client.call("POST", "/api/authentication/login", {"username": username, "password": password})


def main():
    if os.environ.get("ALLOW_RESTORE") != "1":
        sys.exit("This replaces the whole database. Set ALLOW_RESTORE=1 on a test stack.")
    environment = env_values()
    admin, response = log_in(environment["ADMIN_USERNAME"], environment["ADMIN_PASSWORD"])
    if response.status != 200:
        sys.exit(f"could not log in as the admin: {detail(response)}")
    before = player("before")

    print("\n== Making a backup")
    check("nobody downloads one without logging in", anonymous("GET", "/api/admin/backup").status == 401)
    refused = before.call("GET", "/api/admin/backup")
    check("a player can't download one", refused.status == 403, detail(refused))
    at_backup = fingerprint()
    with admin.opener.open(DASHBOARD + "/api/admin/backup", timeout=120) as download:
        backup = download.read()
        cache = download.headers.get("Cache-Control", "")
    check("the backup is a PostgreSQL backup file", backup[:5] == b"PGDMP", backup[:20])
    check("nothing on the way may keep a copy", "no-store" in cache, cache)
    check("nothing changed meanwhile", fingerprint() == at_backup, differences(at_backup, fingerprint()))
    leftovers = compose("exec", "-T", "orchestrator", "sh", "-c", "ls /tmp | grep -c backup-").stdout.strip()
    check("the backend keeps no copy", leftovers == "0", leftovers)

    print("\n== What must not harm the database")
    after = player("after")
    # As a newer version would leave behind: a table the backup doesn't know, pointing at one it replaces.
    sql("CREATE TABLE newer_version (user_id BIGINT REFERENCES app_user (id))")
    changed = fingerprint()
    with tempfile.TemporaryDirectory() as folder:
        whole, damaged = Path(folder, "whole.dump"), Path(folder, "damaged.dump")
        whole.write_bytes(backup)
        damaged.write_bytes(backup[: len(backup) * 3 // 4])
        running = restore(whole)
        check("refused while the backend runs", running.returncode != 0 and "Stop it first" in running.stderr, running)
        compose("stop", "orchestrator")
        changed = fingerprint()
        broken = restore(damaged)
        check("a damaged file is refused", broken.returncode != 0, broken)
        check("and leaves everything as it was", fingerprint() == changed, differences(changed, fingerprint()))

        print("\n== Restoring")
        restored = restore(whole)
        check("the backup is restored", restored.returncode == 0, restored)
        check("every table is exactly as it was", fingerprint() == at_backup, differences(at_backup, fingerprint()))
    check("the backend starts on it", start_backend())
    _, response = log_in(before.username, "deep-password")
    check("a player from before it logs in with their password", response.status == 200, detail(response))
    _, response = log_in(after.username, "deep-password")
    check("a player from after it no longer exists", response.status == 401, detail(response))
    me = after.call("GET", "/api/users/me")
    check("and is logged out where they still were logged in", me.status == 401, detail(me))
    admin, response = log_in(environment["ADMIN_USERNAME"], environment["ADMIN_PASSWORD"])
    with admin.opener.open(DASHBOARD + "/api/admin/backup", timeout=120) as download:
        check("a new backup can be made", download.read(5) == b"PGDMP")

    failed = [result for result in results if not result[2]]
    print(f"\n== Summary: {len(results) - len(failed)}/{len(results)} checks passed")
    print("BACKUP AND RESTORE E2E:", "FAILED" if failed else "PASSED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
