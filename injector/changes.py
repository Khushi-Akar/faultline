import random

import httpx

URL = "http://api:8000/changes"

# Harmless changes, so that "something changed recently" is not a clue by itself
HARMLESS = [
    ("order", "log format: v1", "log format: v2"),
    ("order", "image tag: 1.4.2", "image tag: 1.4.3"),
    ("payment", "request id header: off", "request id header: on"),
    ("payment", "image tag: 2.1.0", "image tag: 2.1.1"),
    ("notification", "template: receipt-v3", "template: receipt-v4"),
    ("notification", "image tag: 0.9.5", "image tag: 0.9.6"),
]


def record(service, old_value, new_value):
    httpx.post(URL, timeout=10, json={"service": service, "old_value": old_value,
                                      "new_value": new_value}).raise_for_status()


def add_distractors(count=2):
    for change in random.sample(HARMLESS, count):
        record(*change)
