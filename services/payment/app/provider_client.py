import httpx
from app.settings import provider_url

async def pay(order_id: str, amount: int) -> dict:
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(
            f"{provider_url()}/pay",
            json={"order_id": order_id, "amount": amount},
        )
        response.raise_for_status()
        return response.json()