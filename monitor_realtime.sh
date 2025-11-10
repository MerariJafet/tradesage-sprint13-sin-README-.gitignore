#!/bin/bash
# Monitor WebSocket Collector en Tiempo Real
# Uso: ./monitor_realtime.sh

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color
BOLD='\033[1m'

# Función para limpiar pantalla
clear_screen() {
    clear
}

# Función para mostrar header
show_header() {
    echo -e "${BOLD}${CYAN}╔═══════════════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BOLD}${CYAN}║           📊 MONITOR EN TIEMPO REAL - WEBSOCKET COLLECTOR               ║${NC}"
    echo -e "${BOLD}${CYAN}║                     Colección de 5 Días (Nov 3-8, 2025)                  ║${NC}"
    echo -e "${BOLD}${CYAN}╚═══════════════════════════════════════════════════════════════════════════╝${NC}"
    echo ""
}

# Función para mostrar estado del proceso
show_process_status() {
    echo -e "${BOLD}${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BOLD}  🔧 ESTADO DEL PROCESO${NC}"
    echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    
    PROCESS=$(ps aux | grep real_binance_socket_collector | grep -v grep)
    
    if [ -n "$PROCESS" ]; then
        PID=$(echo $PROCESS | awk '{print $2}')
        CPU=$(echo $PROCESS | awk '{print $3}')
        MEM=$(echo $PROCESS | awk '{print $4}')
        TIME=$(echo $PROCESS | awk '{print $10}')
        
        echo -e "  ${GREEN}✅ Status:${NC}    ${BOLD}${GREEN}RUNNING${NC}"
        echo -e "  ${CYAN}🆔 PID:${NC}       ${BOLD}$PID${NC}"
        echo -e "  ${CYAN}💻 CPU:${NC}       ${BOLD}$CPU%${NC}"
        echo -e "  ${CYAN}🧠 Memory:${NC}    ${BOLD}$MEM%${NC}"
        echo -e "  ${CYAN}⏱️  Runtime:${NC}   ${BOLD}$TIME${NC}"
    else
        echo -e "  ${RED}❌ Status:${NC}    ${BOLD}${RED}NOT RUNNING${NC}"
        echo -e "  ${YELLOW}⚠️  El colector no está activo!${NC}"
    fi
    echo ""
}

# Función para mostrar tamaño de datos
show_data_size() {
    echo -e "${BOLD}${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BOLD}  💾 DATOS RECOLECTADOS${NC}"
    echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    
    DATA_DIR="data/real_binance_5d"
    
    if [ -d "$DATA_DIR" ]; then
        # Tamaño total
        TOTAL_SIZE=$(du -sh "$DATA_DIR" 2>/dev/null | awk '{print $1}')
        echo -e "  ${CYAN}📦 Total:${NC}     ${BOLD}$TOTAL_SIZE${NC}"
        echo ""
        
        # Por símbolo
        for SYMBOL in BTCUSDT ETHUSDT BNBUSDT; do
            if [ -d "$DATA_DIR/$SYMBOL" ]; then
                SIZE=$(du -sh "$DATA_DIR/$SYMBOL" 2>/dev/null | awk '{print $1}')
                FILES=$(find "$DATA_DIR/$SYMBOL" -name "*.parquet" 2>/dev/null | wc -l | tr -d ' ')
                echo -e "  ${MAGENTA}🪙 $SYMBOL:${NC}  ${BOLD}$SIZE${NC}  (${FILES} archivos)"
            fi
        done
    else
        echo -e "  ${YELLOW}⚠️  Directorio de datos no encontrado${NC}"
    fi
    echo ""
}

# Función para mostrar últimas líneas del log
show_log_tail() {
    echo -e "${BOLD}${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BOLD}  📋 ÚLTIMAS ACTIVIDADES (últimas 15 líneas)${NC}"
    echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    
    LOG_FILE="logs/ws_5d.log"
    
    if [ -f "$LOG_FILE" ]; then
        tail -15 "$LOG_FILE" | while IFS= read -r line; do
            # Colorear según tipo de mensaje
            if echo "$line" | grep -q "ERROR"; then
                echo -e "  ${RED}$line${NC}"
            elif echo "$line" | grep -q "WARNING"; then
                echo -e "  ${YELLOW}$line${NC}"
            elif echo "$line" | grep -q "INFO"; then
                echo -e "  ${GREEN}$line${NC}"
            else
                echo -e "  $line"
            fi
        done
    else
        echo -e "  ${YELLOW}⚠️  Archivo de log no encontrado${NC}"
    fi
    echo ""
}

# Función para mostrar estadísticas rápidas
show_quick_stats() {
    echo -e "${BOLD}${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BOLD}  📊 ESTADÍSTICAS RÁPIDAS${NC}"
    echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    
    LOG_FILE="logs/ws_5d.log"
    
    if [ -f "$LOG_FILE" ]; then
        # Contar errores y warnings
        ERRORS=$(grep -c "ERROR" "$LOG_FILE" 2>/dev/null || echo "0")
        WARNINGS=$(grep -c "WARNING" "$LOG_FILE" 2>/dev/null || echo "0")
        
        # Tiempo transcurrido
        START_TIME=$(head -1 "$LOG_FILE" | awk '{print $1, $2}' 2>/dev/null)
        CURRENT_TIME=$(date '+%Y-%m-%d %H:%M:%S')
        
        echo -e "  ${CYAN}⏰ Inicio:${NC}      ${BOLD}$START_TIME${NC}"
        echo -e "  ${CYAN}🕐 Ahora:${NC}       ${BOLD}$CURRENT_TIME${NC}"
        
        if [ "$ERRORS" -gt 0 ]; then
            echo -e "  ${RED}❌ Errores:${NC}     ${BOLD}${RED}$ERRORS${NC}"
        else
            echo -e "  ${GREEN}✅ Errores:${NC}     ${BOLD}${GREEN}0${NC}"
        fi
        
        if [ "$WARNINGS" -gt 0 ]; then
            echo -e "  ${YELLOW}⚠️  Warnings:${NC}    ${BOLD}${YELLOW}$WARNINGS${NC}"
        else
            echo -e "  ${GREEN}✅ Warnings:${NC}    ${BOLD}${GREEN}0${NC}"
        fi
    fi
    echo ""
}

# Función para mostrar progreso estimado
show_progress() {
    echo -e "${BOLD}${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BOLD}  📈 PROGRESO ESTIMADO${NC}"
    echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    
    # Calcular tiempo transcurrido y restante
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
            
            # Barra de progreso
            FILLED=$((PROGRESS / 2))
            EMPTY=$((50 - FILLED))
            
            BAR="["
            for ((i=0; i<$FILLED; i++)); do BAR="${BAR}█"; done
            for ((i=0; i<$EMPTY; i++)); do BAR="${BAR}░"; done
            BAR="${BAR}]"
            
            echo -e "  ${CYAN}🎯 Progreso:${NC}   ${BOLD}${GREEN}$PROGRESS%${NC}"
            echo -e "  ${CYAN}${BAR}${NC}"
            echo ""
            
            # Tiempo transcurrido
            ELAPSED_HOURS=$((ELAPSED / 3600))
            ELAPSED_MINS=$(((ELAPSED % 3600) / 60))
            echo -e "  ${CYAN}⏱️  Transcurrido:${NC} ${BOLD}${ELAPSED_HOURS}h ${ELAPSED_MINS}m${NC}"
            
            # Tiempo restante
            if [ $REMAINING -gt 0 ]; then
                REMAINING_DAYS=$((REMAINING / 86400))
                REMAINING_HOURS=$(((REMAINING % 86400) / 3600))
                REMAINING_MINS=$(((REMAINING % 3600) / 60))
                echo -e "  ${CYAN}⏳ Restante:${NC}     ${BOLD}${REMAINING_DAYS}d ${REMAINING_HOURS}h ${REMAINING_MINS}m${NC}"
            else
                echo -e "  ${GREEN}✅ Completado!${NC}"
            fi
        fi
    fi
    echo ""
}

# Función para mostrar comandos útiles
show_commands() {
    echo -e "${BOLD}${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BOLD}  🔧 COMANDOS DISPONIBLES${NC}"
    echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "  ${CYAN}[q]${NC} Salir del monitor"
    echo -e "  ${CYAN}[r]${NC} Refrescar manualmente"
    echo -e "  ${CYAN}[l]${NC} Ver log completo (tail -f)"
    echo -e "  ${CYAN}[s]${NC} Detener colector"
    echo ""
    echo -e "${BOLD}${MAGENTA}  🔄 Auto-refresh cada 5 segundos...${NC}"
    echo ""
}

# Loop principal
main_loop() {
    while true; do
        clear_screen
        show_header
        show_process_status
        show_data_size
        show_progress
        show_quick_stats
        show_log_tail
        show_commands
        
        # Esperar 5 segundos con opción de salir
        read -t 5 -n 1 key
        
        case $key in
            q|Q)
                echo -e "\n${GREEN}👋 Saliendo del monitor...${NC}\n"
                exit 0
                ;;
            r|R)
                # Refresh manual
                continue
                ;;
            l|L)
                echo -e "\n${CYAN}📋 Abriendo log completo (Ctrl+C para salir)...${NC}\n"
                tail -f logs/ws_5d.log
                ;;
            s|S)
                echo -e "\n${YELLOW}⚠️  ¿Seguro que deseas detener el colector? (y/n)${NC}"
                read -n 1 confirm
                if [ "$confirm" = "y" ] || [ "$confirm" = "Y" ]; then
                    pkill -f real_binance_socket_collector
                    echo -e "\n${RED}🛑 Colector detenido${NC}\n"
                    sleep 2
                fi
                ;;
        esac
    done
}

# Verificar que estamos en el directorio correcto
if [ ! -d "logs" ] || [ ! -d "data" ]; then
    echo -e "${RED}❌ Error: Este script debe ejecutarse desde el directorio raíz del proyecto${NC}"
    echo -e "${YELLOW}   cd /Users/merari/Desktop/bot\\ de\\ scalping${NC}"
    exit 1
fi

# Iniciar loop principal
main_loop
