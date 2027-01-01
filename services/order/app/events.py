import redis
from opentelemetry import propagate, trace

client = redis.Redis(host="redis", socket_timeout=2, socket_connect_timeout=2)
tracer = trace.get_tracer("faultline")

def publish(order_id: str, amount: int):
    with tracer.start_as_current_span("orders.publish", kind=trace.SpanKind.PRODUCER):
        message = {"order_id": order_id, "amount": amount}
        propagate.inject(message)  # adds the trace ID to the event
        client.xadd("orders", message, maxlen=10000)