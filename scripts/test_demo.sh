#!/usr/bin/env bash
# Test de bout en bout, lancé depuis le Mac (accès SSH par clé aux deux VMs).
#   ./scripts/test_demo.sh <IP_PASSERELLE> <IP_KALI> [cle_ssh]
# Utilisateur de la passerelle : GW_USER (kali par défaut, pi sur un Raspberry Pi).
# Les attaques visent UNIQUEMENT la passerelle du laboratoire.
set -uo pipefail
G="${1:?IP passerelle}"; K="${2:?IP Kali}"; KEY="${3:-$HOME/.ssh/iot_lab}"
SSH=(ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=8)
gw()   { "${SSH[@]}" "${GW_USER:-kali}@$G" "$@"; }
kali() { "${SSH[@]}" "kali@$K" "$@"; }
PASS=0; FAIL=0
check() { if eval "$2" >/dev/null 2>&1; then echo "  [OK]    $1"; PASS=$((PASS+1)); else echo "  [ECHEC] $1"; FAIL=$((FAIL+1)); fi; }

echo "== 1. Services"
check "3 conteneurs actifs"        '[ "$(gw "docker ps -q | wc -l" | tr -d " ")" = 3 ]'
check "IDS actif"                  'gw "systemctl is-active --quiet iot-ids"'
check "dashboard actif"            'gw "systemctl is-active --quiet iot-dashboard"'
for p in 23 2222 1883 8080; do check "port $p ouvert" "nc -z -G 4 $G $p"; done
check "dashboard refuse l'accès anonyme (401)" '[ "$(curl -s -m 8 -o /dev/null -w "%{http_code}" http://'"$G"':5000/)" = 401 ]'
check "télémétrie ESP reçue"       'gw "timeout 14 mosquitto_sub -h localhost -t iot/esp32/telemetry -C 1"'

echo "== 2. Trafic normal : aucune IP bloquée (30 s)"
gw "cd ~/iot-sec-lab && ./scripts/demo.sh reset" >/dev/null
sleep 30
check "ESP non bloqué en usage normal" '[ -z "$(gw "sudo iptables -S DOCKER-USER | grep DROP")" ]'

echo "== 3. Attaque depuis Kali : détection et isolement"
check "Kali joint la caméra avant l'attaque" 'kali "curl -s -m 6 http://'"$G"':8080/"'
T0=$(date +%s)
kali "timeout 40 ./kali_attacks.sh $G scan" >/dev/null 2>&1
sleep 6
check "Kali bloqué (INPUT + DOCKER-USER)" 'gw "sudo iptables -C INPUT -s '"$K"' -j DROP && sudo iptables -C DOCKER-USER -s '"$K"' -j DROP"'
check "Kali ne joint plus la caméra"       '! kali "curl -s -m 6 http://'"$G"':8080/"'
check "alerte avec explication SHAP"       'gw "grep '"$K"' ~/iot-sec-lab/logs/ids_alerts.jsonl | grep -q shap_top3"'
echo "  durée de la séquence : $(( $(date +%s) - T0 )) s"
gw "grep $K ~/iot-sec-lab/logs/ids_alerts.jsonl | head -1"

echo "== 4. Déblocage"
gw "cd ~/iot-sec-lab && sudo ./venv/bin/python scripts/unblock_all.py"
check "Kali rejoint la caméra après déblocage" 'kali "curl -s -m 6 http://'"$G"':8080/"'

echo; echo "Résultat : $PASS réussi(s), $FAIL échec(s)"
[ "$FAIL" = 0 ]
