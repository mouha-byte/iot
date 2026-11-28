#!/usr/bin/env bash
# Pilotage de la démonstration sur la passerelle (IDS + dashboard en services).
#   ./scripts/demo.sh start    honeypots + IDS + dashboard
#   ./scripts/demo.sh status   état, alertes récentes, IPs bloquées
#   ./scripts/demo.sh logs     journal de l'IDS en direct (Ctrl+C pour quitter)
#   ./scripts/demo.sh reset    débloque tout et vide l'historique des alertes
#   ./scripts/demo.sh stop     arrête l'IDS et le dashboard, débloque tout
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
PY="$ROOT/venv/bin/python"

start_unit() {  # nom, script
  sudo systemctl reset-failed "$1" 2>/dev/null
  sudo systemctl is-active --quiet "$1" && return 0
  sudo systemd-run --quiet --unit="$1" --working-directory="$ROOT" \
    --setenv=PYTHONUNBUFFERED=1 "$PY" "$ROOT/$2"
}

case "${1:-status}" in
  start)
    [ -f ids/ids_model.joblib ] || { echo "Modèle absent : python ids/train_ids.py"; exit 1; }
    docker compose up -d
    start_unit iot-ids ids/ids_realtime.py
    start_unit iot-dashboard dashboard/dashboard.py
    sleep 8
    "$0" status
    # shellcheck disable=SC1091
    source lab.env
    echo "Dashboard : http://$GATEWAY_IP:5000  (identifiants : grep DASHBOARD lab.env)"
    ;;
  stop)
    sudo systemctl stop iot-ids iot-dashboard 2>/dev/null
    sudo "$PY" scripts/unblock_all.py
    ;;
  reset)
    sudo "$PY" scripts/unblock_all.py
    sudo rm -f logs/ids_alerts.jsonl logs/firewall_actions.jsonl
    echo "Alertes effacées."
    ;;
  logs)
    sudo journalctl -u iot-ids -f -n 30
    ;;
  status)
    docker ps --format '{{.Names}}  {{.Status}}'
    for u in iot-ids iot-dashboard; do echo "$u : $(systemctl is-active $u)"; done
    echo "IPs bloquées : $(sudo iptables -S DOCKER-USER | awk '/DROP/{print $4}' | tr '\n' ' ')"
    [ -f logs/ids_alerts.jsonl ] && tail -n 3 logs/ids_alerts.jsonl | cut -c1-220
    ;;
  *) echo "Usage : $0 start|status|logs|reset|stop"; exit 1 ;;
esac
