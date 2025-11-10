# Sprint 14 – Edge Reconstruction with Real Binance Data

**Branch:** `sprint14_edge_reconstruction`  
**Lead Quant:** Alejandra  
**ML Engineer:** Abinadab  
**Date:** 2025-01-XX  
**Status:** ✅ CODE COMPLETE | ⏳ PENDING EXECUTION

---

## 📋 Executive Summary

Sprint 14 fue diseñado como respuesta al **fracaso completo** de Sprint 13, que reveló que el modelo XGBoost no tenía edge predictivo real (PF 0.26-0.68, WR 17-28%, expectancia negativa). 

**Objetivo principal:** Reconstruir el edge desde cero usando:
1. **Datos reales** de Binance (vs. MOCK data)
2. **Features avanzadas** (VPIN, Roll spread) probadas en literatura académica
3. **Etiquetas multi-clase** para reducir ruido
4. **Optimización Optuna** para hyperparameters
5. **Arquitectura stacking** (two-level ensemble)

**Estado actual:**
- ✅ Toda la infraestructura de código está completa (7 archivos nuevos, ~2,510 LOC)
- ⏳ Pipeline listo para ejecutar pero aún NO ejecutado
- ⏳ Datasets V2 no construidos
- ⏳ Modelos V2 no entrenados
- ⏳ Evaluación pendiente

---

## 🎯 Sprint 14 Specifications (from Alejandra)

### Paso 1: Real Data Integration ✅ COMPLETE
**Objetivo:** Reemplazar MOCK orderbook/funding con datos reales de Binance Futures API

**Implementación:**
- Archivo: `backend/scripts/collect_binance_data.py` (662 LOC)
- Biblioteca: `ccxt.async_support` para llamadas asíncronas
- APIs utilizadas:
  * `/fapi/v1/fundingRate` → Funding rate history (8h intervals)
  * `/fapi/v1/depth?limit=5` → L5 orderbook snapshot
  * `/fapi/v1/aggTrades` → Aggregate trades para CVD

**Funciones principales:**
```python
async def fetch_funding_rate_history(symbol, start_date, end_date)
async def fetch_orderbook_snapshot(symbol, timestamp)
async def fetch_agg_trades(symbol, start_timestamp, end_timestamp)
```

**Output:** Parquet files en `/data/raw/binance/{symbol}/YYYY-MM-DD.parquet`

**Limitaciones:**
- ⚠️ Requiere API keys de Binance (testnet o producción)
- ⚠️ Rate limits: 1200 req/min (weight-based)
- ⚠️ Historical data limitado (max 7 días para orderbook, 1 mes para trades)

**Estado:** Código completo pero **NO EJECUTADO** (puede usar CSVs existentes con `build_dataset_v2.py`)

---

### Paso 2: Feature Engineering V2 ✅ COMPLETE
**Objetivo:** Agregar 9 features de microestructura avanzadas basadas en investigación académica

**Implementación:**
- Archivo: `backend/app/features/microstructure_v2.py` (300 LOC)
- Total features V2: 9 nuevas + 53 originales = **62+ features**

**Features nuevas:**

| Feature | Formula | Propósito | Window |
|---------|---------|-----------|--------|
| **vpin** | VPIN(V_buy, V_sell, buckets=50) | Toxicidad de order flow (Easley et al.) | Rolling 50 |
| **roll_spread** | 2×√-Cov(ΔP_t, ΔP_{t-1}) | Effective spread proxy (Roll 1984) | Rolling 20 |
| **funding_momentum** | dF/dt | Cambio temporal de funding rate | Rolling 3 |
| **cvd_acceleration** | ΔCVD/Δt | Segunda derivada de CVD | Rolling 5 |
| **depth_imbalance_ratio** | (Σbid - Σask)/(Σbid + Σask) | Presión direccional en orderbook | L5 snapshot |
| **weighted_mid_price** | (P_bid×V_ask + P_ask×V_bid)/(V_bid + V_ask) | Mid-price ajustado por volumen | L1 |
| **buy_pressure** | V_buy_15m / V_total_15m | % de volumen comprador reciente | Rolling 15m |
| **price_impact** | \|ΔP\| / √V_total | Eficiencia de mercado | Rolling 10 |
| **funding_price_divergence** | z-score(funding_rate) - z-score(returns) | Desacople funding-precio | Rolling 24h |

**Normalización:**
- Z-score con ventana rolling de 250 barras (≈4h)
- Clip a ±5 para evitar outliers extremos

**Validación:**
- Detección de NaN/Inf
- Alerta si >30% de valores son NaN

**Estado:** Código completo, listo para usar con datos reales

---

### Paso 3: Multi-Class Labeling ✅ COMPLETE
**Objetivo:** Reducir ruido con etiquetas de 5 clases en lugar de binarias

**Implementación:**
- Archivo: `backend/app/features/labels_v2.py` (280 LOC)
- Clases: `0=strong_down, 1=weak_down, 2=neutral, 3=weak_up, 4=strong_up`

**Métodos de labeling:**

**1. Quantile Mode (recomendado):**
```python
def label_multiclass_quantiles(df, forward_bars=5, atr_window=14):
    # Divide returns en quintiles → 5 clases balanceadas (20% cada una)
    forward_returns = df['close'].pct_change(forward_bars).shift(-forward_bars)
    df['label'] = pd.qcut(forward_returns, q=5, labels=[0,1,2,3,4])
```

**Ventajas:**
- ✅ Balance perfecto (20% por clase)
- ✅ Adaptativo a volatilidad del mercado
- ✅ Reduce overfitting a regímenes específicos

**2. Threshold Mode:**
```python
def label_multiclass_thresholds(df, atr_window=14, forward_bars=5):
    # Umbrales fijos basados en ATR
    # strong_down: ret < -1.5×ATR
    # weak_down: -1.5×ATR ≤ ret < -0.5×ATR
    # neutral: -0.5×ATR ≤ ret ≤ 0.5×ATR
    # weak_up: 0.5×ATR < ret ≤ 1.5×ATR
    # strong_up: ret > 1.5×ATR
```

**Ventajas:**
- ✅ Interpretable (basado en volatilidad realizada)
- ✅ Consistente con gestión de riesgo (SL/TP en ATR)

**Análisis de calidad:**
```python
def analyze_label_quality(df):
    entropy = -Σ(p_i × log(p_i))  # Entropía (ideal: 1.61 para 5 clases)
    balance_ratio = min(counts) / max(counts)  # Ratio de balance (ideal: 1.0)
    transition_rate = (labels[t] != labels[t-1]).mean()  # % cambios (ideal: 0.5-0.7)
```

**Trading Logic:**
- Solo operar en clases extremas: `class 0` (SHORT) o `class 4` (LONG)
- Ignorar clases 1, 2, 3 (señales débiles/neutrales)

**Estado:** Código completo, ambos modos disponibles

---

### Paso 4: Ensemble Training V2 ✅ COMPLETE
**Objetivo:** Stacking con Optuna para optimizar hyperparameters

**Implementación:**
- Archivo: `backend/scripts/train_ensemble_v2.py` (470 LOC)

**Arquitectura Stacking:**
```
Level 1 (Base Learners):
├── XGBoost → probabilities (5 clases)
├── LightGBM → probabilities (5 clases)  
└── CatBoost → probabilities (5 clases)
         ↓ (concatenate meta-features: 15 dims)
Level 2 (Meta-Learner):
└── LogisticRegression(multi_class='multinomial') + IsotonicCalibration
         ↓
    Final probabilities (5 clases)
```

**Ventaja vs. Sprint 13 (simple voting):**
- Meta-learner aprende a **ponderar** las predicciones de cada base model
- Isotonic calibration corrige **over-confidence** de los modelos

**Optuna Hyperparameter Search:**

| Param | Range | Distribution |
|-------|-------|--------------|
| n_estimators | [50, 200] | IntUniform |
| max_depth | [3, 8] | IntUniform |
| learning_rate | [0.01, 0.2] | LogUniform |
| subsample | [0.6, 1.0] | Uniform |
| colsample_bytree | [0.6, 1.0] | Uniform |

**Objective:** Maximize F1 macro (mejor que AUC para multi-clase desbalanceada)

**Trials:**
- Quick mode: 5 trials (~15 min por window)
- Standard mode: 10 trials (~30 min)
- Full mode: 30 trials (~90 min)

**Output:**
```
models/ensemble_v2/{symbol}/
├── ensemble_v2_window_0.pkl  # {xgb, lgbm, catboost, meta_learner}
├── ensemble_v2_window_1.pkl
...
└── ensemble_v2_window_7.pkl
```

**Estado:** Código completo, no ejecutado

---

### Paso 5: Walk-Forward Evaluation V2 ✅ COMPLETE
**Objetivo:** Evaluar con metodología rigurosa + análisis por buckets

**Implementación:**
- Archivo: `backend/scripts/eval_walk_forward_v2.py` (380 LOC)

**Inference con Stacking:**
```python
def predict_with_stacking(base_models, meta_learner, X):
    xgb_pred = base_models['xgb'].predict_proba(X)      # (N, 5)
    lgbm_pred = base_models['lgbm'].predict_proba(X)    # (N, 5)
    catboost_pred = base_models['catboost'].predict_proba(X)  # (N, 5)
    meta_features = np.hstack([xgb_pred, lgbm_pred, catboost_pred])  # (N, 15)
    final_probas = meta_learner.predict_proba(meta_features)  # (N, 5)
    return final_probas
```

**Trading Rules:**
- Entry: `proba[0] ≥ threshold` → SHORT | `proba[4] ≥ threshold` → LONG
- Thresholds: BTC 0.75, ETH 0.70, BNB 0.65
- TP: 2.0 × ATR
- SL: 1.0 × ATR
- Trailing: 50% de profit
- Max trades: 100/día
- Slippage: 3 bps
- Latency: 1 bar (5m)

**Bucket Analysis (NEW in Sprint 14):**

| Bucket Type | Categories | Purpose |
|-------------|------------|---------|
| **Hour** | 24 buckets (0-23h) | Identificar mejores horarios (e.g., Asia open, NY close) |
| **Volatility** | 3 terciles (low/mid/high) | Edge en diferentes regímenes |
| **Direction** | long/short | Detectar bias direccional |

**Criterio de éxito:**
- ≥ 2 buckets con PF ≥ 1.2 (indica edge localizado)

**Outputs:**
```
qa_metrics_wf_v2.json  # Métricas globales por símbolo + window
buckets_wf_v2.json      # Métricas por bucket (hour/vol/direction)
pnl_log_wf_v2.txt       # Log trade-by-trade
```

**Estado:** Código completo, no ejecutado

---

### Paso 6: Pipeline Automation ✅ COMPLETE
**Objetivo:** Runner end-to-end para facilitar ejecución

**Implementación:**
- Archivo: `backend/scripts/run_sprint14_pipeline.py` (130 LOC)

**Uso:**
```bash
# Quick test (5 trials, 1 símbolo)
python run_sprint14_pipeline.py --symbols BTCUSDT --quick

# Standard (10 trials, 3 símbolos)
python run_sprint14_pipeline.py --symbols BTCUSDT ETHUSDT BNBUSDT

# Full optimization (30 trials)
python run_sprint14_pipeline.py --symbols BTCUSDT ETHUSDT BNBUSDT --full

# Skip steps (útil para debugging)
python run_sprint14_pipeline.py --symbols BTCUSDT --skip-build  # usa datasets existentes
python run_sprint14_pipeline.py --symbols BTCUSDT --skip-train  # usa modelos existentes
```

**Pipeline steps:**
1. `build_dataset_v2.py` → Datasets con V2 features
2. `train_ensemble_v2.py` → Stacking + Optuna
3. `eval_walk_forward_v2.py` → WFA + buckets

**Estado:** Código completo, listo para ejecutar

---

## 📊 Success Criteria (from Alejandra)

| Metric | Target | Sprint 13 Result | Sprint 14 Target |
|--------|--------|------------------|------------------|
| **Profit Factor** | ≥ 1.4 | 0.26 - 0.68 ❌ | ≥ 1.4 ✅ |
| **Sharpe Ratio** | ≥ 0.6 | -2.1 a -0.8 ❌ | ≥ 0.6 ✅ |
| **Win Rate** | ≥ 52% | 17 - 28% ❌ | ≥ 52% ✅ |
| **Expectancy** | > $8/trade | -$12 a -$4 ❌ | > $8 ✅ |
| **Max Drawdown** | ≥ -8% | -18% a -12% ❌ | ≥ -8% ✅ |
| **Window Consistency** | ≥3/4 con PF≥1.3 | 0/8 ❌ | ≥3/4 ✅ |
| **Bucket Edge** | ≥2 buckets PF≥1.2 | N/A | ≥2 ✅ |

**⚠️ CRITICAL:** Si Sprint 14 NO pasa criterios → iterar en horizonte/features (Step 7 de specs de Alejandra)

---

## 🛠️ Technical Implementation

### Data Pipeline
```
1. Raw Data (CSVs existentes o Binance API)
   ↓
2. Load + Merge (klines + orderbook + funding)
   ↓
3. Technical Indicators (ATR, RSI, BB, ADX, etc.)
   ↓
4. Microstructure V2 Features (+9 nuevas)
   ↓
5. Multi-Class Labels (quantiles o thresholds)
   ↓
6. 1-bar Latency Shift (prevenir look-ahead)
   ↓
7. Walk-Forward Splits (3m/1m, 1w purge)
   ↓
8. Dataset V2 → Parquet
```

### Training Pipeline
```
For each window (8 windows):
  1. Load train/test split
  2. Optuna Study (5-30 trials):
     - Sample hyperparameters
     - Train base learners (XGB, LGBM, CatBoost)
     - Train meta-learner (LogisticRegression)
     - Evaluate F1 macro on validation
  3. Select best trial
  4. Retrain on full train set
  5. Isotonic calibration
  6. Save ensemble (4 models)
```

### Evaluation Pipeline
```
For each test window:
  1. Load test data + trained ensemble
  2. Stacking inference (base → meta → probas)
  3. Generate signals (class 0/4 only, threshold filter)
  4. Simulate trades (TP/SL/trailing, slippage, latency)
  5. Calculate metrics (PF, Sharpe, WR, etc.)
  6. Bucket analysis (hour/volatility/direction)
  7. Aggregate results
```

---

## 📁 File Structure

```
backend/
├── app/
│   ├── features/
│   │   ├── microstructure.py           # Sprint 13 (MOCK data)
│   │   ├── microstructure_v2.py        # ✅ Sprint 14 (real data + 9 features)
│   │   ├── labels.py                   # Sprint 13 (binary)
│   │   └── labels_v2.py                # ✅ Sprint 14 (multi-class)
│   └── utils/
│       └── metrics.py                  # Corrected MaxDD + Sharpe
└── scripts/
    ├── collect_binance_data.py         # ✅ Sprint 14 Step 1
    ├── build_dataset_v2.py             # ✅ Sprint 14 Step 3
    ├── train_ensemble_v2.py            # ✅ Sprint 14 Step 4
    ├── eval_walk_forward_v2.py         # ✅ Sprint 14 Step 5
    └── run_sprint14_pipeline.py        # ✅ Sprint 14 Step 6

data/
├── datasets/                           # Sprint 13 datasets (525k rows, 53 features)
└── datasets_v2/                        # ⏳ Sprint 14 datasets (pending build)

models/
├── ensemble_v1/                        # Sprint 13 models (24 models, 603 MB)
└── ensemble_v2/                        # ⏳ Sprint 14 models (pending training)
```

---

## 🔬 Root Cause Analysis: Why Sprint 13 Failed

| Issue | Sprint 13 | Sprint 14 Fix |
|-------|-----------|---------------|
| **Data Quality** | MOCK orderbook/funding (synthetic) | Real Binance API data |
| **Feature Sophistication** | Basic (imbalance5, cvd_delta) | Advanced (VPIN, Roll spread) |
| **Label Quality** | Binary, 70% imbalance | Multi-class, balanced 20% each |
| **Model Architecture** | Simple soft voting | Stacking (meta-learner) |
| **Hyperparameters** | Hardcoded defaults | Optuna optimization (30 trials) |
| **Analysis Depth** | Global metrics only | + Bucket analysis (hour/vol/dir) |

**Key Insight:** Sprint 13 confirmó que el modelo aprendió **ruido**, no **patrones reales**. Sprint 14 ataca las causas raíz sistemáticamente.

---

## 📈 Expected Improvements

### Feature Quality
- **VPIN:** Detecta informed trading (correlación probada con volatilidad futura)
- **Roll spread:** Captura costos implícitos de trading (↑ spread = ↓ edge)
- **Funding momentum:** Anticipa reversiones por funding rate extremo

### Label Quality
- **Multi-class balance:** Evita bias hacia clase mayoritaria (70% → 20%)
- **Noise reduction:** Solo operar en class 0/4 (señales fuertes) ignora neutral

### Model Performance
- **Stacking:** Meta-learner aprende a ponderar base models (vs. voting uniforme)
- **Optuna:** Encuentra hyperparameters óptimos (vs. defaults arbitrarios)

### Analysis Quality
- **Buckets:** Identifica **dónde** está el edge (e.g., "NY close + high vol + long")
- **Permite** especialización de estrategia por condiciones de mercado

---

## ⚠️ Known Limitations

### Data Collection
- ❌ Binance Futures API requiere keys (no incluidas en repo)
- ❌ Historical data limitado (7 días orderbook, 1 mes trades)
- ❌ Rate limits (1200 req/min) → colección lenta para períodos largos
- ✅ **Workaround:** Usar CSVs existentes con `build_dataset_v2.py`

### Compute Resources
- ❌ Optuna 30 trials × 8 windows × 3 symbols = **720 model trains** (~12h)
- ✅ **Workaround:** `--quick` mode (5 trials) para testing rápido

### Model Size
- ❌ Sprint 13 models (603 MB) causan problemas con `git push`
- ✅ **Solución:** Git LFS o `.gitignore` en `models/`

### Feature Engineering
- ⚠️ VPIN requiere **buckets de volumen** (configurable, default=50)
- ⚠️ Roll spread puede ser **negativo** si Cov(ΔP) > 0 (inestable, clip a 0)
- ⚠️ Funding-price divergence requiere **24h de datos** (primeras barras = NaN)

---

## 🚀 Next Steps

### Immediate (this session)
1. ✅ Commit Sprint 14 Steps 4-6 code
2. ⏳ Execute pipeline in quick mode:
   ```bash
   cd /Users/merari/Desktop/bot\ de\ scalping
   python backend/scripts/run_sprint14_pipeline.py \
       --symbols BTCUSDT \
       --quick \
       --skip-build  # usar CSVs existentes
   ```
3. ⏳ Review quick results vs. success criteria
4. ⏳ Decide: Full training or iterate features?

### Short-term (next session)
1. Full training (if quick results promising):
   ```bash
   python backend/scripts/run_sprint14_pipeline.py \
       --symbols BTCUSDT ETHUSDT BNBUSDT \
       --full
   ```
2. Analyze bucket metrics:
   - Identify positive buckets (PF ≥ 1.2)
   - Consider filtering strategy to only trade in those buckets
3. Feature importance analysis:
   - Which V2 features contribute most to F1 macro?
   - Consider pruning weak features

### Medium-term
1. If Sprint 14 PASSES:
   - Pre-live testing on paper trading
   - Monitor latency, slippage, execution quality
   - Gradual capital allocation
   
2. If Sprint 14 FAILS:
   - **Step 7 (from Alejandra specs):** Iterate on horizons/features
   - Test different forward_bars (3, 5, 10)
   - Add/remove features based on importance
   - Consider regime switching (separate models per volatility regime)

### Long-term
1. Production deployment:
   - Dockerize pipeline
   - CI/CD for retraining (weekly)
   - Monitoring dashboard (PF, Sharpe, DD in real-time)
2. Model improvements:
   - Alternative architectures (TabNet, AutoML)
   - Online learning (incremental updates)
   - Ensemble of ensembles (meta-meta-learner)

---

## 📚 References

### Academic Papers
- **VPIN:** Easley, D., et al. (2012). "Flow Toxicity and Liquidity in a High-Frequency World"
- **Roll Spread:** Roll, R. (1984). "A Simple Implicit Measure of the Effective Bid-Ask Spread"
- **Funding Rates:** Makarov, I., & Schoar, A. (2020). "Trading and Arbitrage in Cryptocurrency Markets"

### Code Dependencies
- **Optuna:** Akiba, T., et al. (2019). "Optuna: A Next-generation Hyperparameter Optimization Framework"
- **XGBoost:** Chen, T., & Guestrin, C. (2016). "XGBoost: A Scalable Tree Boosting System"
- **CCXT:** Unified cryptocurrency exchange API

---

## 👥 Team

- **Lead Quant:** Alejandra (designed Sprint 14 specs)
- **ML Engineer:** Abinadab (implemented all code)
- **Review:** Merari (user feedback + validation)

---

## 📝 Changelog

### Sprint 14 Commits
1. `a480f26` - "FEAT: Sprint 14 Steps 4-6 - Optuna training, WFA evaluation, pipeline runner"
   - Files: `train_ensemble_v2.py`, `eval_walk_forward_v2.py`, `run_sprint14_pipeline.py`
   - LOC: +1,081 insertions

2. `[hash]` - "FEAT: Sprint 14 - Real Binance data integration, V2 microstructure features, multiclass labels"
   - Files: `collect_binance_data.py`, `microstructure_v2.py`, `labels_v2.py`, `build_dataset_v2.py`
   - LOC: +1,108 insertions

**Total Sprint 14:** 7 new files, ~2,510 LOC

---

## ✅ Status Summary

| Component | Status | Notes |
|-----------|--------|-------|
| Data Collector | ✅ Complete | Ready to use (needs API keys) |
| V2 Features | ✅ Complete | 9 new features implemented |
| Multi-Class Labels | ✅ Complete | Quantile + threshold modes |
| Stacking Trainer | ✅ Complete | Optuna + calibration |
| V2 Evaluator | ✅ Complete | Buckets analysis |
| Pipeline Runner | ✅ Complete | Quick/standard/full modes |
| Dataset V2 | ⏳ Pending | Need to build |
| Models V2 | ⏳ Pending | Need to train |
| Evaluation V2 | ⏳ Pending | Need to run |
| Validation | ⏳ Pending | Check vs. criteria |

**Overall Status:** 🟢 **CODE COMPLETE** | 🟡 **EXECUTION PENDING**

---

**END OF SPRINT 14 SUMMARY**

*Next action: Execute quick pipeline test to validate approach*
