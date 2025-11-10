#!/usr/bin/env python3
"""
Download Historical 90-Day BTCUSDT Data from Binance Public Data API

Downloads 1-minute OHLCV data for September, October, November 2024
Expected: ~129,600 candles total
"""

import requests
import zipfile
import os
import pandas as pd
from pathlib import Path
import shutil

# Configuration
BASE_URL = "https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m/"
DATA_DIR = Path("backend/data/historical_90d")
MONTHS = ["2024-09", "2024-10", "2024-11"]
EXPECTED_CANDLES_PER_MONTH = 43200  # 30 days * 24 hours * 60 minutes

def download_monthly_data(month: str) -> str:
    """Download and extract monthly ZIP file"""
    filename = f"BTCUSDT-1m-{month}.zip"
    url = BASE_URL + filename
    zip_path = DATA_DIR / filename

    print(f"Downloading {filename}...")
    response = requests.get(url, stream=True)
    response.raise_for_status()

    with open(zip_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

    # Extract ZIP
    print(f"Extracting {filename}...")
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(DATA_DIR)

    # Remove ZIP file
    os.remove(zip_path)

    csv_file = DATA_DIR / f"BTCUSDT-1m-{month}.csv"
    return str(csv_file)

def validate_csv_file(csv_path: str, month: str) -> dict:
    """Validate CSV file quality"""
    df = pd.read_csv(csv_path, header=None,
                     names=['timestamp', 'open', 'high', 'low', 'close', 'volume',
                            'close_time', 'quote_volume', 'trades', 'taker_base', 'taker_quote', 'ignore'])

    # Basic validations
    validations = {
        'total_candles': len(df),
        'expected_candles': EXPECTED_CANDLES_PER_MONTH,
        'completeness_pct': len(df) / EXPECTED_CANDLES_PER_MONTH * 100,
        'nan_count': df[['open', 'high', 'low', 'close', 'volume']].isna().sum().sum(),
        'duplicate_timestamps': df['timestamp'].duplicated().sum(),
        'invalid_ohlc': ((df['high'] < df[['open', 'close']].max(axis=1)) | (df['low'] > df[['open', 'close']].min(axis=1))).sum()
    }

    print(f"\n{month} Validation Results:")
    for key, value in validations.items():
        print(f"  {key}: {value}")

    return validations

def analyze_market_regimes(df: pd.DataFrame) -> dict:
    """Analyze market regimes in the data"""
    # Calculate hourly returns
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df_hourly = df.set_index('timestamp').resample('1H')['close'].last().pct_change()

    # Define regimes
    high_volatility = (df_hourly.abs() > 0.05).sum()  # >5% moves
    trending = ((df_hourly.rolling(4).sum().abs() > 0.02) & (df_hourly.rolling(4).std() < 0.02)).sum()  # 2% over 4 hours with low variance
    ranging = ((df_hourly.rolling(24).std() < 0.01)).sum()  # <1% daily volatility

    return {
        'high_volatility_hours': int(high_volatility),
        'trending_periods': int(trending),
        'ranging_periods': int(ranging),
        'total_hours': len(df_hourly)
    }

def main():
    """Main download and validation workflow"""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    all_validations = {}
    all_regimes = {}

    for month in MONTHS:
        try:
            csv_path = download_monthly_data(month)
            validations = validate_csv_file(csv_path, month)
            all_validations[month] = validations

            # Load for regime analysis
            df = pd.read_csv(csv_path, header=None,
                           names=['timestamp', 'open', 'high', 'low', 'close', 'volume',
                                  'close_time', 'quote_volume', 'trades', 'taker_base', 'taker_quote', 'ignore'])

            regimes = analyze_market_regimes(df)
            all_regimes[month] = regimes

        except Exception as e:
            print(f"Error processing {month}: {e}")
            continue

    # Summary report
    total_candles = sum(v['total_candles'] for v in all_validations.values())
    total_expected = len(MONTHS) * EXPECTED_CANDLES_PER_MONTH
    overall_completeness = total_candles / total_expected * 100

    print("\n=== DOWNLOAD COMPLETE ===")
    print(f"Total candles downloaded: {total_candles:,}")
    print(f"Expected candles: {total_expected:,}")
    print(f"Overall completeness: {overall_completeness:.1f}%")

    # Quality checks
    total_nan = sum(v['nan_count'] for v in all_validations.values())
    total_dupes = sum(v['duplicate_timestamps'] for v in all_validations.values())
    total_invalid = sum(v['invalid_ohlc'] for v in all_validations.values())

    print(f"Data quality: {'✅ PASS' if total_nan == 0 and total_dupes == 0 and total_invalid == 0 else '❌ FAIL'}")
    print(f"  - NaN values: {total_nan}")
    print(f"  - Duplicate timestamps: {total_dupes}")
    print(f"  - Invalid OHLC: {total_invalid}")

    # Regime analysis summary
    total_vol = sum(r['high_volatility_hours'] for r in all_regimes.values())
    total_trend = sum(r['trending_periods'] for r in all_regimes.values())
    total_range = sum(r['ranging_periods'] for r in all_regimes.values())

    print("\nMarket Regime Analysis:")
    print(f"  - High volatility periods: {total_vol} hours")
    print(f"  - Trending periods: {total_trend} periods")
    print(f"  - Ranging periods: {total_range} periods")

if __name__ == "__main__":
    main()