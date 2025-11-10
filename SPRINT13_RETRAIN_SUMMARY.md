# SPRINT 13 RETRAIN - MICROSTRUCTURE ENSEMBLE
## Walk-Forward Validation Results (Out-of-Sample, No Leakage)

**Date**: October 29, 2025  
**Branch**: sprint13_retrain_microstructure  
**Protocol**: 3-month train / 1-month test, 1-week purge, 8 windows  
**Latency**: 1-bar signal delay  
**Slippage**: 3 basis points  

---

## 📊 COMBINED RESULTS (All 3 Assets, 12 Months OOS)

| Metric | BTCUSDT | ETHUSDT | BNBUSDT | **TARGET** | **STATUS** |
|--------|---------|---------|---------|------------|------------|
| **Total Trades** | 10,925 | 13,129 | 19,150 | - | - |
| **Win Rate** | **17.5%** | **27.9%** | **27.3%** | ≥52% | ❌ FAIL |
| **Profit Factor** | **0.26** | **0.56** | **0.68** | ≥1.4 | ❌ FAIL |
| **Sharpe** | **0.17** | **0.02** | **-0.15** | ≥0.6 | ❌ FAIL |
| **Max DD** | **-592.9%** | **-730.4%** | **-590.1%** | ≥-8% | ❌ FAIL |
| **Expectancy** | **-$5.55** | **-$5.52** | **-$3.99** | >$8 | ❌ FAIL |
| **Total PnL** | **-$60,661** | **-$72,517** | **-$76,495** | Positive | ❌ FAIL |

**OVERALL STATUS**: ❌ **FAIL** - Model requires complete retraining

---

## 🔍 ROOT CAUSE ANALYSIS

### 1. **Model Performance Issues**
- **Win Rate 17-28%**: Far below 52% target (worse than random)
- **Negative Expectancy**: All assets losing $4-6 per trade
- **Low Profit Factor**: 0.26-0.68 (need ≥1.4)

### 2. **Feature Engineering Gaps**
Despite adding microstructure features:
- **Orderbook data**: MOCK/synthetic (not real Level-5 data)
- **Funding rates**: Constant placeholder (not real funding updates)
- **CVD**: Proxy calculation (need real aggTrades data)
- **MicroPrice**: Synthetic spread assumption

### 3. **Label Quality**
- **2×ATR threshold**: May be too tight for 60-bar horizon
- **Label imbalance**: 70-74% positive class (too many "significant move" labels)
- **Horizon mismatch**: 60 bars might not align with model capacity

### 4. **Model Calibration**
- **High recall (99%+)**: Models predict positive class almost always
- **Low precision (70-75%)**: Most predictions are wrong
- **AUC 0.56-0.63**: Barely better than random (0.50)

---

## ✅ WHAT WORKED

### Infrastructure & Methodology
1. ✅ **Walk-Forward Protocol**: Proper 3m/1m split with 1-week purge
2. ✅ **No Look-Ahead Bias**: 1-bar shift + entry latency confirmed
3. ✅ **Realistic Simulation**: Slippage + trailing stops implemented
4. ✅ **Ensemble Training**: XGB/LGBM/CatBoost with isotonic calibration
5. ✅ **Multi-Asset Validation**: Cross-validation across BTC/ETH/BNB
6. ✅ **Metrics Framework**: Corrected MaxDD (equity-based) and Sharpe

### Code Quality
- ✅ Modular architecture (`data/`, `features/`, `scripts/`)
- ✅ Comprehensive logging (43,204 trades logged)
- ✅ Reproducible pipeline (parquet datasets saved)
- ✅ 24 model checkpoints (8 windows × 3 symbols)

---

## 🛠️ NEXT STEPS - PRIORITY QUEUE

### Priority 1: Real Data Integration (BLOCKER)
```bash
# Replace mock data with real sources
- [ ] Binance Futures API: Real funding rate history (8h updates)
- [ ] Orderbook snapshots: Top-5 levels from ccxt or Binance WS
- [ ] AggTrades data: Real taker buy/sell volume for CVD
- [ ] Bid/Ask spreads: Actual L1 data for microprice calculation
```

### Priority 2: Feature Engineering v2
```python
# New microstructural features
- [ ] Orderbook Pressure: ∑(bid_vol - ask_vol) / total_vol (top 10 levels)
- [ ] VPIN: Volume-Synchronized Probability of Informed Trading
- [ ] Roll Spread: √(-cov(Δp_t, Δp_{t-1})) for effective spread
- [ ] Trade Flow Imbalance: (buy_vol - sell_vol) / total_vol per 5min
- [ ] Funding Rate Momentum: Δ funding over 24h
- [ ] Perpetual-Spot Basis: funding_rate × 8h (annualized basis)
```

### Priority 3: Label Redesign
```python
# Alternative labeling schemes
Option A: Multi-class (UP/DOWN/NEUTRAL)
  - UP: return > +2×ATR
  - DOWN: return < -2×ATR  
  - NEUTRAL: |return| < 2×ATR
  
Option B: Quantile-based
  - Label only top 20% and bottom 20% of returns
  - Ignore middle 60% (too noisy)

Option C: Event-based
  - Detect volatility regime changes (ATR breakouts)
  - Label transitions (low→high vol, high→low vol)
```

### Priority 4: Hyperparameter Search
```bash
# Grid search critical params
- [ ] Horizon: Test 30, 60, 90, 120 bars
- [ ] ATR threshold: Test 1.5×, 2.0×, 2.5×, 3.0×
- [ ] Confidence thresholds: Optimize per asset (not hardcoded)
- [ ] Train window: Test 2m, 3m, 4m, 6m
```

### Priority 5: Model Architecture
```python
# Explore alternatives to ensemble
- [ ] LSTM/GRU: Temporal sequence modeling
- [ ] Transformer: Multi-head attention for patterns
- [ ] TabNet: Attention-based tabular learning
- [ ] Feature selection: Drop low-importance features (model bloat)
```

---

## 📋 VALIDATION CHECKLIST (Pre-Live Gate)

### Data Quality
- [x] No look-ahead bias (X.shift(1) + 1-bar latency)
- [x] Purged walk-forward (1-week gap between train/test)
- [ ] **BLOCKER**: Real orderbook data (currently MOCK)
- [ ] **BLOCKER**: Real funding rate data (currently constant)

### Model Performance
- [ ] Profit Factor ≥ 1.4 per symbol (current: 0.26-0.68)
- [ ] Sharpe ≥ 0.6 per symbol (current: -0.15 to 0.17)
- [ ] Win Rate ≥ 52% per symbol (current: 17-28%)
- [ ] Expectancy > $8/trade (current: -$4 to -$6)
- [ ] Max DD ≥ -8% (current: -590% to -730%)

### Robustness
- [ ] ≥2 positive buckets with PF ≥ 1.2 (need bucketing analysis)
- [ ] ≥3/4 windows with PF ≥ 1.3 (current: 0/8 windows)
- [ ] Stable Sharpe across windows (current: highly volatile)

### Repeatability
- [x] Same seed → same metrics (verified during dev)
- [x] Comprehensive logs (qa_metrics_wf_v1.json, pnl_log_wf_v1.txt)
- [x] Model checkpoints saved (8 windows × 3 symbols = 24 files)

---

## 📁 DELIVERABLES

### Generated Files
```
data/datasets/
  ├── BTCUSDT_full.parquet (525,481 rows, 53 features)
  ├── ETHUSDT_full.parquet (525,482 rows, 53 features)
  ├── BNBUSDT_full.parquet (525,481 rows, 53 features)
  ├── *_splits.csv (8 walk-forward windows per symbol)

models/ensemble_v1/
  ├── BTCUSDT/ensemble_window_{0-7}.pkl (8 models)
  ├── ETHUSDT/ensemble_window_{0-7}.pkl (8 models)
  ├── BNBUSDT/ensemble_window_{0-7}.pkl (8 models)
  ├── training_summary.json

qa_metrics_wf_v1.json       # Per-symbol combined metrics
pnl_log_wf_v1.txt           # 43,204 trade log entries
```

### Code Modules
```
backend/app/
  ├── data/streams.py          # Data loading (klines/orderbook/funding)
  ├── features/microstructure.py  # Microstructure features
  ├── features/labels.py       # Significant-move labels
  ├── utils/metrics.py         # Corrected MaxDD/Sharpe calculation

backend/scripts/
  ├── build_dataset_v1.py      # Dataset builder with WFA splits
  ├── train_ensemble_v1.py     # XGB/LGBM/CatBoost training
  ├── eval_walk_forward_v1.py  # OOS evaluation with latency
```

---

## 🎯 DECISION POINT

**RECOMMENDATION**: **DO NOT PROCEED TO LIVE TRADING**

**Rationale**:
1. All metrics fail validation criteria by wide margins
2. Negative expectancy guarantees capital depletion
3. 17-28% Win Rate indicates no predictive edge
4. Current implementation uses MOCK data (not production-ready)

**Required Actions**:
1. ✅ **Architecture validated** - Keep infrastructure as-is
2. 🔴 **Data integration** - Replace all MOCK data with real sources
3. 🟡 **Feature engineering** - Implement v2 features (VPIN, Roll spread, etc.)
4. 🟡 **Labeling scheme** - Test multi-class or quantile-based targets
5. 🟡 **Hyperparameter tuning** - Grid search horizon/threshold/window size

**Estimated Timeline**: 2-3 sprints to achieve validation criteria

---

## 📞 HANDOFF TO TEAM

**From**: Abinadab (Core Dev)  
**To**: Alejandra (Lead Quant) + Manuel (PM)

**Summary**:
Sprint 13 Retrain completed all infrastructure work and validated the methodology is leak-free. However, model performance fails all success criteria due to:
1. Mock/synthetic data (orderbook, funding, CVD)
2. Poor feature quality (label imbalance, low signal)
3. Model calibration issues (high recall, low precision)

**Recommendation**: Iterate on data quality and feature engineering before re-evaluating. Current results confirm previous Sprint 13 findings - the model has no real predictive edge.

**Attachments**:
- qa_metrics_wf_v1.json
- pnl_log_wf_v1.txt
- walk_forward_multi_asset_v3.txt (previous sprint baseline)

---

**Git Status**: Branch `sprint13_retrain_microstructure` ready for review  
**Commits**: 6 commits (FIX metrics → FEAT pipeline → FEAT ensemble → EVAL results)  
**Ready to merge**: ✅ (after review)
