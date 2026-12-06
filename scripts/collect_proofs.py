"""Collecte les preuves du projet (sorties de commandes et pages web) dans captures/.

Lancé depuis le Mac : python3 scripts/collect_proofs.py <IP_PASSERELLE> [étiquette]
Produit captures/<étiquette>/preuves.md et des images PNG. Aucun mot de passe n'est enregistré.
"""
import base64
import os
import datetime
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GW = sys.argv[1]
TAG = sys.argv[2] if len(sys.argv) > 2 else datetime.datetime.now().strftime("%Y%m%d_%H%M")
OUT = ROOT / "captures" / TAG
OUT.mkdir(parents=True, exist_ok=True)
SSH = ["ssh", "-i", str(Path.home() / ".ssh/iot_lab"), "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", f"{os.environ.get('GW_USER', 'kali')}@{GW}"]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def remote(cmd, timeout=60):
    r = subprocess.run(SSH + [f"cd ~/iot-sec-lab && {cmd}"], capture_output=True, text=True, timeout=timeout)
    return (r.stdout + r.stderr).strip() or "(aucune sortie)"


def screenshot(html, name, size="1500,1100"):
    """Rend une page HTML enregistrée en image avec Chrome sans interface."""
    if not Path(CHROME).exists():
        return False
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "page.html"
        page.write_text(html.replace('http-equiv="refresh"', 'http-equiv="x-none"'))
        png = OUT / name
        try:
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}/profil",
                            f"--screenshot={png}", f"--window-size={size}", page.as_uri()],
                           capture_output=True, timeout=40)
        except subprocess.TimeoutExpired:
            pass
        return png.exists()


def fetch(url, auth=None):
    req = urllib.request.Request(url)
    if auth:
        req.add_header("Authorization", "Basic " + base64.b64encode(auth.encode()).decode())
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read().decode()


COMMANDS = [
    ("Système de la passerelle", "uname -srm; grep PRETTY /etc/os-release; ip -4 -br a show enp0s1"),
    ("Honeypots actifs (docker ps)", "docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'"),
    ("Télémétrie MQTT de la carte (18 s)", "timeout 18 mosquitto_sub -h localhost -t 'iot/#' -v; true"),
    ("Jeu de données", "wc -l logs/datasets/*.csv 2>/dev/null; head -4 $(ls logs/datasets/*.csv 2>/dev/null | head -1) 2>/dev/null"),
    ("Métriques du modèle", "cat logs/report/metrics.json 2>/dev/null"),
    ("Services IDS et dashboard", "systemctl is-active iot-ids iot-dashboard; true"),
    ("Dernières alertes IDS", "tail -n 5 logs/ids_alerts.jsonl 2>/dev/null"),
    ("Règles de blocage iptables", "sudo iptables -L DOCKER-USER -n; sudo iptables -L INPUT -n"),
    ("Honeypot Cowrie (Telnet / SSH)", "grep -E 'login|command' logs/cowrie/cowrie.json 2>/dev/null | tail -n 6 | cut -c1-260"),
    ("Honeypot caméra", "tail -n 6 logs/camera_honeypot.jsonl 2>/dev/null"),
]

doc = [f"# Preuves collectées — {datetime.datetime.now():%d/%m/%Y %H:%M}", ""]
for title, cmd in COMMANDS:
    try:
        output = remote(cmd)
    except subprocess.TimeoutExpired:
        output = "(délai dépassé)"
    doc += [f"## {title}", "```text", output[:5000], "```", ""]
    print("collecté :", title)

try:
    if screenshot(fetch(f"http://{GW}:8080/"), "camera_honeypot.png", "900,600"):
        doc += ["## Fausse caméra", "![caméra](camera_honeypot.png)", ""]
except Exception as exc:
    print("caméra indisponible :", exc)

try:  # identifiants lus sur la passerelle, jamais écrits sur disque
    env = dict(line.split("=", 1) for line in remote("grep ^DASHBOARD_ lab.env").splitlines())
    html = fetch(f"http://{GW}:5000/", f"{env['DASHBOARD_USER']}:{env['DASHBOARD_PASSWORD']}")
    if screenshot(html, "dashboard.png"):
        doc += ["## Dashboard", "![dashboard](dashboard.png)", ""]
except Exception as exc:
    print("dashboard indisponible :", exc)

for name in ("confusion_matrix.png", "feature_importance.png", "shap_summary.png"):
    r = subprocess.run(["scp", "-q", "-i", str(Path.home() / ".ssh/iot_lab"), "-o", "BatchMode=yes",
                        f"{os.environ.get('GW_USER', 'kali')}@{GW}:iot-sec-lab/logs/report/{name}", str(OUT / name)], capture_output=True)
    if r.returncode == 0:
        doc += [f"## {name}", f"![{name}]({name})", ""]

(OUT / "preuves.md").write_text("\n".join(doc))
print("Terminé :", OUT)
