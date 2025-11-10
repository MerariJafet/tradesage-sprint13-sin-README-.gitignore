#!/usr/bin/env python3
"""
Backtest Engine V3.2 - Grid Trading Support

Extended engine for grid trading strategies:
- Multiple position support (grid levels)
- Grid-specific position management
- Compatible with both trailing and grid strategies
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class GridPosition:
    """Single grid position"""
    level: int  # Grid level (-5 to +5, 0 is center)
    side: str   # 'LONG' or 'SHORT'
    entry_time: datetime
    entry_price: float
    quantity: float
    grid_price: float  # The grid level price
    stop_loss: float

    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    exit_reason: Optional[str] = None
    pnl: Optional[float] = None
    pnl_pct: Optional[float] = None

    commission: float = 0.0

@dataclass
class BacktestResult:
    """Backtest results"""
    strategy_name: str
    initial_balance: float
    final_balance: float

    trades: List = field(default_factory=list)  # Can be Trade or GridPosition objects

    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0

    win_rate: float = 0.0

    total_pnl: float = 0.0
    gross_profit: float = 0.0
    gross_loss: float = 0.0

    avg_win: float = 0.0
    avg_loss: float = 0.0
    largest_win: float = 0.0
    largest_loss: float = 0.0

    expectancy: float = 0.0
    profit_factor: float = 0.0

    max_drawdown: float = 0.0
    max_drawdown_pct: float = 0.0

    sharpe_ratio: float = 0.0

    exit_reasons: Dict[str, int] = field(default_factory=dict)

class BacktestEngineV3Grid:
    """
    Extended backtest engine for V3.2 grid strategies
    """

    def __init__(
        self,
        initial_balance: float = 10000.0,
        commission_rate: float = 0.0002,  # 0.02% MAKER
        max_positions: int = 10  # Higher for grid strategies
    ):
        self.initial_balance = initial_balance
        self.current_balance = initial_balance
        self.commission_rate = commission_rate
        self.max_positions = max_positions

        self.open_positions = []  # Can be Trade or GridPosition objects
        self.closed_trades = []
        self.trade_counter = 0

        self.equity_curve = []

    def run_backtest(
        self,
        strategy,
        df: pd.DataFrame
    ) -> BacktestResult:
        """
        Run backtest on historical data
        """

        print(f"\n🚀 Running backtest: {strategy.name}")
        print(f"   Bars: {len(df):,}")
        print(f"   Period: {df['timestamp'].min()} to {df['timestamp'].max()}")
        print(f"   Initial balance: ${self.initial_balance:,.2f}\n")

        # Calculate indicators
        print("📊 Calculating indicators...")
        df = strategy.calculate_indicators(df)
        df = df.dropna()  # Remove warmup period
        print(f"   Ready bars: {len(df):,}\n")

        # Detect strategy type
        is_grid_strategy = hasattr(strategy, 'check_exit_signal')

        # Process each bar
        for idx, row in df.iterrows():
            # 1. Check exits for open positions
            positions_to_close = []
            for position in self.open_positions:
                if is_grid_strategy:
                    exit_signal = strategy.check_exit_signal(position, row)
                else:
                    exit_signal = strategy.check_exit_trailing(position, row)

                if exit_signal:
                    positions_to_close.append((position, exit_signal))

            # Close positions
            for position, exit_signal in positions_to_close:
                self._close_position(position, exit_signal, row['timestamp'])

            # 2. Check for new entries (if space available)
            remaining_slots = self.max_positions - len(self.open_positions)
            if remaining_slots > 0:
                entry_signals = strategy.check_entry_signal(row)

                if entry_signals:
                    # Handle both single signal and list of signals
                    if not isinstance(entry_signals, list):
                        entry_signals = [entry_signals]

                    # Open positions up to available slots
                    for signal in entry_signals[:remaining_slots]:
                        if signal:  # Skip None signals
                            self._open_position(signal, row['timestamp'], is_grid_strategy)

        # Close remaining positions at end
        for position in self.open_positions[:]:
            self._close_position(
                position,
                {
                    'exit_price': df.iloc[-1]['close'],
                    'reason': 'BACKTEST_END',
                    'pnl_pct': 0
                },
                df.iloc[-1]['timestamp']
            )

        # Calculate results
        result = self._calculate_results(strategy.name)

        return result

    def _open_position(self, signal: Dict, timestamp: datetime, is_grid_strategy: bool = False):
        """Open new position"""

        self.trade_counter += 1

        # Calculate position size based on risk
        if is_grid_strategy:
            # Grid strategy: use position_size_pct of capital
            position_value = self.current_balance * 0.01  # INCREASED: 0.1% → 1% per position
        else:
            # Trailing strategy: fixed $1000 per trade
            position_value = 1000.0

        quantity = position_value / signal['entry_price']
        commission = position_value * self.commission_rate

        if is_grid_strategy:
            # Create GridPosition
            position = GridPosition(
                level=signal.get('level', 0),
                side=signal['side'],
                entry_time=timestamp,
                entry_price=signal['entry_price'],
                quantity=quantity,
                grid_price=signal.get('grid_price', signal['entry_price']),
                stop_loss=signal['stop_loss'],
                commission=commission
            )
        else:
            # Create Trade (from original engine)
            from app.strategies_v3.trailing_only_strategy import Trade
            position = Trade(
                trade_id=self.trade_counter,
                side=signal['side'],
                entry_time=timestamp,
                entry_price=signal['entry_price'],
                quantity=quantity,
                stop_loss=signal['stop_loss'],
                take_profit=signal.get('take_profit'),
                atr=signal['atr'],
                commission=commission
            )

        self.open_positions.append(position)
        self.current_balance -= commission

    def _close_position(self, position, exit_signal: Dict, timestamp: datetime):
        """Close position"""

        position.exit_time = timestamp
        position.exit_price = exit_signal['exit_price']
        position.exit_reason = exit_signal['reason']

        # Calculate P&L
        if position.side == 'LONG':
            pnl = (position.exit_price - position.entry_price) * position.quantity
        else:  # SHORT
            pnl = (position.entry_price - position.exit_price) * position.quantity

        # Commission on exit
        exit_commission = position.exit_price * position.quantity * self.commission_rate
        pnl -= exit_commission

        position.pnl = pnl
        position.pnl_pct = exit_signal.get('pnl_pct', 0)
        position.commission += exit_commission

        # Update balance
        self.current_balance += pnl

        # Move to closed
        self.closed_trades.append(position)
        self.open_positions.remove(position)

        # Record equity
        self.equity_curve.append(self.current_balance)

    def _calculate_results(self, strategy_name: str) -> BacktestResult:
        """Calculate performance metrics"""

        result = BacktestResult(
            strategy_name=strategy_name,
            initial_balance=self.initial_balance,
            final_balance=self.current_balance,
            trades=self.closed_trades
        )

        if not self.closed_trades:
            return result

        # Basic stats
        result.total_trades = len(self.closed_trades)

        wins = [t for t in self.closed_trades if t.pnl > 0]
        losses = [t for t in self.closed_trades if t.pnl <= 0]

        result.winning_trades = len(wins)
        result.losing_trades = len(losses)
        result.win_rate = (len(wins) / result.total_trades) * 100 if result.total_trades > 0 else 0

        # P&L
        result.total_pnl = sum(t.pnl for t in self.closed_trades)
        result.gross_profit = sum(t.pnl for t in wins) if wins else 0
        result.gross_loss = abs(sum(t.pnl for t in losses)) if losses else 0

        result.avg_win = result.gross_profit / len(wins) if wins else 0
        result.avg_loss = result.gross_loss / len(losses) if losses else 0

        result.largest_win = max((t.pnl for t in wins), default=0)
        result.largest_loss = min((t.pnl for t in losses), default=0)

        # Expectancy
        if result.total_trades > 0:
            result.expectancy = result.total_pnl / result.total_trades

        # Profit factor
        if result.gross_loss > 0:
            result.profit_factor = result.gross_profit / result.gross_loss

        # Exit reasons
        for trade in self.closed_trades:
            reason = trade.exit_reason or 'UNKNOWN'
            result.exit_reasons[reason] = result.exit_reasons.get(reason, 0) + 1

        # Drawdown
        if self.equity_curve:
            equity = np.array(self.equity_curve)
            running_max = np.maximum.accumulate(equity)
            drawdown = equity - running_max
            result.max_drawdown = abs(drawdown.min())
            result.max_drawdown_pct = (result.max_drawdown / self.initial_balance) * 100 if self.initial_balance > 0 else 0

        # Sharpe (simplified)
        if self.equity_curve:
            returns = np.diff(self.equity_curve) / self.equity_curve[:-1]
            if len(returns) > 0 and returns.std() > 0:
                result.sharpe_ratio = (returns.mean() / returns.std()) * np.sqrt(252)  # Annualized

        return result