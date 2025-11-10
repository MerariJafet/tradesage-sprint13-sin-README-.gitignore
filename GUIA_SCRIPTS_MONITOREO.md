# 📊 Guía de Scripts de Monitoreo

## Scripts Disponibles

### 1️⃣ Monitor en Tiempo Real (`monitor_realtime.sh`)

**Descripción:** Dashboard interactivo que se actualiza automáticamente cada 5 segundos.

**Uso:**
```bash
cd /Users/merari/Desktop/bot\ de\ scalping
./monitor_realtime.sh
```

**Características:**
- ✅ Actualización automática cada 5 segundos
- 📊 Estado del proceso (PID, CPU, Memoria)
- 💾 Tamaño de datos por símbolo
- 📈 Barra de progreso visual
- 📋 Últimas 15 líneas del log
- ⚠️ Contador de errores/warnings
- 🎨 Coloreado según tipo de evento

**Controles Interactivos:**
- `[q]` - Salir del monitor
- `[r]` - Refrescar manualmente
- `[l]` - Ver log completo (tail -f)
- `[s]` - Detener colector (con confirmación)

**Pantalla:**
```
╔═══════════════════════════════════════════════════════════════════════════╗
║           📊 MONITOR EN TIEMPO REAL - WEBSOCKET COLLECTOR               ║
║                     Colección de 5 Días (Nov 3-8, 2025)                  ║
╚═══════════════════════════════════════════════════════════════════════════╝

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  🔧 ESTADO DEL PROCESO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✅ Status:    RUNNING
  🆔 PID:       3579
  💻 CPU:       1.3%
  🧠 Memory:    0.2%
  ⏱️  Runtime:   0:10.36

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  💾 DATOS RECOLECTADOS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  📦 Total:     664K
  
  🪙 BTCUSDT:  224K  (3 archivos)
  🪙 ETHUSDT:  256K  (3 archivos)
  🪙 BNBUSDT:  184K  (3 archivos)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  📈 PROGRESO ESTIMADO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  🎯 Progreso:   0%
  [░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░]
  
  ⏱️  Transcurrido: 0h 7m
  ⏳ Restante:     4d 23h 52m

[...]
```

---

### 2️⃣ Reporte de Progreso (`reporte_progreso.sh`)

**Descripción:** Reporte detallado estático con análisis completo del estado actual.

**Uso:**
```bash
cd /Users/merari/Desktop/bot\ de\ scalping
./reporte_progreso.sh
```

**Características:**
- 🖥️ Estado del sistema (hostname, OS, uptime)
- 📊 Proceso colector (PID, CPU, memoria detallada)
- 💾 Análisis de datos recolectados
  - Tamaño total y por símbolo
  - Número de archivos
  - Análisis temporal (inicio, fin, duración)
  - Estimación de registros
- 📋 Análisis del log
  - Tamaño y líneas
  - Contador de errores/warnings/info
  - Últimas 10 líneas
  - Últimos errores (si existen)
- ⏱️ Progreso temporal
  - Timeline completo
  - Barra de progreso
  - Tiempo transcurrido/restante
  - Proyecciones de tamaño final
- 📈 Métricas proyectadas
  - Basadas en piloto 12h
  - Proyección a 5 días
  - Criterios de éxito
- 🔧 Acciones recomendadas

**Cuándo usar:**
- Revisión diaria del progreso
- Análisis detallado del estado
- Verificar que todo está funcionando bien
- Compartir reporte con el equipo

---

## 🎯 Casos de Uso

### Monitoreo Continuo (Diario)
```bash
# Abrir monitor en tiempo real
./monitor_realtime.sh

# Dejar corriendo 5-10 minutos para observar
# Presionar [q] para salir
```

### Revisión Rápida
```bash
# Ver estado actual
./reporte_progreso.sh

# Ver última actividad
tail -20 logs/ws_5d.log
```

### Análisis Profundo
```bash
# Generar reporte completo
./reporte_progreso.sh > reportes/progreso_$(date +%Y%m%d_%H%M).txt

# Ver log completo
tail -f logs/ws_5d.log
```

### Troubleshooting
```bash
# Ver errores
grep ERROR logs/ws_5d.log

# Ver warnings
grep WARNING logs/ws_5d.log

# Verificar proceso
ps aux | grep real_binance_socket_collector

# Ver archivos generados
ls -lh data/real_binance_5d/*/
```

---

## 📅 Calendario de Monitoreo Sugerido

### **Día 1 (Nov 3 - HOY)**
- ✅ 22:26 - Inicio de colección
- ✅ 22:30 - Verificar arranque (reporte_progreso.sh)
- ⏰ 23:00 - Monitor de 5 min (monitor_realtime.sh)
- ⏰ Antes de dormir - Reporte final del día

### **Día 2-4 (Nov 4-6)**
- ⏰ 10:00 - Reporte matutino
- ⏰ 22:00 - Reporte nocturno
- Opcional: Monitor 5 min si hay tiempo

### **Día 5 (Nov 7)**
- ⏰ 10:00 - Verificar progreso (debe estar ~80%)
- ⏰ 22:00 - Última revisión antes del final

### **Día 6 (Nov 8)**
- ⏰ 22:00 - Preparar para detener
- ✅ 22:26 - DETENER colector
- ✅ 22:30 - Reporte final
- ✅ 23:00 - Ejecutar validación completa

---

## 🔧 Comandos Adicionales Útiles

### Ver proceso activo
```bash
ps aux | grep real_binance_socket_collector
```

### Ver log en tiempo real
```bash
tail -f logs/ws_5d.log
```

### Ver últimas 50 líneas del log
```bash
tail -50 logs/ws_5d.log
```

### Ver errores
```bash
grep ERROR logs/ws_5d.log
```

### Ver warnings
```bash
grep WARNING logs/ws_5d.log
```

### Ver tamaño de datos
```bash
du -sh data/real_binance_5d/
du -sh data/real_binance_5d/*/
```

### Contar archivos
```bash
find data/real_binance_5d/ -name "*.parquet" | wc -l
```

### Ver archivos por símbolo
```bash
ls -lh data/real_binance_5d/BTCUSDT/
ls -lh data/real_binance_5d/ETHUSDT/
ls -lh data/real_binance_5d/BNBUSDT/
```

### Detener colector (si necesario)
```bash
pkill -f real_binance_socket_collector
```

### Reiniciar colector (si se detuvo)
```bash
nohup .venv/bin/python backend/scripts/real_binance_socket_collector.py \
  --symbols BTCUSDT ETHUSDT BNBUSDT \
  --duration 5d \
  --out data/real_binance_5d \
  > logs/ws_5d_restart.log 2>&1 &
```

---

## 📊 Interpretación de Resultados

### ✅ Todo va bien si:
- ✅ Proceso RUNNING
- ✅ CPU < 10%
- ✅ Memory < 5%
- ✅ Errores = 0
- ✅ Warnings < 10
- ✅ Datos creciendo constantemente
- ✅ Archivos nuevos cada ~5 min

### ⚠️ Revisar si:
- ⚠️ CPU > 20% (posible problema)
- ⚠️ Memory > 10% (posible memory leak)
- ⚠️ Warnings > 50 (revisar log)
- ⚠️ Datos no crecen por > 10 min
- ⚠️ No hay archivos nuevos por > 15 min

### 🔴 Detener y reiniciar si:
- 🔴 Proceso NOT RUNNING
- 🔴 Errores > 100
- 🔴 CPU > 50% sostenido
- 🔴 Memory > 20%
- 🔴 Datos corruptos

---

## 💡 Tips

### Para Mac/Terminal
1. **Abrir múltiples terminales:**
   - Terminal 1: `./monitor_realtime.sh` (dejar corriendo)
   - Terminal 2: Trabajar normalmente
   - Terminal 3: `tail -f logs/ws_5d.log` (opcional)

2. **Crear alias (opcional):**
   ```bash
   echo "alias monitor='cd /Users/merari/Desktop/bot\\ de\\ scalping && ./monitor_realtime.sh'" >> ~/.zshrc
   echo "alias reporte='cd /Users/merari/Desktop/bot\\ de\\ scalping && ./reporte_progreso.sh'" >> ~/.zshrc
   source ~/.zshrc
   
   # Ahora puedes usar:
   monitor   # En lugar de ./monitor_realtime.sh
   reporte   # En lugar de ./reporte_progreso.sh
   ```

3. **Generar reportes diarios automáticos:**
   ```bash
   # Agregar a crontab (opcional)
   # Ejecutar reporte a las 10:00 y 22:00 cada día
   0 10,22 * * * cd /Users/merari/Desktop/bot\ de\ scalping && ./reporte_progreso.sh > reportes/auto_$(date +\%Y\%m\%d_\%H\%M).txt 2>&1
   ```

---

## 🎉 ¡Listo!

Ahora tienes dos herramientas poderosas para monitorear tu colección:

1. **`./monitor_realtime.sh`** → Dashboard interactivo en tiempo real
2. **`./reporte_progreso.sh`** → Reporte detallado estático

**Recomendación:**
- Usa el monitor en tiempo real cuando estés activamente revisando
- Usa el reporte de progreso para revisiones rápidas diarias
- Revisa el log directamente (`tail -f`) si necesitas debugging profundo

¡Nos vemos el 8 de Noviembre para la validación final! 🚀
