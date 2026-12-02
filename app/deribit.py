from decimal import Decimal

import aiohttp


class DeribitClient:
    def __init__(self, base_url: str, timeout_seconds: int = 10) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds

    async def get_index_price(self, ticker: str) -> Decimal:
        url = f"{self._base_url}/public/get_index_price"
        timeout = aiohttp.ClientTimeout(total=self._timeout_seconds)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, params={"index_name": ticker}) as response:
                response.raise_for_status()
                payload = await response.json()
        try:
            return Decimal(str(payload["result"]["index_price"]))
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"Deribit returned an unexpected payload for {ticker}") from error

