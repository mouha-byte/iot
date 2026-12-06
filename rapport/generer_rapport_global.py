"""Rapport global explicatif (pour un lecteur débutant) -> rapport/Rapport_Global_Projet10.pdf
    python3 rapport/generer_rapport_global.py
"""
import html
import runpy
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
base = runpy.run_path(str(ROOT / "rapport" / "generer_rapport.py"))   # réutilise styles et outils
tab, fig, box, CSS = base["tab"], base["fig"], base["box"], base["CSS"]
AUTEUR, ENSEIGNANT = base["AUTEUR"], base["ENSEIGNANT"]
CAP = ROOT / "captures" / "07_global"
CAP4 = ROOT / "captures" / "04_scenarios"
OUT = ROOT / "rapport" / "Rapport_Global_Projet10.pdf"


def note(t, text):
    return f'<div class="note"><b>{t}</b><br>{text}</div>'


def arrow(x1, y1, x2, y2, color="#6b7280"):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="2.4" marker-end="url(#m)"/>'


SVG = ('<svg viewBox="0 0 700 {h}" width="100%" font-family="Helvetica,Arial"><defs><marker id="m" markerWidth="7" markerHeight="7" '
       'refX="6" refY="3.5" orient="auto"><path d="M0 0 L7 3.5 L0 7 z" fill="#6b7280"/></marker></defs>{body}</svg>')

ARCHI = SVG.format(h=330, body=(
    box(230, 20, 240, 290, "Passerelle « debian » (.254)", ["Le gardien (rôle du Raspberry Pi)", "", "1. Pièges (honeypots)", "   faux Telnet / SSH : 23, 2222",
        "   fausse caméra : 8080", "2. Boîte aux lettres MQTT : 1883", "3. Détecteur (IA)", "4. Barrière (pare-feu)", "5. Tableau de bord : 5000"], "#1d4ed8")
    + box(10, 30, 160, 96, "ESP8266 (.144)", ["Objet connecté n°1", "capteur DHT11 (D1)", "bouton FLASH"], "#b45309")
    + box(10, 200, 160, 96, "ESP32 (.99)", ["Objet connecté n°2", "sans capteur", "bouton BOOT"], "#b45309")
    + box(530, 30, 160, 96, "Kali Linux (.253)", ["Le « pirate » du labo", "attaques contrôlées"], "#b91c1c")
    + box(530, 200, 160, 96, "Mac (.252)", ["L'administrateur", "regarde le tableau", "de bord"], "#047857")
    + arrow(170, 78, 228, 110) + arrow(170, 248, 228, 220) + arrow(530, 78, 472, 110, "#b91c1c") + arrow(530, 248, 472, 220)))

STEPS = [("Observer", ["La passerelle regarde", "le réseau pendant", "2 secondes"], "#1d4ed8"),
         ("Résumer", ["Pour chaque adresse :", "7 nombres (paquets,", "ports, taille...)"], "#1d4ed8"),
         ("Décider", ["L'IA donne un score", "entre 0 et 1"], "#7c3aed"),
         ("Expliquer", ["SHAP montre les", "3 raisons principales"], "#7c3aed"),
         ("Bloquer", ["Si score >= 0,70 :", "règle de pare-feu", "et alerte affichée"], "#b91c1c")]
FLOW = SVG.format(h=120, body="".join(box(4 + i * 140, 10, 124, 100, t, l, c) + (arrow(128 + i * 140, 60, 143 + i * 140, 60) if i < 4 else "")
                                      for i, (t, l, c) in enumerate(STEPS)))

photos = "".join(fig(p, html.escape(p.stem.replace("_", " ")), "photo") for p in sorted((ROOT / "rapport" / "photos").glob("*"))
                 if p.suffix.lower() in (".jpg", ".jpeg", ".png")) or '<p class="todo">[Photos du montage à placer dans rapport/photos/]</p>'

BODY = f"""
<section class="cover"><p class="kicker">Programmation IoT — Projet 10</p>
<h1>Un gardien intelligent pour objets connectés</h1>
<p class="sub">Rapport global expliqué pas à pas : honeypot IoT et détection d'intrusion par IA<br>avec un ESP8266, un ESP32 et un capteur DHT11</p>
<p><b>Auteurs :</b> {AUTEUR}<br><b>Enseignant :</b> {ENSEIGNANT}<br><b>Date :</b> 29 novembre 2026<br><b>Code :</b> github.com/mouha-byte/iot</p>
<div class="summary"><h3>Le projet en cinq lignes</h3><p>Des petits objets connectés envoient des mesures à un ordinateur « gardien ».
Le gardien tend des pièges aux pirates, observe le réseau, reconnaît les comportements anormaux grâce à une intelligence artificielle,
explique sa décision et coupe automatiquement la machine fautive. Un tableau de bord montre tout en direct.</p></div></section>

<h2>1. Comprendre le problème</h2>
<p>Une caméra, une prise ou un capteur « connecté » est un petit ordinateur. Il est souvent mal protégé : mot de passe d'usine, services
inutiles ouverts, mises à jour rares. Des pirates en prennent le contrôle automatiquement et les regroupent en <b>botnet</b> (une armée de
machines infectées). Le botnet <b>Mirai</b> en est un exemple connu.</p>
<p><b>Notre idée :</b> les objets sont trop faibles pour se défendre seuls, on place donc un gardien à côté d'eux.</p>
{note("Une image pour comprendre", "La passerelle est comme le gardien d'un immeuble. Elle reçoit le courrier des habitants (les mesures), laisse de fausses portes pour repérer les cambrioleurs (les pièges), remarque les comportements étranges (l'IA) et ferme la porte au fautif (le pare-feu).")}
<h3>Petit dictionnaire</h3>
{tab(["Mot", "Explication simple"], [
["IoT", "« Internet des objets » : des objets reliés au réseau."], ["Passerelle", "Ordinateur placé entre les objets et le reste du réseau."],
["Honeypot (pot de miel)", "Faux service qui attire les attaquants et note ce qu'ils font."], ["Adresse IP", "Le numéro d'une machine sur le réseau."],
["Port", "Le numéro d'une « porte » d'un service (ex. 8080)."], ["Paquet", "Un petit morceau d'information qui circule sur le réseau."],
["MQTT / broker", "Messagerie légère des objets ; le broker est la boîte aux lettres."], ["Flood", "Envoi massif de messages pour saturer un service."],
["Scan de ports", "Essayer beaucoup de portes pour trouver celles qui sont ouvertes."], ["Brute-force", "Essayer de nombreux mots de passe."],
["Pare-feu / iptables", "Filtre qui autorise ou refuse les paquets."], ["IA / modèle", "Programme qui apprend à partir d'exemples."],
["SHAP", "Méthode qui indique pourquoi le modèle a pris sa décision."], ["Machine virtuelle (VM)", "Un ordinateur simulé à l'intérieur d'un autre."],
["Docker / conteneur", "Boîte isolée qui fait tourner un service."], ["SSH", "Connexion sécurisée à distance en ligne de commande."]])}

<h2>2. Qui fait quoi</h2>{ARCHI}
<p class="legend">Figure 1 — Les cinq acteurs, tous sur le même Wi-Fi (partage de connexion d'un téléphone). Les nombres sont la fin de l'adresse 10.122.232.x.</p>
{tab(["Matériel ou machine", "Rôle", "Pourquoi"], [
["Mac (M3 Pro)", "héberge les machines virtuelles et affiche le tableau de bord", "un seul ordinateur suffit"],
["VM « debian »", "passerelle gardienne", "remplace un Raspberry Pi (même famille de processeur ARM64, base Debian)"],
["VM « Kali Linux »", "attaquant autorisé", "système contenant les outils de test de sécurité"],
["ESP8266 + DHT11", "objet réel qui mesure température et humidité", "montre un usage légitime avec de vraies mesures"],
["ESP32", "second objet réel", "montre que seul l'objet fautif est coupé"]])}
{note("Attention aux noms", "L'utilisateur s'appelle <code>kali</code> sur les deux machines virtuelles. <code>kali@10.122.232.254</code> est la passerelle <b>debian</b> ; <code>kali@10.122.232.253</code> est la machine <b>Kali Linux</b>.")}

<h2>3. Les objets connectés</h2>
<h3>Que font les deux cartes ?</h3>
<p>Le même programme est installé sur les deux. Toutes les 5 secondes, chaque carte envoie un message à la passerelle :</p>
<pre>{{"device":"esp32-01","temp":22.6,"hum":45.0,"capteur":"dht11","rssi":-52}}</pre>
{tab(["Champ", "Signification"], [["temp / hum", "température (°C) et humidité (%)"], ["capteur", "<b>dht11</b> = mesure réelle (ESP8266) ; <b>simule</b> = valeur inventée car aucun capteur (ESP32)"],
["rssi", "force du signal Wi-Fi (plus proche de 0 = meilleur)"], ["device", "nom envoyé ; il est actuellement identique sur les deux cartes, qu'on distingue par « capteur » et par l'adresse IP"]])}
<h3>Câblage du DHT11 sur l'ESP8266</h3>
{tab(["DHT11", "ESP8266 (NodeMCU)"], [["VCC (+)", "3V3"], ["GND (−)", "GND"], ["DATA", "D1 (GPIO 5)"]])}
<p>Un capteur nu à 4 broches demande une résistance de 10 kΩ entre DATA et 3V3 ; les petits modules l'ont généralement déjà.
Le DHT11 ne sert <b>pas</b> à détecter les attaques : il rend le trafic normal réel et visible.</p>
<h3>Le mode « objet piraté »</h3>
<p>Un appui court sur <b>FLASH</b> (ESP8266) ou <b>BOOT</b> (ESP32) fait envoyer des rafales de messages, comme un objet infecté. Un second appui revient à la normale.</p>
{tab(["LED", "Signification"], [["bref éclair toutes les 5 s", "fonctionnement normal"], ["clignotement très rapide", "mode flood"], ["allumée 1 s, éteinte 1 s", "hors ligne (par exemple isolée)"]])}

<h2>4. La passerelle, élément par élément</h2>
<h3>4.1 Les pièges</h3>
{tab(["Piège", "Porte", "Ce que croit le pirate", "Ce que nous notons"], [
["Cowrie", "23 et 2222", "un vrai serveur Telnet / SSH", "identifiants essayés, commandes"], ["Fausse caméra", "8080", "la page d'une caméra IP", "visites, identifiants, adresses sondées"],
["Mosquitto ouvert", "1883", "une messagerie sans mot de passe", "connexions et messages"]])}
<p>La fausse caméra n'accepte <b>aucun</b> mot de passe : c'est voulu. Il ne faut jamais y saisir un vrai mot de passe, car tout est enregistré.</p>
{fig(CAP4 / "camera_honeypot.png", "Figure 2 — La fausse caméra", "small")}
<h3>4.2 Le détecteur intelligent</h3>{FLOW}
<p class="legend">Figure 3 — La boucle exécutée en continu.</p>
<p>Les sept nombres : nombre de paquets, nombre d'octets, taille moyenne, demandes de connexion (SYN), nombre de portes visées,
présence de la porte MQTT, présence d'une porte piège. L'IA est une <b>forêt aléatoire</b> : 100 « arbres de questions » qui votent.</p>
<h3>4.3 Comment l'IA a appris</h3>
<p>Nous avons enregistré du trafic dont nous connaissions la nature, puis découpé ce trafic en tranches de 2 secondes.</p>
{tab(["Exemples", "Tranches"], [["Normal : carte au repos", "136"], ["Normal : administration depuis le Mac", "67"], ["Attaques depuis Kali", "61"], ["Carte en mode flood (ESP8266)", "49"], ["<b>Total</b>", "<b>313</b>"]])}
<p>75 % servent à apprendre, 25 % (79 tranches) à vérifier.</p>
<h3>4.4 La barrière et le tableau de bord</h3>
<p>Quand le score atteint 0,70, une règle <code>iptables</code> rejette les paquets de cette adresse vers la passerelle et ses pièges.
Le Mac, le routeur et la passerelle sont sur une <b>liste blanche</b> : ils ne sont jamais bloqués. Le bouton « Débloquer » retire la règle.</p>
{fig(CAP4 / "dashboard.png", "Figure 4 — Tableau de bord : alertes expliquées, machines isolées, messages des objets, journaux des pièges", "wide")}

<h2>5. Tout mettre en marche</h2>
{tab(["#", "Action", "Résultat attendu"], [
["1", "Activer le partage de connexion (2,4 GHz) et y connecter le Mac", "Mac connecté"],
["2", "Démarrer dans UTM les VMs debian et kali", "écrans de connexion"],
["3", "Alimenter les deux cartes", "bref éclair de LED toutes les 5 s"],
["4", "Vérifier les adresses (<code>ip a</code> sur les VMs, moniteur série des cartes)", "mêmes adresses qu'au chapitre 2, sinon adapter la configuration"],
["5", "Lancer la commande de démarrage ci-dessous", "3 conteneurs et 2 services actifs"],
["6", "Ouvrir http://10.122.232.254:5000 (identifiants dans lab.env)", "« IDS actif », messages qui défilent"]])}
<pre>ssh -i ~/.ssh/iot_lab kali@10.122.232.254 "cd iot-sec-lab &amp;&amp; ./scripts/demo.sh start &amp;&amp; ./scripts/demo.sh reset"</pre>
<p>Si l'adresse de la passerelle change, il faut la corriger dans <code>lab.env</code> (sur debian) et dans <code>secrets.h</code>, puis reprogrammer les cartes.</p>

<h2>6. Scénario de test global</h2>
<p>Le script <code>scripts/test_global.sh</code> enchaîne les phases depuis le Mac. Les phases 5 et 6 demandent d'appuyer sur un bouton.</p>
<pre>./scripts/test_global.sh 10.122.232.254 10.122.232.253 10.122.232.144 10.122.232.99</pre>
{tab(["Phase", "Ce qu'on fait", "Ce qu'on doit voir", "Ce que cela prouve"], [
["1 Services", "vérifier pièges, ports, services", "tout actif ; tableau de bord refusé sans mot de passe", "le système est prêt"],
["2 Normal", "laisser les deux cartes 60 s", "deux flux de messages, aucun blocage", "le trafic légitime passe"],
["3 Attaques", "Kali lance 6 attaques, une à une", "alerte et blocage à chaque fois", "la détection fonctionne"],
["4 Sélectivité", "pendant le blocage de Kali", "les cartes continuent ; Kali revient après déblocage", "seul le fautif est coupé"],
["5 ESP8266 piraté", "appui sur FLASH", "ESP8266 isolé, ESP32 continue", "un vrai objet compromis est coupé"],
["6 ESP32 piraté", "appui sur BOOT", "ESP32 isolé, le DHT11 continue d'arriver", "idem avec le second objet"],
["Retour", "second appui (ou redémarrage), puis Débloquer", "la carte se reconnecte et n'est pas rebloquée", "la récupération fonctionne"]])}
{note("Piège fréquent", "Si on débloque une carte encore en mode flood, elle est aussitôt rebloquée : c'est normal. Il faut d'abord la remettre en mode normal (second appui, ou bouton RST / EN).")}
<h3>Les six attaques de la phase 3</h3>
{tab(["Nom", "Ce que fait Kali"], [["scan", "cherche les ports ouverts"], ["web", "essaie des mots de passe sur la fausse caméra"], ["probe", "demande des fichiers sensibles à la caméra"],
["mqtt", "inonde la messagerie de faux ordres"], ["ssh", "essaie des mots de passe SSH"], ["telnet", "essaie des mots de passe Telnet (méthode de Mirai)"]])}
{note("Règle éthique", "Ces attaques ne visent que nos propres machines de laboratoire. Les lancer sur un réseau ou un appareil sans autorisation est interdit.")}

<h2>7. Résultats obtenus</h2>
<h3>7.1 Phases automatiques, avec les deux cartes : 23 vérifications réussies sur 23</h3>
{tab(["Attaque", "Score", "Paquets", "Traitement (ms)", "Résultat"], [
["scan", "1,00", "1234", "2088", "isolée"], ["web", "1,00", "388", "2073", "isolée"], ["probe", "0,99", "49", "2062", "isolée"],
["mqtt", "1,00", "323", "2075", "isolée"], ["ssh", "0,82", "216", "2087", "isolée"], ["telnet", "1,00", "24", "2091", "isolée"]], "num")}
<h3>7.2 Phases manuelles, réalisées le même jour</h3>
{tab(["Test", "Score", "Paquets", "Observation"], [
["Flood ESP8266", "0,88", "61", "isolé avec retard (premières tranches à 0,22 et 0,57, réseau alors chargé par un téléchargement) ; reconnexion après déblocage"],
["Flood ESP32", "1,00", "83", "isolé ; l'ESP8266 et son DHT11 continuaient d'émettre ; rebloqué tant qu'il restait en mode flood, puis normal après redémarrage"],
["DHT11", "—", "—", "12 lectures réelles sur 12 en une minute ; humidité en hausse en soufflant (constaté par l'utilisateur)"]])}
<p class="legend">Les essais manuels ont été faits un par un, avant la rédaction du script global. « Traitement » inclut la tranche d'observation de 2 s ; ce n'est pas le délai depuis le début de l'attaque.</p>
<h3>7.3 Qualité de l'IA sur les 79 tranches de vérification</h3>
{tab(["Mesure", "Valeur", "En clair"], [["Exactitude", "96,2 %", "76 bonnes réponses sur 79"], ["Précision", "96,3 %", "quand il dit « attaque », il a presque toujours raison"],
["Rappel", "92,9 %", "il trouve 26 attaques sur 28"], ["F1", "94,6 %", "équilibre entre précision et rappel"], ["Temps de calcul", "1,85 ms", "très rapide"]])}
<div class="row">{fig(CAP4 / "confusion_matrix.png", "Figure 5 — Bonnes réponses sur la diagonale")}{fig(CAP4 / "feature_importance.png", "Figure 6 — Les nombres qui comptent le plus")}</div>

<h2>8. Ce que le projet ne fait pas</h2>
<ul><li>Le modèle a appris sur peu d'exemples d'une seule journée : son score est optimiste et il n'est pas prouvé qu'il détecte des attaques inconnues.</li>
<li>Une attaque lente ou irrégulière peut être détectée tard, voire pas du tout.</li>
<li>La passerelle ne route pas le Wi-Fi : elle protège ses propres services, pas les autres appareils du réseau.</li>
<li>Un attaquant qui change d'adresse contourne le blocage.</li>
<li>MQTT et le tableau de bord ne sont pas chiffrés : acceptable dans ce laboratoire, pas en production.</li></ul>
<h2>9. Sécurité et vie privée</h2>
<p>On ne garde pour l'apprentissage que des nombres sur le trafic. Les journaux des pièges et les captures contiennent des adresses et des
identifiants d'essai : ils sont à effacer après la soutenance. Les mots de passe ne sont pas publiés sur GitHub. La clé SSH et les droits
<code>sudo</code> sans mot de passe créés pour le laboratoire sont à retirer ensuite.</p>

<h2>10. En cas de problème</h2>
{tab(["Symptôme", "Que faire"], [["Le tableau de bord ne s'ouvre pas", "vérifier l'adresse en http://, le Wi-Fi et que les services sont actifs"],
["La LED clignote lentement", "carte hors ligne : vérifier le Wi-Fi, l'adresse de la passerelle, ou la débloquer"], ["capteur = simule sur l'ESP8266", "vérifier les 3 fils, DATA sur D1"],
["Téléversement ESP32 en échec", "réduire la vitesse à 115200"], ["Plus rien ne répond après redémarrage", "les adresses IP ont peut-être changé"]])}
<h2>11. Questions probables à la soutenance</h2>
{tab(["Question", "Réponse courte"], [
["Pourquoi pas un vrai Raspberry Pi ?", "Non disponible ; Debian ARM64 virtualisée offre le même environnement logiciel."],
["Pourquoi une forêt aléatoire ?", "Rapide sur petit matériel, peu de données nécessaires, explicable avec SHAP."],
["Pourquoi deux chaînes de pare-feu ?", "Le trafic vers les conteneurs Docker ne passe pas par INPUT mais par FORWARD (DOCKER-USER)."],
["Que se passe-t-il en cas d'erreur de l'IA ?", "La liste blanche protège l'administration et un bouton permet de débloquer."],
["Que feriez-vous ensuite ?", "Plus de données, un jeu public, MQTT chiffré, passerelle en point d'accès."]])}
<h2>12. Photos du montage</h2>{photos}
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
