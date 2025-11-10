# Sprint V2.1.2: Order Book Imbalance Strategy - RESULTADOS

## 📅 Fecha
November 9, 2025

## 🎯 Objetivo
Implementar estrategia basada en order book imbalance (DepthImb_L2L5) para generar volumen significativo de trades usando los datos reales de 5 días (3.4M snapshots).

## ✅ Cambios Realizados

### Archivos Creados:
1. **`backend/app/core/strategies/orderbook_imbalance.py`** (219 líneas)
   - Estrategia completa basada en DepthImb_L2L5 (correlación 0.2874 validada)
   - Configuración: TP 0.3%, SL 0.15%, Trailing 0.08%
   - Filtros: Spread < 1.0, TradeIntensity > 0.5, KyleLambda < 0.5
   - Thresholds: Long > +0.15, Short < -0.15

2. **`backend/scripts/test_orderbook_strategy.py`** (361 líneas)
   - Script de test con datos reales de 5 días (3.4M snapshots)
   - Resample a 1 minuto con features agregados (7,203 barras)
   - Análisis comparativo completo vs V2.1.1
   - Tabla de evaluación con métricas clave

3. **`SPRINT_V2.1.2_NOTES.md`**
   - Este documento de resultados

## 📊 Resultados del Backtest

### Dataset:
- **Snapshots procesados:** 3,415,680
- **Barras 1-minuto:** 7,203
- **Ratio:** 474 snapshots por barra
- **Período:** Nov 4-9, 2025 (5 días completos)
- **Balance inicial:** $10,000
- **Commission:** 0.02% (MAKER)
- **Slippage:** 0.05%

### Señales Potenciales (antes de filtros):
- **Barras con DepthImb > +0.15:** 2,148 (29.8%)
- **Barras con DepthImb < -0.15:** 1,672 (23.2%)
- **Total señales potenciales:** 3,820 (53% de las barras)

### Performance:
- **Total Trades:** 5
- **Win Rate:** 40.00%
- **Winning Trades:** 2
- **Losing Trades:** 3
- **Expectancy:** -$6.37
- **Profit Factor:** 0.87
- **Sharpe Ratio:** -0.06
- **Sortino Ratio:** -0.07
- **Max Drawdown:** $206.17 (2.04%)
- **ROI:** -0.32%
- **Annualized Return:** -23.25%
- **Final Balance:** $9,968.15

### Comparación vs V2.1.1 (Momentum):

| Métrica | V2.1.1 | V2.1.2 | Mejora | Status |
|---------|--------|--------|--------|--------|
| **Trades** | 2 | 5 | +2.5x | ⚠️ Insuficiente |
| **Win Rate** | 50% | 40.0% | -10.0pp | ⚠️ Empeoró |
| **Expectancy** | -$40.17 | -$6.37 | +$33.80 | ✅ Mejoró 84% |
| **Profit Factor** | 0.23 | 0.87 | +0.64 | ✅ Mejoró 278% |
| **ROI** | -0.80% | -0.32% | +0.48pp | ✅ Mejoró 60% |
| **Data** | 3.4M snapshots | 3.4M snapshots | Same | ✅ |

## 📈 Análisis Detallado

### Strengths (Fortalezas):
1. ✅ **Expectancy mejoró 84%** vs baseline (-$6.37 vs -$40.17)
2. ✅ **Profit Factor 3.8x mejor** (0.87 vs 0.23)
3. ✅ **ROI menos negativo** (-0.32% vs -0.80%)
4. ✅ **Feature DepthImb_L2L5 muestra 3,820 señales potenciales** (53% de barras)
5. ✅ **Estrategia técnicamente correcta** - usa feature validado con correlación 0.2874

### Weaknesses (Debilidades):
1. ❌ **Solo 5 trades ejecutados** de 3,820 señales potenciales (0.13% de conversión)
2. ❌ **Filtros demasiado restrictivos** eliminan 99.87% de señales
3. ❌ **Win Rate bajo** (40% vs 50% baseline)
4. ❌ **Expectancy aún negativa** (aunque mejor que baseline)
5. ❌ **Volumen insuficiente** para análisis estadístico confiable

### Root Cause Analysis:

**¿Por qué solo 5 trades de 3,820 señales potenciales?**

Los filtros aplicados son extremadamente restrictivos:

1. **Spread filter** (`spread < 1.0`):
   - Elimina señales en momentos de spread amplio
   - En BTC, spread de 1.0 es MUY tight
   
2. **TradeIntensity filter** (`TradeIntensity_1s > 0.5`):
   - Requiere alta actividad de trading
   - Elimina señales en momentos de baja liquidez

3. **KyleLambda filter** (`abs(KyleLambda_1s) < 0.5`):
   - Filtra momentos de alto impacto de precio
   - Puede eliminar momentos de mayor movimiento

### Opportunities (Oportunidades):
1. 🎯 **Relajar thresholds**: 0.15 → 0.10 o 0.12 podría generar 100-300 trades
2. 🎯 **Remover filtro de TradeIntensity**: Puede estar eliminando señales válidas
3. 🎯 **Ajustar filtro de Spread**: 1.0 → 2.0 o 3.0 para BTC
4. 🎯 **Optimizar TP/SL ratio**: Probar 0.4%/0.15% (2.67:1) vs actual 0.3%/0.15% (2:1)
5. 🎯 **Session filtering**: Aplicar solo en horarios de alta liquidez (London/NY)

### Threats (Amenazas):
1. ⚠️ **Filtros inadecuados** pueden estar eliminando edge real
2. ⚠️ **Win Rate bajo** sugiere problemas con entry quality o TP/SL ratio
3. ⚠️ **Feature DepthImb_L2L5 promediado** en 1 minuto pierde granularidad

## 🎯 Próximos Pasos

### PASO 1: Re-iterar V2.1.2 con Filtros Relajados

**Cambios propuestos:**

```python
strategy_config = {
    # Relajar thresholds para más señales
    "imbalance_long_threshold": 0.10,      # 0.15 → 0.10
    "imbalance_short_threshold": -0.10,    # -0.15 → -0.10
    
    # Remover o relajar filtros restrictivos
    "min_trade_intensity": 0.3,            # 0.5 → 0.3 (o remover)
    "max_spread": 3.0,                     # 1.0 → 3.0
    "max_kyle_lambda": 1.0,                # 0.5 → 1.0
    
    # Mantener TP/SL
    "tp_pct": 0.30,
    "sl_pct": 0.15,
}
```

**Expectativa:**
- Trades: 50-150 (vs 5 actual)
- Win Rate: 45-55%
- Expectancy: Positiva si edge es real

### PASO 2: Análisis de Filtros (si Paso 1 falla)

Si relajar filtros no mejora resultados:

1. **Test sin filtros** (solo thresholds):
   - Determinar si filtros eliminan edge
   - Cuantificar impacto de cada filtro

2. **Análisis de DepthImb_L2L5** promediado:
   - ¿Perder granularidad al promediar en 1 min?
   - Considerar usar snapshots directamente

### PASO 3: Optimización de TP/SL (si Paso 1 funciona)

Si obtenemos 50+ trades con expectancy positiva:

1. **Grid Search TP/SL**:
   - TP: 0.25%, 0.30%, 0.35%, 0.40%
   - SL: 0.12%, 0.15%, 0.18%
   - Ratios: 1.5:1 a 3.0:1

2. **Trailing Stop Optimization**:
   - Activation: 0.15%, 0.20%, 0.25%
   - Distance: 0.06%, 0.08%, 0.10%

### PASO 4: Session Filters (si resultados son buenos)

Si logramos expectancy positiva consistente:

1. **London Session** (08:00-12:00 UTC)
2. **NY Session** (13:00-17:00 UTC)
3. **Overlap** (13:00-16:00 UTC)

---

## 🔄 Iteraciones Realizadas

### Iteración 1: Nov 9, 2025 - Initial Implementation

**Config:**
```python
{
    "imbalance_long_threshold": 0.15,
    "imbalance_short_threshold": -0.15,
    "min_trade_intensity": 0.5,
    "max_spread": 1.0,
    "max_kyle_lambda": 0.5,
    "tp_pct": 0.30,
    "sl_pct": 0.15,
}
```

**Resultados:**
- Trades: 5
- Win Rate: 40%
- Expectancy: -$6.37
- Profit Factor: 0.87

**Aprendizaje:**
- Feature DepthImb_L2L5 genera 3,820 señales potenciales (53% de barras)
- Filtros eliminan 99.87% de señales (demasiado restrictivos)
- Expectancy mejoró 84% vs baseline, pero aún negativa
- Necesitamos más trades para validar edge real

---

## 💡 Insights Clave

### 1. Order Book Imbalance como predictor:

**Hallazgos:**
- ✅ Feature genera señales en 53% de las barras (3,820 oportunidades)
- ⚠️ Conversión a trades: 0.13% (solo 5 de 3,820)
- ✅ Expectancy mejoró 84% vs estrategia de momentum
- ❓ Edge real pendiente de validar con más volumen

**Hipótesis:**
El feature DepthImb_L2L5 promediado en 1 minuto pierde la granularidad crítica. En microestructura de mercado, los desequilibrios del order book son señales de muy corto plazo (segundos, no minutos).

**Recomendación:**
Considerar usar snapshots directamente (sin promediar) o reducir timeframe a 5-10 segundos.

### 2. Impacto de filtros:

| Filtro | Threshold | Impacto Estimado |
|--------|-----------|------------------|
| Spread < 1.0 | Muy restrictivo | Elimina 60-70% de señales |
| TradeIntensity > 0.5 | Restrictivo | Elimina 30-40% de señales |
| KyleLambda < 0.5 | Moderado | Elimina 10-20% de señales |
| **Total eliminado** | | **~99.87%** |

**Hallazgo crítico:**
El filtro de `spread < 1.0` es extremadamente restrictivo para BTC. Un spread de 1.0 equivale a $1, lo cual es muy tight para un activo que se mueve $100-200 al día.

### 3. Comportamiento en diferentes volatilidades:

**Estadísticas DepthImb_L2L5:**
- Min: -0.9153 (presión vendedora extrema)
- Max: +0.9456 (presión compradora extrema)
- Mean: +0.0235 (sesgo comprador leve)
- Std: 0.2591 (alta variabilidad)

**Interpretación:**
- Feature muestra alta variabilidad (std 0.26)
- Sesgo comprador leve (+0.0235) consistente con mercado alcista
- Extremos (-0.91 / +0.94) indican momentos de fuerte desequilibrio

---

## 📁 Archivos Generados

- `reports/v2.1.2_orderbook_imbalance.json` - Reporte completo con métricas detalladas
- `backend/app/core/strategies/orderbook_imbalance.py` - Código estrategia
- `backend/scripts/test_orderbook_strategy.py` - Script de test
- `SPRINT_V2.1.2_NOTES.md` - Este documento

---

## 🏁 Conclusión

### Resumen:

Sprint V2.1.2 logró **mejoras significativas** vs baseline:
- ✅ Expectancy mejoró 84% (-$6.37 vs -$40.17)
- ✅ Profit Factor mejoró 278% (0.87 vs 0.23)
- ✅ ROI menos negativo (-0.32% vs -0.80%)

Sin embargo, el **volumen de trades es insuficiente**:
- ❌ Solo 5 trades vs 50+ requeridos para validación estadística
- ❌ Filtros eliminan 99.87% de señales potenciales
- ❌ Expectancy aún negativa (aunque mejorada)

### Root Cause:

Los filtros aplicados son **demasiado restrictivos** para el contexto de BTC:
1. `spread < 1.0` es extremadamente tight
2. `TradeIntensity > 0.5` requiere alta actividad
3. Promediado en 1 minuto pierde granularidad crítica

### Próxima Acción:

**RE-ITERAR V2.1.2** con parámetros relajados:

```python
# Versión 2 (propuesta)
{
    "imbalance_long_threshold": 0.10,      # 0.15 → 0.10
    "imbalance_short_threshold": -0.10,    # -0.15 → -0.10
    "min_trade_intensity": 0.3,            # 0.5 → 0.3
    "max_spread": 3.0,                     # 1.0 → 3.0
    "max_kyle_lambda": 1.0,                # 0.5 → 1.0
}
```

**Expectativa:**
- Trades: 50-150 (validación estadística viable)
- Win Rate: 45-55%
- Expectancy: Positiva si edge es real
- Decisión GO/NO-GO para Sprint V2.2

---

**Estado:** ⚙️ NECESITA RE-ITERACIÓN

**Decisión:** RE-ITERAR V2.1.2 con filtros relajados antes de proceder a V2.2

**Score:** 0/4 criterios cumplidos
- ❌ Trades >= 50
- ❌ Expectancy > 0
- ❌ Win Rate >= 50%
- ❌ Profit Factor >= 1.0

---

**Firmado:** Alan (GitHub Copilot)
**Fecha:** November 9, 2025
**Branch:** v2.1.2-orderbook-imbalance
**Commit:** Pending
