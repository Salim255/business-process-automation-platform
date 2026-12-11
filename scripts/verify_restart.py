"""Verify persisted acceptance data across a real API process restart. No database reset."""
import os
import subprocess
import sys
import time
from contextlib import contextmanager

import httpx
from sqlalchemy.engine import make_url

url = os.environ["TEST_DATABASE_URL"]
if not make_url(url).database.endswith("_test"):
    raise RuntimeError("Only a dedicated test database is allowed")
env = dict(os.environ, DATABASE_URL=url)
base = "http://127.0.0.1:8013"

@contextmanager
def server():
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8013"],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError("API process exited before startup; check port 8013")
            try:
                if httpx.get(base + "/api/v1/health", timeout=1).status_code == 200:
                    break
            except httpx.TransportError:
                pass
            time.sleep(0.1)
        else:
            raise RuntimeError("API startup timeout")
        yield
    finally:
        process.terminate()
        process.wait(timeout=10)

with httpx.Client(base_url=base) as client:
    with server():
        response = client.post("/api/v1/auth/login", json={"email": "employee@example.test", "password": "Synthetic-browser-password-2026"})
        response.raise_for_status()
        client.headers["X-Organization-ID"] = response.json()["organizations"][0]["id"]
        before = client.get("/api/v1/requests").json()
        assert {r["status"] for r in before["items"]} >= {"approved", "rejected"}
        instances = client.get("/api/v1/executions").json()
        history_before = {i["id"]: client.get("/api/v1/executions/" + i["id"]).json() for i in instances}
        request_details = {r["id"]: client.get("/api/v1/requests/" + r["id"]).json() for r in before["items"]}
        notifications_before = client.get("/api/v1/notifications").json()
    with server():
        # Same cookie, no login: the session itself must also survive process restart.
        after_response = client.get("/api/v1/requests")
        after_response.raise_for_status()
        assert after_response.json() == before
        for key, detail in request_details.items():
            assert client.get("/api/v1/requests/" + key).json() == detail
        assert client.get("/api/v1/notifications").json() == notifications_before
        for key, history in history_before.items():
            assert client.get("/api/v1/executions/" + key).json() == history
    print(f"PASS: real API process restart preserved session, {before['total']} requests, {len(instances)} executions and notifications")
