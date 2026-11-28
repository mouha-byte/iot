#!/usr/bin/env bash
# Installation complète de la passerelle « Raspberry Pi virtuel » (Debian 12 ARM64).
# À lancer UNE fois, en tant qu'utilisateur pi, depuis la racine du projet :
#     ./scripts/setup_rpi.sh
set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> Paquets système"
sudo apt update
sudo apt install -y curl git python3-venv python3-pip tcpdump tshark iptables mosquitto-clients

if ! command -v docker >/dev/null; then
  echo "==> Docker (script officiel, fournit 'docker compose')"
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "$USER"
fi

echo "==> Environnement Python"
python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

echo "==> Dossiers de logs (écriture par les conteneurs Cowrie et Mosquitto)"
mkdir -p logs/cowrie logs/mosquitto logs/datasets logs/report
chmod 777 logs/cowrie logs/mosquitto

[ -f lab.env ] || { cp lab.env.example lab.env; echo "==> lab.env créé : éditez-le (nano lab.env)"; }

echo
echo "Terminé. Déconnectez-vous / reconnectez-vous (groupe docker), puis :"
echo "  docker compose up -d --build"
