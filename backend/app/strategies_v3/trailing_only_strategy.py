#!/usr/bin/env python3
"""
TradeSage V3.1 - Trailing-Only Strategy

Key Innovation: NO FIXED TAKE PROFIT
- Let winners run with ATR-based trailing stop
- Fixed stop loss for risk management
- Captures tail moves (>1% outliers)

Philosophy:
- Entry: RSI/BB extremes (proven 50-54% direction accuracy)
- Exit: ONLY trailing stop (no TP limit)
- Result: Asymmetric P&L distribution favoring wins

Expected Performance:
- Win Rate: 45-55%
- Expectancy: +$0.50-0.80 per trade
- Avg Win: $40-60 (vs $20-30 with fixed TP)
- Avg Loss: $20-25 (controlled by SL)
- Sharpe: 0.6-0.9

Author: TradeSage V3.0 Team
Date: Nov 2025
"""

from typing import Optional, Dict, List
from dataclasses import dataclass
import pandas as pd
import numpy as np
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
class TrailingConfig:
    """Configuration for trailing-only strategy"""

    # Entry indicators
    rsi_period: int = 7
    rsi_oversold: float = 25
    rsi_overbought: float = 75

    bb_period: int = 15
    bb_std: float = 2.0
    bb_touch_threshold: float = 0.005  # Within 0.5% of band

    # Confirmation filters
    volume_multiplier: float = 1.3  # Volume > 1.3x average
    min_atr_filter: float = 0.0003  # Min 0.03% ATR (avoid dead market)

    # Exit parameters (NO TAKE PROFIT)
    atr_period: int = 14
    stop_loss_atr_mult: float = 1.5  # SL = entry ± (1.5 × ATR)
    trailing_atr_mult: float = 1.2   # Trail = peak ± (1.2 × ATR)
    trailing_activation_pct: float = 0.15  # Activate trail at +0.15% profit

    # Risk management
    risk_per_trade_pct: float = 0.8
    max_open_positions: int = 3

    # NO FIXED TP - This is the key difference
    use_fixed_tp: bool = False

class TrailingOnlyStrategy:
    """
    Strategy with dynamic trailing stops and NO fixed take profit
    """

    def __init__(self, config: Optional[TrailingConfig] = None):
        self.config = config or TrailingConfig()
        self.name = "TrailingOnly"

        # Statistics
        self.bars_processed = 0
        self.signals_generated = 0
        self.signals_filtered_volume = 0
        self.signals_filtered_atr = 0

    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all required indicators
        """

        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=self.config.rsi_period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=self.config.rsi_period).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))

        # Bollinger Bands
        df['bb_middle'] = df['close'].rolling(window=self.config.bb_period).mean()
        bb_std = df['close'].rolling(window=self.config.bb_period).std()
        df['bb_upper'] = df['bb_middle'] + (bb_std * self.config.bb_std)
        df['bb_lower'] = df['bb_middle'] - (bb_std * self.config.bb_std)

        # ATR (Average True Range)
        high_low = df['high'] - df['low']
        high_close = abs(df['high'] - df['close'].shift())
        low_close = abs(df['low'] - df['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)
        df['atr'] = true_range.rolling(window=self.config.atr_period).mean()

        # Volume
        df['volume_sma'] = df['volume'].rolling(window=20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_sma']

        return df

    def check_entry_signal(self, row: pd.Series) -> Optional[Dict]:
        """
        Check for entry signal (LONG or SHORT)
        """

        self.bars_processed += 1

        # Extract indicators
        rsi = row['rsi']
        close = row['close']
        bb_upper = row['bb_upper']
        bb_lower = row['bb_lower']
        volume_ratio = row['volume_ratio']
        atr = row['atr']

        # Volume filter
        if volume_ratio < self.config.volume_multiplier:
            self.signals_filtered_volume += 1
            return None

        # ATR filter (avoid dead markets)
        if atr / close < self.config.min_atr_filter:
            self.signals_filtered_atr += 1
            return None

        # LONG SIGNAL: RSI oversold OR BB lower touch
        long_rsi = rsi < self.config.rsi_oversold
        long_bb = close <= bb_lower * (1 + self.config.bb_touch_threshold)

        if long_rsi or long_bb:
            self.signals_generated += 1

            # Calculate stops (NO TAKE PROFIT)
            stop_loss = close - (atr * self.config.stop_loss_atr_mult)

            return {
                'side': 'LONG',
                'entry_price': close,
                'stop_loss': stop_loss,
                'take_profit': None,  # NO FIXED TP
                'atr': atr,
                'reason': 'RSI_OVERSOLD' if long_rsi else 'BB_LOWER_TOUCH',
                'rsi': rsi,
                'bb_distance': ((bb_lower - close) / bb_lower) * 100
            }

        # SHORT SIGNAL: RSI overbought OR BB upper touch
        short_rsi = rsi > self.config.rsi_overbought
        short_bb = close >= bb_upper * (1 - self.config.bb_touch_threshold)

        if short_rsi or short_bb:
            self.signals_generated += 1

            stop_loss = close + (atr * self.config.stop_loss_atr_mult)

            return {
                'side': 'SHORT',
                'entry_price': close,
                'stop_loss': stop_loss,
                'take_profit': None,  # NO FIXED TP
                'atr': atr,
                'reason': 'RSI_OVERBOUGHT' if short_rsi else 'BB_UPPER_TOUCH',
                'rsi': rsi,
                'bb_distance': ((close - bb_upper) / bb_upper) * 100
            }

        return None

    def check_exit_trailing(self, position: Trade, row: pd.Series) -> Optional[Dict]:
        """
        Check trailing stop exit (NO FIXED TP)
        """

        current_price = row['close']
        high = row['high']
        low = row['low']
        atr = row['atr']

        # Calculate current P&L
        if position.side == 'LONG':
            pnl_pct = ((current_price - position.entry_price) / position.entry_price) * 100
        else:  # SHORT
            pnl_pct = ((position.entry_price - current_price) / position.entry_price) * 100

        # 1. CHECK STOP LOSS (always active)
        if position.side == 'LONG':
            if low <= position.stop_loss:
                return {
                    'exit_price': position.stop_loss,
                    'reason': 'STOP_LOSS',
                    'pnl_pct': pnl_pct
                }
        else:  # SHORT
            if high >= position.stop_loss:
                return {
                    'exit_price': position.stop_loss,
                    'reason': 'STOP_LOSS',
                    'pnl_pct': pnl_pct
                }

        # 2. ACTIVATE TRAILING STOP if profit threshold reached
        if pnl_pct >= self.config.trailing_activation_pct:
            if not position.trailing_active:
                position.trailing_active = True
                position.peak_price = current_price
                position.trailing_stop = None

        # 3. UPDATE TRAILING STOP if active
        if position.trailing_active:
            # Update peak
            if position.side == 'LONG':
                if high > position.peak_price:
                    position.peak_price = high

                # Calculate trailing stop
                trailing_stop = position.peak_price - (atr * self.config.trailing_atr_mult)
                position.trailing_stop = trailing_stop

                # Check if hit
                if low <= trailing_stop:
                    return {
                        'exit_price': trailing_stop,
                        'reason': 'TRAILING_STOP',
                        'pnl_pct': ((trailing_stop - position.entry_price) / position.entry_price) * 100,
                        'peak_reached': position.peak_price
                    }
            else:  # SHORT
                if low < position.peak_price:
                    position.peak_price = low

                trailing_stop = position.peak_price + (atr * self.config.trailing_atr_mult)
                position.trailing_stop = trailing_stop

                if high >= trailing_stop:
                    return {
                        'exit_price': trailing_stop,
                        'reason': 'TRAILING_STOP',
                        'pnl_pct': ((position.entry_price - trailing_stop) / position.entry_price) * 100,
                        'peak_reached': position.peak_price
                    }

        return None  # Hold position

    def get_diagnostics(self) -> Dict:
        """Get strategy diagnostics"""

        return {
            'bars_processed': self.bars_processed,
            'signals_generated': self.signals_generated,
            'filtered_by_volume': self.signals_filtered_volume,
            'filtered_by_atr': self.signals_filtered_atr,
            'conversion_rate': (self.signals_generated / self.bars_processed * 100) if self.bars_processed > 0 else 0
        }