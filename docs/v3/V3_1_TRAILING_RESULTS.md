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
- **Total Trades:** 20,174
- **Win Rate:** 36.83%
- **Expectancy:** -$0.34
- **Profit Factor:** 0.57
- **Sharpe Ratio:** 0.05
- **ROI:** -109.37%
- **Max Drawdown:** 109.36%

### P&L Breakdown
- **Gross Profit:** $9,248.81
- **Gross Loss:** $16,151.08
- **Avg Win:** $1.24
- **Avg Loss:** $1.27
- **Largest Win:** $9.63
- **Largest Loss:** -$6.93

### Exit Reasons
- **Stop Loss:** 61.5% (12,408 trades)
- **Trailing Stop:** 38.5% (7,763 trades)
- **Backtest End:** 0.0% (3 trades)

## Comparison vs V2.x

| Metric | V2.x Best | V3.1 Trailing | Improvement |
|--------|-----------|---------------|-------------|
| Trades | 13 | 20,174 | 1,551x |
| Win Rate | 53.85% | 36.83% | -17pp |
| Expectancy | -$6.96 | -$0.34 | +$6.62 |
| Profit Factor | 0.85 | 0.57 | -0.28 |

## Key Insights

### What Worked
- ✅ Trailing stops captured some winners (38.5% of exits)
- ✅ Strategy processed all 131K candles successfully
- ✅ No technical errors in implementation

### What Didn't Work
- ❌ **Over-signaling**: 20,174 trades = 224/day (insane!)
- ❌ **Poor Win Rate**: 36.83% vs target 45%+
- ❌ **Negative Expectancy**: -$0.34 vs target +$0.50
- ❌ **Entry filters too loose**: 17.4% conversion rate

### Surprises
- Volume filter (1.3x) filtered only 90K signals
- ATR filter (0.03%) filtered only 5.7K signals
- RSI 25/75 + BB touches = too common in ranging market

## Success Criteria Evaluation

- [x] Trades >= 50: ✅ (20,174 trades)
- [ ] Win Rate >= 45%: ❌ (36.83%)
- [ ] Expectancy > $0.40: ❌ (-$0.34)
- [ ] Profit Factor >= 1.2: ❌ (0.57)
- [ ] Sharpe >= 0.5: ❌ (0.05)

**Score:** 1/5

## Decision

### ❌ OPTION C: NEEDS MAJOR WORK
**Problem:** Strategy generates 200x too many signals
**Root Cause:** Entry conditions too loose for ranging market

### Required Fixes:
1. **Tighter Volume Filter:** 1.3x → 2.0x average
2. **Stricter ATR Filter:** 0.03% → 0.08% (avoid micro moves)
3. **RSI Extreme Levels:** 25/75 → 20/80
4. **BB Touch Threshold:** Within 0.5% → Within 1.0%
5. **Add Trend Filter:** Avoid entries in strong trends

### Alternative Approach:
- **5-minute timeframe** (reduce noise)
- **Combine with momentum** (avoid choppy markets)
- **Machine learning signal filter**

## Next Steps

**IMMEDIATE ACTION:**
1. Fix entry filters (reduce signals by 90%)
2. Re-test with tighter conditions
3. If still failing, switch to 5-min timeframe
4. Consider V3.2 Grid Trading as backup plan

**The core idea (no fixed TP) is sound, but execution needs work.**

## Files
- Strategy: `backend/app/strategies_v3/trailing_only_strategy.py`
- Engine: `backend/app/strategies_v3/backtest_engine_v3.py`
- Test: `backend/scripts/v3_data/test_trailing_strategy.py`
- Results: This document</content>
<parameter name="filePath">/Users/merari/Desktop/bot de scalping/docs/v3/V3_1_TRAILING_RESULTS.md