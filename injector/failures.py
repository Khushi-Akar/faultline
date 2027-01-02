import json
import os
from pathlib import Path

import docker
import httpx

from injector import changes

RUNTIME = Path(os.getenv("RUNTIME_DIR", "runtime"))
LINK_API = "http://payment-link:8474"
NOTIFICATION = "http://notification:8000"
NOTIFIER = "http://notification-provider:8003"
GOOD_URL = "http://payment-link:8001"
BAD_URL = "http://payment-provider-v2:8001"


def container(service):
    found = docker.from_env().containers.list(all=True, filters={"label": [
        "com.docker.compose.project=faultline", f"com.docker.compose.service={service}"]})
    if not found:
        raise RuntimeError(f"no container for {service}")
    return found[0]


def post(url, **kwargs):
    httpx.post(url, timeout=10, **kwargs).raise_for_status()


def write(name, data):
    (RUNTIME / name).write_text(json.dumps(data) + "\n")


def payment_down():
    container("payment").stop()


def latency():
    post(f"{LINK_API}/proxies/payment_provider/toxics",
         json={"name": "delay", "type": "latency", "attributes": {"latency": 5000}})


def database_down():
    container("postgres").stop()


def queue_backlog():
    post(f"{NOTIFICATION}/settings", json={"delay_seconds": 0.5})
    write("load.json", {"rate": 6})
    changes.record("notification", "worker profile: standard", "worker profile: compact")


def bad_config():
    write("payment.json", {"provider_url": BAD_URL})
    changes.record("payment", f"provider_url: {GOOD_URL}", f"provider_url: {BAD_URL}")


def notification_errors():
    post(f"{NOTIFIER}/admin/fail", params={"on": "true"})


# name: (function, expected service, expected category)
FAILURES = {
    "payment_down": (payment_down, "payment", "service_down"),
    "latency": (latency, "payment", "latency"),
    "database_down": (database_down, "postgres", "database_down"),
    "queue_backlog": (queue_backlog, "notification", "queue_backlog"),
    "bad_config": (bad_config, "payment", "bad_config"),
    "notification_errors": (notification_errors, "notification", "dependency_errors"),
}
