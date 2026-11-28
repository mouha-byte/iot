"""Lecture de la configuration du laboratoire (fichier lab.env à la racine).

Les variables d'environnement ont priorité sur le fichier, ce qui permet
par exemple : IFACE=eth0 sudo -E ./venv/bin/python ids/ids_realtime.py
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGS = ROOT / "logs"
MODEL_PATH = ROOT / "ids" / "ids_model.joblib"
ALERTS_FILE = LOGS / "ids_alerts.jsonl"
FIREWALL_LOG = LOGS / "firewall_actions.jsonl"
STATUS_FILE = LOGS / "ids_status.json"
CAMERA_LOG = LOGS / "camera_honeypot.jsonl"
COWRIE_LOG = LOGS / "cowrie" / "cowrie.json"
REPORT_DIR = LOGS / "report"


def _load_env_file():
    values = {}
    for name in ("lab.env", "lab.env.example"):
        path = ROOT / name
        if path.exists():
            for line in path.read_text().splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                values[key.strip()] = val.strip().strip('"').strip("'")
            if name == "lab.env.example":
                print("[config] ATTENTION : lab.env absent, utilisation de lab.env.example")
            break
    return values


_FILE = _load_env_file()


def get(key, default=""):
    return os.environ.get(key, _FILE.get(key, default))


IFACE = get("IFACE", "enp0s1")
GATEWAY_IP = get("GATEWAY_IP")
MAC_IP = get("MAC_IP")
ROUTER_IP = get("ROUTER_IP")
KALI_IP = get("KALI_IP")
ESP32_IP = get("ESP32_IP")
IDS_THRESHOLD = float(get("IDS_THRESHOLD", "0.70"))
DASHBOARD_USER = get("DASHBOARD_USER", "admin")
DASHBOARD_PASSWORD = get("DASHBOARD_PASSWORD", "change-moi")

# LISTE BLANCHE : ces IPs ne seront JAMAIS bloquées (administration + passerelle).
# Kali et l'ESP32 n'y figurent volontairement pas, sinon la démo de blocage échoue.
WHITELIST_IPS = {ip for ip in ("127.0.0.1", GATEWAY_IP, MAC_IP, ROUTER_IP) if ip}
