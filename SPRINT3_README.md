# Sprint 3: Technical Indicators Implementation

## Overview

Sprint 3 implements a comprehensive technical analysis system for the scalping trading bot. The system includes 7 key indicators with real-time calculation, Redis caching, and REST API endpoints.

## Architecture

```
WebSocket Data Flow:
Binance WS → WS Manager → Data Writer + Indicator Manager → Redis Cache → API

Indicator Manager:
├── ATR (Average True Range) - Volatility
├── Bollinger Bands - Compression/Expansion
├── RSI (2,3,5,14 periods) - Momentum
├── MACD - Trend Analysis
├── VWAP - Volume Weighted Price
└── OBI (Order Book Imbalance) - Market Pressure
```

## Indicators Implemented

### 1. ATR (Average True Range)
- **Purpose**: Measures volatility using true range
- **Parameters**: period=14 (default)
- **Calculations**:
  - True Range = max(high-low, |high-prev_close|, |low-prev_close|)
  - ATR = Rolling mean of True Range
- **Methods**:
  - `get_atr_multiple(price, stop_loss)` - Risk multiples

### 2. Bollinger Bands
- **Purpose**: Detects volatility compression and expansion
- **Parameters**: period=20, num_std=2.0
- **Calculations**:
  - Middle = SMA(close, period)
  - Upper/Lower = Middle ± (std_dev × num_std)
  - Bandwidth = (upper-lower)/middle
- **Methods**:
  - `is_compressed(threshold)` - Detects squeeze conditions
  - `get_position(price)` - Price position relative to bands

### 3. RSI (Relative Strength Index)
- **Purpose**: Momentum oscillator (0-100 scale)
- **Parameters**: Multiple periods (2,3,5,14)
- **Calculations**:
  - RS = avg_gain / avg_loss
  - RSI = 100 - (100 / (1 + RS))
- **Methods**:
  - `is_oversold(threshold)` - Below threshold (default 30)
  - `is_overbought(threshold)` - Above threshold (default 70)
  - `is_extreme(overbought, oversold)` - Extreme conditions

### 4. MACD (Moving Average Convergence Divergence)
- **Purpose**: Trend following momentum indicator
- **Parameters**: fast=12, slow=26, signal=9
- **Calculations**:
  - MACD Line = EMA(close, fast) - EMA(close, slow)
  - Signal Line = EMA(MACD Line, signal)
  - Histogram = MACD Line - Signal Line
- **Methods**:
  - `is_bullish_crossover()` - MACD crosses above signal
  - `is_bearish_crossover()` - MACD crosses below signal
  - `get_momentum()` - Histogram momentum

### 5. VWAP (Volume Weighted Average Price)
- **Purpose**: Volume-weighted price average
- **Parameters**: Daily reset
- **Calculations**:
  - VWAP = Σ(price × volume) / Σ(volume)
  - Resets daily at market open
- **Methods**:
  - `get_deviation_pct(price)` - Percentage deviation from VWAP

### 6. OBI (Order Book Imbalance)
- **Purpose**: Measures buying vs selling pressure
- **Parameters**: depth=5/10 levels
- **Calculations**:
  - Bid Volume = Σ bid sizes (top N levels)
  - Ask Volume = Σ ask sizes (top N levels)
  - OBI = bid_volume / (bid_volume + ask_volume)
- **Methods**:
  - `is_buy_pressure(threshold)` - OBI > threshold
  - `is_sell_pressure(threshold)` - OBI < threshold
  - `get_trend(window)` - Trend analysis

## API Endpoints

### Status
```http
GET /indicators/status
```
Returns overall indicator system status.

### Get Indicators
```http
GET /indicators/{symbol}
GET /indicators/{symbol}?indicators=atr,rsi_2,bb
```
Get current indicator values for a symbol.

### Trading Signals
```http
GET /indicators/{symbol}/signals
```
Get trading signals based on indicator conditions.

### Readiness Check
```http
GET /indicators/{symbol}/ready
GET /indicators/{symbol}/ready?required_indicators=rsi_2,bb
```
Check if indicators are ready for trading.

### Cache Access
```http
GET /indicators/{symbol}/cache
```
Get cached indicator values from Redis.

### Detailed State
```http
GET /indicators/{symbol}/detailed
```
Get detailed indicator state including internal buffers.

### Reset Indicators
```http
POST /indicators/{symbol}/reset
```
Reset all indicators for a symbol.

## Trading Signals

The system generates the following signals:

### Bollinger Bands
- `bb_compressed`: Bandwidth below threshold (squeeze)
- `bb_bandwidth`: Current bandwidth value

### RSI Signals
- `rsi_2_oversold`: RSI(2) below 10
- `rsi_2_overbought`: RSI(2) above 90
- `rsi_3_extreme`: RSI(3) in extreme zones

### MACD Signals
- `macd_bullish_cross`: MACD crosses above signal line
- `macd_bearish_cross`: MACD crosses below signal line

### Order Book Signals
- `obi_buy_pressure`: OBI > 0.62 (strong buying)
- `obi_sell_pressure`: OBI < 0.38 (strong selling)
- `obi_trend`: Trend direction (-1, 0, 1)

## Caching System

### Redis Cache Features
- **TTL-based expiration**: 60s for bar indicators, 10s for orderbook
- **Key structure**: `{symbol}:{indicator_name}`
- **Serialization**: Pickle for complex objects
- **Operations**: set, get, delete, clear_symbol

### Cache Methods
```python
cache.set(symbol, indicator, data, ttl=60)
cache.get(symbol, indicator)
cache.get_all_symbol(symbol)
cache.clear_symbol(symbol)
```

## Integration with WebSocket

The IndicatorManager is integrated into the WebSocketManager:

```python
# In WS Manager
async def _handle_bar(self, bar: dict):
    await self.data_writer.add_bar(bar)
    indicator_results = self.indicator_manager.update_with_bar(symbol, bar)

async def _handle_orderbook(self, orderbook: dict):
    await self.data_writer.add_orderbook(orderbook)
    obi_results = self.indicator_manager.update_with_orderbook(symbol, orderbook)
```

## Testing

### Unit Tests
Run comprehensive tests:
```bash
cd backend
python -m pytest tests/test_sprint3.py -v
```

### Manual Testing
Run interactive test script:
```bash
cd backend
python test_indicators.py
```

### Test Coverage
- ✅ IndicatorManager orchestration
- ✅ Individual indicator calculations
- ✅ Cache operations
- ✅ API endpoints
- ✅ WebSocket integration
- ✅ Signal generation

## Performance Considerations

### Memory Management
- Circular buffers (collections.deque) for streaming data
- Fixed-size buffers prevent memory leaks
- Efficient recalculation on updates

### Caching Strategy
- Redis TTL prevents stale data
- Selective caching of ready indicators
- Fast retrieval for API calls

### Streaming Updates
- Incremental calculations (no full recalculation)
- Event-driven updates from WebSocket
- Minimal latency for real-time trading

## Configuration

### Default Indicator Configs
```python
default_configs = {
    'atr': {'period': 14},
    'bb': {'period': 20, 'num_std': 2.0},
    'rsi_2': {'period': 2},
    'rsi_3': {'period': 3},
    'rsi_5': {'period': 5},
    'rsi_14': {'period': 14},
    'macd': {'fast': 12, 'slow': 26, 'signal': 9},
    'vwap': {}
}
```

### Environment Requirements
- Redis server running
- Python dependencies installed
- WebSocket connections active

## Usage Examples

### Python API
```python
from app.core.indicators.indicator_manager import IndicatorManager

manager = IndicatorManager()
manager.initialize_symbol("BTCUSDT")

# Update with bar data
bar = {'timestamp': datetime.utcnow(), 'open': 50000, 'high': 51000,
       'low': 49000, 'close': 50500, 'volume': 100}
results = manager.update_with_bar("BTCUSDT", bar)

# Get signals
signals = manager.get_signals("BTCUSDT")

# Check readiness
ready = manager.is_ready("BTCUSDT", ['rsi_2', 'bb'])
```

### REST API
```bash
# Get all indicators
curl http://localhost:8000/indicators/BTCUSDT

# Get specific indicators
curl "http://localhost:8000/indicators/BTCUSDT?indicators=atr,rsi_2"

# Get trading signals
curl http://localhost:8000/indicators/BTCUSDT/signals

# Check readiness
curl http://localhost:8000/indicators/BTCUSDT/ready
```

## Next Steps

Sprint 3 completes the technical analysis foundation. Future sprints will focus on:

1. **Strategy Development**: Combine indicators into trading strategies
2. **Risk Management**: Position sizing, stop losses using ATR
3. **Order Execution**: Integration with Binance API
4. **Backtesting**: Historical performance validation
5. **Live Trading**: Paper trading to production

## Files Created/Modified

### New Files
- `app/core/indicators/cache.py` - Redis caching system
- `app/core/indicators/atr.py` - ATR indicator
- `app/core/indicators/bollinger.py` - Bollinger Bands
- `app/core/indicators/rsi.py` - RSI indicator
- `app/core/indicators/macd.py` - MACD indicator
- `app/core/indicators/vwap.py` - VWAP indicator
- `app/core/indicators/obi.py` - Order Book Imbalance
- `app/core/indicators/indicator_manager.py` - Main orchestrator
- `app/api/indicators.py` - REST API endpoints
- `tests/test_sprint3.py` - Comprehensive tests
- `test_indicators.py` - Manual test script

### Modified Files
- `app/core/ws_manager.py` - Integrated indicators
- `app/main.py` - Added indicators router

## Validation Results

✅ **Sprint 3 Complete**: All 7 indicators implemented with:
- Real-time streaming calculations
- Redis caching with TTL
- REST API endpoints
- Comprehensive testing
- WebSocket integration
- Trading signal generation

The scalping bot now has a complete technical analysis foundation ready for strategy development.