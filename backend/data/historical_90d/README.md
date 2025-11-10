# Historical 90-Day BTCUSDT Dataset

## Overview
90 days of BTCUSDT 1-minute OHLCV data from Binance Public Data API.
- **Period**: September 1, 2024 - November 30, 2024
- **Expected candles**: ~129,600 (90 days × 24 hours × 60 minutes)
- **Source**: Binance Public Data (monthly ZIP files)
- **Format**: CSV with columns [timestamp, open, high, low, close, volume]

## Data Quality Checks
- ✅ Completeness: >90% of expected candles
- ✅ No NaN values in OHLCV columns
- ✅ No duplicate timestamps
- ✅ Valid OHLC relationships (high >= max(open,close), low <= min(open,close))

## Market Regime Analysis
- **High Volatility Periods**: Sudden price movements >5% in 1 hour
- **Trending Periods**: Sustained directional movement >2% over 4+ hours
- **Ranging Periods**: Sideways movement within 1-2% bands

## Usage
```python
import pandas as pd
df = pd.read_csv('BTCUSDT-1m-2024-09.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
```

## Files
- `BTCUSDT-1m-2024-09.csv`: September 2024 data
- `BTCUSDT-1m-2024-10.csv`: October 2024 data
- `BTCUSDT-1m-2024-11.csv`: November 2024 data