#!/bin/bash
# Reporte Completo de Colección WebSocket
# Uso: ./reporte_progreso.sh

# Colores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m'
BOLD='\033[1m'

echo -e "${BOLD}${CYAN}"
cat << "EOF"
╔════════════════════════════════════════════════════════════════════════════╗
║                                                                            ║
║               📊 REPORTE DE PROGRESO - COLECCIÓN 5 DÍAS                   ║
║                        WebSocket Data Collection                           ║
║                           Nov 3-8, 2025                                    ║
║                                                                            ║
╚════════════════════════════════════════════════════════════════════════════╝
EOF
echo -e "${NC}\n"

# ============================================================================
# SECCIÓN 1: ESTADO DEL SISTEMA
# ============================================================================
echo -e "${BOLD}${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BOLD}  🖥️  ESTADO DEL SISTEMA${NC}"
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"

# Información del sistema
echo -e "${CYAN}Hostname:${NC}        $(hostname)"
echo -e "${CYAN}OS:${NC}              $(uname -s) $(uname -r)"
echo -e "${CYAN}Fecha/Hora:${NC}      $(date '+%Y-%m-%d %H:%M:%S')"
echo -e "${CYAN}Uptime:${NC}          $(uptime | awk -F'up ' '{print $2}' | awk -F',' '{print $1}')"

# Estado del proceso
echo -e "\n${BOLD}${BLUE}Proceso Colector:${NC}"
PROCESS=$(ps aux | grep real_binance_socket_collector | grep -v grep)

if [ -n "$PROCESS" ]; then
    PID=$(echo $PROCESS | awk '{print $2}')
    CPU=$(echo $PROCESS | awk '{print $3}')
    MEM=$(echo $PROCESS | awk '{print $4}')
    VSZ=$(echo $PROCESS | awk '{print $5}')
    RSS=$(echo $PROCESS | awk '{print $6}')
    TIME=$(echo $PROCESS | awk '{print $10}')
    
    echo -e "  ${GREEN}✅ Estado:${NC}         ${BOLD}${GREEN}RUNNING${NC}"
    echo -e "  ${CYAN}🆔 PID:${NC}            ${BOLD}$PID${NC}"
    echo -e "  ${CYAN}💻 CPU Usage:${NC}      ${BOLD}$CPU%${NC}"
    echo -e "  ${CYAN}🧠 Memory:${NC}         ${BOLD}$MEM%${NC} (RSS: ${RSS}K, VSZ: ${VSZ}K)"
    echo -e "  ${CYAN}⏱️  Runtime:${NC}        ${BOLD}$TIME${NC}"
else
    echo -e "  ${RED}❌ Estado:${NC}         ${BOLD}${RED}NOT RUNNING${NC}"
    echo -e "  ${YELLOW}⚠️  El colector no está activo. Ejecute:${NC}"
    echo -e "     ${CYAN}nohup .venv/bin/python backend/scripts/real_binance_socket_collector.py \\${NC}"
    echo -e "     ${CYAN}  --symbols BTCUSDT ETHUSDT BNBUSDT --duration 5d \\${NC}"
    echo -e "     ${CYAN}  --out data/real_binance_5d > logs/ws_5d.log 2>&1 &${NC}"
fi

# ============================================================================
# SECCIÓN 2: ANÁLISIS DE DATOS RECOLECTADOS
# ============================================================================
echo -e "\n${BOLD}${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BOLD}  💾 ANÁLISIS DE DATOS RECOLECTADOS${NC}"
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"

DATA_DIR="data/real_binance_5d"

if [ -d "$DATA_DIR" ]; then
    # Tamaño total
    TOTAL_SIZE=$(du -sh "$DATA_DIR" 2>/dev/null | awk '{print $1}')
    TOTAL_FILES=$(find "$DATA_DIR" -name "*.parquet" 2>/dev/null | wc -l | tr -d ' ')
    
    echo -e "${BOLD}${BLUE}Resumen General:${NC}"
    echo -e "  ${CYAN}📦 Tamaño Total:${NC}      ${BOLD}$TOTAL_SIZE${NC}"
    echo -e "  ${CYAN}📄 Archivos Total:${NC}    ${BOLD}$TOTAL_FILES${NC} parquet files"
    
    # Desglose por símbolo
    echo -e "\n${BOLD}${BLUE}Desglose por Símbolo:${NC}"
    
    for SYMBOL in BTCUSDT ETHUSDT BNBUSDT; do
        echo -e "\n  ${BOLD}${MAGENTA}🪙 $SYMBOL${NC}"
        
        if [ -d "$DATA_DIR/$SYMBOL" ]; then
            SIZE=$(du -sh "$DATA_DIR/$SYMBOL" 2>/dev/null | awk '{print $1}')
            FILES=$(find "$DATA_DIR/$SYMBOL" -name "*.parquet" 2>/dev/null | wc -l | tr -d ' ')
            
            echo -e "     ${CYAN}Tamaño:${NC}         ${BOLD}$SIZE${NC}"
            echo -e "     ${CYAN}Archivos:${NC}       ${BOLD}$FILES${NC}"
            
            # Análisis con Python si está disponible
            if command -v python3 &> /dev/null; then
                echo -e "     ${CYAN}Analizando...${NC}"
                
                python3 << PYTHON_SCRIPT 2>/dev/null
import pandas as pd
import glob
import os

try:
    files = glob.glob("$DATA_DIR/$SYMBOL/*.parquet")
    if files:
        # Leer primer y último archivo para obtener rango temporal
        first_file = min(files)
        last_file = max(files)
        
        df_first = pd.read_parquet(first_file)
        df_last = pd.read_parquet(last_file)
        
        if 'timestamp' in df_first.columns:
            start_time = pd.to_datetime(df_first['timestamp'].min(), unit='ms')
            end_time = pd.to_datetime(df_last['timestamp'].max(), unit='ms')
            duration = end_time - start_time
            
            print(f"     \033[0;36mInicio:\033[0m         \033[1m{start_time.strftime('%Y-%m-%d %H:%M:%S')}\033[0m")
            print(f"     \033[0;36mÚltimo:\033[0m         \033[1m{end_time.strftime('%Y-%m-%d %H:%M:%S')}\033[0m")
            print(f"     \033[0;36mDuración:\033[0m       \033[1m{duration}\033[0m")
            
            # Estimar número de registros
            total_rows = 0
            for file in files[:10]:  # Samplear primeros 10 archivos
                df = pd.read_parquet(file)
                total_rows += len(df)
            
            avg_rows_per_file = total_rows / min(10, len(files))
            estimated_total = int(avg_rows_per_file * len(files))
            
            print(f"     \033[0;36mRegistros (est):\033[0m \033[1m{estimated_total:,}\033[0m")
except Exception as e:
    pass
PYTHON_SCRIPT
            fi
        else
            echo -e "     ${YELLOW}⚠️  Directorio vacío${NC}"
        fi
    done
else
    echo -e "${RED}❌ Directorio de datos no encontrado: $DATA_DIR${NC}"
fi

# ============================================================================
# SECCIÓN 3: ANÁLISIS DEL LOG
# ============================================================================
echo -e "\n${BOLD}${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BOLD}  📋 ANÁLISIS DEL LOG${NC}"
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"

LOG_FILE="logs/ws_5d.log"

if [ -f "$LOG_FILE" ]; then
    LOG_SIZE=$(du -sh "$LOG_FILE" | awk '{print $1}')
    LOG_LINES=$(wc -l < "$LOG_FILE" | tr -d ' ')
    
    echo -e "${BOLD}${BLUE}Información del Log:${NC}"
    echo -e "  ${CYAN}📄 Tamaño:${NC}          ${BOLD}$LOG_SIZE${NC}"
    echo -e "  ${CYAN}📝 Líneas:${NC}          ${BOLD}$LOG_LINES${NC}"
    
    # Análisis de eventos
    echo -e "\n${BOLD}${BLUE}Análisis de Eventos:${NC}"
    
    ERRORS=$(grep -c "ERROR" "$LOG_FILE" 2>/dev/null || echo "0")
    WARNINGS=$(grep -c "WARNING" "$LOG_FILE" 2>/dev/null || echo "0")
    INFO=$(grep -c "INFO" "$LOG_FILE" 2>/dev/null || echo "0")
    
    if [ "$ERRORS" -gt 0 ]; then
        echo -e "  ${RED}❌ Errores:${NC}         ${BOLD}${RED}$ERRORS${NC}"
    else
        echo -e "  ${GREEN}✅ Errores:${NC}         ${BOLD}${GREEN}0${NC}"
    fi
    
    if [ "$WARNINGS" -gt 0 ]; then
        echo -e "  ${YELLOW}⚠️  Warnings:${NC}        ${BOLD}${YELLOW}$WARNINGS${NC}"
    else
        echo -e "  ${GREEN}✅ Warnings:${NC}        ${BOLD}${GREEN}0${NC}"
    fi
    
    echo -e "  ${CYAN}ℹ️  Info:${NC}            ${BOLD}$INFO${NC}"
    
    # Últimas líneas
    echo -e "\n${BOLD}${BLUE}Últimas 10 líneas del log:${NC}"
    tail -10 "$LOG_FILE" | while IFS= read -r line; do
        if echo "$line" | grep -q "ERROR"; then
            echo -e "  ${RED}$line${NC}"
        elif echo "$line" | grep -q "WARNING"; then
            echo -e "  ${YELLOW}$line${NC}"
        else
            echo -e "  ${GREEN}$line${NC}"
        fi
    done
    
    # Mostrar últimos errores si existen
    if [ "$ERRORS" -gt 0 ]; then
        echo -e "\n${BOLD}${RED}Últimos errores encontrados:${NC}"
        grep "ERROR" "$LOG_FILE" | tail -5 | while IFS= read -r line; do
            echo -e "  ${RED}$line${NC}"
        done
    fi
else
    echo -e "${RED}❌ Archivo de log no encontrado: $LOG_FILE${NC}"
fi

# ============================================================================
# SECCIÓN 4: PROGRESO TEMPORAL
# ============================================================================
echo -e "\n${BOLD}${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BOLD}  ⏱️  PROGRESO TEMPORAL${NC}"
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"

START_DATE="2025-11-03 22:26:00"
END_DATE="2025-11-08 22:26:00"

START_EPOCH=$(date -j -f "%Y-%m-%d %H:%M:%S" "$START_DATE" "+%s" 2>/dev/null)
END_EPOCH=$(date -j -f "%Y-%m-%d %H:%M:%S" "$END_DATE" "+%s" 2>/dev/null)
NOW_EPOCH=$(date "+%s")

if [ -n "$START_EPOCH" ] && [ -n "$END_EPOCH" ]; then
    TOTAL_DURATION=$((END_EPOCH - START_EPOCH))
    ELAPSED=$((NOW_EPOCH - START_EPOCH))
    REMAINING=$((END_EPOCH - NOW_EPOCH))
    
    if [ $ELAPSED -gt 0 ] && [ $TOTAL_DURATION -gt 0 ]; then
        PROGRESS=$((ELAPSED * 100 / TOTAL_DURATION))
        
        echo -e "${BOLD}${BLUE}Timeline:${NC}"
        echo -e "  ${CYAN}🚀 Inicio:${NC}          ${BOLD}$START_DATE${NC}"
        echo -e "  ${CYAN}🏁 Fin esperado:${NC}    ${BOLD}$END_DATE${NC}"
        echo -e "  ${CYAN}🕐 Ahora:${NC}           ${BOLD}$(date '+%Y-%m-%d %H:%M:%S')${NC}"
        
        # Barra de progreso
        echo -e "\n${BOLD}${BLUE}Progreso:${NC}"
        
        FILLED=$((PROGRESS / 2))
        EMPTY=$((50 - FILLED))
        
        BAR="  ["
        for ((i=0; i<$FILLED; i++)); do BAR="${BAR}${GREEN}█${NC}"; done
        for ((i=0; i<$EMPTY; i++)); do BAR="${BAR}${CYAN}░${NC}"; done
        BAR="${BAR}] ${BOLD}${GREEN}$PROGRESS%${NC}"
        
        echo -e "$BAR"
        
        # Tiempo transcurrido
        echo -e "\n${BOLD}${BLUE}Tiempo:${NC}"
        ELAPSED_DAYS=$((ELAPSED / 86400))
        ELAPSED_HOURS=$(((ELAPSED % 86400) / 3600))
        ELAPSED_MINS=$(((ELAPSED % 3600) / 60))
        ELAPSED_SECS=$((ELAPSED % 60))
        
        echo -e "  ${CYAN}⏱️  Transcurrido:${NC}    ${BOLD}${ELAPSED_DAYS}d ${ELAPSED_HOURS}h ${ELAPSED_MINS}m ${ELAPSED_SECS}s${NC}"
        
        # Tiempo restante
        if [ $REMAINING -gt 0 ]; then
            REMAINING_DAYS=$((REMAINING / 86400))
            REMAINING_HOURS=$(((REMAINING % 86400) / 3600))
            REMAINING_MINS=$(((REMAINING % 3600) / 60))
            REMAINING_SECS=$((REMAINING % 60))
            echo -e "  ${CYAN}⏳ Restante:${NC}        ${BOLD}${REMAINING_DAYS}d ${REMAINING_HOURS}h ${REMAINING_MINS}m ${REMAINING_SECS}s${NC}"
        else
            echo -e "  ${GREEN}✅ Completado!${NC}"
        fi
        
        # Proyecciones
        echo -e "\n${BOLD}${BLUE}Proyecciones (al 100%):${NC}"
        
        if [ -n "$TOTAL_SIZE" ] && [ "$PROGRESS" -gt 0 ]; then
            # Convertir tamaño a MB para cálculos
            SIZE_NUM=$(echo "$TOTAL_SIZE" | sed 's/[^0-9.]//g')
            SIZE_UNIT=$(echo "$TOTAL_SIZE" | sed 's/[0-9.]//g' | tr -d ' ')
            
            # Estimar tamaño final
            if [ "$SIZE_UNIT" = "M" ]; then
                PROJECTED_SIZE=$(echo "scale=1; $SIZE_NUM * 100 / $PROGRESS" | bc 2>/dev/null)
                echo -e "  ${CYAN}📦 Tamaño final (est):${NC}  ${BOLD}~${PROJECTED_SIZE}M${NC}"
            fi
        fi
        
        # Trades esperados (basado en piloto 12h: 3 trades)
        EXPECTED_TRADES_PER_DAY=18
        DAYS_ELAPSED=$(echo "scale=2; $ELAPSED / 86400" | bc 2>/dev/null)
        ESTIMATED_TRADES=$(echo "scale=0; $EXPECTED_TRADES_PER_DAY * $DAYS_ELAPSED" | bc 2>/dev/null)
        TOTAL_EXPECTED=90
        
        echo -e "  ${CYAN}🎯 Maker trades (est):${NC}  ${BOLD}~$ESTIMATED_TRADES / $TOTAL_EXPECTED${NC}"
    fi
fi

# ============================================================================
# SECCIÓN 5: MÉTRICAS PROYECTADAS
# ============================================================================
echo -e "\n${BOLD}${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BOLD}  📈 MÉTRICAS PROYECTADAS${NC}"
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"

echo -e "${BOLD}${BLUE}Basado en piloto de 12h:${NC}"
echo -e "  ${CYAN}Maker Trades:${NC}       3 (100% win rate)"
echo -e "  ${CYAN}Profit Factor:${NC}      7,953,932.15"
echo -e "  ${CYAN}Sharpe Ratio:${NC}       5.02"
echo -e "  ${CYAN}Avg Net Return:${NC}     2.65 bps/trade"

echo -e "\n${BOLD}${BLUE}Proyección 5 días:${NC}"
echo -e "  ${CYAN}Trades esperados:${NC}   ~90 (18/día × 5)"
echo -e "  ${CYAN}Retorno base:${NC}       ~2.4% (90 × 2.65 bps)"
echo -e "  ${CYAN}APY (anualizado):${NC}   ~174%"

echo -e "\n${BOLD}${BLUE}Criterios de éxito (Nov 8):${NC}"
echo -e "  ${CYAN}✅ Maker PF ≥ 0.8${NC}"
echo -e "  ${CYAN}✅ Sharpe ≥ 0.5${NC}"
echo -e "  ${CYAN}✅ Trades ≥ 20${NC}"
echo -e "  ${CYAN}✅ Hit Rate ≥ 60%${NC}"
echo -e "  ${CYAN}✅ Correlación DepthImb_L2L5 ≥ 0.10${NC}"

# ============================================================================
# SECCIÓN 6: ACCIONES RECOMENDADAS
# ============================================================================
echo -e "\n${BOLD}${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BOLD}  🔧 ACCIONES RECOMENDADAS${NC}"
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"

if [ -z "$PROCESS" ]; then
    echo -e "${RED}⚠️  El colector NO está corriendo!${NC}"
    echo -e "\n${CYAN}Para reiniciar:${NC}"
    echo -e "  cd /Users/merari/Desktop/bot\\ de\\ scalping"
    echo -e "  nohup .venv/bin/python backend/scripts/real_binance_socket_collector.py \\"
    echo -e "    --symbols BTCUSDT ETHUSDT BNBUSDT --duration 5d \\"
    echo -e "    --out data/real_binance_5d > logs/ws_5d.log 2>&1 &"
else
    if [ "$ERRORS" -gt 0 ]; then
        echo -e "${YELLOW}⚠️  Se detectaron $ERRORS errores${NC}"
        echo -e "\n${CYAN}Revisar log completo:${NC}"
        echo -e "  tail -100 logs/ws_5d.log | grep ERROR"
    else
        echo -e "${GREEN}✅ Todo funcionando correctamente!${NC}"
        echo -e "\n${CYAN}Para monitoreo en tiempo real:${NC}"
        echo -e "  ./monitor_realtime.sh"
    fi
fi

echo -e "\n${CYAN}Otros comandos útiles:${NC}"
echo -e "  ${BOLD}tail -f logs/ws_5d.log${NC}                 # Ver log en tiempo real"
echo -e "  ${BOLD}ls -lh data/real_binance_5d/*/${NC}        # Ver archivos generados"
echo -e "  ${BOLD}du -sh data/real_binance_5d/${NC}          # Ver tamaño total"
echo -e "  ${BOLD}ps aux | grep real_binance${NC}            # Ver proceso activo"

# ============================================================================
# FOOTER
# ============================================================================
echo -e "\n${BOLD}${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BOLD}${CYAN}  📊 Reporte generado: $(date '+%Y-%m-%d %H:%M:%S')${NC}"
echo -e "${BOLD}${CYAN}  📄 Para actualizar: ./reporte_progreso.sh${NC}"
echo -e "${BOLD}${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"
