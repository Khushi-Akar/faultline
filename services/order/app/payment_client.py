import httpx

def charge(order_id: str, amount: int):
    response = httpx.post(
        "http://payment:8000/charge",
        json={"order_id": order_id, "amount": amount},
        timeout=12,
    )
    response.raise_for_status()