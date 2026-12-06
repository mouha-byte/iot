#!/usr/bin/env bash
# Scénario de test global : passerelle, Kali, ESP8266 (DHT11) et ESP32. Lancé depuis le Mac.
#   ./scripts/test_global.sh IP_PASSERELLE IP_KALI IP_ESP8266 IP_ESP32            (complet, avec boutons)
#   AUTO=1 ./scripts/test_global.sh ...                                           (sans les étapes manuelles)
# Utilisateur de la passerelle : GW_USER (kali par défaut, pi sur un Raspberry Pi).
# Les attaques visent uniquement la passerelle du laboratoire.
set -uo pipefail
G="${1:?IP passerelle}"; K="${2:?IP Kali}"; E1="${3:?IP ESP8266}"; E2="${4:?IP ESP32}"
KEY="${KEY:-$HOME/.ssh/iot_lab}"
SSH=(ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=8 -o ServerAliveInterval=15)
gw()   { "${SSH[@]}" "${GW_USER:-kali}@$G" "$@"; }
kali() { "${SSH[@]}" "kali@$K" "$@"; }
PASS=0; FAIL=0
res() { if [ "$1" = 0 ]; then echo "  [OK]    $2"; PASS=$((PASS+1)); else echo "  [ECHEC] $2"; FAIL=$((FAIL+1)); fi; }
check() { eval "$2" >/dev/null 2>&1; res $? "$1"; }
blocked() { gw "sudo iptables -C DOCKER-USER -s $1 -j DROP" >/dev/null 2>&1; }
reset_all() { gw "cd ~/iot-sec-lab && ./scripts/demo.sh reset" >/dev/null; sleep 3; }
telemetry() { gw "timeout ${1:-22} mosquitto_sub -h localhost -t iot/esp32/telemetry; true"; }
IFACE_GW="$(gw "grep ^IFACE= ~/iot-sec-lab/lab.env | cut -d= -f2")"
emits() { gw "sudo timeout 14 tcpdump -i $IFACE_GW -c 1 'src host $1 and dst port 1883' >/dev/null 2>&1"; }
both() {  # $1 = libellé ; vérifie que chaque carte émet (écoute de son trafic MQTT)
  emits "$E1"; res $? "$1 : ESP8266 ($E1) émet"
  emits "$E2"; res $? "$1 : ESP32 ($E2) émet"
}

echo "== Phase 1 : services"
check "3 honeypots actifs"        '[ "$(gw "docker ps -q | wc -l" | tr -d " ")" = 3 ]'
check "IDS et dashboard actifs"   'gw "systemctl is-active --quiet iot-ids && systemctl is-active --quiet iot-dashboard"'
for p in 23 2222 1883 8080 5000; do check "port $p ouvert" "nc -z -G 4 $G $p"; done
check "dashboard protégé (401)"   '[ "$(curl -s -m 8 -o /dev/null -w "%{http_code}" http://'"$G"':5000/)" = 401 ]'

echo "== Phase 2 : fonctionnement normal (60 s)"
reset_all; both "usage normal"; sleep 38
check "aucune carte bloquée après 60 s" '! blocked '"$E1"' && ! blocked '"$E2"

echo "== Phase 3 : attaques depuis Kali, une par une"
for s in scan web probe mqtt ssh telnet; do
  reset_all
  kali "timeout 30 ./kali_attacks.sh $G $s" >/dev/null 2>&1; sleep 5
  blocked "$K"; res $? "attaque '$s' détectée, Kali isolée"
  line="$(gw "grep '\"$K\"' ~/iot-sec-lab/logs/ids_alerts.jsonl | head -1")"
  [ -n "$line" ] && python3 -c 'import json,sys; a=json.loads(sys.argv[1]); print("          score=%s paquets=%s traitement=%s ms" % (a["probability"],a["pkt_count"],a["response_ms"]))' "$line"
done

echo "== Phase 4 : isolement sélectif (Kali bloquée, les cartes continuent)"
check "Kali est bloquée"            'blocked '"$K"
check "Kali ne joint plus la caméra" '! kali "curl -s -m 6 http://'"$G"':8080/"'
check "aucune carte bloquée"         '! blocked '"$E1"' && ! blocked '"$E2"
both "pendant le blocage de Kali"
reset_all
check "Kali revient après déblocage" 'kali "curl -s -m 6 http://'"$G"':8080/"'

if [ "${AUTO:-0}" != 1 ]; then
  n=5
  for pair in "ESP8266|$E1|FLASH|$E2" "ESP32|$E2|BOOT|$E1"; do
    IFS='|' read -r name ip btn other <<<"$pair"
    echo "== Phase $n : objet compromis, $name"; n=$((n+1)); reset_all
    read -r -p "  >> Appuyez une fois sur $btn de l'$name, puis Entrée " _
    ok=1; for _ in $(seq 1 30); do blocked "$ip" && { ok=0; break; }; sleep 2; done
    res $ok "$name détecté et isolé"
    emits "$other"; res $? "l'autre carte ($other) continue d'émettre"
    read -r -p "  >> Appuyez de nouveau sur $btn (ou redémarrez l'$name avec RST/EN), puis Entrée " _
    sleep 5; reset_all; sleep 10
    check "$name débloqué et non rebloqué" '! blocked '"$ip"
    both "après récupération"
  done
fi
reset_all
echo; echo "Résultat : $PASS réussi(s), $FAIL échec(s)"
[ "$FAIL" = 0 ]
