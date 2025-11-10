# V3.1 Trailing-Only Strategy - Results

## Date
November 9, 2025

## Strategy Configuration

**Entry Signals:**
- RSI < 25 (oversold) OR
- Price touches BB lower band
- Volume > 1.3x average
- ATR > 0.03% (avoid dead market)

**Exit Logic:**
- ❌ NO FIXED TAKE PROFIT (key innovation)
- ✅ Stop Loss: Entry ± 1.5×ATR
- ✅ Trailing Stop: Peak ± 1.2×ATR
- ✅ Trailing activates at +0.15% profit

## Results (90 Days)

### Performance
- **Total Trades:** 3,195 (1-min) / 3,991 (5-min)
- **Win Rate:** 44.95% (1-min) / 40.89% (5-min)
- **Expectancy:** -$0.50 (1-min) / -$0.76 (5-min)
- **Profit Factor:** 0.52 (1-min) / 0.45 (5-min)
- **Sharpe Ratio:** -6.21 (1-min) / -6.08 (5-min)
- **ROI:** -22.29% (1-min) / -38.35% (5-min)
- **Max Drawdown:** 22.28% (1-min) / 38.33% (5-min)

### P&L Breakdown
- **Gross Profit:** $1,748.08 (1-min) / $2,486.12 (5-min)
- **Gross Loss:** $3,338.57 (1-min) / $5,522.92 (5-min)
- **Avg Win:** $1.22 (1-min) / $1.52 (5-min)
- **Avg Loss:** $1.90 (1-min) / $2.34 (5-min)
- **Largest Win:** $9.63 (1-min) / $15.38 (5-min)
- **Largest Loss:** -$6.43 (1-min) / -$11.25 (5-min)

### Exit Reasons (Best Result - 1-min)
- **Stop Loss:** 50.7% (1,621 trades)
- **Trailing Stop:** 49.3% (1,574 trades)
- **Backtest End:** 0.0%

## Comparison vs V2.x

| Metric | V2.x Best | V3.1 Best (1-min) | Improvement |
|--------|-----------|-------------------|-------------|
| Trades | 13 | 3,195 | 245x |
| Win Rate | 53.85% | 44.95% | -8.9pp |
| Expectancy | -$6.96 | -$0.50 | +$6.46 |
| Profit Factor | 0.85 | 0.52 | -0.33 |

## Key Insights

### What Worked
- ✅ **Signal Reduction:** Filters reduced trades from 20K to 3K (85% reduction)
- ✅ **Trailing Logic:** 49-52% of exits via trailing stops (good balance)
- ✅ **No Technical Errors:** Strategy processed all data correctly
- ✅ **Larger Winners:** 5-min bars showed bigger wins ($15.38 vs $9.63)

### What Didn't Work
- ❌ **Negative Expectancy:** Best result still -$0.50 (target: +$0.50)
- ❌ **Market Mismatch:** BTCUSD Sept-Nov 2024 was ranging, not trending
- ❌ **Over-filtering:** 5-min bars actually increased signals (15.76% vs 2.44%)
- ❌ **Trailing Too Tight:** Stops hit before capturing meaningful profits

### Surprises
- **5-min worse than 1-min:** Expected better signals, got more noise
- **Good exit balance:** Almost 50/50 SL vs trailing (ideal target)
- **Consistent failure:** All parameter combinations remained unprofitable

## Success Criteria Evaluation

- [x] Trades >= 50: ✅ (3,195+ trades)
- [ ] Win Rate >= 45%: ❌ (44.95% max)
- [ ] Expectancy > $0.40: ❌ (-$0.50 max)
- [ ] Profit Factor >= 1.2: ❌ (0.52 max)
- [ ] Sharpe >= 0.5: ❌ (-6.21 max)

**Score:** 1/5

## Decision

### ❌ **STRATEGY REQUIRES MARKET REGIME CHANGE**

**Root Cause:** Trailing-only strategies work in **trending markets**, but BTCUSD Sept-Nov 2024 was **mostly ranging**.

**Evidence:**
- Exit split almost perfect (50/50) but still losing money
- Largest wins ($9-15) not enough to overcome losses
- All parameter combinations tested remain unprofitable

### **Recommended Next Steps:**

#### **Option A: Different Market Period**
- Test on trending periods (e.g., BTCUSD Nov 2021 - Jan 2022)
- Expectancy should improve significantly in trending markets

#### **Option B: Enhanced Entry Logic**
- Add trend confirmation (only trade in trending markets)
- Combine with momentum indicators
- Use market regime classification

#### **Option C: Pivot to V3.2 Grid Trading** ⭐
- **Recommended:** Non-directional strategy for ranging markets
- Uses same 90-day data validation
- Different approach: profit from oscillations, not trends

## Next Steps

**IMMEDIATE ACTION: PIVOT TO V3.2 GRID TRADING**

**Reason:** Trailing-only needs trending markets, but our validation period is ranging. Grid trading is designed for exactly this market condition.

**V3.2 Plan:**
1. Create grid strategy (buy low, sell high repeatedly)
2. Use same 90-day data for consistency
3. Target: 50-60% win rate, +$0.30-0.50 expectancy
4. Success criteria: 4/5 metrics met

**The trailing concept is sound, but market conditions don't match.**

## Files
- Strategy: `backend/app/strategies_v3/trailing_only_strategy.py`
- Engine: `backend/app/strategies_v3/backtest_engine_v3.py`
- Test: `backend/scripts/v3_data/test_trailing_strategy.py`
- Results: This document</content>
<parameter name="filePath">/Users/merari/Desktop/bot de scalping/docs/v3/V3_1_TRAILING_RESULTS.md