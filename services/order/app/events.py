import redis

client = redis.Redis(host="redis", socket_timeout=2, socket_connect_timeout=2)

def publish(order_id: str, amount: int):
    client.xadd("orders", {"order_id": order_id, "amount": amount}, maxlen=10000)