"""Rapport final : passerelle Raspberry Pi -> rapport/Rapport_Projet10_RaspberryPi.pdf
    python3 rapport/generer_rapport_rpi.py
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
OUT = ROOT / "rapport" / "Rapport_Projet10_RaspberryPi.pdf"


def note(t, text):
    return f'<div class="note"><b>{t}</b><br>{text}</div>'


def arrow(x1, y1, x2, y2, c="#6b7280"):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="2.4" marker-end="url(#m)"/>'


def svg(h, body):
    return (f'<svg viewBox="0 0 700 {h}" width="100%" font-family="Helvetica,Arial"><defs><marker id="m" markerWidth="7" '
            f'markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0 L7 3.5 L0 7 z" fill="#6b7280"/></marker></defs>{body}</svg>')


ARCHI = svg(330, box(230, 20, 240, 290, "Raspberry Pi 4 — passerelle", ["Raspberry Pi OS Lite 64 bits, Wi-Fi", "", "1. Pièges (Docker)",
    "   faux Telnet / SSH : 23, 2222", "   fausse caméra : 8080", "2. Messagerie MQTT : 1883", "3. Détecteur IA (IDS)",
    "4. Pare-feu iptables", "5. Tableau de bord : 5000"], "#1d4ed8")
    + box(10, 30, 160, 96, "ESP8266", ["objet connecté n°1", "mesures toutes les 5 s", "bouton FLASH"], "#b45309")
    + box(10, 200, 160, 96, "ESP32", ["objet connecté n°2", "mesures toutes les 5 s", "bouton BOOT"], "#b45309")
    + box(530, 30, 160, 96, "Kali Linux (VM)", ["attaquant du", "laboratoire"], "#b91c1c")
    + box(530, 200, 160, 96, "Mac", ["administration SSH", "tableau de bord", "(liste blanche)"], "#047857")
    + arrow(170, 78, 228, 110) + arrow(170, 248, 228, 220) + arrow(530, 78, 472, 110, "#b91c1c") + arrow(530, 248, 472, 220))

STEPS = [("Observer", ["écoute du Wi-Fi", "pendant 2 s"], "#1d4ed8"), ("Résumer", ["7 nombres par", "adresse IP"], "#1d4ed8"),
         ("Décider", ["score de l'IA", "entre 0 et 1"], "#7c3aed"), ("Expliquer", ["SHAP : les 3", "raisons"], "#7c3aed"),
         ("Bloquer", ["si score >= 0,70 :", "pare-feu + alerte"], "#b91c1c")]
FLOW = svg(120, "".join(box(4 + i * 140, 10, 124, 100, t, l, c) + (arrow(128 + i * 140, 60, 143 + i * 140, 60) if i < 4 else "")
                        for i, (t, l, c) in enumerate(STEPS)))

photos = "".join(fig(p, html.escape(p.stem.replace("_", " ")), "photo") for p in sorted((ROOT / "rapport" / "photos").glob("*"))
                 if p.suffix.lower() in (".jpg", ".jpeg", ".png")) or '<p class="todo">[Photos du montage à placer dans rapport/photos/]</p>'

BODY = f"""
<section class="cover"><p class="kicker">Programmation IoT — Projet 10</p>
<h1>Honeypot IoT et détection d'intrusion par IA sur passerelle Raspberry Pi</h1>
<p class="sub">Rapport final</p>
<p><b>Auteur :</b> {AUTEUR}<br><b>Enseignant :</b> {ENSEIGNANT}<br><b>Date :</b> décembre 2026<br><b>Code :</b> github.com/mouha-byte/iot</p>
<div class="summary"><h3>Résumé</h3><p>Un Raspberry Pi 4 joue le rôle de gardien pour des objets connectés (ESP8266 et ESP32).
Il attire les attaquants avec trois faux services, observe le réseau, reconnaît les comportements anormaux grâce à une forêt
aléatoire, explique chaque décision avec SHAP et bloque la machine fautive avec <code>iptables</code>. Entraîné sur le Pi avec 376 tranches de
trafic, le modèle obtient un F1 de 89,4 % ± 18,1 en validation croisée. En direct, le test global réussit 23 vérifications sur 23 :
six types d'attaque depuis Kali et le flood de chacune des deux cartes ont été détectés et bloqués, sans bloquer les autres appareils.</p></div></section>

<h2>1. Le problème</h2>
<p>Les objets connectés (caméras, prises, capteurs) sont de petits ordinateurs souvent mal protégés : mot de passe d'usine, services
inutiles ouverts. Des réseaux de machines infectées comme <b>Mirai</b> en prennent le contrôle, notamment par Telnet.
Comme ces objets sont trop limités pour se défendre, on place à côté d'eux une <b>passerelle</b> qui les surveille.</p>
{note("Une image pour comprendre", "Le Raspberry Pi est le gardien d'un immeuble : il reçoit le courrier des habitants (les mesures), installe de fausses portes pour repérer les cambrioleurs (les pièges), remarque les comportements étranges (l'IA) et ferme la porte au fautif (le pare-feu).")}
<h3>Objectifs</h3>
<ul><li>Attirer et observer les attaques avec des honeypots.</li><li>Classer le trafic en temps réel et expliquer chaque alerte.</li>
<li>Isoler automatiquement la source malveillante, avec possibilité de débloquer.</li><li>Tout superviser depuis un tableau de bord.</li></ul>
<h3>Petit dictionnaire</h3>
{tab(["Mot", "Explication"], [["Passerelle", "ordinateur placé entre les objets et le reste du réseau"], ["Honeypot", "faux service qui sert d'appât et enregistre l'attaquant"],
["Adresse IP / port", "numéro d'une machine / numéro d'une « porte » d'un service"], ["MQTT / broker", "messagerie légère des objets / sa boîte aux lettres"],
["Scan, brute-force, flood", "chercher les portes ouvertes / essayer des mots de passe / envoyer des messages en masse"],
["Pare-feu (iptables)", "filtre qui autorise ou refuse les paquets"], ["Forêt aléatoire", "IA formée de 100 arbres de décision qui votent"],
["SHAP", "méthode qui explique la décision de l'IA"], ["Docker", "boîte isolée dans laquelle tourne un service"]])}

<h2>2. Architecture</h2>{ARCHI}
<p class="legend">Figure 1 — Les composants, reliés par le Wi-Fi d'un partage de connexion (téléphone).</p>
{tab(["Composant", "Rôle", "Configuration"], [
["Raspberry Pi 4 Model B", "passerelle : pièges, IA, pare-feu, tableau de bord", "Raspberry Pi OS Lite 64 bits (Debian 12), 2 Go, Wi-Fi <code>wlan0</code>"],
["ESP8266 (NodeMCU)", "objet connecté n°1", "envoie une mesure toutes les 5 s ; FLASH = mode « objet piraté »"],
["ESP32", "objet connecté n°2", "même programme ; BOOT = mode « objet piraté »"],
["Kali Linux (machine virtuelle sur le Mac)", "attaquant autorisé", "nmap, hydra, flood MQTT"],
["Mac Apple M3 Pro", "administration et supervision", "SSH, navigateur ; jamais bloqué (liste blanche)"]])}
<p>Les mesures envoyées par les cartes (température, humidité) sont <b>simulées</b> : elles servent uniquement à produire un
trafic normal et régulier, que la passerelle doit laisser passer.</p>

<h2>3. Les relations entre composants</h2>
{tab(["De → vers", "Ce qui circule", "But"], [["Cartes → Raspberry Pi", "messages MQTT toutes les 5 s", "trafic normal à laisser passer"],
["Cartes → Raspberry Pi (après le bouton)", "rafales de messages", "simuler un objet piraté"], ["Kali → Raspberry Pi", "scans, essais de mots de passe, flood", "trafic d'attaque"],
["Raspberry Pi → Mac", "tableau de bord web", "supervision"], ["Mac → Raspberry Pi", "SSH", "installation et commandes"],
["Raspberry Pi → attaquant", "plus rien après le blocage", "isolement"]])}

<h2>4. Fonctionnement de la passerelle</h2>
<h3>4.1 Les pièges</h3>
{tab(["Piège", "Port", "Ce qui est enregistré"], [["Cowrie (faux Telnet / SSH)", "23, 2222", "identifiants essayés, commandes"],
["Fausse caméra IP", "8080", "visites, identifiants, adresses sondées"], ["Mosquitto (MQTT ouvert)", "1883", "connexions et messages ; reçoit aussi les vraies mesures des cartes"]])}
{fig(IMG / "camera_honeypot.png", "Figure 2 — La fausse caméra : aucun mot de passe ne fonctionne, chaque essai est enregistré", "small")}
<h3>4.2 La détection, toutes les deux secondes</h3>{FLOW}
<p class="legend">Figure 3 — Boucle de l'IDS.</p>
<p>Les sept nombres calculés par adresse : paquets, octets, taille moyenne, ouvertures de connexion (SYN), ports visés, présence du
port MQTT, présence d'un port piège. Seul le trafic du réseau local destiné à la passerelle est analysé.</p>
<h3>4.3 La réponse</h3>
<p>Si le score atteint 0,70, une règle de blocage est ajoutée dans les chaînes <code>INPUT</code> et <code>DOCKER-USER</code> :
le trafic vers les conteneurs Docker ne passe pas par <code>INPUT</code>, une seule règle ne protégerait donc pas les pièges.
Le Mac, le téléphone et le Raspberry Pi sont sur une liste blanche. Le tableau de bord permet de débloquer une adresse.</p>
{fig(IMG / "dashboard.png", "Figure 4 — Tableau de bord du Raspberry Pi pendant une attaque : alerte expliquée, Kali isolée, messages des cartes", "wide")}

<h2>5. Mise en œuvre sur le Raspberry Pi</h2>
{tab(["#", "Étape", "Détail"], [
["1", "Système", "Raspberry Pi OS Lite 64 bits avec SSH et Wi-Fi, préparés avec Raspberry Pi Imager"],
["2", "Connexion", "Pi trouvé sur le partage de connexion (raspberrypi.local), accès SSH par clé"],
["3", "Installation", "copie du projet puis <code>scripts/setup_rpi.sh</code> : Docker, Python, scikit-learn, SHAP, Scapy"],
["4", "Configuration", "<code>lab.env</code> : interface <code>wlan0</code>, adresses, liste blanche ; économie d'énergie Wi-Fi désactivée"],
["5", "Pièges", "<code>docker compose up -d</code> ; ports 23, 2222, 1883 et 8080 vérifiés depuis le Mac et depuis Kali"],
["6", "Cartes", "adresse du Raspberry Pi programmée dans les cartes ; l'ESP8266 publie sur son broker"],
["7", "Données et IA", "captures sur le Pi (trafic normal des deux cartes, administration, attaques Kali, flood), puis entraînement (<code>ids/train_ids.py</code>)"],
["8", "Démonstration", "<code>./scripts/demo.sh start</code> lance pièges, IDS et tableau de bord"]])}

<h2>6. Scénario de test</h2>
{tab(["Phase", "Action", "Résultat attendu"], [["Services", "vérifier pièges, ports et services", "tout actif ; tableau de bord protégé par mot de passe"],
["Normal", "laisser les cartes fonctionner 60 s", "aucun blocage"], ["Attaques", "six attaques depuis Kali", "chaque attaque détectée, Kali isolée"],
["Sélectivité", "pendant le blocage de Kali", "les cartes continuent d'émettre"], ["Objet piraté", "appui sur FLASH ou BOOT", "la carte est isolée, l'autre continue"],
["Retour", "second appui puis « Débloquer »", "la carte se reconnecte"]])}
<p>Le script <code>scripts/test_global.sh</code> enchaîne ces phases.</p>

<h2>7. Résultats obtenus sur le Raspberry Pi</h2>
<h3>7.1 Données collectées sur le Pi</h3>
{tab(["Capture", "Étiquette", "Tranches de 2 s"], [["ESP8266, fonctionnement normal", "normal", "100"], ["ESP32, fonctionnement normal", "normal", "110"],
["Administration depuis le Mac", "normal", "44"], ["Attaques depuis Kali", "attaque", "67"], ["ESP8266 en mode flood", "attaque", "55"], ["<b>Total</b>", "254 normales, 122 attaques", "<b>376</b>"]])}
<h3>7.2 Qualité de l'IA</h3>
{tab(["Mesure", "Valeur", "En clair"], [["Jeu de test (94 tranches)", "100 % correct", "64 normales et 30 attaques bien classées"],
["F1 en validation croisée (5 découpages)", "<b>89,4 % ± 18,1</b>", "résultat moyen bon mais très variable d'un découpage à l'autre"],
["Calcul sur le Pi", "30 ms par tranche", "largement assez rapide pour une décision toutes les 2 s"]])}
{note("Comment lire ce résultat", "Le score de 100 % sur le jeu de test est trompeur : les tranches de test viennent des mêmes captures que celles d'apprentissage. La validation croisée, plus fiable, varie fortement (± 18,1), signe d'un jeu de données encore trop petit. Pendant le développement sur une machine virtuelle, le même code avait obtenu un F1 de 94,6 % sur 313 tranches.")}
<div class="row">{fig(IMG / "confusion_matrix.png", "Figure 5 — Matrice de confusion (Raspberry Pi)")}{fig(IMG / "feature_importance.png", "Figure 6 — Importance des variables")}</div>
<p>Le nombre de paquets et le volume d'octets dominent la décision (0,37 et 0,35), devant la taille moyenne (0,17).</p>
<h3>7.3 Test global en direct : 23 vérifications sur 23</h3>
<p>Services, 60 secondes de fonctionnement normal des deux cartes sans blocage, six attaques, isolement sélectif et déblocage.</p>
{tab(["Attaque ou objet piraté", "Score", "Paquets", "Traitement (ms)", "Résultat"], [["Scan de ports", "1,00", "2041", "2393", "Kali isolée"],
["Brute-force web (caméra)", "1,00", "345", "2188", "Kali isolée"], ["Sondage d'URL", "0,94", "49", "2170", "Kali isolée"],
["Flood MQTT", "1,00", "306", "2184", "Kali isolée"], ["Brute-force SSH", "1,00", "95", "2156", "Kali isolée"], ["Brute-force Telnet", "1,00", "24", "2186", "Kali isolée"],
["Flood de l'ESP8266 (FLASH)", "1,00", "94", "2153", "ESP8266 isolé, l'ESP32 continue"], ["Flood de l'ESP32 (BOOT)", "1,00", "100", "2156", "ESP32 isolé, l'ESP8266 continue"]], "num")}
<p class="legend">« Traitement » mesure le temps entre le début de la tranche observée (2 s comprises) et la pose de la règle, pas le délai depuis le début de l'attaque.
Après chaque test, la carte remise en mode normal et débloquée a de nouveau émis, sans nouveau blocage.</p>
<h2>8. Difficultés rencontrées</h2>
{tab(["Problème", "Solution"], [["Écran noir de l'installateur Kali", "installation par le port série"], ["Carte ESP8266 au lieu d'un ESP32", "programme commun aux deux cartes"],
["Ports Docker non protégés par INPUT", "blocage aussi dans DOCKER-USER"], ["Captures de tcpdump impossibles à écrire", "option -Z root"],
["Adresses changeant avec le partage de connexion", "configuration centralisée dans lab.env et secrets.h"]])}

<h2>9. Limites</h2>
<ul><li>Peu de données, issues d'une seule séance : la validation croisée varie fortement (± 18,1).</li><li>Seules des attaques connues ont été testées.</li>
<li>Un trafic lent ou irrégulier peut être détecté tard.</li><li>La passerelle protège ses propres services, pas tout le Wi-Fi.</li>
<li>Un attaquant qui change d'adresse contourne le blocage.</li><li>MQTT et le tableau de bord ne sont pas chiffrés.</li></ul>
<h2>10. Sécurité, éthique et vie privée</h2>
<p>Les attaques ne visent que les machines du laboratoire. L'IA n'utilise que des statistiques de trafic ; les journaux des pièges
sont effacés après la démonstration. Les mots de passe ne sont pas publiés sur GitHub. En production : MQTT chiffré (TLS) avec
authentification, HTTPS, réseau séparé pour les objets, mots de passe uniques.</p>
<h2>11. Conclusion</h2>
<p>Le Raspberry Pi accueille l'ensemble de la chaîne : pièges, détection expliquée, isolement automatique et supervision.
Les tests en direct ont tous réussi sur le Pi avec deux cartes et un attaquant. Les prochaines étapes sont d'élargir le jeu de données et de chiffrer les échanges MQTT.</p>
<h2>Annexe — Photos du montage</h2>{photos}
"""

EXTRA = ".note{background:#fef9c3;border-left:4px solid #ca8a04;padding:8px 12px;margin:9px 0;break-inside:avoid}"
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
