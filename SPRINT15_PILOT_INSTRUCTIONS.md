# Sprint 15 - Instrucciones de Ejecución (Piloto 24-48h)

**Fecha:** 30 de octubre, 2025  
**Responsable:** Abinadab (Core Dev)  
**Supervisión:** Gabriel (Motor de Ejecución)  
**QA:** Manuel

---

## ✅ PASO 1: Verificar Ambiente

```bash
# Activar virtualenv
cd "/Users/merari/Desktop/bot de scalping"
source venv/bin/activate

# Verificar branch
git branch --show-current
# Debe mostrar: sprint15_data_integrity_validation

# Verificar dependencias
pip install aiohttp pyarrow pandas numpy scipy matplotlib seaborn

# Crear directorios necesarios
mkdir -p data/raw/binance/{BTCUSDT,ETHUSDT,BNBUSDT}/{orderbook,aggtrades,funding}
mkdir -p data/checkpoints
mkdir -p logs
mkdir -p reports/validation
```

---

## ✅ PASO 2: Iniciar Colector de Datos (Piloto 24-48h)

### Opción A: Con tmux (recomendado)

```bash
# Crear sesión tmux
tmux new -s binance_collector

# Dentro de tmux, ejecutar:
cd "/Users/merari/Desktop/bot de scalping"
source venv/bin/activate
python backend/scripts/real_binance_collector.py --symbols BTCUSDT ETHUSDT BNBUSDT --out data/raw/binance

# Desconectar tmux (mantiene proceso corriendo):
# Presionar: Ctrl+B, luego D

# Reconectar después:
tmux attach -t binance_collector
```

### Opción B: Con nohup (alternativa)

```bash
nohup python backend/scripts/real_binance_collector.py \
  --symbols BTCUSDT ETHUSDT BNBUSDT \
  --out data/raw/binance \
  > logs/collector_nohup.log 2>&1 &

# Ver proceso
ps aux | grep real_binance_collector

# Ver logs en tiempo real
tail -f logs/collector.log
```

### Opción C: Con systemd (producción)

Crear archivo: `/etc/systemd/system/binance-collector.service`

```ini
[Unit]
Description=Binance Futures Real Data Collector
After=network.target

[Service]
Type=simple
User=merari
WorkingDirectory=/Users/merari/Desktop/bot de scalping
Environment="PATH=/Users/merari/Desktop/bot de scalping/venv/bin"
ExecStart=/Users/merari/Desktop/bot de scalping/venv/bin/python backend/scripts/real_binance_collector.py --symbols BTCUSDT ETHUSDT BNBUSDT --out data/raw/binance
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Activar servicio
sudo systemctl daemon-reload
sudo systemctl enable binance-collector
sudo systemctl start binance-collector

# Ver estado
sudo systemctl status binance-collector

# Ver logs
sudo journalctl -u binance-collector -f
```

---

## ✅ PASO 3: Monitoreo del Piloto (24-48h)

### Verificar Datos Recolectados

```bash
# Cada 1 hora, ejecutar:
python -c "
import pandas as pd
from pathlib import Path
import datetime

symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT']
base = Path('data/raw/binance')

print(f'\n{'='*60}')
print(f'BINANCE COLLECTOR MONITORING - {datetime.datetime.now()}')
print(f'{'='*60}\n')

for symbol in symbols:
    print(f'Symbol: {symbol}')
    
    # Orderbook
    ob_files = list((base / symbol / 'orderbook').rglob('*.parquet'))
    if ob_files:
        df_ob = pd.concat([pd.read_parquet(f) for f in ob_files[-3:]])
        print(f'  Orderbook: {len(df_ob)} snapshots, latest: {df_ob[\"timestamp\"].max()}')
        
        # Check coverage (should be ~1 Hz)
        duration = (df_ob['timestamp'].max() - df_ob['timestamp'].min()).total_seconds()
        expected = duration
        coverage = len(df_ob) / expected if expected > 0 else 0
        print(f'    Coverage: {coverage*100:.2f}% (target: >99.9%)')
    else:
        print(f'  Orderbook: ❌ NO DATA')
    
    # AggTrades
    trades_files = list((base / symbol / 'aggtrades').rglob('*.parquet'))
    if trades_files:
        df_trades = pd.concat([pd.read_parquet(f) for f in trades_files[-3:]])
        print(f'  AggTrades: {len(df_trades)} trades, latest: {df_trades[\"timestamp\"].max()}')
    else:
        print(f'  AggTrades: ❌ NO DATA')
    
    # Funding
    funding_files = list((base / symbol / 'funding').rglob('*.parquet'))
    if funding_files:
        df_funding = pd.concat([pd.read_parquet(f) for f in funding_files])
        print(f'  Funding: {len(df_funding)} updates, latest: {df_funding[\"timestamp\"].max()}')
    else:
        print(f'  Funding: ⚠️  NO DATA (normal if < 8 hours)')
    
    print()
"
```

### Verificar Logs

```bash
# Ver últimas 50 líneas
tail -n 50 logs/collector.log

# Buscar errores
grep -i "error\|failed\|exception" logs/collector.log | tail -20

# Buscar rate limits
grep -i "rate limit" logs/collector.log | tail -10
```

### Criterios de Aceptación (24-48h)

| Métrica | Target | Comando Verificación |
|---------|--------|---------------------|
| **Uptime** | >99.9% | `grep "Flushed" logs/collector.log \| wc -l` (debe ser ~288 en 24h) |
| **Orderbook coverage** | >99% | Script monitoreo arriba |
| **Gaps max** | <10s consecutivos | Revisar timestamps |
| **Funding updates** | 3-6 updates (cada 8h) | Contar registros en funding/ |
| **AggTrades continuity** | Sin saltos de aggTradeId | Revisar checkpoint DB |
| **Storage** | ~2-5 GB/día | `du -sh data/raw/binance` |

---

## ✅ PASO 4: Detener Colector (Post-Piloto)

### Si usaste tmux:

```bash
# Reconectar
tmux attach -t binance_collector

# Presionar Ctrl+C para detener gracefully
# El script hará flush final de buffers

# Salir de tmux
exit
```

### Si usaste nohup:

```bash
# Encontrar PID
ps aux | grep real_binance_collector

# Matar proceso (gracefully)
kill -SIGINT <PID>

# Verificar que terminó
ps aux | grep real_binance_collector
```

### Si usaste systemd:

```bash
# Detener servicio
sudo systemctl stop binance-collector

# Ver logs finales
sudo journalctl -u binance-collector --since "5 minutes ago"
```

---

## ✅ PASO 5: Validación Post-Piloto

```bash
# Generar reporte de calidad
python -c "
import pandas as pd
from pathlib import Path
import json

base = Path('data/raw/binance')
symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT']

report = {
    'pilot_duration_hours': 24,
    'symbols': {}
}

for symbol in symbols:
    # Orderbook stats
    ob_files = list((base / symbol / 'orderbook').rglob('*.parquet'))
    if ob_files:
        df_ob = pd.concat([pd.read_parquet(f) for f in ob_files])
        duration = (df_ob['timestamp'].max() - df_ob['timestamp'].min()).total_seconds() / 3600
        coverage = len(df_ob) / (duration * 3600) if duration > 0 else 0
        
        report['symbols'][symbol] = {
            'orderbook': {
                'total_snapshots': len(df_ob),
                'duration_hours': duration,
                'coverage_pct': coverage * 100,
                'first_timestamp': str(df_ob['timestamp'].min()),
                'last_timestamp': str(df_ob['timestamp'].max())
            }
        }
        
        # Check for crossed market
        df_ob['spread'] = df_ob['ask_px_1'] - df_ob['bid_px_1']
        crossed = (df_ob['spread'] <= 0).sum()
        report['symbols'][symbol]['orderbook']['crossed_market_count'] = int(crossed)
        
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

print('Pilot Quality Report:')
print(json.dumps(report, indent=2))
print(f'\nSaved to: reports/pilot_quality_report.json')
"
```

---

## ✅ PASO 6: Decisión Go/No-Go

### ✅ GO (Continuar a 90 días):

**Criterios:**
- Coverage > 99%
- No crossed markets (< 0.1%)
- Funding updates cada 8h exacto
- AggTrades sin saltos de ID

**Acción:**
```bash
# Reiniciar colector para 90 días
sudo systemctl start binance-collector

# Programar revisión semanal
echo "0 12 * * 1 cd /Users/merari/Desktop/bot\ de\ scalping && python backend/scripts/monitor_collector.py" | crontab -
```

### ❌ NO-GO (Investigar problemas):

**Criterios:**
- Coverage < 95%
- Gaps frecuentes > 10s
- Funding desincronizado

**Acción:**
1. Revisar logs: `grep ERROR logs/collector.log`
2. Verificar rate limits: `grep "429" logs/collector.log`
3. Revisar conectividad: `ping fapi.binance.com`
4. Ajustar parámetros (buffer_size, retry logic)
5. Re-ejecutar piloto

---

## 📧 Email a Stakeholders (Post-Piloto Exitoso)

**Para:** Alejandra, Merari, Gabriel, Manuel  
**Asunto:** ✅ Sprint 15 Piloto Exitoso - Colector de Datos Reales

---

Hola equipo,

El **piloto de 24-48h del colector de datos reales** ha finalizado exitosamente:

**Resultados:**
- ✅ Coverage: 99.X% (>99% target)
- ✅ Uptime: XX.X% (>99.9% target)
- ✅ Orderbook snapshots: XXX,XXX (esperado: ~86,400/día)
- ✅ AggTrades: XXX,XXX trades
- ✅ Funding updates: X (esperado: 3-6 cada 8h)
- ✅ Sin crossed markets, sin gaps >10s

**Próximos pasos:**
1. ✅ Aprobar colección continua (90 días)
2. ⏳ Semanas 1-13: Recolección automática + monitoreo semanal
3. ⏳ Semana 14: Validación estadística (KS-tests, leakage scan)
4. ⏳ Semana 15: Re-entrenamiento + WFA (Decision Gate)

**Decision Gate (Semana 15):**
- Si PF ≥ 0.8: ✅ Escalar a producción
- Si PF < 0.5: ❌ Pivotar a estrategia fundamental

Adjunto: `reports/pilot_quality_report.json`

Saludos,  
Abinadab

---

## 🛠️ Troubleshooting

### Error: "Rate limited"

```bash
# Reducir frecuencia en real_binance_collector.py
# Línea ~XXX: await asyncio.sleep(1.0) → await asyncio.sleep(2.0)
```

### Error: "Connection timeout"

```bash
# Verificar internet
ping fapi.binance.com

# Aumentar timeout en código
# Línea ~XXX: timeout=10 → timeout=30
```

### Error: "Disk full"

```bash
# Verificar espacio
df -h

# Limpiar archivos antiguos si es piloto
rm -rf data/raw/binance/*/*/date=2025-10-29

# Comprimir con mayor ratio
# Modificar compression='snappy' → compression='gzip'
```

### Error: "SQLite locked"

```bash
# Verificar procesos múltiples
ps aux | grep real_binance_collector

# Matar duplicados
kill <PID>

# Reiniciar checkpoint DB
rm data/checkpoints/collector_state.db
```

---

## 📊 Scripts de Monitoreo Útiles

### Ver últimas 100 líneas de log en tiempo real

```bash
tail -f -n 100 logs/collector.log
```

### Contar registros por símbolo

```bash
python -c "
import pandas as pd
from pathlib import Path

for symbol in ['BTCUSDT', 'ETHUSDT', 'BNBUSDT']:
    ob = list(Path(f'data/raw/binance/{symbol}/orderbook').rglob('*.parquet'))
    total = sum(len(pd.read_parquet(f)) for f in ob) if ob else 0
    print(f'{symbol} Orderbook: {total:,} snapshots')
"
```

### Graficar coverage por hora

```bash
python -c "
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

symbol = 'BTCUSDT'
files = list(Path(f'data/raw/binance/{symbol}/orderbook').rglob('*.parquet'))
df = pd.concat([pd.read_parquet(f) for f in files])

df['hour'] = df['timestamp'].dt.floor('H')
coverage = df.groupby('hour').size()

plt.figure(figsize=(12, 6))
plt.bar(range(len(coverage)), coverage.values)
plt.axhline(3600, color='r', linestyle='--', label='Expected (3600/hour)')
plt.xlabel('Hour')
plt.ylabel('Snapshots')
plt.title(f'{symbol} Orderbook Coverage by Hour')
plt.legend()
plt.tight_layout()
plt.savefig('reports/coverage_by_hour.png')
print('Saved: reports/coverage_by_hour.png')
"
```

---

**FIN DE INSTRUCCIONES DE PILOTO**

**Última actualización:** 2025-10-30  
**Autor:** Abinadab  
**Revisor:** Gabriel (Motor de Ejecución)
