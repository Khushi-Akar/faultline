import httpx

def send(order_id: str):
    response = httpx.post("http://notification-provider:8003/send",
                          json={"order_id": order_id}, timeout=10)
    response.raise_for_status()