#!/usr/bin/env python3
"""SIA API Workflow Kit - one-command training environment.

    python3 start.py            start all three API servers and stop with Ctrl+C
    python3 start.py --test     start servers, run the Postman collection with
                                Newman + HTML report, then stop
    python3 start.py --broken --test
                                run the same tests against the intentionally
                                broken API (port 8766), then stop
    python3 start.py --reset    start servers, reset lab state, stop
    python3 start.py --status   print health of any already-running servers

No third-party Python packages are needed: the servers and this script use only
the Python 3.9+ standard library. Newman runs through npx (Node.js 18+) only
when you pass --test, so students who only explore with Postman need nothing
but Python.
"""
import argparse
import json
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SERVERS = [
    ("library", ROOT / "servers" / "library_sandbox.py", 8765),
    ("library-broken", ROOT / "servers" / "library_sandbox_broken.py", 8766),
    ("library-auth", ROOT / "servers" / "library_auth_sandbox.py", 8767),
]
COLLECTION = ROOT / "postman" / "collection.json"
ENVIRONMENT = ROOT / "postman" / "environment.json"
ENVIRONMENT_BROKEN = ROOT / "postman" / "environment-broken.json"
DATA_DIR = ROOT / "data"
REPORTS_DIR = ROOT / "reports"
NEWMAN = "newman@6.2.3"
HTMLEXTRA = "newman-reporter-htmlextra@1.23.1"


def health(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as r:
            return json.loads(r.read())
    except Exception:
        return None


def wait_healthy(name, port, timeout=15):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if health(port):
            print(f"  [ok] {name:15s} http://127.0.0.1:{port}")
            return True
        time.sleep(0.3)
    print(f"  [FAIL] {name} on {port} did not answer /health in {timeout}s")
    return False


def start_servers():
    procs = []
    for name, script, port in SERVERS:
        if health(port):
            print(f"  [skip] {name:15s} already running on {port}")
            continue
        procs.append(subprocess.Popen(
            [sys.executable, str(script)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        ))
    ok = all(wait_healthy(name, port) for name, _, port in SERVERS)
    return procs, ok


def stop_servers(procs):
    for p in procs:
        p.terminate()
    for p in procs:
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()


def reset_all():
    for _, _, port in SERVERS:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/lab/reset", method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                print(f"  [ok] reset {port}: {json.loads(r.read())}")
        except Exception as e:
            print(f"  [warn] reset {port} failed: {e}")


def run_newman(broken):
    if not COLLECTION.exists():
        print(f"  [FAIL] missing {COLLECTION}")
        return 1
    REPORTS_DIR.mkdir(exist_ok=True)
    tag = "broken" if broken else "library"
    html = REPORTS_DIR / f"{tag}.html"
    js = REPORTS_DIR / f"{tag}.json"
    if shutil.which("newman"):
        cmd = ["newman", "run", str(COLLECTION)]
    elif shutil.which("npx"):
        cmd = ["npx", "--yes", "-p", NEWMAN, "-p", HTMLEXTRA,
               "newman", "run", str(COLLECTION)]
    else:
        print("  [FAIL] Newman needs Node.js 18+ (https://nodejs.org). "
              "Servers are unaffected - Postman can still be used.")
        return 1
    env = ENVIRONMENT_BROKEN if broken else ENVIRONMENT
    if env.exists():
        cmd += ["-e", str(env)]
    else:
        print(f"  [warn] no environment file at {env}, using collection defaults")
    data_files = sorted(DATA_DIR.glob("*.json"))
    if data_files:
        cmd += ["-d", str(data_files[0])]
        print(f"  [info] data file: {data_files[0].name}")
    cmd += ["-r", "cli,htmlextra,json",
            "--reporter-htmlextra-export", str(html),
            "--reporter-json-export", str(js)]
    print("  [run] " + " ".join(cmd))
    rc = subprocess.run(cmd).returncode
    if html.exists():
        print(f"  [ok] HTML report: {html}")
    if js.exists():
        print(f"  [ok] JSON report: {js}")
    return rc


def main():
    ap = argparse.ArgumentParser(description="SIA API Workflow Kit")
    ap.add_argument("--test", action="store_true", help="run Newman tests then stop")
    ap.add_argument("--broken", action="store_true",
                    help="with --test: run against the intentionally broken API (8766)")
    ap.add_argument("--reset", action="store_true", help="reset lab state then stop")
    ap.add_argument("--status", action="store_true", help="print server health and exit")
    args = ap.parse_args()

    if args.status:
        for name, _, port in SERVERS:
            h = health(port)
            print(f"  {name:15s} {'UP  ' if h else 'down'} http://127.0.0.1:{port} "
                  + (json.dumps(h) if h else ""))
        return 0

    print("SIA API Workflow Kit - starting training servers")
    procs, ok = start_servers()
    if not ok:
        stop_servers(procs)
        return 1

    if args.reset:
        reset_all()

    if args.test:
        try:
            return run_newman(args.broken)
        finally:
            stop_servers(procs)

    if args.reset:
        stop_servers(procs)
        return 0

    print("\nAll servers running. Import postman/collection.json into Postman.")
    print("Press Ctrl+C to stop.\n")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        print("\nStopping servers...")
        stop_servers(procs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
