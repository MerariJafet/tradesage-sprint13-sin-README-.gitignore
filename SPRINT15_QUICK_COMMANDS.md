# Sprint 15 - Quick Commands (Copy/Paste)

**Branch:** `sprint15_data_integrity_validation`  
**Commit:** `c815495`  
**Status:** ✅ READY FOR EXECUTION

---

## 🚀 PASO 1: Setup Environment (Una sola vez)

```bash
# Navegar al proyecto
cd "/Users/merari/Desktop/bot de scalping"

# Activar virtualenv
source venv/bin/activate

# Instalar dependencias
pip install aiohttp pyarrow pandas numpy scipy matplotlib seaborn

# Crear estructura de directorios
mkdir -p data/raw/binance/{BTCUSDT,ETHUSDT,BNBUSDT}/{orderbook,aggtrades,funding}
mkdir -p data/checkpoints
mkdir -p logs
mkdir -p reports/validation
```

---

## 🚀 PASO 2: Iniciar Piloto 24-48h (Opción TMUX - Recomendado)

```bash
# Crear sesión tmux
tmux new -s binance_collector

# Dentro de tmux, ejecutar colector:
cd "/Users/merari/Desktop/bot de scalping"
source venv/bin/activate
python backend/scripts/real_binance_collector.py --symbols BTCUSDT ETHUSDT BNBUSDT --out data/raw/binance

# IMPORTANTE: Presionar Ctrl+B, luego D para desconectar (proceso sigue corriendo)

# Para reconectar después:
tmux attach -t binance_collector

# Para detener (dentro de tmux):
# Presionar Ctrl+C (hace flush final de buffers)
```

---

## 📊 PASO 3: Monitoreo del Piloto (Ejecutar cada 1-2 horas)

### Opción A: Verificar datos recolectados

```bash
cd "/Users/merari/Desktop/bot de scalping"
source venv/bin/activate

python -c "
import pandas as pd
from pathlib import Path
import datetime

symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT']
base = Path('data/raw/binance')

print(f'\n{'='*60}')
print(f'BINANCE COLLECTOR STATUS - {datetime.datetime.now()}')
print(f'{'='*60}\n')

for symbol in symbols:
    print(f'Symbol: {symbol}')
    
    # Orderbook
    ob_files = list((base / symbol / 'orderbook').rglob('*.parquet'))
    if ob_files:
        df_ob = pd.concat([pd.read_parquet(f) for f in ob_files])
        print(f'  Orderbook: {len(df_ob):,} snapshots')
        print(f'    Latest: {df_ob[\"timestamp\"].max()}')
        
        # Coverage check
        duration = (df_ob['timestamp'].max() - df_ob['timestamp'].min()).total_seconds()
        expected = duration
        coverage = (len(df_ob) / expected * 100) if expected > 0 else 0
        status = '✅' if coverage > 99 else '⚠️'
        print(f'    Coverage: {coverage:.2f}% {status}')
    else:
        print(f'  Orderbook: ❌ NO DATA YET')
    
    # AggTrades
    trades_files = list((base / symbol / 'aggtrades').rglob('*.parquet'))
    if trades_files:
        df_trades = pd.concat([pd.read_parquet(f) for f in trades_files])
        print(f'  AggTrades: {len(df_trades):,} trades')
    else:
        print(f'  AggTrades: ❌ NO DATA YET')
    
    # Funding
    funding_files = list((base / symbol / 'funding').rglob('*.parquet'))
    if funding_files:
        df_funding = pd.concat([pd.read_parquet(f) for f in funding_files])
        print(f'  Funding: {len(df_funding)} updates')
    else:
        print(f'  Funding: ⚠️ NO DATA (normal si < 8 horas)')
    
    print()

print('Target 24h: ~86,400 snapshots per symbol')
print('Target Coverage: >99%')
print()
"
```

### Opción B: Ver logs en tiempo real

```bash
# Ver últimas 50 líneas
tail -n 50 logs/collector.log

# Ver en tiempo real (Ctrl+C para salir)
tail -f logs/collector.log

# Buscar errores
grep -i "error\|failed\|exception" logs/collector.log | tail -20
```

### Opción C: Verificar proceso corriendo

```bash
# Ver si está corriendo
ps aux | grep real_binance_collector

# Ver sesiones tmux
tmux ls
```

---

## 📈 PASO 4: Validación Post-Piloto (Después de 24-48h)

### Generar reporte de calidad

```bash
cd "/Users/merari/Desktop/bot de scalping"
source venv/bin/activate

python -c "
import pandas as pd
from pathlib import Path
import json

base = Path('data/raw/binance')
symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT']

report = {
    'pilot_duration_hours': 24,
    'timestamp': pd.Timestamp.now().isoformat(),
    'symbols': {}
}

for symbol in symbols:
    # Orderbook stats
    ob_files = list((base / symbol / 'orderbook').rglob('*.parquet'))
    if ob_files:
        df_ob = pd.concat([pd.read_parquet(f) for f in ob_files])
        duration = (df_ob['timestamp'].max() - df_ob['timestamp'].min()).total_seconds() / 3600
        coverage = len(df_ob) / (duration * 3600) if duration > 0 else 0
        
        # Check for crossed market
        df_ob['spread'] = df_ob['ask_px_1'] - df_ob['bid_px_1']
        crossed = (df_ob['spread'] <= 0).sum()
        
        report['symbols'][symbol] = {
            'orderbook': {
                'total_snapshots': len(df_ob),
                'duration_hours': round(duration, 2),
                'coverage_pct': round(coverage * 100, 2),
                'first_timestamp': str(df_ob['timestamp'].min()),
                'last_timestamp': str(df_ob['timestamp'].max()),
                'crossed_market_count': int(crossed),
                'crossed_market_pct': round(crossed / len(df_ob) * 100, 4)
            }
        }
        
        # AggTrades stats
        trades_files = list((base / symbol / 'aggtrades').rglob('*.parquet'))
        if trades_files:
            df_trades = pd.concat([pd.read_parquet(f) for f in trades_files])
            report['symbols'][symbol]['aggtrades'] = {
                'total_trades': len(df_trades),
                'first_timestamp': str(df_trades['timestamp'].min()),
                'last_timestamp': str(df_trades['timestamp'].max())
            }
        
        # Funding stats
        funding_files = list((base / symbol / 'funding').rglob('*.parquet'))
        if funding_files:
            df_funding = pd.concat([pd.read_parquet(f) for f in funding_files])
            report['symbols'][symbol]['funding'] = {
                'total_updates': len(df_funding),
                'first_timestamp': str(df_funding['timestamp'].min()),
                'last_timestamp': str(df_funding['timestamp'].max())
            }

# Save report
Path('reports').mkdir(exist_ok=True)
with open('reports/pilot_quality_report.json', 'w') as f:
    json.dump(report, f, indent=2)

print('='*60)
print('PILOT QUALITY REPORT')
print('='*60)
print(json.dumps(report, indent=2))
print()
print('✅ Saved to: reports/pilot_quality_report.json')
print()

# Decision
print('='*60)
print('DECISION CRITERIA')
print('='*60)
for symbol, data in report['symbols'].items():
    coverage = data['orderbook']['coverage_pct']
    crossed = data['orderbook']['crossed_market_pct']
    
    decision = '✅ GO' if coverage > 99 and crossed < 0.1 else '❌ NO-GO'
    print(f'{symbol}: Coverage {coverage:.2f}%, Crossed {crossed:.4f}% → {decision}')
print()
"
```

### Decisión Go/No-Go

```bash
# Si Coverage > 99% y Crossed < 0.1% → ✅ GO
# Continuar a 90 días con systemd

# Si Coverage < 99% o problemas → ❌ NO-GO
# Investigar y re-ejecutar piloto
```

---

## 🔧 PASO 5: Configurar Systemd para 90 días (Solo si piloto exitoso)

### Crear servicio systemd

```bash
# Crear archivo de servicio (REQUIERE SUDO)
sudo tee /etc/systemd/system/binance-collector.service > /dev/null <<EOF
[Unit]
Description=Binance Futures Real Data Collector
After=network.target

[Service]
Type=simple
User=$(whoami)
WorkingDirectory=$(pwd)
Environment="PATH=$(pwd)/venv/bin"
ExecStart=$(pwd)/venv/bin/python backend/scripts/real_binance_collector.py --symbols BTCUSDT ETHUSDT BNBUSDT --out data/raw/binance
Restart=always
RestartSec=10
StandardOutput=append:$(pwd)/logs/collector.log
StandardError=append:$(pwd)/logs/collector.log

[Install]
WantedBy=multi-user.target
EOF

# Activar servicio
sudo systemctl daemon-reload
sudo systemctl enable binance-collector
sudo systemctl start binance-collector

# Verificar estado
sudo systemctl status binance-collector

# Ver logs en tiempo real
sudo journalctl -u binance-collector -f
```

### Comandos útiles systemd

```bash
# Detener servicio
sudo systemctl stop binance-collector

# Reiniciar servicio
sudo systemctl restart binance-collector

# Ver estado
sudo systemctl status binance-collector

# Ver últimas 100 líneas de log
sudo journalctl -u binance-collector -n 100

# Ver logs desde hace 1 hora
sudo journalctl -u binance-collector --since "1 hour ago"
```

---

## 🛠️ Troubleshooting Rápido

### Error: "ModuleNotFoundError: No module named 'aiohttp'"

```bash
source venv/bin/activate
pip install aiohttp pyarrow pandas numpy scipy matplotlib seaborn
```

### Error: "Rate limited" o "429" en logs

```bash
# Normal si hay picos, el script reintenta automáticamente
# Si es persistente, reduce frecuencia:

# Editar backend/scripts/real_binance_collector.py
# Línea ~XXX: await asyncio.sleep(1.0) → await asyncio.sleep(2.0)
```

### Error: Proceso muerto, tmux no responde

```bash
# Ver procesos
ps aux | grep real_binance_collector

# Si no hay proceso, reiniciar:
tmux kill-session -t binance_collector
tmux new -s binance_collector
python backend/scripts/real_binance_collector.py --symbols BTCUSDT ETHUSDT BNBUSDT
```

### Error: Disco lleno

```bash
# Verificar espacio
df -h

# Limpiar archivos antiguos (solo piloto)
rm -rf data/raw/binance/*/*/date=2025-10-29

# Para producción: considerar comprimir con gzip (más ratio)
```

### Error: SQLite database locked

```bash
# Ver procesos duplicados
ps aux | grep real_binance_collector

# Matar duplicados (usar PID correcto)
kill <PID>

# Si persiste, reiniciar checkpoint DB
rm data/checkpoints/collector_state.db
```

---

## 📊 Después de 90 días de colección

### PASO 6: Build Dataset REAL (Semana 14)

```bash
cd "/Users/merari/Desktop/bot de scalping"
source venv/bin/activate

# PENDIENTE: Crear build_dataset_v3_real.py
# (Por ahora, usar build_dataset_v3_adaptive.py modificado para leer de data/raw/binance)

python backend/scripts/build_dataset_v3_real.py \
  --symbols BTCUSDT ETHUSDT BNBUSDT \
  --horizon 60 \
  --atr-thresholds 1.5 2.0 2.5

# Output esperado:
# data/datasets_real/BTCUSDT_real_adaptive.parquet
# data/datasets_real/ETHUSDT_real_adaptive.parquet
# data/datasets_real/BNBUSDT_real_adaptive.parquet
```

### PASO 7: Validate MOCK vs REAL (Semana 14)

```bash
cd "/Users/merari/Desktop/bot de scalping"
source venv/bin/activate

python backend/scripts/validate_real_vs_mock.py \
  --symbols BTCUSDT ETHUSDT BNBUSDT \
  --out reports/validation

# Output esperado:
# reports/validation/*.png (15 visualizations)
# reports/validation/leakage_scan.csv
# reports/SPRINT15_DATA_VALIDATION_REPORT.md

# Revisar reporte
open reports/SPRINT15_DATA_VALIDATION_REPORT.md
```

### PASO 8: Re-train on REAL data (Semana 15)

```bash
cd "/Users/merari/Desktop/bot de scalping"
source venv/bin/activate

# Train (4 trials sanity check)
python backend/scripts/train_ensemble_v3.py \
  --symbols BTCUSDT ETHUSDT \
  --trials 4

# Evaluate
python backend/scripts/eval_walk_forward_v3.py \
  --symbols BTCUSDT ETHUSDT \
  --latency 1bar \
  --slippage 3bps

# Revisar resultados
cat qa_metrics_wf_v3_real.json
```

### PASO 9: DECISION GATE

```bash
# Abrir qa_metrics_wf_v3_real.json y revisar:

# SI PF >= 0.8 y WR >= 35%:
echo "✅ SUCCESS - Data quality was the issue"
echo "Action: Scale to full optimization (30 trials)"

# SI 0.5 <= PF < 0.8:
echo "🟡 MARGINAL - Some improvement"
echo "Action: Feature selection, separate LONG/SHORT models"

# SI PF < 0.5:
echo "❌ FAILURE - No ML edge exists"
echo "Action: PIVOT TO FUNDAMENTALS or STOP DEVELOPMENT"
```

---

## 📧 Email Templates

### Piloto Exitoso (Post 24-48h)

```
Asunto: ✅ Sprint 15 Piloto Exitoso - Colector de Datos Reales

Hola equipo,

El piloto de 24-48h ha finalizado exitosamente:

Resultados:
- Coverage: 99.X% (target: >99%) ✅
- Uptime: 99.X% (target: >99.9%) ✅
- Orderbook snapshots: XXX,XXX (esperado: ~86,400/día)
- Crossed markets: 0.0X% (target: <0.1%) ✅
- Storage: X.X GB

Próximos pasos:
1. ✅ Aprobar colección continua (90 días)
2. ⏳ Configurar systemd service
3. ⏳ Monitoreo semanal automático

Adjunto: reports/pilot_quality_report.json

Saludos,
Abinadab
```

### Piloto Fallido (Post 24-48h)

```
Asunto: ⚠️ Sprint 15 Piloto - Issues Detectados

Hola equipo,

El piloto de 24-48h ha detectado los siguientes issues:

Problemas:
- Coverage: XX% (target: >99%) ❌
- Gaps frecuentes: XX ocurrencias >10s
- [Otros problemas específicos]

Acción:
1. Investigar logs: [detalles]
2. Ajustar parámetros: [cambios]
3. Re-ejecutar piloto 24h

ETA re-ejecución: [fecha]

Saludos,
Abinadab
```

---

## 🎯 Checklist Final

### Pre-Piloto
- [ ] Virtualenv activado
- [ ] Dependencias instaladas (aiohttp, pyarrow, etc.)
- [ ] Directorios creados (data/raw/binance, logs, etc.)
- [ ] Espacio en disco >30 GB libre

### Durante Piloto (24-48h)
- [ ] Colector corriendo en tmux/systemd
- [ ] Monitoreo cada 6h (coverage, gaps)
- [ ] Logs revisados para errores
- [ ] No rate limits persistentes

### Post-Piloto
- [ ] Reporte de calidad generado
- [ ] Coverage >99% verificado
- [ ] Crossed markets <0.1% verificado
- [ ] Decisión Go/No-Go documentada
- [ ] Email a stakeholders enviado

### Colección 90 días (Si GO)
- [ ] Systemd service configurado
- [ ] Monitoreo semanal activo
- [ ] Backups configurados
- [ ] Alertas funcionando

### Post-Colección (Semana 14-15)
- [ ] Dataset REAL construido
- [ ] Validación MOCK vs REAL ejecutada
- [ ] Reporte validación revisado
- [ ] Re-training completado
- [ ] Decision Gate ejecutado

---

**LISTO PARA EJECUTAR**

**Comando inicial:**
```bash
cd "/Users/merari/Desktop/bot de scalping"
source venv/bin/activate
tmux new -s binance_collector
python backend/scripts/real_binance_collector.py --symbols BTCUSDT ETHUSDT BNBUSDT --out data/raw/binance
```

**Presionar:** Ctrl+B, luego D para desconectar

**Verificar después:** `tmux attach -t binance_collector`

---

**Fecha:** 30 de octubre, 2025  
**Branch:** sprint15_data_integrity_validation  
**Commit:** c815495  
**Status:** ✅ READY
