#!/usr/bin/env python3
"""
Test Trailing-Only Strategy on 90 Days Data
"""

import sys
import pandas as pd
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.strategies_v3.trailing_only_strategy import TrailingOnlyStrategy, TrailingConfig
from app.strategies_v3.backtest_engine_v3 import BacktestEngineV3

def print_results(result):
    """Print backtest results"""

    print("\n" + "=" * 80)
    print(" " * 30 + "BACKTEST RESULTS")
    print("=" * 80)

    print(f"\n💰 PERFORMANCE:")
    print(f"   Initial Balance: ${result.initial_balance:,.2f}")
    print(f"   Final Balance: ${result.final_balance:,.2f}")
    print(f"   Total P&L: ${result.total_pnl:,.2f}")
    print(f"   ROI: {((result.final_balance - result.initial_balance) / result.initial_balance * 100):.2f}%")

    print(f"\n📊 TRADE STATISTICS:")
    print(f"   Total Trades: {result.total_trades}")
    print(f"   Winners: {result.winning_trades} ({result.win_rate:.2f}%)")
    print(f"   Losers: {result.losing_trades}")

    print(f"\n💵 P&L BREAKDOWN:")
    print(f"   Gross Profit: ${result.gross_profit:,.2f}")
    print(f"   Gross Loss: ${result.gross_loss:,.2f}")
    print(f"   Avg Win: ${result.avg_win:.2f}")
    print(f"   Avg Loss: ${result.avg_loss:.2f}")
    print(f"   Largest Win: ${result.largest_win:.2f}")
    print(f"   Largest Loss: ${result.largest_loss:.2f}")

    print(f"\n📈 METRICS:")
    print(f"   Expectancy: ${result.expectancy:.2f} per trade")
    print(f"   Profit Factor: {result.profit_factor:.2f}")
    print(f"   Sharpe Ratio: {result.sharpe_ratio:.2f}")
    print(f"   Max Drawdown: ${result.max_drawdown:.2f} ({result.max_drawdown_pct:.2f}%)")

    print(f"\n🚪 EXIT REASONS:")
    for reason, count in sorted(result.exit_reasons.items(), key=lambda x: x[1], reverse=True):
        pct = (count / result.total_trades * 100) if result.total_trades > 0 else 0
        print(f"   {reason}: {count} ({pct:.1f}%)")

def main():
    print("=" * 80)
    print(" " * 20 + "V3.1 TRAILING-ONLY STRATEGY TEST")
    print("=" * 80)

    # Load data
    print("\n📊 Loading 90 days data...")
    data_dir = Path('backend/data/historical_90d')
    
    if not data_dir.exists():
        data_dir = Path('data/historical_90d')
    
    if not data_dir.exists():
        print(f"❌ Data directory not found: {data_dir}")
        return 1
    
    # Load and combine monthly files
    monthly_files = [
        data_dir / 'BTCUSDT-1m-2024-09.csv',
        data_dir / 'BTCUSDT-1m-2024-10.csv', 
        data_dir / 'BTCUSDT-1m-2024-11.csv'
    ]
    
    dfs = []
    for file_path in monthly_files:
        if file_path.exists():
            df_month = pd.read_csv(file_path, header=None,
                                 names=['timestamp', 'open', 'high', 'low', 'close', 'volume',
                                        'close_time', 'quote_volume', 'trades', 'taker_base', 'taker_quote', 'ignore'])
            dfs.append(df_month)
            print(f"   ✅ Loaded {file_path.name}: {len(df_month):,} candles")
        else:
            print(f"   ⚠️  Missing file: {file_path.name}")
    
    if not dfs:
        print("❌ No data files found")
        return 1
    
    df = pd.concat(dfs, ignore_index=True)
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df = df.sort_values('timestamp').reset_index(drop=True)
    
    # RESAMPLE TO 5-MINUTE BARS
    print(f"   📊 Resampling to 5-minute bars...")
    df = df.set_index('timestamp')
    df_5min = df.resample('5min').agg({
        'open': 'first',
        'high': 'max', 
        'low': 'min',
        'close': 'last',
        'volume': 'sum'
    }).dropna()
    df = df_5min.reset_index()
    
    print(f"   📊 Combined total: {len(df):,} candles")
    print(f"   Period: {df['timestamp'].min()} to {df['timestamp'].max()}")
    print(f"   Days: {(df['timestamp'].max() - df['timestamp'].min()).days}")
    print(f"   Timeframe: 5-minute bars (reduced noise)")

    # Create strategy
    print("\n🎯 Initializing Trailing-Only Strategy...")
    config = TrailingConfig(
        rsi_oversold=25,        # RELAXED for 5-min: 20 → 25
        rsi_overbought=75,      # RELAXED for 5-min: 80 → 75
        bb_period=15,
        stop_loss_atr_mult=1.5,
        trailing_atr_mult=1.2,  # BACK to conservative: 1.5 → 1.2
        trailing_activation_pct=0.15,  # BACK to conservative: 0.08 → 0.15
        volume_multiplier=1.5,  # RELAXED for 5-min: 2.0 → 1.5
        min_atr_filter=0.0005,  # RELAXED for 5-min: 0.0008 → 0.0005
        bb_touch_threshold=0.008 # RELAXED for 5-min: 0.01 → 0.008
    )

    strategy = TrailingOnlyStrategy(config)
    print(f"   Strategy: {strategy.name}")
    print(f"   Config: RSI {config.rsi_oversold}/{config.rsi_overbought}, BB({config.bb_period},{config.bb_std})")
    print(f"   SL: {config.stop_loss_atr_mult}×ATR, Trail: {config.trailing_atr_mult}×ATR")
    print(f"   NO FIXED TAKE PROFIT ⭐")
    print(f"   FIXED FILTERS: Volume {config.volume_multiplier}x, ATR {config.min_atr_filter*100:.1f}%, BB ±{config.bb_touch_threshold*100:.1f}%")
    print(f"   TRAILING: Activate at {config.trailing_activation_pct:.1f}%, Distance {config.trailing_atr_mult}×ATR")
    print(f"   TIMEFRAME: 5-minute bars (reduced noise)")

    # Run backtest
    print("\n🚀 Running backtest...")
    engine = BacktestEngineV3(
        initial_balance=10000.0,
        commission_rate=0.0002,  # MAKER 0.02%
        max_positions=3
    )

    result = engine.run_backtest(strategy, df)

    # Print results
    print_results(result)

    # Strategy diagnostics
    print("\n" + "=" * 80)
    print(" " * 30 + "STRATEGY DIAGNOSTICS")
    print("=" * 80)

    diag = strategy.get_diagnostics()
    print(f"\n📊 Signal Generation:")
    print(f"   Bars processed: {diag['bars_processed']:,}")
    print(f"   Signals generated: {diag['signals_generated']:,}")
    print(f"   Filtered by volume: {diag['filtered_by_volume']:,}")
    print(f"   Filtered by ATR: {diag['filtered_by_atr']:,}")
    print(f"   Conversion rate: {diag['conversion_rate']:.3f}%")

    # Comparison vs V2.x
    print("\n" + "=" * 80)
    print(" " * 30 + "COMPARISON VS V2.x")
    print("=" * 80)

    print("\n📊 V2.x (Fixed TP/SL):")
    print("   Best: 53.85% WR, -$6.96 expectancy (13 trades)")
    print("   Worst: 15.57% WR, -$2.22 expectancy (3,244 trades)")
    print("   Problem: TP rarely reached (16%), SL hit often (41-50%)")

    print(f"\n🚀 V3.1 (Trailing Only):")
    print(f"   Win Rate: {result.win_rate:.2f}%")
    print(f"   Expectancy: ${result.expectancy:.2f}")
    print(f"   Trades: {result.total_trades}")
    print(f"   Innovation: No TP limit - winners can run")

    # Success criteria
    print("\n" + "=" * 80)
    print(" " * 35 + "EVALUATION")
    print("=" * 80)

    criteria = {
        "Trades >= 50": result.total_trades >= 50,
        "Win Rate >= 45%": result.win_rate >= 45,
        "Expectancy > $0.40": result.expectancy > 0.40,
        "Profit Factor >= 1.2": result.profit_factor >= 1.2,
        "Sharpe >= 0.5": result.sharpe_ratio >= 0.5
    }

    print("\n✅ SUCCESS CRITERIA:")
    for criterion, passed in criteria.items():
        status = "✅" if passed else "❌"
        print(f"   {status} {criterion}: {passed}")

    score = sum(criteria.values())
    total = len(criteria)

    print(f"\n📊 Score: {score}/{total} criteria met")

    if score >= 4:
        print("\n🎉 SUCCESS! Strategy is profitable and ready for production")
        print("   Next: V3.2 - Grid Trading Strategy")
    elif score >= 3:
        print("\n✅ PROMISING! Minor optimization needed")
        print("   Action: Adjust trailing parameters and re-test")
    else:
        print("\n⚠️ NEEDS WORK. Consider:")
        print("   - Relax entry filters (more trades)")
        print("   - Adjust trailing activation threshold")
        print("   - Try different timeframe (5-min)")

    print("\n" + "=" * 80)
    print("✅ TEST COMPLETE")
    print("=" * 80)

    return 0

if __name__ == "__main__":
    sys.exit(main())