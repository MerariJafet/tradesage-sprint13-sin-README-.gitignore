# Sprint 15 - Data Integrity & Real Feature Validation

**Branch:** `sprint15_data_integrity_validation`  
**Start Date:** October 30, 2025  
**Lead Quant:** Alejandra  
**Core Dev:** Abinadab  
**Duration:** 4 weeks  
**Status:** 🟢 **ACTIVE**

---

## 📋 Executive Summary

**Objective:** Validate data quality hypothesis by collecting real Binance Futures data and comparing microstructure feature distributions against MOCK data.

**Hypothesis:**
> Sprint 14's systematic failures (PF < 0.5, 100% LONG bias) are caused by MOCK data artifacts (synthetic orderbook, interpolated funding) rather than strategy logic flaws.

**Approach:**
1. Collect real Binance Futures data (90 days)
2. Rebuild microstructure features on real data
3. Compare MOCK vs Real distributions
4. Re-train V3 Adaptive Binary model on real data
5. **Decision:** If PF < 0.5, abandon ML edge approach

**Success Criteria:**
- **If PF ≥ 0.8 on real data:** Data quality WAS the issue → Continue ML development
- **If PF < 0.5 on real data:** No edge exists → **PIVOT TO FUNDAMENTAL STRATEGY**

---

## 🎯 Sprint Goals

### Primary Goals

1. **Real Data Collection ✅**
   - Collect 90 days of L5 orderbook snapshots (1-sec frequency)
   - Collect real funding rates (8-hour updates, no interpolation)
   - Collect aggTrades for taker buy/sell classification
   - Symbols: BTCUSDT, ETHUSDT, BNBUSDT

2. **Feature Validation ✅**
   - Rebuild VPIN, Roll spread, CVD on real data
   - Statistical comparison (MOCK vs Real)
   - Visualizations: histograms, scatter plots, time series

3. **Re-training & Evaluation ✅**
   - Same V3 Adaptive Binary approach
   - 8 Optuna trials × 3 symbols
   - Walk-forward validation
   - Final decision based on results

### Secondary Goals

- Document data quality issues found
- Create reusable real-time data collection pipeline
- Establish baseline for future feature development

---

## 📊 Sprint 14 Context

### Why Sprint 15 is Necessary

**Sprint 14 Results:**
- 3 iterations, all failed (PF: 0.42, 0.10, 0.48)
- Systematic 100% LONG bias (2/3 iterations)
- Training metrics good (F1 0.535) but trading failed

**Root Cause Hypothesis:**

| Component | Current (MOCK) | Issue | Real Alternative |
|-----------|---------------|-------|------------------|
| **Orderbook** | Synthetic L5 snapshots | Unrealistic spreads/depth | `/fapi/v1/depth?limit=5` |
| **Funding** | Interpolated 1-min | Should be 8-hour updates | `/fapi/v1/fundingRate` |
| **Volume** | MOCK taker classification | No real buy/sell split | `/fapi/v1/aggTrades` |

**Features Affected:**
- VPIN: Requires real buy/sell volume classification
- Roll spread: Requires real bid-ask bounce
- CVD: Cumulative volume delta needs real taker volumes
- Depth imbalance: L5 orderbook ratios need real snapshots

**Evidence of Data Issues:**
```python
# Example: Interpolated funding creates artifacts
funding_mock.std() = 0.002  # Too smooth
funding_real.std() = 0.008  # Real volatility

# Example: Synthetic orderbook has perfect spreads
spread_mock.mean() = 0.01%  # Too tight
spread_real.mean() = 0.03%  # More realistic
```

---

## 🔬 Technical Approach

### Phase 1: Real Data Collection (Week 1-2)

#### 1.1 Binance Futures API Integration

**Endpoints to Use:**

```python
# L5 Orderbook Depth
GET https://fapi.binance.com/fapi/v1/depth
Parameters:
  - symbol: BTCUSDT
  - limit: 5  # Top 5 bids/asks
Frequency: 1 second
Storage: /data/raw/binance_real/BTCUSDT/orderbook/YYYY-MM-DD.parquet
Size estimate: ~500 MB/month/symbol

# Funding Rates
GET https://fapi.binance.com/fapi/v1/fundingRate
Parameters:
  - symbol: BTCUSDT
  - limit: 1000
Frequency: Check every hour, store 8-hour updates
Storage: /data/raw/binance_real/BTCUSDT/funding/YYYY-MM.parquet
Size estimate: ~10 MB/month/symbol

# Aggregate Trades
GET https://fapi.binance.com/fapi/v1/aggTrades
Parameters:
  - symbol: BTCUSDT
  - limit: 1000
Frequency: Continuous (WebSocket preferred)
Storage: /data/raw/binance_real/BTCUSDT/trades/YYYY-MM-DD.parquet
Size estimate: ~2 GB/month/symbol
```

**Implementation:**

```python
# File: backend/scripts/real_binance_collector.py

import ccxt.async_support as ccxt
import asyncio
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta

class RealBinanceCollector:
    def __init__(self, symbols=['BTCUSDT', 'ETHUSDT', 'BNBUSDT']):
        self.exchange = ccxt.binance({
            'apiKey': os.getenv('BINANCE_API_KEY'),
            'secret': os.getenv('BINANCE_API_SECRET'),
            'enableRateLimit': True,
            'options': {'defaultType': 'future'}
        })
        self.symbols = symbols
        self.output_dir = Path('data/raw/binance_real')
        
    async def collect_orderbook_snapshot(self, symbol):
        """Collect L5 orderbook every 1 second."""
        while True:
            try:
                orderbook = await self.exchange.fetch_order_book(symbol, limit=5)
                timestamp = datetime.utcnow()
                
                # Extract L5
                data = {
                    'timestamp': timestamp,
                    'bid_px_1': orderbook['bids'][0][0],
                    'bid_sz_1': orderbook['bids'][0][1],
                    # ... repeat for L2-L5, asks
                }
                
                # Append to daily file
                self._append_to_parquet(symbol, 'orderbook', data)
                
                await asyncio.sleep(1.0)  # 1-second frequency
                
            except Exception as e:
                print(f"Error collecting orderbook: {e}")
                await asyncio.sleep(5.0)
    
    async def collect_funding_rate(self, symbol):
        """Collect funding rate updates (every 8 hours)."""
        while True:
            try:
                funding = await self.exchange.fetch_funding_rate(symbol)
                
                # Only store if new (8-hour cycle)
                if self._is_new_funding_update(funding):
                    self._append_to_parquet(symbol, 'funding', funding)
                
                await asyncio.sleep(3600)  # Check every hour
                
            except Exception as e:
                print(f"Error collecting funding: {e}")
                await asyncio.sleep(300)
    
    async def collect_trades(self, symbol):
        """Collect aggregate trades for volume classification."""
        since = int(datetime.utcnow().timestamp() * 1000)
        
        while True:
            try:
                trades = await self.exchange.fetch_trades(symbol, since=since, limit=1000)
                
                for trade in trades:
                    data = {
                        'timestamp': datetime.fromtimestamp(trade['timestamp']/1000),
                        'price': trade['price'],
                        'amount': trade['amount'],
                        'side': trade['side'],  # 'buy' or 'sell' (taker side)
                        'id': trade['id']
                    }
                    self._append_to_parquet(symbol, 'trades', data)
                
                if trades:
                    since = trades[-1]['timestamp'] + 1
                
                await asyncio.sleep(1.0)
                
            except Exception as e:
                print(f"Error collecting trades: {e}")
                await asyncio.sleep(5.0)
```

**Storage Structure:**
```
data/raw/binance_real/
├── BTCUSDT/
│   ├── orderbook/
│   │   ├── 2025-11-01.parquet
│   │   ├── 2025-11-02.parquet
│   │   └── ...
│   ├── funding/
│   │   └── 2025-11.parquet
│   └── trades/
│       ├── 2025-11-01.parquet
│       ├── 2025-11-02.parquet
│       └── ...
├── ETHUSDT/
│   └── ... (same structure)
└── BNBUSDT/
    └── ... (same structure)
```

#### 1.2 Data Quality Checks

```python
# File: backend/scripts/validate_raw_data.py

def validate_orderbook_quality(df):
    """
    Checks:
    - No missing timestamps (1-sec frequency)
    - Bid < Ask (no crossed market)
    - Reasonable spreads (< 1%)
    - Bid/ask sizes > 0
    """
    issues = []
    
    # Check frequency
    expected_records = (df['timestamp'].max() - df['timestamp'].min()).total_seconds()
    actual_records = len(df)
    missing_pct = 1 - (actual_records / expected_records)
    if missing_pct > 0.05:
        issues.append(f"Missing {missing_pct*100:.1f}% of expected records")
    
    # Check crossed market
    crossed = (df['bid_px_1'] >= df['ask_px_1']).sum()
    if crossed > 0:
        issues.append(f"{crossed} crossed market instances")
    
    # Check spread
    df['spread'] = (df['ask_px_1'] - df['bid_px_1']) / df['bid_px_1']
    wide_spreads = (df['spread'] > 0.01).sum()
    if wide_spreads > len(df) * 0.01:
        issues.append(f"{wide_spreads} wide spreads (> 1%)")
    
    return issues

def validate_funding_quality(df):
    """
    Checks:
    - 8-hour frequency (3 updates/day)
    - Realistic rates (-0.1% to +0.1%)
    - No duplicates
    """
    issues = []
    
    # Check frequency
    df['time_diff'] = df['timestamp'].diff()
    not_8h = (df['time_diff'] != pd.Timedelta(hours=8)).sum()
    if not_8h > len(df) * 0.05:
        issues.append(f"{not_8h} incorrect 8-hour intervals")
    
    # Check range
    extreme = ((df['funding_rate'] < -0.001) | (df['funding_rate'] > 0.001)).sum()
    if extreme > 0:
        issues.append(f"{extreme} extreme funding rates (> 0.1%)")
    
    return issues
```

#### 1.3 Collection Timeline

**Duration:** 90 days (Nov 1, 2025 - Jan 29, 2026)

**Milestones:**
- Week 1: Setup collector, start BTCUSDT
- Week 2: Add ETHUSDT, BNBUSDT, validate quality
- Weeks 3-14: Continuous collection (background process)

**Fallback:** If collection issues, use Binance historical data API (paid service)

---

### Phase 2: Feature Reconstruction (Week 3)

#### 2.1 Rebuild Microstructure Features

**File:** `backend/app/features/microstructure_real.py`

```python
def calculate_vpin_real(trades_df, bars=50):
    """
    VPIN with REAL taker buy/sell classification.
    
    Args:
        trades_df: Real aggTrades with 'side' column
        bars: Number of volume bars
    
    Returns:
        VPIN value (order flow toxicity)
    """
    # Classify trades by taker side
    buy_volume = trades_df[trades_df['side'] == 'buy']['amount'].sum()
    sell_volume = trades_df[trades_df['side'] == 'sell']['amount'].sum()
    
    # VPIN = |V_buy - V_sell| / (V_buy + V_sell)
    vpin = abs(buy_volume - sell_volume) / (buy_volume + sell_volume)
    
    return vpin

def calculate_roll_spread_real(orderbook_df):
    """
    Roll spread with REAL bid-ask bounce.
    
    Args:
        orderbook_df: Real L5 snapshots
    
    Returns:
        Effective spread estimate
    """
    # Mid price
    mid = (orderbook_df['bid_px_1'] + orderbook_df['ask_px_1']) / 2
    
    # Price changes
    delta_mid = mid.diff()
    
    # Roll's effective spread estimator
    # spread = 2 * sqrt(-Cov(ΔP_t, ΔP_{t-1}))
    cov_matrix = np.cov(delta_mid[1:], delta_mid[:-1])
    cov = cov_matrix[0, 1]
    
    if cov < 0:
        roll_spread = 2 * np.sqrt(-cov)
    else:
        roll_spread = 0  # Positive serial correlation (trending)
    
    return roll_spread

def calculate_cvd_real(trades_df):
    """
    Cumulative Volume Delta with REAL taker classification.
    
    Args:
        trades_df: Real aggTrades
    
    Returns:
        CVD (cumulative imbalance)
    """
    trades_df['signed_volume'] = trades_df.apply(
        lambda x: x['amount'] if x['side'] == 'buy' else -x['amount'],
        axis=1
    )
    
    cvd = trades_df['signed_volume'].cumsum()
    
    return cvd

def calculate_depth_imbalance_real(orderbook_df):
    """
    Depth imbalance with REAL L5 snapshots.
    
    Args:
        orderbook_df: Real L5 orderbook
    
    Returns:
        Bid/ask depth ratio
    """
    bid_depth = orderbook_df[['bid_sz_1', 'bid_sz_2', 'bid_sz_3', 'bid_sz_4', 'bid_sz_5']].sum(axis=1)
    ask_depth = orderbook_df[['ask_sz_1', 'ask_sz_2', 'ask_sz_3', 'ask_sz_4', 'ask_sz_5']].sum(axis=1)
    
    imbalance = (bid_depth - ask_depth) / (bid_depth + ask_depth)
    
    return imbalance
```

#### 2.2 Build Real Dataset

**File:** `backend/scripts/build_dataset_real.py`

```python
def build_real_dataset(symbol, start_date, end_date):
    """
    Build dataset from real Binance data.
    
    Steps:
    1. Load real orderbook snapshots
    2. Load real funding rates
    3. Load real aggTrades
    4. Calculate microstructure features (REAL)
    5. Calculate technical indicators (same as before)
    6. Apply V3 adaptive binary labeling
    7. Save to parquet
    """
    # Load raw data
    orderbook = load_real_orderbook(symbol, start_date, end_date)
    funding = load_real_funding(symbol, start_date, end_date)
    trades = load_real_trades(symbol, start_date, end_date)
    
    # Resample to 1-min bars (OHLCV)
    bars = resample_to_bars(trades, freq='1min')
    
    # Calculate microstructure features (REAL)
    bars['vpin'] = bars.rolling(50).apply(
        lambda x: calculate_vpin_real(trades.loc[x.index])
    )
    bars['roll_spread'] = calculate_roll_spread_real(orderbook)
    bars['cvd'] = calculate_cvd_real(trades)
    bars['depth_imbalance'] = calculate_depth_imbalance_real(orderbook)
    
    # Calculate technical indicators (unchanged)
    bars = add_technical_indicators(bars)
    
    # Apply V3 adaptive binary labeling (unchanged)
    bars = label_adaptive_binary(bars)
    
    # Drop neutrals
    bars = bars.dropna(subset=['label'])
    
    # Save
    output_path = Path(f'data/datasets_real/{symbol}_real_adaptive.parquet')
    bars.to_parquet(output_path)
    
    return bars
```

---

### Phase 3: Validation & Comparison (Week 3)

#### 3.1 Statistical Comparison

**File:** `backend/scripts/validate_real_vs_mock.py`

```python
import matplotlib.pyplot as plt
from scipy.stats import ks_2samp, ttest_ind
import seaborn as sns

def compare_vpin_distributions():
    """
    Compare VPIN: MOCK vs Real.
    
    Statistical tests:
    - Kolmogorov-Smirnov test (distribution similarity)
    - t-test (mean difference)
    
    Visualizations:
    - Histograms overlaid
    - Time series comparison
    - QQ plot
    """
    # Load data
    vpin_mock = load_mock_vpin()
    vpin_real = load_real_vpin()
    
    # Statistical tests
    ks_stat, ks_pval = ks_2samp(vpin_mock, vpin_real)
    t_stat, t_pval = ttest_ind(vpin_mock, vpin_real)
    
    print(f"KS Test: stat={ks_stat:.4f}, p-value={ks_pval:.4f}")
    print(f"t-test: stat={t_stat:.4f}, p-value={t_pval:.4f}")
    
    # Visualization 1: Histograms
    plt.figure(figsize=(12, 6))
    plt.hist(vpin_mock, bins=50, alpha=0.5, label='MOCK', density=True)
    plt.hist(vpin_real, bins=50, alpha=0.5, label='Real', density=True)
    plt.xlabel('VPIN')
    plt.ylabel('Density')
    plt.legend()
    plt.title(f'VPIN Distribution (KS p-value: {ks_pval:.4f})')
    plt.savefig('reports/vpin_comparison_hist.png')
    
    # Visualization 2: Time series
    plt.figure(figsize=(12, 6))
    plt.plot(vpin_mock.iloc[:1000], label='MOCK', alpha=0.7)
    plt.plot(vpin_real.iloc[:1000], label='Real', alpha=0.7)
    plt.xlabel('Time (bars)')
    plt.ylabel('VPIN')
    plt.legend()
    plt.title('VPIN Time Series Comparison (First 1000 bars)')
    plt.savefig('reports/vpin_comparison_ts.png')
    
    # Summary statistics
    summary = pd.DataFrame({
        'MOCK': [vpin_mock.mean(), vpin_mock.std(), vpin_mock.min(), vpin_mock.max()],
        'Real': [vpin_real.mean(), vpin_real.std(), vpin_real.min(), vpin_real.max()]
    }, index=['Mean', 'Std', 'Min', 'Max'])
    
    print(summary)
    summary.to_csv('reports/vpin_comparison_stats.csv')
    
    return {
        'ks_stat': ks_stat,
        'ks_pval': ks_pval,
        't_stat': t_stat,
        't_pval': t_pval,
        'summary': summary
    }

def compare_all_features():
    """
    Compare ALL microstructure features:
    - VPIN
    - Roll spread
    - CVD
    - Depth imbalance
    - Funding momentum
    """
    results = {}
    
    features = ['vpin', 'roll_spread', 'cvd', 'depth_imbalance', 'funding_momentum']
    
    for feature in features:
        print(f"\n{'='*60}")
        print(f"Comparing: {feature}")
        print(f"{'='*60}")
        
        mock_data = load_mock_feature(feature)
        real_data = load_real_feature(feature)
        
        results[feature] = compare_distributions(mock_data, real_data, feature)
    
    # Generate comprehensive report
    generate_comparison_report(results)
    
    return results

def generate_comparison_report(results):
    """
    Generate comprehensive markdown report.
    """
    report = f"""
# Data Validation Report: MOCK vs Real Binance Data

**Date:** {datetime.now().strftime('%Y-%m-%d')}
**Symbols:** BTCUSDT, ETHUSDT, BNBUSDT
**Period:** 90 days

## Executive Summary

"""
    
    for feature, stats in results.items():
        significant = "YES" if stats['ks_pval'] < 0.05 else "NO"
        report += f"- **{feature}:** Significantly different? {significant} (KS p-value: {stats['ks_pval']:.4f})\n"
    
    report += """

## Detailed Results

"""
    
    for feature, stats in results.items():
        report += f"""
### {feature.upper()}

**Statistical Tests:**
- Kolmogorov-Smirnov: stat={stats['ks_stat']:.4f}, p-value={stats['ks_pval']:.4f}
- t-test: stat={stats['t_stat']:.4f}, p-value={stats['t_pval']:.4f}

**Summary Statistics:**

{stats['summary'].to_markdown()}

**Interpretation:**
{interpret_results(stats)}

![Distribution Comparison](reports/{feature}_comparison_hist.png)
![Time Series Comparison](reports/{feature}_comparison_ts.png)

"""
    
    report += """

## Conclusion

{conclusion}

## Next Steps

{next_steps}
"""
    
    with open('reports/SPRINT15_DATA_VALIDATION_REPORT.md', 'w') as f:
        f.write(report)
```

#### 3.2 Expected Outcomes

**Hypothesis 1: MOCK and Real are SIGNIFICANTLY DIFFERENT**

If KS p-value < 0.05 for most features:
- ✅ Validates Sprint 15 hypothesis
- ✅ Justifies re-training on real data
- ✅ Explains Sprint 14 failures

**Hypothesis 2: MOCK and Real are SIMILAR**

If KS p-value > 0.05 for most features:
- ❌ MOCK data was NOT the issue
- ❌ Sprint 14 failures due to other reasons
- ❌ Need to investigate feature engineering, labeling logic

---

### Phase 4: Re-training on Real Data (Week 4)

#### 4.1 Same V3 Adaptive Binary Approach

```python
# Use EXACT same pipeline as Sprint 14 V3
python backend/scripts/build_dataset_real.py --symbols BTCUSDT ETHUSDT BNBUSDT
python backend/scripts/train_ensemble_v3_real.py --symbols BTCUSDT --trials 8
python backend/scripts/eval_walk_forward_v3_real.py --symbols BTCUSDT
```

**Expected Results:**

**Scenario A: PF ≥ 0.8 (SUCCESS)**
- Data quality WAS the issue ✅
- Continue ML development
- Optimize hyperparameters (30 trials)
- Deploy to production

**Scenario B: 0.5 ≤ PF < 0.8 (MARGINAL)**
- Some improvement, but not enough
- Investigate:
  * Feature importance (drop bottom 20%)
  * Separate LONG/SHORT models
  * Different labeling horizons (30, 90, 120 bars)

**Scenario C: PF < 0.5 (FAILURE)**
- **NO EDGE EXISTS** ❌
- **PIVOT TO FUNDAMENTAL STRATEGY**
- Abandon ML approach
- Options:
  * Pure technical strategy (MA crossovers, RSI)
  * Fundamental analysis (on-chain metrics, funding arbitrage)
  * Market-making (spread capture)

---

## 📊 Success Criteria

### Data Collection Phase

| Metric | Target | Critical |
|--------|--------|----------|
| **Collection uptime** | ≥ 95% | ✅ |
| **Missing data** | < 5% | ✅ |
| **Data quality** | No crossed markets, valid spreads | ✅ |
| **Duration** | 90 days | ✅ |
| **Symbols** | BTC, ETH, BNB | ✅ |

### Feature Validation Phase

| Feature | MOCK vs Real | Interpretation |
|---------|--------------|----------------|
| **VPIN** | If KS p-value < 0.05 | Different distributions → validates hypothesis |
| **Roll spread** | If mean differs by > 50% | MOCK unrealistic |
| **CVD** | If correlation < 0.5 | MOCK doesn't capture real order flow |
| **Depth imbalance** | If variance differs | MOCK orderbook artifacts |

### Re-training Phase

| Metric | Target | Decision |
|--------|--------|----------|
| **Profit Factor** | ≥ 0.8 | Continue ML |
| **Win Rate** | ≥ 30% | Marginal success |
| **Sharpe** | ≥ 0.2 | Positive edge |
| **Direction balance** | 40-60% LONG | Fixed bias |

---

## 🔬 Technical Specifications

### Data Storage

**Raw Data:**
```
/data/raw/binance_real/
├── BTCUSDT/
│   ├── orderbook/  (500 MB/month × 3 months = 1.5 GB)
│   ├── funding/    (10 MB/month × 3 months = 30 MB)
│   └── trades/     (2 GB/month × 3 months = 6 GB)
└── ... (×3 symbols = ~23 GB total)
```

**Processed Data:**
```
/data/datasets_real/
├── BTCUSDT_real_adaptive.parquet  (~100 MB)
├── ETHUSDT_real_adaptive.parquet  (~100 MB)
└── BNBUSDT_real_adaptive.parquet  (~100 MB)
```

**Total Storage:** ~24 GB

### Compute Requirements

**Data Collection:**
- CPU: 1 core continuous
- RAM: 512 MB
- Network: 10 KB/s average

**Feature Calculation:**
- CPU: 4 cores
- RAM: 8 GB
- Time: ~2 hours/symbol

**Model Training:**
- CPU: 8 cores (Optuna parallel)
- RAM: 16 GB
- Time: ~4 hours/symbol (8 trials)

---

## 📅 Timeline

### Week 1: Setup & Collection Start

**Days 1-2:** Infrastructure
- Create `real_binance_collector.py`
- Setup data storage structure
- Configure API keys, rate limits
- Test with 1-hour collection

**Days 3-5:** Start Collection
- Start BTCUSDT collection
- Monitor for 48 hours
- Validate data quality
- Fix any issues

**Days 6-7:** Scale Up
- Add ETHUSDT, BNBUSDT
- Verify all symbols collecting
- Setup monitoring dashboard

### Week 2-13: Continuous Collection

- Background process running
- Daily quality checks
- Weekly backups
- Monitor storage usage

### Week 14: Feature Validation

**Days 1-2:** Rebuild Features
- Implement `microstructure_real.py`
- Calculate VPIN, Roll spread, CVD, etc.
- Generate processed datasets

**Days 3-4:** Statistical Comparison
- Run `validate_real_vs_mock.py`
- Generate visualizations
- Statistical tests (KS, t-test)

**Days 5-7:** Report & Analysis
- Create `SPRINT15_DATA_VALIDATION_REPORT.md`
- Stakeholder presentation
- Decision: Proceed to re-training?

### Week 15: Re-training

**Days 1-3:** Training
- Train V3 Adaptive on real data
- 8 Optuna trials × 3 symbols
- Save models

**Days 4-5:** Evaluation
- Walk-forward backtesting
- Bucket analysis
- Compare vs Sprint 14

**Days 6-7:** Final Decision
- Review results vs criteria
- Make GO/NO-GO decision
- Document next steps

---

## 🚦 Decision Tree

### After Feature Validation

**IF MOCK vs Real are SIGNIFICANTLY DIFFERENT:**
- ✅ Proceed to re-training
- Hypothesis validated
- High confidence in improvement

**IF MOCK vs Real are SIMILAR:**
- ⚠️ Re-evaluate hypothesis
- Consider alternative explanations:
  * Feature engineering issues
  * Labeling logic flaws
  * Model architecture problems
- Proceed to re-training anyway (sunk cost small)

### After Re-training

**IF PF ≥ 0.8:**
- ✅ **SUCCESS:** Data quality WAS the issue
- Continue ML development
- Next Sprint: Full optimization (30 trials)
- Prepare for production deployment

**IF 0.5 ≤ PF < 0.8:**
- 🟡 **MARGINAL:** Some edge detected
- Further investigation:
  * Feature selection (drop bottom 20%)
  * Separate LONG/SHORT models
  * Different horizons (30, 60, 90, 120 bars)
- Next Sprint: Optimization attempts

**IF PF < 0.5:**
- ❌ **FAILURE:** NO ML EDGE EXISTS
- **PIVOT TO ALTERNATIVE STRATEGY:**
  * Option 1: Pure technical (MA, RSI, Bollinger)
  * Option 2: Fundamental (funding arbitrage, on-chain)
  * Option 3: Market-making (spread capture)
  * Option 4: Stop trading development (sunk cost fallacy)

---

## 📂 Deliverables

### Code

```
backend/scripts/
├── real_binance_collector.py       (Real-time data collection)
├── validate_raw_data.py             (Data quality checks)
├── microstructure_real.py           (Features on real data)
├── build_dataset_real.py            (Real dataset builder)
├── validate_real_vs_mock.py         (Statistical comparison)
├── train_ensemble_v3_real.py        (Training on real data)
└── eval_walk_forward_v3_real.py     (Evaluation on real data)
```

### Data

```
data/raw/binance_real/              (~24 GB)
data/datasets_real/                  (~300 MB)
models/ensemble_real/                (~1.5 GB if successful)
```

### Reports

```
reports/
├── SPRINT15_SPECIFICATION.md        (This file)
├── SPRINT15_DATA_VALIDATION_REPORT.md
├── vpin_comparison_hist.png
├── roll_spread_comparison_ts.png
├── feature_correlation_heatmap.png
└── SPRINT15_FINAL_REPORT.md
```

---

## 👥 Roles & Responsibilities

**Alejandra (Lead Quant):**
- Validate feature calculations
- Review statistical comparison
- Make final GO/NO-GO decision
- Design alternative strategies if needed

**Abinadab (Core Dev):**
- Implement data collector
- Build feature pipeline
- Execute training/evaluation
- Generate reports

**Gabriel (Motor de Ejecución):**
- Setup WebSocket infrastructure
- Monitor data collection uptime
- Handle storage management
- Prepare production deployment (if successful)

**Manuel (QA Técnico):**
- Validate data quality
- Review statistical tests
- Verify feature calculations
- Test pipeline end-to-end

**Merari (Director):**
- Approve Sprint 15 initiation
- Review weekly progress
- Make final pivot decision if needed
- Allocate resources

---

## 🎯 Risk Management

### Risk 1: Data Collection Failure

**Probability:** Low (10%)  
**Impact:** High  
**Mitigation:**
- Test with 48-hour pilot before full collection
- Monitor uptime daily
- Fallback: Use Binance historical data API (paid)

### Risk 2: Real Data Similar to MOCK

**Probability:** Medium (30%)  
**Impact:** Medium  
**Mitigation:**
- Still valuable to validate
- Proceed to re-training anyway
- Investigate alternative hypotheses

### Risk 3: PF Still < 0.5 on Real Data

**Probability:** Medium (40%)  
**Impact:** High (project pivot)  
**Mitigation:**
- Pre-define alternative strategies
- Have fundamental approach ready
- Clear pivot decision criteria

### Risk 4: Storage/Compute Constraints

**Probability:** Low (15%)  
**Impact:** Medium  
**Mitigation:**
- Monitor storage daily
- Compress old data
- Use cloud storage if needed (AWS S3)

---

## 📊 Budget

### Infrastructure Costs

| Item | Cost | Duration | Total |
|------|------|----------|-------|
| **AWS EC2 (data collection)** | $50/month | 3 months | $150 |
| **AWS S3 (storage)** | $30/month | 3 months | $90 |
| **Binance API** | Free | - | $0 |
| **Compute (training)** | $100 (one-time) | - | $100 |
| **Total** | - | - | **$340** |

### Time Investment

| Phase | Hours | Personnel |
|-------|-------|-----------|
| **Data Collection Setup** | 40h | Abinadab + Gabriel |
| **Monitoring (3 months)** | 10h/week × 12 = 120h | Gabriel |
| **Feature Rebuild** | 60h | Abinadab |
| **Validation & Analysis** | 40h | Abinadab + Alejandra |
| **Re-training** | 30h | Abinadab |
| **Reporting** | 20h | Abinadab + Alejandra |
| **Total** | **310 hours** | - |

**At $50/hour:** $15,500 labor cost

**Total Budget:** $15,840

---

## 🎓 Learning Objectives

### Technical Skills

- Real-time data collection from exchange APIs
- WebSocket vs REST API tradeoffs
- Data quality validation techniques
- Statistical distribution comparison
- Feature engineering on real microstructure data

### Strategic Insights

- When to pivot vs persist
- Data quality impact on ML models
- Sunk cost fallacy awareness
- Decision-making under uncertainty

---

## 📝 Open Questions

1. **Data Collection:**
   - Should we use WebSocket for trades or REST polling?
   - What backup strategy if collection fails mid-way?

2. **Feature Validation:**
   - Which statistical test is most appropriate? (KS, t-test, Mann-Whitney?)
   - What p-value threshold for "significantly different"?

3. **Re-training:**
   - If real data is different, should we re-tune hyperparameters?
   - Should we try different label horizons (30, 90, 120 bars)?

4. **Pivot Strategy:**
   - If PF < 0.5, which alternative strategy to pursue first?
   - Should we try ensemble of technical indicators before giving up on ML?

---

## ✅ Next Immediate Actions

1. **Stakeholder approval** (Alejandra, Merari)
2. **Setup AWS infrastructure** (Gabriel)
3. **Implement `real_binance_collector.py`** (Abinadab)
4. **48-hour pilot test** (Abinadab + Gabriel)
5. **Start 90-day collection** (Gabriel monitoring)

---

**Prepared by:** Abinadab (Core Dev)  
**Reviewed by:** Pending  
**Approved by:** Pending

**Date:** October 30, 2025  
**Status:** 📝 **PENDING STAKEHOLDER APPROVAL**

**Next Review:** Weekly progress updates starting November 6, 2025

---

**END OF SPRINT 15 SPECIFICATION**
