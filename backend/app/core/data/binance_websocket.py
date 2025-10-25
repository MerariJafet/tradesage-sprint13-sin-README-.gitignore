import asyncio
import json

import websockets


async def stream_orderbook(symbol: str = "BTCUSDT"):
    """Stream Binance orderbook and yield simple bid/ask imbalance."""
    uri = f"wss://fstream.binance.com/ws/{symbol.lower()}@depth"
    async with websockets.connect(uri) as websocket:
        while True:
            message = await websocket.recv()
            payload = json.loads(message)
            bids = payload.get("b", [])
            asks = payload.get("a", [])
            top_bid_volume = sum(float(level[1]) for level in bids[:10])
            top_ask_volume = sum(float(level[1]) for level in asks[:10])
            if top_ask_volume == 0:
                # Prevent division by zero when the ask side is empty
                imbalance = float("inf")
            else:
                imbalance = top_bid_volume / top_ask_volume
            yield imbalance
