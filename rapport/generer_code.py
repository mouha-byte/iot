"""Annexe : tout le code et toute la configuration -> rapport/Rapport_Code_et_Configuration.pdf
    python3 rapport/generer_code.py
Les fichiers secrets (secrets.h, lab.env) ne sont jamais lus : seuls leurs modèles sont inclus.
"""
import html
import runpy
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
base = runpy.run_path(str(ROOT / "rapport" / "generer_rapport.py"))
tab, CSS = base["tab"], base["CSS"]
AUTEUR, ENSEIGNANT = base["AUTEUR"], base["ENSEIGNANT"]
OUT = ROOT / "rapport" / "Rapport_Code_et_Configuration.pdf"
FORBIDDEN = {"secrets.h", "lab.env"}

GROUPS = [
 ("A", "Raspberry Pi 4 — la passerelle", "Tout ce code s'exécute sur le Raspberry Pi (les pièges dans Docker, le reste dans un environnement Python).", [
  ("docker-compose.yml", "Lance les trois pièges Docker : Cowrie, Mosquitto et la fausse caméra."),
  ("mosquitto/config/mosquitto.conf", "Configuration du broker MQTT (accès anonyme volontaire, c'est un piège)."),
  ("camera_honeypot/Dockerfile", "Image Docker de la fausse caméra."),
  ("camera_honeypot/app.py", "Fausse caméra IP : page de connexion piège qui journalise chaque essai."),
  ("requirements.txt", "Bibliothèques Python de la passerelle."),
  ("ids/config.py", "Lecture de lab.env, chemins et liste blanche."),
  ("ids/extract_features.py", "Transforme les paquets en 7 variables par adresse et par tranche de 2 s."),
  ("ids/train_ids.py", "Entraîne la forêt aléatoire, calcule les mesures et les graphiques."),
  ("ids/shap_utils.py", "Compatibilité des versions de SHAP."),
  ("ids/firewall.py", "Blocage et déblocage avec iptables (INPUT et DOCKER-USER)."),
  ("ids/ids_realtime.py", "IDS temps réel : observe, décide, explique, bloque."),
  ("dashboard/dashboard.py", "Tableau de bord web Flask protégé par mot de passe."),
  ("scripts/setup_rpi.sh", "Installation de Docker, Python et des bibliothèques."),
  ("scripts/capture.sh", "Capture étiquetée du trafic et extraction des variables."),
  ("scripts/demo.sh", "Démarre, arrête et surveille l'IDS et le tableau de bord."),
  ("scripts/unblock_all.py", "Retire tous les blocages posés par l'IDS."),
  ("lab.env.example", "Modèle de configuration : interface, adresses, seuil, identifiants."),
 ]),
 ("B", "ESP8266 et ESP32 — les objets connectés", "Le même programme fonctionne sur les deux cartes ; seul le paquet de la carte change à la compilation.", [
  ("esp32/esp32_iot_node/esp32_iot_node.ino", "Programme des cartes : mesures MQTT toutes les 5 s et mode « objet piraté »."),
  ("esp32/esp32_iot_node/secrets.example.h", "Modèle du fichier secrets.h (Wi-Fi et adresse de la passerelle)."),
 ]),
 ("C", "Kali Linux — la machine virtuelle attaquante", "Ces deux fichiers sont copiés sur la machine Kali ; ils visent uniquement la passerelle du laboratoire.", [
  ("scripts/kali_attacks.sh", "Six scénarios d'attaque contrôlés."),
  ("scripts/mqtt_flood.py", "Flood de messages MQTT."),
 ]),
 ("D", "Mac — administration et tests", "Ces scripts sont lancés depuis le Mac, avec un accès SSH par clé vers le Pi et Kali.", [
  ("scripts/test_demo.sh", "Test de bout en bout court."),
  ("scripts/test_global.sh", "Scénario de test global : deux cartes, Kali, isolement et déblocage."),
  ("scripts/collect_proofs.py", "Collecte les preuves (sorties de commandes, captures du tableau de bord)."),
 ]),
]

BOARD_CONFIG = [
 ("Raspberry Pi 4 Model B (2 Go)", "Raspberry Pi OS Lite 64 bits (Debian 12), utilisateur <code>pi</code>, Wi-Fi <code>wlan0</code>, SSH par clé"),
 ("NodeMCU ESP8266", "carte « NodeMCU 1.0 (ESP-12E) » (<code>esp8266:esp8266:nodemcuv2</code>), cœur Arduino 3.1.2, PubSubClient 2.8, 115200 bauds"),
 ("ESP32", "carte « ESP32 Dev Module » (<code>esp32:esp32:esp32</code>), cœur Arduino 2.0.17, vitesse d'envoi 115200"),
]
VM_CONFIG = [
 ("Machine virtuelle Kali", "Kali Linux 2026.3 ARM64, 2 cœurs, 3 Go de mémoire, disque 32 Go, réseau Bridged sur <code>en0</code>, utilisateur <code>kali</code>"),
 ("Machine virtuelle debian (passerelle de développement)", "Debian 13 ARM64, 4 cœurs, 4 Go, disque 32 Go, Bridged sur <code>en0</code> ; remplacée par le Raspberry Pi pour les résultats finaux"),
 ("Hôte", "Mac Apple M3 Pro, 18 Go, UTM 5.0.8 (moteur QEMU, sans Apple Virtualization)"),
]
NETWORK = [("Partage de connexion du téléphone", "Wi-Fi 2,4 GHz, sous-réseau 10.52.126.0/24", ".49"), ("Raspberry Pi", "wlan0", ".102"), ("Kali", "Bridged", ".253"),
           ("ESP8266", "Wi-Fi", ".144"), ("ESP32", "Wi-Fi", ".99"), ("Mac", "en0", ".252")]
PORTS = [("23", "Cowrie (faux Telnet)"), ("2222", "Cowrie (faux SSH)"), ("1883", "Mosquitto (MQTT)"), ("8080", "fausse caméra IP"), ("5000", "tableau de bord"), ("22", "vrai SSH d'administration du Pi")]
LABENV = """# lab.env réel sur le Raspberry Pi (valeurs du 7 décembre 2026, mots de passe retirés)
IFACE=wlan0
GATEWAY_IP=10.52.126.102
MAC_IP=10.52.126.252
ROUTER_IP=10.52.126.49
KALI_IP=10.52.126.253
ESP32_IP=10.52.126.144        # adresse de la carte suivie par capture.sh (ici l'ESP8266)
IDS_THRESHOLD=0.70
DASHBOARD_USER=admin
DASHBOARD_PASSWORD=<mot de passe généré, non publié>"""
SYSTEM_CMDS = """# --- Raspberry Pi : réglages système ---
sudo iw wlan0 set power_save off                        # évite les coupures Wi-Fi de la passerelle
echo 'pi ALL=(ALL) NOPASSWD:ALL' | sudo tee /etc/sudoers.d/lab    # TEMPORAIRE (laboratoire) : à supprimer ensuite

# --- Mac : clé SSH de laboratoire et accès aux machines ---
ssh-keygen -t ed25519 -f ~/.ssh/iot_lab -N ""
ssh-copy-id -i ~/.ssh/iot_lab.pub pi@IP_PI
ssh-copy-id -i ~/.ssh/iot_lab.pub kali@IP_KALI

# --- Mac : programmation des cartes (arduino-cli) ---
arduino-cli core install esp8266:esp8266 --additional-urls https://arduino.esp8266.com/stable/package_esp8266com_index.json
arduino-cli core install esp32:esp32@2.0.17 --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli lib install PubSubClient
arduino-cli compile -u -p PORT -b esp8266:esp8266:nodemcuv2 esp32/esp32_iot_node
arduino-cli compile -u -p PORT -b esp32:esp32:esp32:UploadSpeed=115200 esp32/esp32_iot_node

# --- Raspberry Pi : lancer le projet ---
./scripts/setup_rpi.sh && docker compose up -d && ./scripts/demo.sh start"""
TEARDOWN = """# Après la démonstration (à faire sur chaque machine)
sudo rm /etc/sudoers.d/lab      # retire l'accès administrateur sans mot de passe
rm ~/.ssh/iot_lab ~/.ssh/iot_lab.pub   # sur le Mac : supprime la clé de laboratoire"""


def pre(text):
    lines = text.expandtabs(4).rstrip("\n").split("\n")
    return '<div class="code">' + "".join(f'<div class="l"><i>{n}</i><span>{html.escape(l) or " "}</span></div>' for n, l in enumerate(lines, 1)) + "</div>"


def lang(name):
    return {"py": "Python", "sh": "Bash", "ino": "C++ (Arduino)", "yml": "YAML", "conf": "Mosquitto", "txt": "texte", "example": "texte", "h": "C++"}.get(name.rsplit(".", 1)[-1], "texte")


total_files = total_lines = 0
sections = []
toc_rows = []
for letter, title, intro, files in GROUPS:
    body = f'<h2>{letter}. {title}</h2><p>{intro}</p>'
    for rel, desc in files:
        assert Path(rel).name not in FORBIDDEN, rel
        text = (ROOT / rel).read_text()
        n = len(text.splitlines())
        total_files += 1; total_lines += n
        toc_rows.append([letter, f"<code>{rel}</code>", desc, str(n)])
        body += f'<h3><code>{rel}</code></h3><p class="meta">{desc} — {lang(rel)}, {n} lignes</p>{pre(text)}'
    sections.append(body)

BODY = f"""
<section class="cover"><p class="kicker">Programmation IoT — Projet 10</p>
<h1>Annexe : code source et configuration</h1>
<p class="sub">Honeypot IoT et détection d'intrusion par IA sur passerelle Raspberry Pi</p>
<p><b>Auteurs :</b> {AUTEUR}<br><b>Encadrante :</b> {ENSEIGNANT}<br><b>Date :</b> décembre 2026<br><b>Dépôt :</b> github.com/mouha-byte/iot</p>
<div class="summary"><h3>Contenu</h3><p>Ce document réunit le code de <b>chaque machine</b> du projet (Raspberry Pi, ESP8266, ESP32, Kali, Mac),
celui du <b>tableau de bord</b>, et toute la <b>configuration</b> : réseau, machines virtuelles, cartes, commandes d'installation.
{total_files} fichiers, {total_lines} lignes. Les mots de passe ne sont pas inclus : <code>secrets.h</code> et <code>lab.env</code> sont remplacés par leurs modèles.</p></div></section>

<h2>1. Vue d'ensemble</h2>
<p>Le projet compte trois « cartes » programmables : le <b>Raspberry Pi</b> (passerelle, la plus grosse partie du code) et les deux objets
connectés <b>ESP8266</b> et <b>ESP32</b> (un seul programme pour les deux). S'y ajoutent deux machines : Kali (attaquant, en machine virtuelle)
et le Mac (administration et tests).</p>
{tab(["Machine", "Rôle", "Code exécuté"], [["Raspberry Pi 4", "passerelle : pièges, IA, pare-feu, tableau de bord", "chapitre A (17 fichiers)"],
["ESP8266 et ESP32", "objets connectés", "chapitre B (programme commun)"], ["Kali (machine virtuelle)", "attaquant autorisé", "chapitre C"], ["Mac", "administration, tests, preuves", "chapitre D"]])}
<h3>Liste des fichiers</h3>
{tab(["", "Fichier", "Rôle", "Lignes"], toc_rows)}

<h2>2. Configuration</h2>
<h3>2.1 Matériel et logiciels</h3>
{tab(["Élément", "Configuration"], [list(x) for x in BOARD_CONFIG + VM_CONFIG])}
<h3>2.2 Réseau</h3>
{tab(["Appareil", "Interface", "Fin de l'adresse (10.52.126.x)"], [list(x) for x in NETWORK])}
<p class="legend">Les adresses sont attribuées automatiquement par le partage de connexion : elles changent d'un réseau à l'autre.
Dans ce cas il faut corriger <code>lab.env</code> sur le Pi et <code>secrets.h</code> (puis reprogrammer les cartes).</p>
<h3>2.3 Ports de la passerelle</h3>
{tab(["Port", "Service"], [list(x) for x in PORTS])}
<h3>2.4 Fichier lab.env du Raspberry Pi</h3>{pre(LABENV)}
<h3>2.5 Seuil et liste blanche</h3>
<p>Le seuil de blocage est <code>IDS_THRESHOLD=0.70</code>. La liste blanche (jamais bloquée) contient la passerelle, le Mac, le téléphone (routeur) et 127.0.0.1 :
elle est construite dans <code>ids/config.py</code> à partir de <code>lab.env</code>. Kali et les cartes n'y figurent volontairement pas.</p>
<h3>2.6 Commandes d'installation et d'exploitation</h3>{pre(SYSTEM_CMDS)}
{pre(TEARDOWN)}
<p class="legend">Les droits administrateur sans mot de passe et la clé SSH servent uniquement au laboratoire ; ils doivent être supprimés après la démonstration.</p>
{"".join(sections)}
"""

EXTRA = """
body { font-size: 10.5pt }
h2 { break-before: page } h2:first-of-type { break-before: auto }
.cover + h2 { break-before: page }
h3 { margin: 16px 0 4px } .meta { color:#4b5563; font-size:9pt; margin:0 0 6px }
.code { background:#f6f7f9; border:1px solid #d9dde3; border-radius:6px; padding:6px 0; font-family: Menlo, Consolas, monospace; font-size:7.4pt; line-height:1.38 }
.l { display:grid; grid-template-columns: 3.2em minmax(0,1fr); break-inside:avoid }
.l i { color:#9aa3ad; text-align:right; padding-right:10px; font-style:normal; user-select:none }
.l span { white-space:pre-wrap; overflow-wrap:anywhere; padding-right:8px }
"""
with tempfile.TemporaryDirectory() as tmp:
    page = Path(tmp) / "r.html"
    page.write_text(f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><style>{CSS}{EXTRA}</style></head><body>{BODY}</body></html>')
    OUT.unlink(missing_ok=True)
    try:
        subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", "--disable-gpu",
                        f"--user-data-dir={tmp}/profil", "--no-pdf-header-footer", f"--print-to-pdf={OUT}", page.as_uri()],
                       capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        pass
print("PDF :", OUT, f"({total_files} fichiers, {total_lines} lignes)") if OUT.exists() else print("Échec")
