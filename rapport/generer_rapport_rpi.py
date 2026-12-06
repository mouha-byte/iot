"""Rapport final détaillé (Raspberry Pi) -> rapport/Rapport_Projet10_RaspberryPi.pdf
    python3 rapport/generer_rapport_rpi.py
Placez les photos du matériel (JPEG ou PNG) dans rapport/photos/ : elles sont ajoutées au chapitre 4.
"""
import html
import runpy
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
base = runpy.run_path(str(ROOT / "rapport" / "generer_rapport.py"))
tab, fig, box, CSS = base["tab"], base["fig"], base["box"], base["CSS"]
AUTEUR, ENSEIGNANT = base["AUTEUR"], base["ENSEIGNANT"]
IMG = ROOT / "docs" / "images" / "raspberry_pi"
MAT = ROOT / "docs" / "images" / "materiel"
OUT = ROOT / "rapport" / "Rapport_Projet10_RaspberryPi.pdf"


def note(t, text):
    return f'<div class="note"><b>{t}</b><br>{text}</div>'


def tip(text):
    return f'<div class="tip">{text}</div>'


def arrow(x1, y1, x2, y2, c="#6b7280"):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="2.4" marker-end="url(#m)"/>'


def svg(h, body):
    return (f'<svg viewBox="0 0 700 {h}" width="100%" font-family="Helvetica,Arial"><defs><marker id="m" markerWidth="7" '
            f'markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0 L7 3.5 L0 7 z" fill="#6b7280"/></marker></defs>{body}</svg>')


ARCHI = svg(330, box(230, 20, 240, 290, "Raspberry Pi 4 — passerelle", ["Raspberry Pi OS Lite 64 bits, Wi-Fi", "", "1. Pièges (Docker)",
    "   faux Telnet / SSH : 23, 2222", "   fausse caméra : 8080", "2. Messagerie MQTT : 1883", "3. Détecteur IA (IDS)",
    "4. Pare-feu iptables", "5. Tableau de bord : 5000"], "#1d4ed8")
    + box(10, 30, 160, 96, "ESP8266 (.144)", ["objet connecté n°1", "mesures toutes les 5 s", "bouton FLASH"], "#b45309")
    + box(10, 200, 160, 96, "ESP32 (.99)", ["objet connecté n°2", "mesures toutes les 5 s", "bouton BOOT"], "#b45309")
    + box(530, 30, 160, 96, "Kali Linux (.253)", ["attaquant du", "laboratoire (VM)"], "#b91c1c")
    + box(530, 200, 160, 96, "Mac (.252)", ["administration SSH", "tableau de bord", "(liste blanche)"], "#047857")
    + arrow(170, 78, 228, 110) + arrow(170, 248, 228, 220) + arrow(530, 78, 472, 110, "#b91c1c") + arrow(530, 248, 472, 220))

STEPS = [("Observer", ["écoute du Wi-Fi", "pendant 2 s"], "#1d4ed8"), ("Résumer", ["7 nombres par", "adresse IP"], "#1d4ed8"),
         ("Décider", ["score de l'IA", "entre 0 et 1"], "#7c3aed"), ("Expliquer", ["SHAP : les 3", "raisons"], "#7c3aed"),
         ("Bloquer", ["si score >= 0,70 :", "pare-feu + alerte"], "#b91c1c")]
FLOW = svg(120, "".join(box(4 + i * 140, 10, 124, 100, t, l, c) + (arrow(128 + i * 140, 60, 143 + i * 140, 60) if i < 4 else "")
                        for i, (t, l, c) in enumerate(STEPS)))

PHASES = [("1. Étude", "menaces, éthique"), ("2. Labo", "Pi, cartes, Kali"), ("3. Pièges", "Docker"), ("4. Collecte", "captures"),
          ("5. Modèle", "entraînement"), ("6. Temps réel", "IDS, pare-feu"), ("7. Doc", "rapport, démo")]
TIMELINE = svg(110, "".join(box(2 + i * 99.5, 14, 92, 82, t, [l], "#1d4ed8") for i, (t, l) in enumerate(PHASES)))


def dev(x, y, w, h, title, lines, color, fill="#ffffff"):
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{color}" stroke-width="1.8"/>'
    out += f'<text x="{x+10}" y="{y+19}" font-size="12.5" font-weight="700" fill="{color}">{title}</text>'
    return out + "".join(f'<text x="{x+10}" y="{y+36+i*15}" font-size="10.5" fill="#1f2937">{l}</text>' for i, l in enumerate(lines))


def wire(x1, y1, x2, y2, label="", dash=False, c="#374151"):
    d = ' stroke-dasharray="6 5"' if dash else ""
    t = f'<text x="{(x1+x2)/2+4}" y="{(y1+y2)/2-4}" font-size="10" fill="{c}">{label}</text>' if label else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="2"{d}/>' + t


HW = svg(436, '<rect x="2" y="250" width="696" height="182" rx="12" fill="#f3f4f6" stroke="#9ca3af"/>'
    '<text x="14" y="270" font-size="11.5" fill="#374151">Mac Apple M3 Pro (macOS)</text>'
    + dev(232, 4, 236, 58, "Téléphone : partage de connexion", ["Wi-Fi 2,4 GHz, réseau 10.52.126.x"], "#7c3aed")
    + dev(2, 108, 300, 112, "Raspberry Pi 4 Model B (2 Go)", ["processeur ARM 64 bits, Wi-Fi intégré", "microSD : Raspberry Pi OS Lite 64 bits", "Docker : Cowrie, Mosquitto, caméra", "IDS, pare-feu, tableau de bord", "alimentation USB-C 5 V / 3 A"], "#1d4ed8", "#eff6ff")
    + dev(420, 108, 132, 80, "NodeMCU ESP8266", ["Wi-Fi 2,4 GHz", "bouton FLASH", "LED GPIO 2"], "#b45309")
    + dev(566, 108, 132, 80, "Carte ESP32", ["Wi-Fi 2,4 GHz", "bouton BOOT", "LED GPIO 2"], "#b45309")
    + dev(16, 282, 300, 66, "UTM : machine virtuelle Kali", ["Kali Linux 2026.3 ARM64, 2 cœurs, 3 Go", "carte réseau en mode Bridged (en0)"], "#b91c1c")
    + dev(16, 356, 300, 62, "Terminal, navigateur, arduino-cli", ["SSH vers le Pi, tableau de bord,", "programmation des cartes"], "#047857")
    + dev(420, 316, 132, 70, "Port USB 1", ["câble de données", "alimentation + code"], "#6b7280", "#fafafa")
    + dev(566, 316, 132, 70, "Port USB 2", ["câble de données", "alimentation + code"], "#6b7280", "#fafafa")
    + wire(486, 188, 486, 316, "USB") + wire(632, 188, 632, 316, "USB")
    + wire(262, 62, 152, 108, "Wi-Fi", True, "#7c3aed") + wire(420, 62, 486, 108, "", True, "#7c3aed")
    + wire(452, 62, 632, 108, "", True, "#7c3aed") + wire(350, 62, 350, 250, "Wi-Fi", True, "#7c3aed"))

photo_files = sorted(p for p in (ROOT / "rapport" / "photos").glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
PHOTOS = "".join(fig(p, html.escape(p.stem.replace("_", " ")), "photo") for p in photo_files) or \
    '<p class="todo">[Photo du montage du laboratoire à placer dans rapport/photos/ : elle apparaîtra ici après régénération.]</p>'

OK, NO, PART = '<span class="ok">Réalisé</span>', '<span class="no">Non réalisé</span>', '<span class="part">Partiel</span>'

BODY = f"""
<section class="cover"><p class="kicker">Programmation IoT — Projet 10</p>
<h1>Honeypot IoT et détection d'intrusion par IA sur passerelle Raspberry Pi</h1>
<p class="sub">Rapport final — IoT Honeypot + ML-based Intrusion Detection</p>
<p><b>Auteur :</b> {AUTEUR}<br><b>Enseignant :</b> {ENSEIGNANT}<br><b>Date :</b> décembre 2026<br><b>Code :</b> github.com/mouha-byte/iot</p>
<div class="summary"><h3>Résumé</h3><p>Un Raspberry Pi 4 joue le rôle de passerelle de sécurité pour deux objets connectés réels
(ESP8266 et ESP32). Il attire les attaquants avec trois faux services (Telnet/SSH, MQTT ouvert, caméra web), enregistre tout,
reconnaît les comportements anormaux grâce à une forêt aléatoire entraînée sur ses propres captures, explique chaque alerte avec
SHAP et isole automatiquement la machine fautive avec <code>iptables</code>. Entraîné sur 376 tranches de trafic, le modèle
obtient un F1 de 89,4 % ± 18,1 en validation croisée. En direct, le test global réussit 23 vérifications sur 23 : six types
d'attaque depuis Kali et le flood de chacune des deux cartes ont été détectés et bloqués, sans bloquer les autres appareils.</p></div></section>

<section class="toc"><h2>Sommaire</h2>
<ol><li>Introduction et contexte</li><li>Étude des menaces IoT et cadre éthique</li><li>Conformité au cahier des charges</li>
<li>Matériel et photos</li><li>Architecture</li><li>Mise en place du laboratoire</li><li>Les honeypots</li>
<li>La détection par IA</li><li>La réponse et le tableau de bord</li><li>Parcours de test</li><li>Résultats</li>
<li>Difficultés rencontrées</li><li>Guide de bonnes pratiques de sécurisation des objets</li><li>Limites et perspectives</li>
<li>Sécurité et vie privée</li><li>Guide pas à pas pour débutant</li><li>Conclusion</li></ol>
<p>Annexes : commandes, organisation du code, exemple d'alerte, glossaire.</p></section>

<h2>1. Introduction et contexte</h2>
<p>Les objets connectés (caméras, prises, capteurs, thermostats) sont de petits ordinateurs reliés au réseau. Ils sont souvent
livrés avec des mots de passe par défaut, des services inutiles ouverts et des mises à jour rares. Ils sont devenus la cible
numéro un des <b>botnets</b>, des réseaux de machines infectées contrôlées à distance. Le plus connu, <b>Mirai</b> (2016),
a recruté des centaines de milliers de caméras et d'enregistreurs en essayant une soixantaine de couples identifiant / mot de
passe sur Telnet, puis s'en est servi pour des attaques par déni de service. Ses successeurs reprennent la même méthode.</p>
<p>La cybersécurité IoT est donc une compétence très demandée. Le <b>Cyber Resilience Act</b> européen impose désormais la
sécurité dès la conception des produits connectés.</p>
{note("Une image pour comprendre le projet", "Le Raspberry Pi est le gardien d'un immeuble. Il reçoit le courrier des habitants (les mesures des cartes), installe de fausses portes pour repérer les cambrioleurs (les pièges), remarque les comportements étranges (l'IA), explique pourquoi (SHAP) et ferme la porte au fautif (le pare-feu).")}
<h3>Objectifs</h3>
<ul><li>Déployer, dans un réseau de laboratoire isolé, un honeypot imitant des objets IoT vulnérables (caméra, broker MQTT, Telnet).</li>
<li>Collecter les attaques simulées et entraîner un système de détection d'intrusion embarqué sur la passerelle.</li>
<li>Isoler automatiquement un objet compromis et afficher les attaques dans un tableau de bord.</li>
<li>Option : expliquer chaque alerte à l'administrateur (SHAP).</li></ul>
<h3>Démarche suivie</h3>{TIMELINE}
<p class="legend">Figure 1 — Les sept étapes du projet, de l'étude des menaces à la soutenance.</p>

<h2>2. Étude des menaces IoT et cadre éthique</h2>
<h3>2.1 Pourquoi les objets sont vulnérables</h3>
{tab(["Faiblesse", "Exemple", "Conséquence"], [["Identifiants par défaut", "admin / admin, root / 12345", "prise de contrôle immédiate"],
["Services inutiles ouverts", "Telnet, interface web d'administration", "porte d'entrée pour les attaquants"],
["Protocoles sans chiffrement", "MQTT ou HTTP en clair", "lecture et modification des messages"],
["Mises à jour absentes ou non signées", "micrologiciel jamais mis à jour", "failles connues jamais corrigées"],
["Peu de ressources", "processeur et mémoire limités", "impossible d'installer un antivirus sur l'objet"]])}
<h3>2.2 Les attaques reproduites dans le laboratoire</h3>
{tab(["Attaque", "Principe", "Outil utilisé", "Trace réseau typique"], [
["Scan de ports", "essayer de nombreuses portes pour trouver les services ouverts", "nmap", "beaucoup de SYN vers beaucoup de ports"],
["Brute-force Telnet / SSH", "essayer des listes d'identifiants (méthode de Mirai)", "hydra", "connexions répétées sur 23 ou 2222"],
["Brute-force web", "essayer des mots de passe sur la page de la caméra", "hydra", "nombreuses requêtes sur 8080"],
["Sondage d'URL", "demander des fichiers sensibles (/admin, /.env)", "curl", "requêtes vers des chemins inconnus"],
["Flood MQTT", "inonder la messagerie de faux ordres", "script Python", "rafale de paquets vers 1883"],
["Objet compromis", "une carte se met à envoyer des rafales", "bouton FLASH / BOOT", "débit anormal depuis une carte"]])}
<h3>2.3 Cadre éthique</h3>
<p>Toutes les attaques visent <b>uniquement les machines du laboratoire</b>, sur un réseau Wi-Fi personnel (partage de connexion
d'un téléphone) sans autre appareil. Aucun service n'est exposé à Internet. Lancer ces outils contre un réseau ou un appareil sans
autorisation est illégal. Les identifiants utilisés sont fictifs ; les journaux sont effacés après la démonstration.</p>

<h2>3. Conformité au cahier des charges</h2>
<p>Le tableau compare chaque exigence du sujet à ce qui a été réalisé.</p>
{tab(["Exigence du sujet", "État", "Ce qui a été fait"], [
["Objets IoT réels (ESP32)", OK, "un ESP32 et un ESP8266 (même programme)"], ["Passerelle Raspberry Pi", OK, "Raspberry Pi 4 Model B, Raspberry Pi OS 64 bits"],
["Machine attaquante Kali", OK, "Kali Linux 2026.3 en machine virtuelle"], ["Réseau isolé", OK, "partage de connexion dédié, aucun service exposé à Internet"],
["Faux Telnet / SSH", OK, "Cowrie dans Docker (ports 23 et 2222)"], ["MQTT ouvert", OK, "Mosquitto anonyme (port 1883)"],
["Interface web de caméra", OK, "fausse page NetCam (port 8080)"], ["Journalisation complète", OK, "journaux JSON de chaque piège et de chaque alerte"],
["Extraction de caractéristiques de flux", OK, "7 variables par adresse et par tranche de 2 s"], ["Random Forest", OK, "100 arbres, profondeur 10"],
["XGBoost", NO, "non comparé"], ["Jeu public (CICIoT2023, TON_IoT)", NO, "seules les données du laboratoire ont été utilisées"],
["Données du laboratoire", OK, "376 tranches capturées sur le Pi"], ["Déploiement sur la passerelle, alertes temps réel", OK, "IDS en service sur le Pi"],
["Isolement automatique (pare-feu)", OK, "iptables INPUT et DOCKER-USER"], ["Tableau de bord des attaques", OK, "Flask, port 5000, protégé par mot de passe"],
["Suricata", NO, "remplacé par un IDS maison basé sur Scapy"], ["Laboratoire reproductible (Docker)", PART, "pièges en Docker ; IDS installé par script"],
["Mesures précision, rappel, latence", OK, "chapitre 11"], ["Guide de bonnes pratiques", OK, "chapitre 13"],
["Option : explicabilité SHAP", OK, "trois raisons affichées pour chaque alerte"]])}
{note("Écarts", "Trois éléments du sujet n'ont pas été réalisés : la comparaison avec XGBoost, l'utilisation d'un jeu de données public et l'outil Suricata. Ils figurent dans les perspectives (chapitre 14).")}

<h2>4. Matériel et photos</h2>
<h3>4.1 Liste du matériel</h3>
{tab(["Élément", "Rôle", "Doit apparaître sur la photo"], [["Raspberry Pi 4 Model B (2 Go) et son alimentation", "passerelle", "oui"],
["Carte microSD (Raspberry Pi OS)", "système du Pi", "dans le Pi"], ["NodeMCU ESP8266", "objet connecté n°1", "oui"],
["Carte ESP32", "objet connecté n°2", "oui"], ["Câbles USB de données", "alimentation et programmation des cartes", "oui"],
["Mac Apple M3 Pro", "administration, machine virtuelle Kali, tableau de bord", "oui, écran allumé si possible"],
["Téléphone (partage de connexion)", "réseau Wi-Fi du laboratoire", "oui"]])}
<h3>4.2 Architecture matérielle</h3>{HW}
<p class="legend">Figure — Liaisons physiques : les cartes sont alimentées et programmées en USB par le Mac ; tous les appareils
communiquent par le Wi-Fi du téléphone (traits pointillés) ; Kali est une machine virtuelle à l'intérieur du Mac.</p>
<h3>4.3 Photos des composants (illustrations)</h3>
<p>Ces photos montrent les modèles de cartes utilisés. Ce ne sont pas des photos du montage du laboratoire.</p>
<div class="row">{fig(MAT / "raspberry_pi_4.jpg", "Raspberry Pi 4 Model B — photo : Laserlicht, Wikimedia Commons, licence CC BY-SA 4.0")}
{fig(MAT / "nodemcu_esp8266.jpg", "NodeMCU ESP8266 — photo : Vowstar, Wikimedia Commons, licence CC BY-SA 4.0")}</div>
{fig(MAT / "esp32_devboard.jpg", "Carte de développement ESP32 — photo : Edwiyanto, Wikimedia Commons, licence CC BY-SA 4.0", "esp")}
<h3>4.4 Photos du montage</h3>
{PHOTOS}
<p class="legend">Sur chaque photo, vérifier la présence des éléments ci-dessus : les deux cartes branchées, le Raspberry Pi alimenté,
le Mac et le téléphone. Le mot de passe Wi-Fi et celui du tableau de bord ne doivent pas être visibles.</p>

<h2>5. Architecture</h2>{ARCHI}
<p class="legend">Figure 2 — Les cinq composants, reliés par le Wi-Fi du partage de connexion (les adresses sont en 10.52.126.x).</p>
{tab(["Composant", "Adresse", "Configuration"], [
["Raspberry Pi 4 Model B", ".102", "Raspberry Pi OS Lite 64 bits (Debian 12), Wi-Fi <code>wlan0</code>, Docker 29.10"],
["ESP8266 (NodeMCU)", ".144", "message MQTT toutes les 5 s ; FLASH = mode « objet piraté »"], ["ESP32", ".99", "même programme ; BOOT = mode « objet piraté »"],
["Kali Linux (VM sur le Mac)", ".253", "nmap, hydra, script de flood MQTT"], ["Mac Apple M3 Pro", ".252", "SSH, navigateur ; liste blanche"],
["Téléphone", ".49", "partage de connexion ; liste blanche"]])}
<h3>Les relations entre composants</h3>
{tab(["De → vers", "Ce qui circule", "But"], [["Cartes → Pi", "messages MQTT toutes les 5 s", "trafic normal à laisser passer"],
["Cartes → Pi (après le bouton)", "rafales de messages", "simuler un objet piraté"], ["Kali → Pi", "scans, mots de passe, flood", "trafic d'attaque"],
["Pi → Mac", "tableau de bord", "supervision"], ["Mac → Pi", "SSH", "installation et commandes"], ["Pi → attaquant", "plus rien après blocage", "isolement"]])}
<p>Les mesures envoyées par les cartes (température, humidité) sont <b>simulées</b> : elles servent uniquement à produire un
trafic normal et régulier, comme celui d'un vrai capteur.</p>

<h2 class="nb">6. Mise en place du laboratoire</h2>
<h3>6.1 Le réseau</h3>
<p>Un téléphone partage sa connexion en Wi-Fi 2,4 GHz (les cartes ne gèrent pas le 5 GHz). Le Mac, le Raspberry Pi et les cartes
s'y connectent. La machine virtuelle Kali est reliée en mode « Bridged » : elle obtient sa propre adresse sur ce réseau.</p>
<h3>6.2 Le Raspberry Pi</h3>
{tab(["#", "Étape", "Détail"], [["1", "Système", "Raspberry Pi OS Lite 64 bits avec SSH et Wi-Fi, préparés avec Raspberry Pi Imager"],
["2", "Connexion", "Pi trouvé sur le réseau (raspberrypi.local), accès SSH par clé"],
["3", "Installation", "<code>scripts/setup_rpi.sh</code> : Docker, Python, scikit-learn, SHAP, Scapy"],
["4", "Configuration", "<code>lab.env</code> : interface <code>wlan0</code>, adresses, liste blanche, mot de passe du tableau de bord ; économie d'énergie Wi-Fi désactivée"],
["5", "Pièges", "<code>docker compose up -d</code> ; ports vérifiés depuis le Mac et depuis Kali"],
["6", "Cartes", "adresse du Pi écrite dans <code>secrets.h</code>, programme téléversé avec arduino-cli"],
["7", "Données et IA", "captures sur le Pi puis entraînement (<code>ids/train_ids.py</code>)"],
["8", "Démonstration", "<code>./scripts/demo.sh start</code> lance pièges, IDS et tableau de bord"]])}
<h3>6.3 Les cartes</h3>
<p>Le même programme Arduino fonctionne sur l'ESP8266 et l'ESP32. Il se connecte au Wi-Fi, puis au broker MQTT du Pi, et publie
un message toutes les 5 secondes. Un appui court sur le bouton <b>FLASH</b> (ESP8266) ou <b>BOOT</b> (ESP32) bascule en mode
« flood » : des rafales de 40 messages espacés de 15 ms, comme un objet infecté. Un second appui revient à la normale.
La LED indique l'état : éclair bref (envoi), clignotement rapide (flood), lent (hors ligne, par exemple après un blocage).</p>
<h3>6.4 Kali</h3>
<p>Le script <code>kali_attacks.sh</code> lance six scénarios, toujours vers l'adresse de la passerelle : <code>scan</code>, <code>telnet</code>,
<code>ssh</code>, <code>web</code>, <code>probe</code> et <code>mqtt</code>.</p>

<h2>7. Les honeypots</h2>
{tab(["Piège", "Port", "Ce que croit l'attaquant", "Ce qui est enregistré"], [["Cowrie", "23, 2222", "un vrai serveur Telnet / SSH", "identifiants essayés, commandes tapées"],
["Fausse caméra NetCam", "8080", "l'interface d'une caméra IP", "visites, identifiants, chemins sondés"], ["Mosquitto", "1883", "une messagerie sans mot de passe", "connexions et messages"]])}
<p>Chaque piège tourne dans son propre conteneur Docker : si l'un est compromis, le reste du Raspberry Pi ne l'est pas. Les
journaux sont écrits au format JSON (un événement par ligne), ce qui permet au tableau de bord de les afficher.</p>
{fig(IMG / "camera_honeypot.png", "Figure 3 — La fausse caméra : aucun mot de passe ne fonctionne, chaque essai est enregistré", "small")}
{tab(["Journal", "Exemple d'événement relevé pendant les tests"], [["Cowrie", "connexion de 10.52.126.253, essai réussi « admin / admin » (Cowrie accepte volontairement pour observer la suite)"],
["Caméra", "10.52.126.253 demande /admin, /.env, /config.bin"], ["IDS", "alerte 10.52.126.253, score 1,00, Kali isolée"]])}

<h2>8. La détection par IA</h2>
<h3>8.1 Le principe</h3>{FLOW}
<p class="legend">Figure 4 — La boucle de l'IDS, exécutée en continu.</p>
<h3>8.2 Les caractéristiques extraites</h3>
{tab(["Variable", "Signification", "Pourquoi elle aide"], [["pkt_count", "nombre de paquets", "un flood ou un scan en envoie beaucoup"],
["byte_count", "volume en octets", "même idée, en volume"], ["avg_pkt_len", "taille moyenne", "les SYN d'un scan sont très petits"],
["syn_count", "ouvertures de connexion", "un scan en fait des centaines"], ["unique_dst_ports", "ports différents visés", "un scan en vise beaucoup"],
["has_mqtt_port", "port 1883 visé", "distingue le trafic MQTT"], ["has_honeypot_port", "port piège visé", "un appareil normal n'y va pas"]])}
<p>Les paquets sont regroupés par adresse source et par tranche de 2 secondes. Seul le trafic du réseau local destiné à la
passerelle est analysé.</p>
<h3>8.3 Les données et l'entraînement</h3>
<p>Chaque capture ne garde que les paquets <b>émis par un appareil précis</b> : l'étiquette (normal ou attaque) est donc sûre.
Le modèle est une <b>forêt aléatoire</b> de 100 arbres de décision (profondeur maximale 10, classes pondérées). Elle est rapide
sur un petit processeur, demande peu de données et peut être expliquée. 75 % des tranches servent à apprendre, 25 % à tester ;
une validation croisée à 5 découpages mesure la stabilité.</p>
<h3>8.4 L'explication des alertes (SHAP)</h3>
<p>Pour chaque alerte, SHAP calcule la contribution de chaque variable à la décision. Exemple réel relevé sur le Pi pendant un
scan de Kali : <b>pkt_count = 2124</b> (+0,185), <b>byte_count = 123 172</b> (+0,137), <b>syn_count = 2119</b> (+0,108).
Autrement dit : « bloqué parce que beaucoup de paquets, beaucoup de volume et beaucoup d'ouvertures de connexion ».</p>
{fig(IMG / "shap_summary.png", "Figure 5 — Contributions SHAP de chaque variable à la classe « attaque »", "medium")}

<h2 class="nb">9. La réponse et le tableau de bord</h2>
<p>Quand le score atteint <b>0,70</b>, l'IDS ajoute une règle <code>DROP</code> pour l'adresse fautive dans deux chaînes du pare-feu :</p>
<pre>iptables -I INPUT 1 -s ADRESSE -j DROP
iptables -I DOCKER-USER 1 -s ADRESSE -j DROP</pre>
<p>La chaîne <code>INPUT</code> protège les services du Pi ; <code>DOCKER-USER</code> protège les pièges, car le trafic vers les conteneurs
Docker passe par une autre chaîne. Le Mac, le téléphone et le Pi lui-même sont sur une <b>liste blanche</b> et ne sont jamais
bloqués. Le tableau de bord, protégé par mot de passe, affiche l'état de l'IDS, les alertes avec leurs raisons SHAP, les adresses
isolées (bouton « Débloquer »), les messages MQTT en direct et les journaux des pièges.</p>
{fig(IMG / "dashboard.png", "Figure 6 — Tableau de bord du Raspberry Pi pendant une attaque : alerte expliquée, Kali isolée, messages des cartes", "wide")}

<h2>10. Parcours de test</h2>
<p>Le script <code>scripts/test_global.sh</code>, lancé depuis le Mac, enchaîne les tests et affiche <b>[OK]</b> ou <b>[ECHEC]</b>.
Les tests 11 et 12 demandent d'appuyer sur un bouton.</p>
{tab(["#", "Test", "Action", "Résultat attendu", "Obtenu"], [
["1", "Pièges", "vérifier les conteneurs", "3 conteneurs actifs", "OK"], ["2", "Services", "vérifier IDS et tableau de bord", "les deux actifs", "OK"],
["3", "Ports", "tester 23, 2222, 1883, 8080, 5000", "tous ouverts", "OK"], ["4", "Protection", "ouvrir le tableau de bord sans mot de passe", "refus (401)", "OK"],
["5", "Normal", "laisser les cartes 60 s", "les deux émettent, aucun blocage", "OK"],
["6", "Scan", "<code>kali_attacks.sh … scan</code>", "alerte, Kali isolée", "OK (1,00)"], ["7", "Web", "<code>… web</code>", "alerte, Kali isolée", "OK (1,00)"],
["8", "Sondage", "<code>… probe</code>", "alerte, Kali isolée", "OK (0,94)"], ["9", "MQTT, SSH, Telnet", "<code>… mqtt / ssh / telnet</code>", "alerte à chaque fois", "OK (1,00)"],
["10", "Sélectivité", "pendant le blocage de Kali", "les cartes continuent, Kali revient après déblocage", "OK"],
["11", "ESP8266 piraté", "appui sur FLASH", "ESP8266 isolé, l'ESP32 continue", "OK (1,00)"],
["12", "ESP32 piraté", "appui sur BOOT", "ESP32 isolé, l'ESP8266 continue", "OK (1,00)"],
["13", "Retour", "remise en mode normal puis déblocage", "la carte émet de nouveau, sans nouveau blocage", "OK"]])}
{note("Piège fréquent", "Une carte débloquée alors qu'elle est encore en mode flood est aussitôt rebloquée : c'est normal. Il faut d'abord la remettre en mode normal (second appui, ou bouton RST / EN).")}

<h2>11. Résultats</h2>
<h3>11.1 Données collectées sur le Raspberry Pi</h3>
{tab(["Capture", "Étiquette", "Tranches de 2 s"], [["ESP8266, fonctionnement normal", "normal", "100"], ["ESP32, fonctionnement normal", "normal", "110"],
["Administration depuis le Mac", "normal", "44"], ["Attaques depuis Kali", "attaque", "67"], ["ESP8266 en mode flood", "attaque", "55"], ["<b>Total</b>", "254 normales, 122 attaques", "<b>376</b>"]])}
<h3>11.2 Qualité du modèle</h3>
{tab(["Mesure", "Valeur", "En clair"], [["Jeu de test (94 tranches)", "100 % correct", "64 normales et 30 attaques bien classées"],
["Précision / rappel (jeu de test)", "100 % / 100 %", "aucune fausse alerte, aucune attaque manquée sur ce jeu"],
["F1 en validation croisée", "<b>89,4 % ± 18,1</b>", "bon en moyenne, très variable d'un découpage à l'autre"],
["Latence d'inférence sur le Pi", "30 ms par tranche", "assez rapide pour une décision toutes les 2 s"], ["Temps d'entraînement", "0,6 s", "réentraînement facile"]])}
{note("Comment lire ce résultat", "Le score parfait sur le jeu de test est optimiste : les tranches de test viennent des mêmes captures que celles d'apprentissage. La validation croisée, plus fiable, varie fortement : le jeu de données est encore petit. Pendant le développement sur une machine virtuelle, le même code avait obtenu un F1 de 94,6 % sur 313 tranches.")}
<div class="row">{fig(IMG / "confusion_matrix.png", "Figure 7 — Matrice de confusion")}{fig(IMG / "feature_importance.png", "Figure 8 — Importance des variables")}</div>
<p>Le nombre de paquets (0,37) et le volume (0,35) dominent la décision, devant la taille moyenne (0,17).</p>
<h3>11.3 Tests en direct : 23 vérifications sur 23</h3>
{tab(["Attaque ou objet piraté", "Score", "Paquets", "Traitement (ms)", "Résultat"], [["Scan de ports", "1,00", "2041", "2393", "Kali isolée"],
["Brute-force web (caméra)", "1,00", "345", "2188", "Kali isolée"], ["Sondage d'URL", "0,94", "49", "2170", "Kali isolée"],
["Flood MQTT", "1,00", "306", "2184", "Kali isolée"], ["Brute-force SSH", "1,00", "95", "2156", "Kali isolée"], ["Brute-force Telnet", "1,00", "24", "2186", "Kali isolée"],
["Flood de l'ESP8266 (FLASH)", "1,00", "94", "2153", "ESP8266 isolé, l'ESP32 continue"], ["Flood de l'ESP32 (BOOT)", "1,00", "100", "2156", "ESP32 isolé, l'ESP8266 continue"]], "num")}
<p class="legend">« Traitement » mesure le temps entre le début de la tranche observée (2 s comprises) et la pose de la règle, pas le
délai depuis le début de l'attaque.</p>

<h2 class="nb">12. Difficultés rencontrées</h2>
{tab(["Problème", "Cause", "Solution"], [["Écran noir de l'installateur Kali", "affichage de la VM", "installation par le port série"],
["Carte ESP8266 en plus de l'ESP32", "matériel disponible", "programme commun aux deux cartes"], ["Pièges non protégés par une règle INPUT", "Docker utilise une autre chaîne", "blocage aussi dans DOCKER-USER"],
["Captures tcpdump impossibles à écrire", "tcpdump abandonne les droits root", "option -Z root"],
["Adresses qui changent", "partage de connexion", "configuration centralisée dans lab.env et secrets.h"],
["Carte rebloquée après déblocage", "toujours en mode flood", "remise en mode normal avant de débloquer"],
["Capteur DHT11 non détecté", "branchement", "capteur retiré du projet, mesures simulées"]])}

<h2>13. Guide de bonnes pratiques de sécurisation des objets</h2>
<p>Ce guide résume ce que le projet a montré, pour un fabricant ou un utilisateur d'objets connectés.</p>
{tab(["#", "Bonne pratique", "Pourquoi (lien avec le projet)"], [
["1", "Changer le mot de passe par défaut, un mot de passe unique par appareil", "Cowrie a reçu des dizaines d'essais « admin / admin »"],
["2", "Désactiver Telnet et tout service inutile", "Telnet est la porte d'entrée de Mirai"],
["3", "Chiffrer MQTT (TLS, port 8883) et exiger une authentification", "notre broker ouvert accepte n'importe quel message"],
["4", "Restreindre les sujets MQTT par appareil (listes de contrôle d'accès)", "un attaquant a pu publier de faux ordres"],
["5", "Placer les objets dans un réseau séparé (VLAN)", "limite ce qu'un objet piraté peut atteindre"],
["6", "Filtrer avec un pare-feu : n'ouvrir que les ports nécessaires", "chaque port ouvert a été trouvé par le scan"],
["7", "Surveiller le trafic et alerter en cas d'anomalie", "c'est le rôle de notre IDS"],
["8", "Mettre à jour régulièrement avec des mises à jour signées", "les failles connues sont exploitées en premier"],
["9", "Ne pas exposer d'interface d'administration sur Internet", "la fausse caméra a été sondée en quelques secondes"],
["10", "Garder une liste blanche pour l'administration", "évite de se bloquer soi-même lors d'une réponse automatique"]])}

<h2 class="nb">14. Limites et perspectives</h2>
<h3>Limites</h3>
<ul><li>Peu de données, collectées en une séance : la validation croisée varie fortement (± 18,1).</li>
<li>Seules des attaques connues ont été testées ; la détection d'attaques nouvelles n'est pas démontrée.</li>
<li>Un trafic lent ou irrégulier pourrait passer sous le seuil.</li><li>La passerelle protège ses propres services, pas tout le Wi-Fi.</li>
<li>Un attaquant qui change d'adresse contourne le blocage.</li><li>MQTT et le tableau de bord ne sont pas chiffrés.</li></ul>
<h3>Perspectives</h3>
<ul><li>Comparer la forêt aléatoire à <b>XGBoost</b> sur les mêmes données.</li>
<li>Ajouter un jeu public (<b>CICIoT2023</b> ou <b>TON_IoT</b>) pour varier les attaques.</li>
<li>Ajouter <b>Suricata</b> pour combiner règles connues et IA.</li>
<li>Faire du Pi un point d'accès Wi-Fi pour filtrer tout le réseau des objets.</li><li>Chiffrer MQTT et passer le tableau de bord en HTTPS.</li></ul>

<h2 class="nb">15. Sécurité et vie privée</h2>
<ul><li>L'IA n'utilise que des statistiques de trafic, jamais le contenu des messages.</li>
<li>Les journaux des pièges contiennent des adresses et des identifiants d'essai : ils sont effacés après la démonstration.</li>
<li>Les mots de passe (Wi-Fi, tableau de bord) sont gardés hors du dépôt GitHub.</li>
<li>La clé SSH et les droits d'administration sans mot de passe créés pour le laboratoire sont à retirer ensuite.</li></ul>

<h2>16. Guide pas à pas pour débutant</h2>
<p>Ce chapitre s'adresse à une personne qui n'a jamais fait d'IoT. Il explique les notions puis la démonstration, étape par étape.</p>
<h3>16.1 Les notions en mots simples</h3>
{tab(["Mot", "Explication simple"], [["Réseau", "des appareils qui peuvent se parler, ici par Wi-Fi"], ["Adresse IP", "le « numéro de maison » d'un appareil sur le réseau, par exemple 10.52.126.102"],
["Port", "le numéro d'une « porte » d'un appareil ; chaque service a la sienne"], ["Paquet", "un petit morceau de message qui circule, comme une lettre"],
["Raspberry Pi", "un ordinateur de la taille d'une carte bancaire"], ["ESP8266 / ESP32", "de petites cartes électroniques avec du Wi-Fi"],
["Terminal", "une fenêtre où l'on tape des commandes au lieu de cliquer"], ["SSH", "commander un autre ordinateur à distance depuis le terminal"],
["MQTT / broker", "la messagerie des objets / sa boîte aux lettres"], ["Docker", "des boîtes isolées dans lesquelles tournent les programmes"],
["Pare-feu", "le portier qui laisse passer ou non les paquets"], ["IA (forêt aléatoire)", "un programme qui a appris à reconnaître une attaque à partir d'exemples"]])}
<h3>16.2 Avant de commencer</h3>
<ol><li>Activer le partage de connexion du téléphone en <b>2,4 GHz</b>.</li><li>Brancher l'alimentation du Raspberry Pi et attendre une minute.</li>
<li>Brancher les deux cartes en USB sur le Mac : leur LED doit faire un éclair toutes les 5 secondes.</li>
<li>Connecter le Mac au même Wi-Fi, puis démarrer la machine virtuelle Kali dans UTM.</li></ol>
<h3>16.3 Lancer la démonstration</h3>
<ol><li>Ouvrir l'application <b>Terminal</b> sur le Mac.</li>
<li>Se connecter au Pi : <code>ssh -i ~/.ssh/iot_lab pi@10.52.126.102</code></li>
<li>Démarrer tout : <code>cd iot-sec-lab &amp;&amp; ./scripts/demo.sh start</code> — on doit lire « iot-ids : active » et « iot-dashboard : active ».</li>
<li>Ouvrir <code>http://10.52.126.102:5000</code> dans le navigateur ; l'identifiant est <code>admin</code>, le mot de passe est dans <code>lab.env</code>.</li>
<li>Observer : « IDS actif » et des messages qui défilent dans « Télémétrie MQTT ».</li></ol>
<h3>16.4 Simuler une attaque</h3>
<ol><li>Dans un second terminal : <code>ssh -i ~/.ssh/iot_lab kali@10.52.126.253 "./kali_attacks.sh 10.52.126.102 scan"</code></li>
<li>Dans le tableau de bord apparaissent une alerte, son score et ses trois raisons, et l'adresse de Kali dans « IPs isolées ».</li>
<li>Cliquer sur « Débloquer » pour rendre l'accès à Kali.</li></ol>
<h3>16.5 Simuler un objet piraté</h3>
<ol><li>Appuyer une fois sur <b>FLASH</b> de l'ESP8266 : sa LED clignote très vite, puis la carte est isolée ; l'autre carte continue.</li>
<li>Appuyer de nouveau sur FLASH (ou sur RST), puis cliquer sur « Débloquer » : la carte revient.</li></ol>
{tip("Si quelque chose ne marche pas : le tableau de bord ne s'ouvre pas → vérifier que l'adresse commence par http:// et que le Mac est sur le même Wi-Fi. Une LED clignote lentement → la carte est hors ligne ou bloquée. Plus rien ne répond après un redémarrage du téléphone → les adresses ont changé : vérifier avec <code>ping raspberrypi.local</code> et corriger lab.env et secrets.h.")}
<h3>16.6 Arrêter</h3>
<p><code>./scripts/demo.sh stop</code> arrête l'IDS et le tableau de bord et débloque tout. On peut ensuite éteindre le Pi avec
<code>sudo poweroff</code>, puis débrancher son alimentation.</p>

<h2 class="nb">17. Conclusion</h2>
<p>Le projet réunit, sur un Raspberry Pi, toutes les briques demandées : pièges réalistes, journalisation, détection par IA
déployée en temps réel, explication des alertes et isolement automatique, avec deux objets connectés réels et un attaquant
contrôlé. Les tests en direct ont tous réussi. La principale faiblesse est la taille du jeu de données ; l'ajout d'un jeu public,
la comparaison avec XGBoost et l'intégration de Suricata sont les prochaines étapes.</p>

<h2>Annexes</h2>
<h3>A. Commandes principales</h3>
<pre># Sur le Raspberry Pi
./scripts/setup_rpi.sh                   # installation
docker compose up -d                      # pièges
sudo ./scripts/capture.sh normal 420      # capture du trafic normal
./venv/bin/python ids/train_ids.py        # entraînement
./scripts/demo.sh start | status | logs | reset | stop

# Sur Kali (cible : la passerelle du laboratoire uniquement)
./kali_attacks.sh IP_PASSERELLE scan|web|probe|mqtt|ssh|telnet

# Sur le Mac : test complet
GW_USER=pi ./scripts/test_global.sh IP_PI IP_KALI IP_ESP8266 IP_ESP32</pre>
<h3>B. Organisation du code</h3>
{tab(["Dossier", "Contenu"], [["docker-compose.yml, mosquitto/, camera_honeypot/", "les trois pièges"], ["ids/", "extraction, entraînement, IDS temps réel, pare-feu"],
["dashboard/", "tableau de bord Flask"], ["esp32/", "programme commun ESP8266 / ESP32"], ["scripts/", "installation, captures, attaques, démonstration, tests"],
["docs/", "images, résultats, rapports, guide"], ["lab.env.example", "modèle de configuration (adresses, seuil, identifiants)"]])}
<h3>C. Exemple d'alerte enregistrée (simplifiée)</h3>
<pre>{{"src_ip": "10.52.126.253", "probability": 1.0, "pkt_count": 2041,
 "isolated": true, "response_ms": 2392.5,
 "shap_top3": [{{"feature": "pkt_count"}}, {{"feature": "byte_count"}}, {{"feature": "syn_count"}}]}}</pre>
<h3>D. Glossaire complémentaire</h3>
{tab(["Terme", "Définition"], [["Botnet", "réseau d'appareils infectés contrôlés à distance"], ["Mirai", "botnet de 2016 qui visait les objets par Telnet"],
["Honeypot", "service leurre qui attire et observe les attaquants"], ["IDS", "système de détection d'intrusion"], ["SYN", "premier paquet d'une connexion TCP"],
["Validation croisée", "répéter le test sur plusieurs découpages des données"], ["F1", "moyenne de la précision et du rappel"],
["Liste blanche", "adresses jamais bloquées"], ["CRA", "Cyber Resilience Act, règlement européen sur la sécurité des produits connectés"]])}
"""

EXTRA = """
body { font-size: 11pt; line-height: 1.55 }
h2 { break-before: page; font-size: 17pt; margin-top: 0 }
.cover + .toc h2, .toc h2 { break-before: auto }
.toc { break-after: page } h2.nb { break-before: auto; margin-top: 22px } .toc ol { font-size: 12pt; line-height: 2 }
table { font-size: 9.8pt } th, td { padding: 5px 8px }
.note{background:#fef9c3;border-left:4px solid #ca8a04;padding:8px 12px;margin:10px 0;break-inside:avoid}
.tip{background:#ecfdf5;border-left:4px solid #059669;padding:8px 12px;margin:10px 0;break-inside:avoid}
.esp img{max-height:80mm} .ok{color:#047857;font-weight:700} .no{color:#b91c1c;font-weight:700} .part{color:#b45309;font-weight:700}
ol li, ul li { margin-bottom: 4px }
"""
with tempfile.TemporaryDirectory() as tmp:
    page = Path(tmp) / "r.html"
    page.write_text(f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><style>{CSS}{EXTRA}</style></head><body>{BODY}</body></html>')
    OUT.unlink(missing_ok=True)
    try:
        subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", "--disable-gpu",
                        f"--user-data-dir={tmp}/profil", "--no-pdf-header-footer", f"--print-to-pdf={OUT}", page.as_uri()],
                       capture_output=True, timeout=60)
    except subprocess.TimeoutExpired:
        pass
print("PDF :", OUT) if OUT.exists() else print("Échec")
