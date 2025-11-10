#!/bin/bash

# Monitor Monetization Progress
# Muestra progreso en tiempo real del edge_monetization_v2.py

LOG_FILE="logs/monetization_5d.log"

# Colores
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color
BOLD='\033[1m'

clear

echo -e "${BOLD}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BOLD}║                                                                ║${NC}"
echo -e "${BOLD}║           📊 MONETIZATION TEST - MONITOR EN TIEMPO REAL       ║${NC}"
echo -e "${BOLD}║                                                                ║${NC}"
echo -e "${BOLD}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""

while true; do
    # Verificar si el log existe
    if [ ! -f "$LOG_FILE" ]; then
        echo -e "${YELLOW}⏳ Esperando que inicie el proceso...${NC}"
        sleep 2
        continue
    fi
    
    # Limpiar pantalla (preservar header)
    tput cup 6 0
    tput ed
    
    # Obtener escenario actual
    CURRENT_SCENARIO=$(tail -100 "$LOG_FILE" | grep "SCENARIO:" | tail -1 | sed 's/.*SCENARIO: //')
    
    if [ -z "$CURRENT_SCENARIO" ]; then
        CURRENT_SCENARIO="Iniciando..."
    fi
    
    echo -e "${BOLD}🎯 ESCENARIO ACTUAL: ${BLUE}$CURRENT_SCENARIO${NC}"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    
    # Extraer trials completados (buscar "Best trial")
    TRIALS_COMPLETED=$(grep -c "Best trial:" "$LOG_FILE" 2>/dev/null || echo "0")
    TOTAL_TRIALS=90  # 30 trials x 3 escenarios
    
    # Calcular progreso
    PROGRESS=$((TRIALS_COMPLETED * 100 / TOTAL_TRIALS))
    
    # Barra de progreso
    BAR_LENGTH=50
    FILLED=$((PROGRESS * BAR_LENGTH / 100))
    EMPTY=$((BAR_LENGTH - FILLED))
    
    echo -n "📈 Progreso Total: ["
    printf "%${FILLED}s" | tr ' ' '█'
    printf "%${EMPTY}s" | tr ' ' '░'
    echo "] $PROGRESS% ($TRIALS_COMPLETED/$TOTAL_TRIALS trials)"
    echo ""
    
    # Detalles por escenario
    echo -e "${BOLD}📊 DETALLE POR ESCENARIO:${NC}"
    echo ""
    
    # Escenario 1: Taker
    TAKER_TRIALS=$(grep -A 5 "SCENARIO: Taker" "$LOG_FILE" | grep -c "Best trial:" 2>/dev/null || echo "0")
    if [ $TAKER_TRIALS -eq 30 ]; then
        STATUS="✅ COMPLETADO"
        COLOR=$GREEN
    elif [ $TAKER_TRIALS -gt 0 ]; then
        STATUS="⏳ EN PROGRESO"
        COLOR=$YELLOW
    else
        STATUS="⏸️  PENDIENTE"
        COLOR=$BLUE
    fi
    echo -e "   1. Taker (4.0 bps):    ${COLOR}${STATUS}${NC}  ($TAKER_TRIALS/30 trials)"
    
    # Escenario 2: Maker
    MAKER_TRIALS=$(grep -A 5 "SCENARIO: Maker" "$LOG_FILE" | grep -c "Best trial:" 2>/dev/null || echo "0")
    if [ $MAKER_TRIALS -eq 30 ]; then
        STATUS="✅ COMPLETADO"
        COLOR=$GREEN
    elif [ $MAKER_TRIALS -gt 0 ]; then
        STATUS="⏳ EN PROGRESO"
        COLOR=$YELLOW
    else
        STATUS="⏸️  PENDIENTE"
        COLOR=$BLUE
    fi
    echo -e "   2. Maker (0.8 bps):    ${COLOR}${STATUS}${NC}  ($MAKER_TRIALS/30 trials)"
    
    # Escenario 3: VIP-1
    VIP_TRIALS=$(grep -A 5 "SCENARIO: VIP-1" "$LOG_FILE" | grep -c "Best trial:" 2>/dev/null || echo "0")
    if [ $VIP_TRIALS -eq 30 ]; then
        STATUS="✅ COMPLETADO"
        COLOR=$GREEN
    elif [ $VIP_TRIALS -gt 0 ]; then
        STATUS="⏳ EN PROGRESO"
        COLOR=$YELLOW
    else
        STATUS="⏸️  PENDIENTE"
        COLOR=$BLUE
    fi
    echo -e "   3. VIP-1 (3.8 bps):    ${COLOR}${STATUS}${NC}  ($VIP_TRIALS/30 trials)"
    
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    
    # Mejor resultado hasta ahora
    BEST_PF=$(grep "Best value:" "$LOG_FILE" | tail -1 | sed 's/.*Best value: //' | cut -d':' -f1)
    if [ ! -z "$BEST_PF" ]; then
        echo ""
        echo -e "${BOLD}🏆 MEJOR PROFIT FACTOR HASTA AHORA:${NC} ${GREEN}${BEST_PF}${NC}"
    fi
    
    # Tiempo estimado
    echo ""
    ELAPSED=$((TRIALS_COMPLETED * 2))  # ~2 min por trial
    REMAINING=$(((TOTAL_TRIALS - TRIALS_COMPLETED) * 2))
    echo -e "⏱️  Tiempo estimado: ${YELLOW}~${REMAINING} minutos restantes${NC}"
    
    # Última línea del log
    echo ""
    echo -e "${BOLD}📋 ÚLTIMA ACTIVIDAD:${NC}"
    tail -1 "$LOG_FILE" | cut -c 1-80
    
    # Verificar si terminó
    if grep -q "FINAL DECISION" "$LOG_FILE" 2>/dev/null; then
        echo ""
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        echo -e "${BOLD}${GREEN}✅ MONETIZATION TEST COMPLETADO${NC}"
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        echo ""
        
        # Mostrar decisión final
        DECISION=$(grep "flag" "$LOG_FILE" | tail -1 | sed 's/.*flag": "//' | cut -d'"' -f1)
        echo -e "${BOLD}🎯 DECISIÓN FINAL: ${GREEN}${DECISION}${NC}"
        echo ""
        echo "Ver reporte completo en: reports/monetization_5d/"
        echo ""
        
        break
    fi
    
    echo ""
    echo -e "${BOLD}[Actualizando cada 5 segundos - Presiona Ctrl+C para salir]${NC}"
    
    sleep 5
done
