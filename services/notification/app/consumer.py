import logging
import time

import httpx
import redis
from opentelemetry import propagate, trace

from app import metrics, provider_client

log = logging.getLogger("uvicorn.error")
tracer = trace.get_tracer("faultline")
STREAM, GROUP, NAME = "orders", "notifiers", "notifier-1"
settings = {"delay_seconds": 0.0}  # kept in memory, so a restart restores it
client = redis.Redis(host="redis", decode_responses=True,
                     socket_timeout=5, socket_connect_timeout=2)

def ensure_group():
    try:
        client.xgroup_create(STREAM, GROUP, id="0", mkstream=True)
    except redis.ResponseError as error:
        if "BUSYGROUP" not in str(error):
            raise

def read(start):
    reply = client.xreadgroup(GROUP, NAME, {STREAM: start}, count=10, block=2000)
    return reply[0][1] if reply else []

def handle(message_id, data):
    if data:
        # continue the trace that the order service started
        with tracer.start_as_current_span("notification.process",
                                          context=propagate.extract(data),
                                          kind=trace.SpanKind.CONSUMER) as span:
            time.sleep(settings["delay_seconds"])
            metrics.attempts.add(1)
            try:
                provider_client.send(data["order_id"])
                log.info("notification sent order_id=%s", data["order_id"])
            except httpx.HTTPError as error:
                span.set_status(trace.StatusCode.ERROR, "send failed")
                metrics.failures.add(1)
                log.error("notification failed order_id=%s error=%s", data["order_id"], error)
    client.xack(STREAM, GROUP, message_id)

def run():
    metrics.start(client, STREAM, GROUP)
    while True:
        try:
            ensure_group()
            while unfinished := read("0"):  # left over from before a restart
                for message in unfinished:
                    handle(*message)
            while True:
                for message in read(">"):  # new events
                    handle(*message)
        except redis.RedisError as error:
            log.error("redis error: %s", error)
            time.sleep(2)
