# Sprint 14 V3 - Próximos Pasos (Training en Background)

**Status:** 🟡 Training ejecutando  
**Terminal ID:** `a9a0a5a2-ee92-4bde-a22b-7caa20493861`  
**Tiempo estimado:** 15-20 minutos

---

## ✅ Completado

1. **Adaptive binary labeling** implementado:
   - Low vol: 1.5×ATR
   - Mid vol: 2.0×ATR  
   - High vol: 2.5×ATR

2. **Dataset V3** construido:
   - 377k rows (28% neutrals dropped)
   - Balance: 0.968 (UP 36.5% / DOWN 35.4%)
   - 3 walk-forward windows

3. **Training script** fixed:
   - Timezone-aware comparisons (`.tz_localize('UTC')`)
   - Integer indices (`int()` wrapping)
   - 8 Optuna trials × 3 windows

---

## ⏭ Siguiente Acción (INMEDIATA)

### 1. Verificar training completado (~15-20 min)

```bash
# Check si terminó
ls models/ensemble_v3/BTCUSDT/

# Ver output
tail -100 <terminal_output>
```

**Esperado:**
```
models/ensemble_v3/BTCUSDT/
  ├── ensemble_v3_window_0.pkl
  ├── ensemble_v3_window_1.pkl
  └── ensemble_v3_window_2.pkl

models/ensemble_v3/
  └── training_summary_v2.json
```

**Verificar métricas:**
```bash
cat models/ensemble_v3/training_summary_v2.json
```

**Target:**
- F1 score ≥ 0.60 (binary, vs 0.26 quantile)
- AUC ≥ 0.65

---

### 2. Ejecutar Evaluación

```bash
cd /Users/merari/Desktop/bot\ de\ scalping

.venv/bin/python backend/scripts/eval_walk_forward_v3.py \
    --symbols BTCUSDT \
    --latency 1bar \
    --slippage 3bps
```

**Outputs esperados:**
- `qa_metrics_wf_v3.json`
- `buckets_wf_v3.json`
- `pnl_log_wf_v3.txt`

---

### 3. Analizar Resultados

```bash
# Métricas globales
cat qa_metrics_wf_v3.json

# Buckets (buscar edge locations)
cat buckets_wf_v3.json | jq '.'

# Sample trades
head -50 pnl_log_wf_v3.txt

# Directional balance
grep -c "LONG" pnl_log_wf_v3.txt
grep -c "SHORT" pnl_log_wf_v3.txt
```

**Criterios de éxito:**

| Métrica | Target Mínimo | Target Óptimo |
|---------|--------------|---------------|
| **Profit Factor** | ≥ 0.8 | ≥ 1.0 |
| **Win Rate** | ≥ 30% | ≥ 35% |
| **Sharpe** | ≥ 0.2 | ≥ 0.3 |
| **Expectancy** | > -$1 | > $0 |
| **Buckets PF>1** | ≥ 1 | ≥ 3 |

---

## 🚦 Decision Tree

### ✅ CASO 1: PF ≥ 1.0 AND WR ≥ 35%

**ÉXITO COMPLETO**

Acción: Full optimization (30 trials × 3 symbols)

```bash
.venv/bin/python backend/scripts/train_ensemble_v3.py \
    --symbols BTCUSDT ETHUSDT BNBUSDT \
    --trials 30
```

Commit:
```bash
git add -A
git commit -m "SUCCESS: Sprint 14 V3 Adaptive Binary - PF=1.XX, WR=XX%"
git push origin sprint14_edge_reconstruction
```

---

### 🟡 CASO 2: PF ≥ 0.8 AND WR ≥ 30%

**ÉXITO PARCIAL** - Muestra edge

Acción: Optimizar antes de full training

1. **Analyze buckets:**
   ```python
   # Identify profitable buckets
   with open('buckets_wf_v3.json') as f:
       buckets = json.load(f)
   
   profitable = [b for b in buckets if b['pf'] >= 1.1]
   print(f"Profitable buckets: {len(profitable)}")
   ```

2. **Feature importance:**
   ```python
   # Load model
   import pickle
   with open('models/ensemble_v3/BTCUSDT/ensemble_v3_window_0.pkl', 'rb') as f:
       model = pickle.load(f)
   
   # XGB importance
   xgb = model['base_models']['xgb']
   importance = xgb.feature_importances_
   
   # Sort
   top_features = sorted(
       zip(feature_names, importance),
       key=lambda x: x[1],
       reverse=True
   )[:30]
   ```

3. **Test different thresholds:**
   ```bash
   # Lower to 0.50
   # Edit eval_walk_forward_v3.py: CONFIDENCE_THRESHOLDS['BTCUSDT'] = 0.50
   
   .venv/bin/python backend/scripts/eval_walk_forward_v3.py \
       --symbols BTCUSDT \
       --latency 1bar \
       --slippage 3bps
   ```

---

### 🟠 CASO 3: PF ≥ 0.5 AND WR ≥ 25%

**MARGINAL** - Better than quantile

Acción: Separate LONG/SHORT models

1. **Create separate datasets:**
   ```python
   # LONG-only (predict UP strength)
   df_long = df[df['label'] == 1].copy()
   df_long['strength'] = df_long['forward_return']
   df_long['binary_label'] = (df_long['strength'] > df_long['strength'].median()).astype(int)
   
   # SHORT-only (predict DOWN strength)
   df_short = df[df['label'] == 0].copy()
   df_short['strength'] = abs(df_short['forward_return'])
   df_short['binary_label'] = (df_short['strength'] > df_short['strength'].median()).astype(int)
   ```

2. **Train separate models:**
   ```bash
   python backend/scripts/train_ensemble_v3.py \
       --symbols BTCUSDT \
       --direction LONG \
       --trials 8
   
   python backend/scripts/train_ensemble_v3.py \
       --symbols BTCUSDT \
       --direction SHORT \
       --trials 8
   ```

3. **Combine predictions:**
   ```python
   long_prob = long_model.predict_proba(X)[:, 1]
   short_prob = short_model.predict_proba(X)[:, 1]
   
   final_signal = long_prob - short_prob
   # > 0.5: LONG, < -0.5: SHORT
   ```

---

### ❌ CASO 4: PF < 0.5

**FALLO FUNDAMENTAL** - No edge detectable

Acción: ABORT Sprint 14 → Investigate data quality

**Hipótesis:** MOCK data (synthetic orderbook/funding) sin alpha real

**Sprint 15 Spec - Real Data Collection:**

1. **Binance API integration:**
   ```python
   # Collect real L5 snapshots
   async def collect_orderbook_L5(symbol, depth=5):
       orderbook = await exchange.fetch_order_book(symbol, limit=depth)
       return {
           'bids': orderbook['bids'][:5],
           'asks': orderbook['asks'][:5],
           'timestamp': orderbook['timestamp']
       }
   ```

2. **3-month collection:**
   - BTC/ETH/BNB futures
   - 1-second snapshots
   - Real funding rates (not MOCK)
   - Real aggTrades (volume classification)

3. **Rebuild microstructure features:**
   - VPIN with real trade classification
   - Roll spread with real orderbook
   - Compare: MOCK vs Real feature distributions

4. **Re-train on real data:**
   - Same V3 adaptive binary approach
   - If PF still < 0.5: **Abandon ML edge hypothesis**

---

## 📊 Expected V3 Results (Prediction)

**Base on previous iterations:**

| Metric | Threshold V2 | Quantile V2 | **Adaptive V3** (esperado) |
|--------|-------------|-------------|---------------------------|
| **Profit Factor** | 0.42 | 0.10 | **0.7 - 1.1** 🎯 |
| **Win Rate** | 25% | 5% | **28 - 35%** 🎯 |
| **Sharpe** | -4.98 | -14.14 | **0.1 - 0.4** 🎯 |
| **Total Trades** | 1,391 | 279 | **500 - 1,000** |
| **Direction** | 100% LONG | 82% LONG | **50-60% LONG** ✅ |

**Rationale:**
- **Binary** es más fácil que 5-class (mejor F1)
- **Adaptive thresholds** respect volatility (menos false signals)
- **Dropping neutrals** improves quality (71.9% density)
- **Lower confidence** (0.55 vs 0.65) captures more trades

**Key to success:** Balance between precision (threshold) and recall (lower conf)

---

## 🔬 Debug Commands (if needed)

### Check label distribution per window:

```python
import pandas as pd

df = pd.read_parquet('data/datasets_v3/BTCUSDT_v3_adaptive.parquet')
splits = pd.read_csv('data/datasets_v3/BTCUSDT_v3_splits.csv')

for idx in splits.index:
    window_id = splits.loc[idx, 'window_id']
    train_start = splits.loc[idx, 'train_start_idx']
    train_end = splits.loc[idx, 'train_end_idx']
    
    train_df = df.iloc[train_start:train_end+1]
    
    print(f"\nWindow {window_id}:")
    print(f"  Total: {len(train_df)}")
    print(f"  UP: {(train_df['label']==1).sum()} ({(train_df['label']==1).mean()*100:.1f}%)")
    print(f"  DOWN: {(train_df['label']==0).sum()} ({(train_df['label']==0).mean()*100:.1f}%)")
```

### Check feature importance:

```python
import pickle
import pandas as pd

with open('models/ensemble_v3/BTCUSDT/ensemble_v3_window_0.pkl', 'rb') as f:
    model = pickle.load(f)

xgb = model['base_models']['xgb']
features = model['feature_names']

importance_df = pd.DataFrame({
    'feature': features,
    'importance': xgb.feature_importances_
}).sort_values('importance', ascending=False)

print(importance_df.head(20))
```

### Analyze prediction distribution:

```python
import pickle
import pandas as pd

df = pd.read_parquet('data/datasets_v3/BTCUSDT_v3_adaptive.parquet')
splits = pd.read_csv('data/datasets_v3/BTCUSDT_v3_splits.csv')

with open('models/ensemble_v3/BTCUSDT/ensemble_v3_window_0.pkl', 'rb') as f:
    model = pickle.load(f)

# Get test data
test_start = splits.loc[0, 'test_start_idx']
test_end = splits.loc[0, 'test_end_idx']
X_test = df.iloc[test_start:test_end+1][model['feature_names']]

# Predict
proba = model['calibrated_meta'].predict_proba(X_test)[:, 1]

print(f"Probability distribution:")
print(f"  Mean: {proba.mean():.3f}")
print(f"  Std: {proba.std():.3f}")
print(f"  Min: {proba.min():.3f}")
print(f"  Max: {proba.max():.3f}")
print(f"\nConfidence > 0.55: {(proba > 0.55).sum()} ({(proba > 0.55).mean()*100:.1f}%)")
print(f"Confidence < 0.45: {(proba < 0.45).sum()} ({(proba < 0.45).mean()*100:.1f}%)")
print(f"Neutral: {((proba >= 0.45) & (proba <= 0.55)).sum()} ({((proba >= 0.45) & (proba <= 0.55)).mean()*100:.1f}%)")
```

---

## 🎯 Commit cuando termine

**Si training exitoso:**
```bash
git add -A
git commit -m "FEAT: Sprint 14 V3 Adaptive Binary

- Implemented volatility-regime based adaptive labeling
- Low vol: 1.5×ATR, Mid: 2.0×ATR, High: 2.5×ATR
- Dataset: 377k rows, balance 0.968, density 71.9%
- Training: 8 Optuna trials, 3 windows
- Binary classification (vs 5-class quantile)

Results:
- F1: X.XX (training)
- PF: X.XX (trading)
- WR: XX%
- Sharpe: X.XX
"
```

**Si evaluación exitosa:**
```bash
git commit --amend -m "FEAT: Sprint 14 V3 Adaptive Binary [PF=X.XX, WR=XX%]

- Implemented volatility-regime based adaptive labeling
- Low vol: 1.5×ATR, Mid: 2.0×ATR, High: 2.5×ATR
- Dataset: 377k rows, balance 0.968, density 71.9%
- Training: 8 Optuna trials, 3 windows
- Binary classification (vs 5-class quantile)

Training:
- F1: X.XX
- AUC: X.XX

Walk-Forward (1bar latency, 3bps slippage):
- Profit Factor: X.XX (vs 0.42 threshold, 0.10 quantile)
- Win Rate: XX% (vs 25% threshold, 5% quantile)
- Sharpe: X.XX (vs -4.98 threshold, -14.14 quantile)
- Total trades: XXX
- Direction: XX% LONG / XX% SHORT

Status: [PASS/FAIL based on criteria]
Next: [Full optimization / Separate models / Data quality investigation]
"
```

---

**Preparado por:** Abinadab  
**Fecha:** 2025-10-29  
**Review:** Alejandra, Merari, Manuel  

**Training Terminal ID:** `a9a0a5a2-ee92-4bde-a22b-7caa20493861`  
**Check status:** `ls models/ensemble_v3/BTCUSDT/`
