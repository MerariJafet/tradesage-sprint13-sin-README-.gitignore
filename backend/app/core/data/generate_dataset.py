import time
from datetime import datetime, timezone
from pathlib import Path
from typing import List

import ccxt
import pandas as pd


START_DATE = datetime(2024, 10, 25, tzinfo=timezone.utc)
END_DATE = datetime(2025, 10, 25, tzinfo=timezone.utc)
TIMEFRAME = "1m"
SYMBOL = "BTC/USDT"
OUTPUT_PATH = Path("data/btc_1m_12months.csv")


def create_exchange() -> ccxt.binance:
    return ccxt.binance({
        "enableRateLimit": True,
        "options": {"defaultType": "future"},
    })


def fetch_ohlcv(exchange: ccxt.binance, symbol: str, timeframe: str, since_ms: int, limit: int = 1000) -> List[List[float]]:
    return exchange.fetch_ohlcv(symbol, timeframe=timeframe, since=since_ms, limit=limit)


def download(symbol: str = SYMBOL, timeframe: str = TIMEFRAME) -> pd.DataFrame:
    exchange = create_exchange()
    start_ms = exchange.parse8601(START_DATE.isoformat())
    end_ms = exchange.parse8601(END_DATE.isoformat())
    all_rows: List[List[float]] = []
    fetch_ms = start_ms

    while fetch_ms < end_ms:
        batch = fetch_ohlcv(exchange, symbol, timeframe, fetch_ms)
        if not batch:
            break
        all_rows.extend(batch)
        last_timestamp = batch[-1][0]
        if last_timestamp <= fetch_ms:
            break
        fetch_ms = last_timestamp + exchange.parse_timeframe(timeframe) * 1000
        if fetch_ms >= end_ms:
            break
        time.sleep(exchange.rateLimit / 1000)

    if not all_rows:
        raise RuntimeError("No OHLCV data retrieved.")

    df = pd.DataFrame(all_rows, columns=["timestamp", "open", "high", "low", "close", "volume"])
    df = df[df["timestamp"] <= end_ms]
    df.drop_duplicates(subset="timestamp", inplace=True)
    df.sort_values("timestamp", inplace=True)
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    return df


def main() -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df = download()
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"Guardado: {len(df)} filas -> {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
