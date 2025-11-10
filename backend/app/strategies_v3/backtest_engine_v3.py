#!/usr/bin/env python3
"""
Backtest Engine V3.0

Simplified engine focused on:
- Multi-position support (up to 3 simultaneous)
- Trailing stop logic
- Clean metrics calculation
- No complex dependencies
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class Trade:
    """Single trade record"""
    trade_id: int
    side: str
    entry_time: datetime
    entry_price: float
    quantity: float
    stop_loss: float
    take_profit: Optional[float]
    atr: float

    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    exit_reason: Optional[str] = None
    pnl: Optional[float] = None
    pnl_pct: Optional[float] = None

    trailing_active: bool = False
    peak_price: Optional[float] = None
    trailing_stop: Optional[float] = None

    commission: float = 0.0

@dataclass
class BacktestResult:
    """Backtest results"""
    strategy_name: str
    initial_balance: float
    final_balance: float

    trades: List[Trade] = field(default_factory=list)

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

class BacktestEngineV3:
    """
    Clean backtest engine for V3.0 strategies
    """

    def __init__(
        self,
        initial_balance: float = 10000.0,
        commission_rate: float = 0.0002,  # 0.02% MAKER
        max_positions: int = 3
    ):
        self.initial_balance = initial_balance
        self.current_balance = initial_balance
        self.commission_rate = commission_rate
        self.max_positions = max_positions

        self.open_positions: List[Trade] = []
        self.closed_trades: List[Trade] = []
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

        # Process each bar
        for idx, row in df.iterrows():
            # 1. Check exits for open positions
            positions_to_close = []
            for position in self.open_positions:
                exit_signal = strategy.check_exit_trailing(position, row)
                if exit_signal:
                    positions_to_close.append((position, exit_signal))

            # Close positions
            for position, exit_signal in positions_to_close:
                self._close_position(position, exit_signal, row['timestamp'])

            # 2. Check for new entries (if space available)
            if len(self.open_positions) < self.max_positions:
                entry_signal = strategy.check_entry_signal(row)
                if entry_signal:
                    self._open_position(entry_signal, row['timestamp'])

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

    def _open_position(self, signal: Dict, timestamp: datetime):
        """Open new position"""

        self.trade_counter += 1

        # Calculate position size (simple: $1000 per trade)
        position_value = 1000.0
        quantity = position_value / signal['entry_price']
        commission = position_value * self.commission_rate

        trade = Trade(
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

        self.open_positions.append(trade)
        self.current_balance -= commission

    def _close_position(self, position: Trade, exit_signal: Dict, timestamp: datetime):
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