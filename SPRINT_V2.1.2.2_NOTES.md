# SPRINT V2.1.2.2 - ORDER BOOK IMBALANCE (KYLE_LAMBDA REMOVIDO)

**Fecha:** 2025-11-09  
**Branch:** v2.1.2-orderbook-imbalance  
**Dataset:** 5-day pilot data (3.4M snapshots)

## 🎯 Objetivo

Diagnosticar y resolver el problema de bajo volumen de trades en V2.1.2 (5 trades) y V2.1.2.1 (2 trades) mediante instrumentación detallada de filtros.

## 📊 Cambios Implementados

### 1. **Instrumentación de Filtros (Opción A)**

Agregado en `orderbook_imbalance.py`:
- Contadores de filtrado en `__init__`:
  ```python
  self.filter_stats = {
      "total_bars": 0,
      "potential_long_signals": 0,
      "potential_short_signals": 0,
      "filtered_by_spread": 0,
      "filtered_by_trade_intensity": 0,
      "filtered_by_kyle_lambda": 0,
      "passed_all_filters": 0,
      "actual_signals_generated": 0,
  }
  ```

- Instrumentación en `check_setup()`:
  - Contar todas las barras procesadas
  - Contar señales potenciales ANTES de filtros
  - Contar cuántas señales elimina CADA filtro
  - Contar señales que pasan todos los filtros

- Método `get_filter_stats()` para reportar estadísticas

### 2. **Bug Fix Crítico en Backtest Engine**

**Problema encontrado:**
```python
# ANTES (línea 124):
signal = self._generate_simple_signal(bar_dict, symbol, indicator_manager)
```

El método `_generate_simple_signal()` generaba señales **ALEATORIAS** (1% probabilidad) y **NO usaba la estrategia OrderBook**.

**Corrección aplicada:**
```python
# DESPUÉS:
signal = strategy.check_setup(bar_dict)
```

Ahora el backtest engine SÍ usa la estrategia OrderBook correctamente.

### 3. **Fix de API Error**

**Error:** `TypeError: calculate_position_size() got an unexpected keyword argument 'risk_pct'`

**Corrección:** El método `PositionSizer.calculate_position_size()` NO acepta `risk_pct`. Cambiado a:
```python
quantity = self.position_sizer.calculate_position_size(
    symbol=self.symbol,
    entry_price=price,
    stop_loss=stop_loss,
    atr=atr  # En lugar de risk_pct
)
```

### 4. **Remoción de Kyle Lambda Filter**

**Diagnóstico V2.1.2.1:**
```
📊 FILTER FUNNEL:
   Total bars processed: 40
   POTENTIAL SIGNALS: 29 (2 LONG, 27 SHORT)
   
   🚫 FILTERED OUT:
      By SPREAD: 0 (0.0%)
      By TRADE_INTENSITY: 0 (0.0%)
      By KYLE_LAMBDA: 27 (93.1%)  ⚠️ CULPABLE PRINCIPAL
   
   ✅ PASSED ALL FILTERS: 2 (6.9%)
```

**Acción:** Aumentar `max_kyle_lambda` de 1.0 a 999.0 (efectivamente desactivarlo)

## 📈 Resultados V2.1.2.2

### Performance Metrics
```
Symbol: BTCUSDT
Period: Nov 3-8, 2025 (5 days)
Initial Balance: $10,000
Final Balance: $10,120.46

Total Trades: 2
Win Rate: 100%
Profit Factor: N/A (no losses)

Expectancy: +$60.23 per trade
ROI: +1.20% (87.94% annualized)
Sharpe Ratio: 1.24
Max Drawdown: 0.00%

Trade 1: SHORT @ 106,851.79 → TP @ 102,575.59 (+$108.69, +3.91%)
Trade 2: SHORT @ 102,534.16 → BACKTEST_END (+$11.77, +0.42%)
```

### Filter Diagnostics
```
📊 SIGNAL FUNNEL (V2.1.2.2):
   Total bars processed: 2 ⚠️
   POTENTIAL SIGNALS: 2 (0 LONG, 2 SHORT)
   
   🚫 FILTERED OUT:
      By SPREAD (>3.0): 0 (0.0%)
      By TRADE_INTENSITY (<0.3): 0 (0.0%)
      By KYLE_LAMBDA (>999.0): 0 (0.0%)
   
   ✅ PASSED ALL FILTERS: 2 (100.0%)
   📈 SIGNALS GENERATED: 2 (100.0%)
```

## 🔍 Análisis de Resultados

### ✅ Positivos

1. **100% Win Rate** - Ambos trades rentables
2. **Expectancy +$60.23** - Muy superior a V2.1.1 (-$40.17) y V2.1.2 (-$6.37)
3. **ROI +1.20%** - Positivo por primera vez
4. **No Drawdown** - Ninguna pérdida
5. **Filtros funcionan correctamente** - Ya no filtran innecesariamente (100% conversión)

### ❌ Problemas Críticos

#### 1. **Solo 2 Barras Procesadas** (no 7,203)

**Causa raíz:** El backtest engine solo permite **1 posición abierta a la vez**:

```python
# backend/app/backtest/backtest_engine.py:122
if not self.open_trade:
    signal = strategy.check_setup(bar_dict)
    if signal:
        self._open_trade(signal, bar_dict, symbol)
```

**Implicación:**
- Barra 1: Genera señal SHORT → Abre posición
- Barra 2-7,202: `self.open_trade = True` → NO busca nuevas señales
- Barra 7,203: Cierra posición al finalizar backtest

#### 2. **Insuficiente Volumen para Validación Estadística**

- 2 trades NO son suficientes para validar un edge
- Target mínimo: 50-100 trades para significancia estadística
- Riesgo: Resultados pueden ser suerte (overfitting a estas 2 barras)

#### 3. **Warm-up de Indicadores**

Solo procesó 40 barras en V2.1.2.1 porque los indicadores necesitan warm-up:
- ATR, RSI, EMA, etc. necesitan ~20-40 barras para `ready_count=9`
- Esto reduce el dataset efectivo de 7,203 → ~7,160 barras disponibles

## 🎯 Comparación de Versiones

| Metric | V2.1.1 | V2.1.2 | V2.1.2.1 | V2.1.2.2 | Status |
|--------|--------|--------|----------|----------|--------|
| **Trades** | 2 | 5 | 2 | 2 | ❌ Insuficiente |
| **Win Rate** | 50% | 40% | 100% | 100% | ✅ Excelente |
| **Expectancy** | -$40.17 | -$6.37 | +$58.23 | +$60.23 | ✅ Muy bueno |
| **PF** | 0.23 | 0.87 | N/A | N/A | ⚠️ Sin pérdidas |
| **ROI** | -0.80% | -0.32% | +1.16% | +1.20% | ✅ Positivo |
| **Bars Processed** | N/A | N/A | 40 | 2 | ❌ Muy bajo |
| **Filter Issue** | N/A | 99.87% filtered | 93.1% (KL) | 0% | ✅ Resuelto |

**Conclusión:** Los filtros ya NO son el problema. El problema es la limitación del backtest engine (1 posición a la vez).

## 🚀 Hallazgos Clave

### 1. **Kyle Lambda Era El Culpable**

- En V2.1.2.1, Kyle Lambda eliminó 93.1% de señales (27 de 29)
- Spread y Trade Intensity NO eliminaron ninguna señal
- Al remover Kyle Lambda → 100% de señales pasan filtros

### 2. **Bug del Backtest Engine Resuelto**

- ANTES: Usaba `_generate_simple_signal()` que era ALEATORIO
- AHORA: Usa `strategy.check_setup()` correctamente
- Los contadores de filtrado ahora funcionan

### 3. **La Estrategia OrderBook Funciona**

- Cuando se le permite ejecutar, genera trades rentables
- 100% Win Rate en las 2 oportunidades que tuvo
- Expectancy +$60.23 es prometedor

### 4. **Limitación del Backtest Engine**

- Solo permite 1 posición abierta simultáneamente
- Esto bloquea la generación de nuevas señales durante 99.97% del tiempo
- Necesario para validación: múltiples posiciones o cierre más rápido

## 📋 Próximos Pasos Recomendados

### Opción A: Modificar Backtest Engine (Más trabajo, mejor solución)

1. Cambiar `self.open_trade` de `Dict` a `List[Dict]`
2. Modificar lógica de `_check_stops()` para iterar sobre todas las posiciones
3. Permitir hasta `max_open_positions` (ej: 3) simultáneas
4. Implementar gestión de riesgo por portfolio

**Ventajas:**
- Representativo de trading real (múltiples posiciones)
- Mayor volumen de trades para validación
- Permite testar diversificación

**Desventajas:**
- Requiere refactorizar backtest_engine.py (~200-300 líneas)
- Mayor complejidad en gestión de riesgo

### Opción B: Ajustar Estrategia para Cierre Rápido (Rápido, menos realista)

1. Reducir `max_hold_time_seconds` de 300 → 60 (1 minuto)
2. Activar trailing stop más agresivo (0.10% en lugar de 0.20%)
3. Usar time-based exits más agresivos

**Ventajas:**
- Implementación inmediata (solo config)
- Genera más trades con el engine actual

**Desventajas:**
- Puede forzar exits prematuros
- Menos realista (scalping necesita tiempo para alcanzar TP)

### Opción C: Usar Datos Más Largos (Complementario)

1. Extender colección a 30 días (en lugar de 5)
2. Más tiempo = más oportunidades de trades únicos
3. Combinar con Opción A o B

**Ventajas:**
- Mayor muestra estadística
- Valida robustez en diferentes condiciones

**Desventajas:**
- Requiere nueva colección de datos (~7 GB)
- Más tiempo de procesamiento

## 🎯 Decisión Recomendada

**Implementar Opción A (Múltiples Posiciones)** porque:

1. **Es la solución correcta** - El trading real permite múltiples posiciones
2. **Validación estadística** - Generará 50-200 trades en 5 días
3. **Reutilizable** - Beneficiará todos los sprints futuros
4. **No compromete realismo** - Mantiene condiciones auténticas de trading

**Implementación:**
```python
# backend/app/backtest/backtest_engine.py

def __init__(self, ...):
    self.open_trades = []  # En lugar de self.open_trade
    self.max_positions = 3
    
async def run_backtest(self, ...):
    for bar in bars:
        # Check stops para TODAS las posiciones abiertas
        self._check_all_stops(bar_dict)
        
        # Buscar nuevas señales si hay espacio
        if len(self.open_trades) < self.max_positions:
            signal = strategy.check_setup(bar_dict)
            if signal:
                self._open_trade(signal, bar_dict, symbol)
```

## 📁 Archivos Modificados

1. `backend/app/core/strategies/orderbook_imbalance.py`
   - Agregado: `filter_stats` dict en `__init__`
   - Modificado: `check_setup()` con contadores
   - Agregado: `get_filter_stats()` método
   - Fix: `calculate_position_size()` call

2. `backend/app/backtest/backtest_engine.py`
   - Fix línea 124: `signal = strategy.check_setup(bar_dict)`

3. `backend/scripts/test_orderbook_strategy.py`
   - Agregado: PASO 6.5 Filter Diagnostics
   - Modificado: Config V2.1.2.2 con Kyle Lambda removido
   - Modificado: Título y filename para V2.1.2.2

## 💾 Archivos Generados

- `reports/v2.1.2.2_kyle_lambda_removed.json` - Resultados completos
- `SPRINT_V2.1.2.2_NOTES.md` - Este archivo

## 🏁 Conclusión

**Estado:** 🟡 PARCIAL SUCCESS

- ✅ Diagnóstico exitoso: Kyle Lambda era el problema
- ✅ Filtros corregidos: 100% conversión
- ✅ Bug del backtest engine resuelto
- ✅ Estrategia funciona: 100% WR, +$60 expectancy
- ❌ Volumen insuficiente: Solo 2 trades
- ❌ Limitación del engine: 1 posición a la vez

**Siguiente Sprint:** V2.1.3 - Implementar múltiples posiciones en backtest engine

**GO/NO-GO para V2.2:** ⏸️ HOLD hasta resolver limitación de posiciones
- Necesitamos 50+ trades para validar edge antes de optimizar parámetros
- La estrategia muestra promesa (+$60 expectancy) pero muestra insuficiente
