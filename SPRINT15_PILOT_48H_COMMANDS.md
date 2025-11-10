# Sprint 15 - PILOTO 48H: Comandos de Ejecución

**Fecha Inicio:** 30 de octubre, 2025  
**Duración:** 48 horas  
**Objetivo:** Validar calidad de datos reales vs MOCK

---

## ✅ PASO 1: Preparación del Entorno

```bash
# Navegar al proyecto
cd "/Users/merari/Desktop/bot de scalping"

# Verificar branch correcto
git branch --show-current
# Debe mostrar: sprint15_data_integrity_validation

# Activar virtualenv
source .venv/bin/activate

# Instalar dependencias
pip install ccxt aiohttp pandas pyarrow fastparquet tqdm scipy matplotlib seaborn
```

---

## ✅ PASO 2: Crear Estructura de Directorios

```bash
# Crear directorios para piloto
mkdir -p data/real_binance_pilot/{BTCUSDT,ETHUSDT,BNBUSDT}/{orderbook,aggtrades,funding}
mkdir -p data/checkpoints
mkdir -p logs
mkdir -p reports/validation
mkdir -p plots
```

---

## ✅ PASO 3: Iniciar Colector de Datos Reales (PILOTO 48H)

### Opción A: Ejecución Directa (Recomendado para piloto)

```bash
cd "/Users/merari/Desktop/bot de scalping"
source .venv/bin/activate

python backend/scripts/real_binance_collector.py \
  --symbols BTCUSDT ETHUSDT BNBUSDT \
  --depth 5 \
  --freq 1s \
  --duration 48h \
  --out data/real_binance_pilot

# El colector se detendrá automáticamente después de 48 horas
# Para detener antes: Ctrl+C
```

### Opción B: Con tmux (permite desconectar terminal)

```bash
# Crear sesión tmux
tmux new -s pilot_48h

# Dentro de tmux:
cd "/Users/merari/Desktop/bot de scalping"
source .venv/bin/activate

python backend/scripts/real_binance_collector.py \
  --symbols BTCUSDT ETHUSDT BNBUSDT \
  --depth 5 \
  --freq 1s \
  --duration 48h \
  --out data/real_binance_pilot

# Desconectar: Ctrl+B, luego D
# Reconectar: tmux attach -t pilot_48h
```

---

## ✅ PASO 4: Monitoreo Durante el Piloto

### Monitoreo Cada 2-4 Horas

```bash
cd "/Users/merari/Desktop/bot de scalping"
source .venv/bin/activate

# Ejecutar monitor
python backend/scripts/monitor_pilot.py --path data/real_binance_pilot
```

**Salida Esperada:**
```
==================================================================
BINANCE COLLECTOR PILOT MONITOR - 2025-10-30 14:23:15
==================================================================

📊 BTCUSDT
----------------------------------------------------------------------
  Orderbook:
    Snapshots: 28,634
    First: 2025-10-30 06:00:01.234567+00:00
    Last:  2025-10-30 14:23:14.567890+00:00
    Duration: 8.39 hours
    Coverage: 99.85% ✅
    Gaps >10s: 0 ✅
    Crossed Markets: 0 (0.0000%) ✅
  AggTrades: 145,678 trades
  Funding: 1 updates

[... similar para ETHUSDT, BNBUSDT ...]

PILOT CRITERIA
==================================================================
Target Coverage: >99%
Target Gaps: <5 total
Target Crossed: <0.1%
Target Duration: 24-48 hours

✅ = PASS | ⚠️ = WARNING | ❌ = FAIL
==================================================================
```

### Ver Logs en Tiempo Real

```bash
# Ver últimas 50 líneas
tail -n 50 logs/collector.log

# Seguir logs en tiempo real
tail -f logs/collector.log

# Buscar errores
grep -i "error\|failed" logs/collector.log | tail -20
```

---

## ✅ PASO 5: Post-Piloto (Después de 48h)

### Verificar Finalización

```bash
# Revisar si collector terminó
ps aux | grep real_binance_collector

# Si aún corre, esperar o detener con Ctrl+C
```

### Generar Reporte Final del Piloto

```bash
cd "/Users/merari/Desktop/bot de scalping"
source .venv/bin/activate

# Monitor final
python backend/scripts/monitor_pilot.py --path data/real_binance_pilot

# Revisar estadísticas JSON
cat data/real_binance_pilot/collection_stats.json | python -m json.tool
```

---

## ✅ PASO 6: Validación MOCK vs REAL

**IMPORTANTE:** Solo ejecutar si tienes datos MOCK para comparar.

```bash
cd "/Users/merari/Desktop/bot de scalping"
source .venv/bin/activate

python backend/scripts/validate_real_vs_mock.py \
  --symbols BTCUSDT ETHUSDT BNBUSDT \
  --out reports/validation

# Outputs:
# - reports/validation/*.png (visualizations)
# - reports/validation/leakage_scan.csv
# - reports/SPRINT15_DATA_VALIDATION_REPORT.md
```

---

## ✅ PASO 7: Decisión Go/No-Go

### Criterios de Aceptación

Revisar archivo: `data/real_binance_pilot/collection_stats.json`

```bash
cd "/Users/merari/Desktop/bot de scalping"

python -c "
import json

with open('data/real_binance_pilot/collection_stats.json', 'r') as f:
    stats = json.load(f)

print('\n' + '='*60)
print('PILOT DECISION CRITERIA')
print('='*60)

for symbol, s in stats['symbols'].items():
    coverage = s.get('coverage_pct', 0)
    gaps = s.get('gaps_over_10s', 0)
    crossed = s.get('crossed_markets', 0)
    
    # Decision logic
    passed = coverage > 99 and gaps < 5 and crossed < 10
    
    print(f'\n{symbol}:')
    print(f'  Coverage: {coverage:.2f}% (target: >99%)')
    print(f'  Gaps >10s: {gaps} (target: <5)')
    print(f'  Crossed: {crossed} (target: <10)')
    print(f'  Decision: {\"✅ GO\" if passed else \"❌ NO-GO\"}')

print('\n' + '='*60)
"
```

### IF ✅ GO (Coverage >99%, Gaps <5, Crossed <10)

```bash
# Commit piloto exitoso
git add -A
git commit -m "Sprint 15: Pilot 48h SUCCESS - Coverage >99%, ready for 90d collection

Results:
- BTCUSDT: Coverage XX.XX%, Gaps X, Crossed X
- ETHUSDT: Coverage XX.XX%, Gaps X, Crossed X
- BNBUSDT: Coverage XX.XX%, Gaps X, Crossed X

Decision: GO for 90-day full collection"

# Iniciar colección completa 90 días
python backend/scripts/real_binance_collector.py \
  --symbols BTCUSDT ETHUSDT BNBUSDT \
  --depth 5 \
  --freq 1s \
  --duration 90d \
  --out data/real_binance_full

# O con systemd para producción (ver SPRINT15_PILOT_INSTRUCTIONS.md)
```

### IF ❌ NO-GO (Coverage <99% o problemas)

```bash
# Generar logs de diagnóstico
grep -i "error\|failed\|exception" logs/collector.log > logs/pilot_errors.log
grep -i "rate limit" logs/collector.log > logs/pilot_rate_limits.log

# Commit resultados para análisis
git add -A
git commit -m "Sprint 15: Pilot 48h FAILED - Coverage <99%, investigating

Issues:
- Coverage: XX.XX%
- Gaps: XX
- Errors: XX

Action: Review logs and re-run pilot"

# Revisar errores
cat logs/pilot_errors.log
cat logs/pilot_rate_limits.log

# Ajustar parámetros si es necesario:
# - Aumentar freq de 1s a 2s si hay rate limits
# - Revisar conectividad si hay timeouts
# - Verificar espacio en disco

# Re-ejecutar piloto
rm -rf data/real_binance_pilot/*
python backend/scripts/real_binance_collector.py \
  --symbols BTCUSDT ETHUSDT BNBUSDT \
  --depth 5 \
  --freq 2s \
  --duration 48h \
  --out data/real_binance_pilot
```

---

## 📊 Resumen de Archivos Generados (Post-Piloto)

```
data/real_binance_pilot/
├── collection_stats.json          ← Estadísticas finales
├── BTCUSDT/
│   ├── orderbook/date=2025-10-30/*.parquet
│   ├── orderbook/date=2025-10-31/*.parquet
│   ├── orderbook/date=2025-11-01/*.parquet
│   ├── aggtrades/date=2025-10-30/*.parquet
│   ├── aggtrades/date=2025-10-31/*.parquet
│   ├── aggtrades/date=2025-11-01/*.parquet
│   └── funding/date=2025-10/*.parquet
├── ETHUSDT/
│   └── ... (same structure)
└── BNBUSDT/
    └── ... (same structure)

logs/
├── collector.log                  ← Logs completos
├── pilot_errors.log               ← Solo errores (si NO-GO)
└── pilot_rate_limits.log          ← Rate limits (si NO-GO)

reports/validation/                ← Si ejecutaste validate_real_vs_mock.py
├── vpin_histogram.png
├── roll_spread_qq.png
├── leakage_scan.csv
└── ...

reports/
└── SPRINT15_DATA_VALIDATION_REPORT.md
```

---

## 📧 Email Post-Piloto (Template)

### Si ✅ GO

```
Asunto: ✅ Sprint 15 Pilot 48h - SUCCESS

Hola equipo,

El piloto de 48 horas ha finalizado exitosamente:

Resultados:
- BTCUSDT: Coverage 99.XX%, Gaps X, Crossed X ✅
- ETHUSDT: Coverage 99.XX%, Gaps X, Crossed X ✅
- BNBUSDT: Coverage 99.XX%, Gaps X, Crossed X ✅

Total Snapshots: XXX,XXX
Total Trades: XX,XXX,XXX
Errors: X
Rate Limits: X

Decisión: ✅ GO para colección 90 días

Próximos pasos:
1. Iniciar colección completa (90d)
2. Configurar monitoreo semanal
3. Validación MOCK vs REAL en semana 14

Archivos: data/real_binance_pilot/collection_stats.json

Saludos,
Abinadab
```

### Si ❌ NO-GO

```
Asunto: ⚠️ Sprint 15 Pilot 48h - Issues Detected

Hola equipo,

El piloto de 48 horas ha detectado problemas:

Resultados:
- BTCUSDT: Coverage XX.XX%, Gaps XX ❌
- ETHUSDT: Coverage XX.XX%, Gaps XX ⚠️
- BNBUSDT: Coverage XX.XX%, Gaps XX ❌

Issues:
- Coverage < 99% (XX.XX% promedio)
- Gaps frecuentes >10s (total: XX)
- Rate limits: XX ocurrencias

Análisis:
[Detalles de logs/pilot_errors.log]

Acción:
1. Ajustar frecuencia (1s → 2s)
2. Re-ejecutar piloto 48h
3. Considerar fallback a Binance historical API

ETA re-ejecución: [fecha]

Saludos,
Abinadab
```

---

## 🔧 Troubleshooting Rápido

### Error: "ModuleNotFoundError: No module named 'aiohttp'"

```bash
source .venv/bin/activate
pip install aiohttp pandas pyarrow
```

### Error: "Rate limited" frecuente

```bash
# Reducir frecuencia a 2s
python backend/scripts/real_binance_collector.py \
  --symbols BTCUSDT ETHUSDT BNBUSDT \
  --freq 2s \
  --duration 48h \
  --out data/real_binance_pilot
```

### Error: "Disk full"

```bash
# Verificar espacio
df -h

# Estimar espacio necesario: ~5-10 GB para 48h
```

### Proceso no detiene después de 48h

```bash
# Verificar proceso
ps aux | grep real_binance_collector

# Detener manualmente si es necesario
kill -SIGINT <PID>
```

---

## ⏭️ NEXT STEPS POST-PILOT

### Si GO ✅

1. **Iniciar colección 90d:**
   ```bash
   python backend/scripts/real_binance_collector.py \
     --symbols BTCUSDT ETHUSDT BNBUSDT \
     --depth 5 \
     --freq 1s \
     --duration 90d \
     --out data/real_binance_full
   ```

2. **Configurar systemd** (ver SPRINT15_PILOT_INSTRUCTIONS.md)

3. **Monitoreo semanal** (Gabriel)

### Si NO-GO ❌

1. **Analizar logs:**
   - `logs/pilot_errors.log`
   - `logs/pilot_rate_limits.log`

2. **Ajustar parámetros:**
   - Frecuencia (1s → 2s)
   - Timeout (10s → 30s)
   - Retry logic

3. **Re-ejecutar piloto 48h**

---

**Fecha:** 30 de octubre, 2025  
**Branch:** sprint15_data_integrity_validation  
**Status:** ✅ READY FOR PILOT EXECUTION

**Comando inicial:**
```bash
cd "/Users/merari/Desktop/bot de scalping" && \
source .venv/bin/activate && \
python backend/scripts/real_binance_collector.py \
  --symbols BTCUSDT ETHUSDT BNBUSDT \
  --depth 5 --freq 1s --duration 48h \
  --out data/real_binance_pilot
```
