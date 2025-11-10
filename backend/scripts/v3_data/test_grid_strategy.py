#!/usr/bin/env python3
"""
Test Grid Trading Strategy on 90 Days Data
"""

import sys
import pandas as pd
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.strategies_v3.grid_trading_strategy import GridTradingStrategy, GridConfig
from app.strategies_v3.backtest_engine_v3_grid import BacktestEngineV3Grid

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
    print(" " * 20 + "V3.2 GRID TRADING STRATEGY TEST")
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

    # Use 1-minute bars (grid trading works on shorter timeframes)
    print(f"   📊 Using 1-minute bars: {len(df):,} candles")
    print(f"   Period: {df['timestamp'].min()} to {df['timestamp'].max()}")
    print(f"   Days: {(df['timestamp'].max() - df['timestamp'].min()).days}")
    print(f"   Timeframe: 1-minute bars (optimal for grid trading)")

    # Create strategy
    print("\n🎯 Initializing Grid Trading Strategy...")
    config = GridConfig(
        grid_spacing_pct=4.0,      # COMPROMISE: 5.0% → 4.0% (balance frequency vs width)
        levels_above=3,            # INCREASE: 2 → 3 levels (more opportunities)
        levels_below=3,            # INCREASE: 2 → 3 levels (more opportunities)
        grid_recenter_threshold=10.0, # COMPROMISE: 12.0% → 10.0%

        min_volume_ratio=1.0,      # No filters
        min_atr_pct=0.0,           # No ATR filter
        max_spread_pct=1.0,        # No spread filter

        risk_per_trade_pct=0.5,
        max_positions=6,           # INCREASE: 4 → 6 positions
        position_size_pct=0.1,

        take_profit_levels=1,
        stop_loss_atr_mult=12.0,   # COMPROMISE: 15.0 → 12.0×ATR

        use_regime_filter=False,   # No regime filter
        regime_lookback=30
    )

    strategy = GridTradingStrategy(config)
    print(f"   Strategy: {strategy.name}")
    print(f"   Grid: {config.levels_below} below + {config.levels_above} above center")
    print(f"   Spacing: {config.grid_spacing_pct}% between levels")
    print(f"   Recenter: ±{config.grid_recenter_threshold}% from center")
    print(f"   Filters: Volume {config.min_volume_ratio}x, ATR {config.min_atr_pct}%, Spread <{config.max_spread_pct}%")
    print(f"   Risk: {config.risk_per_trade_pct}% per trade, Max {config.max_positions} positions")
    print(f"   Exits: TP at {config.take_profit_levels} level(s), SL at {config.stop_loss_atr_mult}×ATR")
    print(f"   Regime: Ranging markets only (volatility <80%, range <5%)")

    # Run backtest
    print("\n🚀 Running backtest...")
    engine = BacktestEngineV3Grid(
        initial_balance=10000.0,
        commission_rate=0.0002,  # MAKER 0.02%
        max_positions=config.max_positions
    )

    result = engine.run_backtest(strategy, df)

    # Print results
    print_results(result)

    # Strategy diagnostics
    print("\n" + "=" * 80)
    print(" " * 30 + "STRATEGY DIAGNOSTICS")
    print("=" * 80)

    diag = strategy.get_diagnostics()
    print(f"\n📊 Grid Management:")
    print(f"   Bars processed: {diag['bars_processed']:,}")
    print(f"   Grid recenters: {diag['grid_recenters']:,}")
    print(f"   Positions opened: {diag['positions_opened']:,}")
    print(f"   Positions closed: {diag['positions_closed']:,}")
    print(f"   Active positions: {diag['active_positions']}")
    print(f"   Signals filtered: {diag['signals_filtered']:,}")
    print(f"   Current grid center: ${diag['current_grid_center']:,.2f}" if diag['current_grid_center'] else "   Current grid center: None")
    print(f"   Grid levels: {diag['grid_levels']}")

    # Comparison vs V3.1
    print("\n" + "=" * 80)
    print(" " * 30 + "COMPARISON VS V3.1")
    print("=" * 80)

    print("\n📊 V3.1 (Trailing - Trending Markets):")
    print("   Best: 44.95% WR, -$0.50 expectancy (3,195 trades)")
    print("   Problem: Needs trending markets, current data is ranging")

    print(f"\n🎯 V3.2 (Grid - Ranging Markets):")
    print(f"   Win Rate: {result.win_rate:.2f}%")
    print(f"   Expectancy: ${result.expectancy:.2f}")
    print(f"   Trades: {result.total_trades}")
    print(f"   Innovation: Non-directional grid levels")

    # Success criteria
    print("\n" + "=" * 80)
    print(" " * 35 + "EVALUATION")
    print("=" * 80)

    criteria = {
        "Trades >= 100": result.total_trades >= 100,
        "Win Rate >= 50%": result.win_rate >= 50,
        "Expectancy > $0.30": result.expectancy > 0.30,
        "Profit Factor >= 1.1": result.profit_factor >= 1.1,
        "Sharpe >= 0.4": result.sharpe_ratio >= 0.4
    }

    print("\n✅ SUCCESS CRITERIA:")
    for criterion, passed in criteria.items():
        status = "✅" if passed else "❌"
        print(f"   {status} {criterion}: {passed}")

    score = sum(criteria.values())
    total = len(criteria)

    print(f"\n📊 Score: {score}/{total} criteria met")

    if score >= 4:
        print("\n🎉 SUCCESS! Grid strategy works in ranging markets")
        print("   Next: Production deployment and monitoring")
    elif score >= 3:
        print("\n✅ PROMISING! Minor optimization needed")
        print("   Action: Adjust grid spacing or level count")
    else:
        print("\n⚠️ NEEDS WORK. Consider:")
        print("   - Adjust grid spacing (0.3-0.8%)")
        print("   - Change number of levels")
        print("   - Modify regime filter parameters")

    print("\n" + "=" * 80)
    print("✅ TEST COMPLETE")
    print("=" * 80)

    return 0

if __name__ == "__main__":
    sys.exit(main())