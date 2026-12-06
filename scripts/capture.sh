#!/usr/bin/env bash
# Capture étiquetée d'un type de trafic + extraction des caractéristiques.
#
#   sudo ./scripts/capture.sh normal       600   # ESP32 en mode normal (10 min)
#   sudo ./scripts/capture.sh normal_mac   180   # trafic d'admin du Mac (SSH, dashboard)
#   sudo ./scripts/capture.sh attack       300   # pendant les attaques Kali
#   sudo ./scripts/capture.sh esp32_flood  120   # ESP32 en mode FLOOD (appui sur BOOT)
#   Un 3e argument remplace l'adresse suivie (ex. une seconde carte) :
#   sudo ./scripts/capture.sh normal 600 192.168.1.50
#
# Chaque capture ne garde que les paquets ÉMIS par l'appareil concerné
# (src host), ce qui évite d'étiqueter « attaque » du trafic légitime.
# Arrêtez l'IDS temps réel pendant les captures (sinon Kali est bloquée).
set -euo pipefail
cd "$(dirname "$0")/.."
source lab.env

TYPE="${1:?type: normal | normal_mac | attack | esp32_flood}"
DURATION="${2:-300}"

case "$TYPE" in
  normal)      HOST="$ESP32_IP"; LABEL=0 ;;
  normal_mac)  HOST="$MAC_IP";   LABEL=0 ;;
  attack)      HOST="$KALI_IP";  LABEL=1 ;;
  esp32_flood) HOST="$ESP32_IP"; LABEL=1 ;;
  *) echo "Type inconnu : $TYPE"; exit 1 ;;
esac
HOST="${3:-$HOST}"

STAMP="$(date +%Y%m%d_%H%M%S)"
mkdir -p logs/pcap logs/datasets
PCAP="logs/pcap/${TYPE}_${HOST}_${STAMP}.pcap"
CSV="logs/datasets/${TYPE}_${HOST}_${STAMP}.csv"

echo "==> Capture '$TYPE' (src $HOST, label=$LABEL) pendant ${DURATION}s sur $IFACE..."
timeout "$DURATION" tcpdump -Z root -i "$IFACE" -w "$PCAP" "src host $HOST" || true

echo "==> Extraction des caractéristiques"
./venv/bin/python ids/extract_features.py "$PCAP" "$LABEL" "$CSV"
chown -R "${SUDO_USER:-$USER}" logs/pcap logs/datasets
