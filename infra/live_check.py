"""Check the live API and measure response times. Prints no passwords or tokens.

Usage: live_check.py API_URL CLIENT_URL, with the seed settings in the environment.
"""

import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request

API, CLIENT = sys.argv[1:3]
SAMPLES = 25


def call(method, path, token=None, body=None, origin=CLIENT):
    headers = {"Content-Type": "application/json", "Origin": origin}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(API + path, data, headers, method=method)
    started = time.perf_counter()
    try:
        response = urllib.request.urlopen(request, timeout=15)
    except urllib.error.HTTPError as error:
        response = error
    raw = response.read()
    elapsed = (time.perf_counter() - started) * 1000
    return response.status, json.loads(raw) if raw else None, response.headers, elapsed


def check(name, passed, detail=""):
    print(f"{'PASS' if passed else 'FAIL'}  {name}  {detail}")
    return passed


def sign_in(email, password):
    status, body, _, _ = call("POST", "/auth/login", body={"email": email, "password": password})
    return status, (body or {}).get("access_token")


def timing(name, path, token=None):
    times = sorted(call("GET", path, token)[3] for _ in range(SAMPLES))
    p95 = times[int(0.95 * len(times) + 0.5) - 1]
    print(
        f"TIME  {name}: n={SAMPLES} median={statistics.median(times):.0f} ms "
        f"p95={p95:.0f} ms max={times[-1]:.0f} ms"
    )


def main():
    results = []
    status, body, headers, _ = call("GET", "/health")
    results.append(check("health", status == 200 and body["database"] == "ok", body))
    allowed = headers.get("Access-Control-Allow-Origin")
    results.append(check("client origin allowed", allowed == CLIENT))
    other = call("GET", "/health", origin="http://example.org")[2]
    results.append(check("other origin refused", "Access-Control-Allow-Origin" not in other))
    results.append(check("no token refused", call("GET", "/patients")[0] == 401))

    admin_status, _ = sign_in(os.environ["SEED_ADMIN_EMAIL"], os.environ["SEED_ADMIN_PASSWORD"])
    results.append(check("administrator signs in", admin_status == 200))
    status, token = sign_in("dr.shah@example.com", os.environ["SEED_CLINICIAN_PASSWORD"])
    results.append(check("clinician signs in", status == 200))
    status, body, _, _ = call("GET", "/patients", token)
    results.append(check("patients listed", status == 200, f"total={body.get('total')}"))

    timing("GET /health", "/health")
    timing("GET /patients?q=amelia", "/patients?q=amelia", token)
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
