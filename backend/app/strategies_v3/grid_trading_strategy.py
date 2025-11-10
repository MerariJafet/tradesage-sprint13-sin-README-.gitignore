#!/usr/bin/env python3
"""
TradeSage V3.2 - Grid Trading Strategy

Key Innovation: NON-DIRECTIONAL RANGE TRADING
- Buy low, sell high within defined ranges
- Multiple grid levels for systematic entries/exits
- Profits from price oscillations, not trends

Philosophy:
- Entry: Price touches grid levels (support/resistance)
- Exit: Opposite grid level hit (profit taking)
- Result: Consistent profits in ranging markets

Expected Performance:
- Win Rate: 50-60%
- Expectancy: +$0.30-0.50 per trade
- Avg Win: $25-35 (grid profits)
- Avg Loss: $20-25 (stop loss)
- Sharpe: 0.5-0.8

Author: TradeSage V3.0 Team
Date: Nov 2025
"""

from typing import Optional, Dict, List
from dataclasses import dataclass
import pandas as pd
import numpy as np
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
class GridConfig:
    """Configuration for grid trading strategy"""

    # Grid parameters
    grid_spacing_pct: float = 0.5  # 0.5% between grid levels
    levels_above: int = 5          # Levels above center
    levels_below: int = 5          # Levels below center
    grid_recenter_threshold: float = 2.0  # Recenter when price moves 2% from center

    # Entry filters
    min_volume_ratio: float = 1.5  # Volume > 1.5x average
    min_atr_pct: float = 0.03      # Min 0.03% ATR (avoid dead markets)
    max_spread_pct: float = 0.02   # Max 0.02% spread (liquidity filter)

    # Risk management
    risk_per_trade_pct: float = 0.5  # Risk per grid position
    max_positions: int = 10          # Max open positions across all levels
    position_size_pct: float = 0.1   # Position size as % of capital per level

    # Exit parameters
    take_profit_levels: int = 1     # Exit after 1 level profit (grid distance)
    stop_loss_atr_mult: float = 2.0 # SL = 2x ATR from entry

    # Market regime filter
    use_regime_filter: bool = True
    regime_lookback: int = 50       # Bars to check for ranging market

class GridTradingStrategy:
    """
    Grid trading strategy for ranging markets
    Places buy/sell orders at predetermined price levels
    """

    def __init__(self, config: Optional[GridConfig] = None):
        self.config = config or GridConfig()
        self.name = "GridTrading"

        # Grid state
        self.grid_center: Optional[float] = None
        self.grid_levels: Dict[int, float] = {}  # level -> price
        self.active_positions: List[GridPosition] = []

        # Statistics
        self.bars_processed = 0
        self.grid_recenters = 0
        self.positions_opened = 0
        self.positions_closed = 0
        self.signals_filtered = 0

    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all required indicators
        """

        # ATR for volatility and stop losses
        high_low = df['high'] - df['low']
        high_close = abs(df['high'] - df['close'].shift())
        low_close = abs(df['low'] - df['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)
        df['atr'] = true_range.rolling(window=14).mean()
        df['atr_pct'] = df['atr'] / df['close']

        # Volume for confirmation
        df['volume_sma'] = df['volume'].rolling(window=20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_sma']

        # Spread estimate (high-low %)
        df['spread_pct'] = ((df['high'] - df['low']) / df['close']) * 100

        # Market regime indicator (simplified range detection)
        # Calculate rolling volatility (std dev of returns)
        df['returns'] = df['close'].pct_change()
        df['volatility'] = df['returns'].rolling(window=self.config.regime_lookback).std() * np.sqrt(252)  # Annualized

        # Ranging market = low volatility + price within recent range
        price_range = df['high'].rolling(self.config.regime_lookback).max() - df['low'].rolling(self.config.regime_lookback).min()
        df['price_range_pct'] = (price_range / df['close']) * 100
        df['is_ranging'] = (df['volatility'] < 0.8) & (df['price_range_pct'] < 5.0)  # Low vol + <5% range

        return df

    def _calculate_grid_levels(self, center_price: float) -> Dict[int, float]:
        """
        Calculate grid levels around center price
        """
        levels = {}

        for level in range(-self.config.levels_below, self.config.levels_above + 1):
            if level == 0:
                continue  # Skip center level

            price_change = center_price * (self.config.grid_spacing_pct / 100) * level
            levels[level] = center_price + price_change

        return levels

    def _should_recenter_grid(self, current_price: float) -> bool:
        """
        Check if grid should be recentered based on price movement
        """
        if self.grid_center is None:
            return True

        deviation_pct = abs((current_price - self.grid_center) / self.grid_center) * 100
        return deviation_pct >= self.config.grid_recenter_threshold

    def _get_available_levels(self) -> List[int]:
        """
        Get grid levels that don't have active positions
        """
        occupied_levels = {pos.level for pos in self.active_positions if pos.exit_time is None}
        all_levels = set(range(-self.config.levels_below, self.config.levels_above + 1))
        all_levels.discard(0)  # Remove center
        return list(all_levels - occupied_levels)

    def check_entry_signal(self, row: pd.Series) -> Optional[List[Dict]]:
        """
        Check for grid entry signals
        Returns list of signals for different levels
        """

        self.bars_processed += 1
        current_price = row['close']
        volume_ratio = row['volume_ratio']
        atr_pct = row['atr_pct']
        spread_pct = row['spread_pct']
        is_ranging = row['is_ranging']

        # Market filters
        if volume_ratio < self.config.min_volume_ratio:
            self.signals_filtered += 1
            return None

        if atr_pct * 100 < self.config.min_atr_pct:
            self.signals_filtered += 1
            return None

        if spread_pct > self.config.max_spread_pct:
            self.signals_filtered += 1
            return None

        if self.config.use_regime_filter and not is_ranging:
            self.signals_filtered += 1
            return None

        # Check if we need to recenter the grid
        if self._should_recenter_grid(current_price):
            self.grid_center = current_price
            self.grid_levels = self._calculate_grid_levels(current_price)
            self.grid_recenters += 1

        # Check for level touches
        signals = []
        available_levels = self._get_available_levels()

        for level in available_levels:
            grid_price = self.grid_levels[level]

            # LONG signal: price touches lower grid level
            if level < 0 and current_price <= grid_price:
                stop_loss = current_price - (row['atr'] * self.config.stop_loss_atr_mult)

                signals.append({
                    'level': level,
                    'side': 'LONG',
                    'entry_price': current_price,
                    'grid_price': grid_price,
                    'stop_loss': stop_loss,
                    'atr': row['atr'],
                    'reason': f'GRID_LEVEL_{level}',
                    'volume_ratio': volume_ratio,
                    'atr_pct': atr_pct
                })

            # SHORT signal: price touches upper grid level
            elif level > 0 and current_price >= grid_price:
                stop_loss = current_price + (row['atr'] * self.config.stop_loss_atr_mult)

                signals.append({
                    'level': level,
                    'side': 'SHORT',
                    'entry_price': current_price,
                    'grid_price': grid_price,
                    'stop_loss': stop_loss,
                    'atr': row['atr'],
                    'reason': f'GRID_LEVEL_{level}',
                    'volume_ratio': volume_ratio,
                    'atr_pct': atr_pct
                })

        return signals if signals else None

    def check_exit_signal(self, position: GridPosition, row: pd.Series) -> Optional[Dict]:
        """
        Check if position should be closed
        """

        current_price = row['close']
        high = row['high']
        low = row['low']

        # Check stop loss first
        if position.side == 'LONG':
            if low <= position.stop_loss:
                pnl_pct = ((position.stop_loss - position.entry_price) / position.entry_price) * 100
                return {
                    'exit_price': position.stop_loss,
                    'reason': 'STOP_LOSS',
                    'pnl_pct': pnl_pct
                }
        else:  # SHORT
            if high >= position.stop_loss:
                pnl_pct = ((position.entry_price - position.stop_loss) / position.entry_price) * 100
                return {
                    'exit_price': position.stop_loss,
                    'reason': 'STOP_LOSS',
                    'pnl_pct': pnl_pct
                }

        # Check take profit at opposite grid level
        target_level = position.level + (self.config.take_profit_levels * (1 if position.side == 'LONG' else -1))

        if target_level in self.grid_levels:
            target_price = self.grid_levels[target_level]

            if position.side == 'LONG' and high >= target_price:
                pnl_pct = ((target_price - position.entry_price) / position.entry_price) * 100
                return {
                    'exit_price': target_price,
                    'reason': 'TAKE_PROFIT',
                    'pnl_pct': pnl_pct,
                    'target_level': target_level
                }
            elif position.side == 'SHORT' and low <= target_price:
                pnl_pct = ((position.entry_price - target_price) / position.entry_price) * 100
                return {
                    'exit_price': target_price,
                    'reason': 'TAKE_PROFIT',
                    'pnl_pct': pnl_pct,
                    'target_level': target_level
                }

        return None  # Hold position

    def get_diagnostics(self) -> Dict:
        """Get strategy diagnostics"""

        active_positions = [p for p in self.active_positions if p.exit_time is None]

        return {
            'bars_processed': self.bars_processed,
            'grid_recenters': self.grid_recenters,
            'positions_opened': self.positions_opened,
            'positions_closed': self.positions_closed,
            'active_positions': len(active_positions),
            'signals_filtered': self.signals_filtered,
            'current_grid_center': self.grid_center,
            'grid_levels': len(self.grid_levels)
        }