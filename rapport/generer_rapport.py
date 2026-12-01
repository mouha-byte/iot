"""Génère rapport/Rapport_Projet10.pdf à partir des résultats mesurés.

    python3 rapport/generer_rapport.py
Renseignez les constantes ci-dessous. Les photos placées dans rapport/photos/ sont ajoutées
automatiquement (légende = nom du fichier).
"""
import html
import subprocess
import tempfile
from pathlib import Path

AUTEUR = "[Nom et prénom à compléter]"
ENSEIGNANT = "[Enseignant à compléter]"
DHT11_BRANCHE = True       # passez à True quand la télémétrie affiche "capteur":"dht11"

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "rapport" / "Rapport_Projet10.pdf"
CAP = ROOT / "captures" / "04_scenarios"


def tab(head, rows, cls=""):
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def fig(path, caption, cls=""):
    if not Path(path).exists():
        return ""
    return f'<figure class="{cls}"><img src="{Path(path).resolve().as_uri()}"><figcaption>{caption}</figcaption></figure>'


def box(x, y, w, h, title, lines, color):
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#fff" stroke="{color}" stroke-width="1.6"/>'
    out += f'<text x="{x+10}" y="{y+20}" font-size="12.5" font-weight="700" fill="{color}">{title}</text>'
    return out + "".join(f'<text x="{x+10}" y="{y+39+i*16}" font-size="11" fill="#1f2937">{l}</text>' for i, l in enumerate(lines))


ARCHI = ('<svg viewBox="0 0 700 330" width="100%" font-family="Helvetica,Arial">'
         '<rect x="4" y="4" width="500" height="320" rx="10" fill="#f3f4f6" stroke="#9ca3af"/>'
         '<text x="16" y="24" font-size="12" fill="#374151">Mac Apple M3 Pro, UTM (VMs en mode Bridged sur le partage de connexion)</text>'
         + box(18, 40, 300, 270, "Passerelle debian — 10.122.232.254", [
             "Debian 13 ARM64, 4 cœurs, 4 Go (rôle du Raspberry Pi)", "", "Conteneurs Docker :", "  Cowrie : Telnet 23, SSH 2222",
             "  Mosquitto : MQTT 1883", "  Fausse caméra : HTTP 8080", "", "IDS : Scapy → Random Forest → SHAP",
             "Réponse : iptables INPUT + DOCKER-USER", "Dashboard Flask : 5000"], "#1d4ed8")
         + box(344, 40, 146, 92, "Kali — .253", ["Kali 2026.3 ARM64", "nmap, hydra", "flood MQTT"], "#b91c1c")
         + box(344, 218, 146, 92, "Mac — .252", ["Administration SSH", "Navigateur", "(liste blanche)"], "#047857")
         + box(540, 120, 152, 110, "ESP8266 — .144", ["NodeMCU, Wi-Fi", "Télémétrie MQTT", "Bouton FLASH :", "mode flood"], "#b45309")
         + '<g stroke="#6b7280" stroke-width="2" fill="none" marker-end="url(#a)"><path d="M344 86 H320"/><path d="M344 264 H320"/><path d="M540 175 H320"/></g>'
         '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 z" fill="#6b7280"/></marker></defs></svg>')

dht = ("Un capteur <b>DHT11</b> relié au GPIO 5 (D1) fournit la température et l'humidité ; la télémétrie indique "
       "<code>\"capteur\":\"dht11\"</code> (exemple relevé : 23,4 °C et 41 % d'humidité). Il a été ajouté après "
       "la capture d'entraînement ; aucun blocage de la carte n'a été observé lors des courtes vérifications qui ont suivi." if DHT11_BRANCHE else
       "Le firmware sait lire un <b>DHT11</b> sur le GPIO 5 (D1). Au moment de cette rédaction, le capteur n'est pas détecté : "
       "les valeurs de température et d'humidité sont <b>simulées</b> et signalées par <code>\"capteur\":\"simule\"</code>.")

photos = "".join(fig(p, html.escape(p.stem.replace("_", " ")), "photo") for p in sorted((ROOT / "rapport" / "photos").glob("*"))
                 if p.suffix.lower() in (".jpg", ".jpeg", ".png")) or '<p class="todo">[Insérer les photos du montage : placez-les dans rapport/photos/ puis relancez le script.]</p>'

BODY = f"""
<section class="cover">
<p class="kicker">Programmation IoT — Édition 2026</p>
<h1>Honeypot IoT et détection d'intrusion par IA sur passerelle</h1>
<p class="sub">Projet 10 — Rapport technique</p>
<p><b>Auteur :</b> {AUTEUR}<br><b>Enseignant :</b> {ENSEIGNANT}<br><b>Date :</b> 29 novembre 2026<br>
<b>Code source :</b> github.com/mouha-byte/iot</p>
<div class="summary"><h3>Résumé</h3>
<p>Une passerelle IoT virtualisée attire les attaquants avec trois leurres (Telnet/SSH, MQTT, caméra IP), détecte les
comportements anormaux avec une forêt aléatoire expliquée par SHAP et isole l'adresse fautive avec <code>iptables</code>.
Sur 313 fenêtres capturées dans notre laboratoire, le modèle obtient un <b>F1 de 94,6 %</b> sur le jeu de test. En direct,
cinq scénarios d'attaque, un scan de ports et des floods émis par deux objets réels ont été détectés et bloqués.
Ces résultats portent sur un petit jeu de données et des attaques connues.</p></div>
</section>

<h2>1. Introduction</h2>
<p>Les objets connectés sont souvent déployés avec des mots de passe par défaut et des services ouverts. Des réseaux de machines
compromises comme <b>Mirai</b> exploitent notamment Telnet pour les recruter. Ces objets étant trop limités pour se défendre,
la protection est placée sur une <b>passerelle</b>.</p>
<h3>Objectifs</h3>
<ul><li>Observer les attaques à l'aide de honeypots.</li><li>Classer le trafic en temps réel (normal ou attaque) et expliquer chaque alerte.</li>
<li>Isoler automatiquement la source malveillante et permettre son déblocage.</li><li>Superviser l'ensemble depuis un tableau de bord.</li></ul>
<h3>Cadre éthique</h3>
<p>Toutes les attaques ont visé <b>exclusivement la passerelle du laboratoire</b>, sur un partage de connexion personnel. Aucun service
n'a été exposé volontairement à Internet et aucun réseau tiers n'a été analysé. Les identifiants des tests sont fictifs ou propres au laboratoire.</p>

<h2>2. Architecture et choix de conception</h2>
{ARCHI}
<p class="legend">Figure 1 — Architecture du laboratoire (adresses attribuées par DHCP pendant les essais).</p>
{tab(["Choix", "Justification"], [
["Debian ARM64 dans UTM à la place du Raspberry Pi", "Aucune carte physique disponible. Même architecture ARM64 et même base Debian que Raspberry Pi OS ; l'émulation matérielle du Pi aurait été lente et limitée."],
["Passerelle sans interface graphique", "Moins de ressources consommées et surface d'attaque réduite."],
["Réseau Bridged", "Chaque VM reçoit une adresse du même sous-réseau que l'objet réel."],
["Docker pour les leurres", "Isolation de chaque service et déploiement reproductible."],
["Random Forest", "Entraînement et inférence rapides sans GPU ; compatible avec SHAP TreeExplainer."],
["ESP8266 à la place de l'ESP32", "Carte utilisée pour les captures et les tests. Le même firmware a ensuite été téléversé sur un ESP32 (télémétrie reçue en parallèle, valeurs simulées sans capteur, aucun blocage observé pendant la vérification) ; son flood a lui aussi été détecté et isolé, tandis que l'ESP8266 continuait d'émettre."]])}
<h3>Matériel et logiciels</h3>
{tab(["Élément", "Version ou configuration"], [
["Hôte", "Mac Apple M3 Pro, 18 Go, UTM"], ["Passerelle", "Debian 13 ARM64 (noyau 6.12), Docker 29.10.1"],
["Attaquant", "Kali Linux 2026.3 ARM64, 2 cœurs, 3 Go"], ["Objet IoT", "NodeMCU ESP8266EX, 4 Mo, capteur DHT11 sur D1 ; cœur Arduino 3.1.2, PubSubClient 2.8"],
["IA", "scikit-learn 1.9.1, SHAP 0.54.1, Scapy 2.8.0, pandas 3.1.1"], ["Supervision", "Flask 3.1.3"]])}

<h2>3. Réalisation</h2>
<h3>3.1 Objet connecté</h3>
<p>En mode <b>normal</b>, la carte publie toutes les 5 secondes sur <code>iot/esp32/telemetry</code> (le nom des topics a été conservé
du sujet). Un appui sur <b>FLASH</b> bascule en mode <b>flood</b>, qui simule un objet compromis par des rafales sur
<code>iot/esp32/attack_flood</code>. La LED indique l'état : flash bref (envoi), clignotement rapide (flood), lent (hors ligne).
La reconnexion est automatique après un déblocage. {dht}</p>
<h3>3.2 Honeypots</h3>
{tab(["Service", "Port", "Ce qui est enregistré"], [
["Cowrie (SSH / Telnet)", "2222 / 23", "connexions, identifiants essayés, commandes"],
["Mosquitto (accès anonyme volontaire)", "1883", "connexions et publications ; reçoit aussi la télémétrie légitime"],
["Fausse caméra IP (Flask)", "8080", "visites, tentatives de connexion, URL sondées"]])}
<h3>3.3 Collecte et caractéristiques</h3>
<p>Le trafic est capturé avec <code>tcpdump</code>, en ne gardant que les paquets <b>émis par l'appareil concerné</b>, ce qui étiquette
proprement chaque capture. Les paquets sont regroupés par IP source en fenêtres de 2 secondes.</p>
{tab(["Variable", "Signification"], [["pkt_count", "nombre de paquets"], ["byte_count", "volume en octets"], ["avg_pkt_len", "taille moyenne"],
["syn_count", "ouvertures de connexion TCP (SYN sans ACK)"], ["unique_dst_ports", "ports de destination distincts"],
["has_mqtt_port", "présence du port 1883"], ["has_honeypot_port", "présence des ports 23, 2222 ou 8080"]])}
{tab(["Capture", "Étiquette", "Fenêtres"], [["Carte en mode normal", "normal", "136"], ["Administration depuis le Mac", "normal", "67"],
["Attaques Kali, première capture", "attaque", "7"], ["Attaques Kali, scénarios variés", "attaque", "54"], ["Carte en mode flood", "attaque", "49"],
["<b>Total</b>", "203 normales, 110 attaques", "<b>313</b>"]])}
<h3>3.4 Modèle, détection et réponse</h3>
<p>Une forêt de 100 arbres (profondeur maximale 10, classes pondérées) est entraînée sur 75 % des fenêtres et testée sur 25 %.
En direct, l'IDS n'analyse que le trafic du réseau local destiné à la passerelle. Si la probabilité d'attaque atteint <b>0,70</b>,
il calcule les trois variables les plus influentes (SHAP), ajoute une règle de blocage et journalise l'alerte.</p>
<p>Les ports publiés par Docker passent par la chaîne <i>FORWARD</i> : une règle dans <code>INPUT</code> seule ne protégerait pas les leurres.
Le blocage est donc posé dans les deux chaînes :</p>
<pre>for chain in ("INPUT", "DOCKER-USER"):
    iptables -I chain 1 -s IP -j DROP</pre>
<p>Une <b>liste blanche</b> (passerelle, Mac, routeur) empêche de couper l'administration.</p>

<h2>4. Tests et résultats</h2>
<h3>4.1 Performances du modèle</h3>
{tab(["Mesure", "Valeur"], [["Exactitude (accuracy)", "96,2 %"], ["Précision (classe attaque)", "96,3 %"], ["Rappel (classe attaque)", "92,9 %"],
["F1 (jeu de test, 79 fenêtres)", "<b>94,6 %</b>"], ["F1 en validation croisée", "95,3 % ± 7,2"], ["Faux positifs / faux négatifs", "1 / 2"],
["Latence d'inférence moyenne", "1,85 ms par fenêtre"]])}
<div class="row">{fig(CAP / "confusion_matrix.png", "Figure 2 — Matrice de confusion")}{fig(CAP / "feature_importance.png", "Figure 3 — Importance des variables")}</div>
<p>Le nombre de paquets (0,37) et le volume (0,35) dominent, devant la taille moyenne (0,13) et les SYN (0,08).
Le modèle s'appuie donc surtout sur l'intensité du trafic.</p>
{fig(CAP / "shap_summary.png", "Figure 4 — Contributions SHAP à la classe « attaque »", "medium")}
<h3>4.2 Test automatique de bout en bout</h3>
<p><b>15 vérifications sur 15 réussies</b> : trois conteneurs et deux services actifs, ports ouverts, accès anonyme au dashboard refusé,
télémétrie reçue, aucun blocage de la carte pendant 30 secondes d'usage normal, Kali bloquée dans les deux chaînes après un scan,
alerte avec explication SHAP, puis retour de l'accès après déblocage.</p>
<h3>4.3 Détection en direct</h3>
{tab(["Scénario", "Score", "Paquets", "SYN", "Traitement (ms)", "Isolé"], [
["Scan de ports SYN", "1,00", "1622", "1616", "2094", "oui"], ["Brute-force web (caméra)", "1,00", "388", "61", "2061", "oui"],
["Sondage d'URL", "0,99", "49", "7", "2044", "oui"], ["Flood MQTT depuis Kali", "1,00", "311", "1", "2073", "oui"],
["Brute-force SSH", "0,82", "216", "17", "2080", "oui"], ["Brute-force Telnet", "1,00", "24", "4", "2056", "oui"],
["Flood depuis l'ESP8266", "0,88", "61", "0", "2083", "oui, avec retard"],
["Flood depuis l'ESP32", "1,00", "83", "0", "2066", "oui"]], "num")}
<p class="legend">« Traitement » mesure le temps entre le début de la fenêtre analysée (2 s comprises) et la pose de la règle,
et non le délai depuis le début de l'attaque. Les valeurs sont celles de la première alerte de chaque essai.</p>
<p><b>Isolement sélectif :</b> pendant le blocage de l'ESP32 (83 paquets dans la fenêtre), la passerelle continuait de recevoir les mesures du DHT11 de l'ESP8266 : seule la carte fautive a été coupée.</p>
<p><b>Flood de l'ESP8266 :</b> les premières fenêtres observées ont reçu des scores de 0,22 et 0,57, sous le seuil. Le trafic arrivait
par à-coups alors qu'un téléchargement occupait le réseau (cause probable), loin des quelque 92 paquets par fenêtre de l'entraînement.
La détection est intervenue sur une fenêtre de 61 paquets. Après retour en mode normal et déblocage, 5 messages ont été reçus en
25 secondes sans nouvelle alerte.</p>
{fig(CAP / "dashboard.png", "Figure 5 — Tableau de bord après une attaque : alerte, explication SHAP, IP isolée et leurres", "wide")}
{fig(CAP / "camera_honeypot.png", "Figure 6 — Fausse page de connexion de la caméra", "small")}

<h2>5. Difficultés rencontrées</h2>
{tab(["Problème", "Cause identifiée", "Solution"], [
["Écran noir de l'installateur Kali", "affichage inutilisable dans la VM", "installation par le port série"],
["La VM relance l'installateur", "image ISO toujours insérée", "éjection de l'ISO"],
["Échec de <code>apt update</code>", "dépôt cdrom seul configuré", "ajout des dépôts en ligne"],
["Debian sans réseau", "interface désactivée dans la configuration", "correction de /etc/network/interfaces"],
["Carte différente de celle prévue", "ESP8266 au lieu d'ESP32", "bibliothèque conditionnelle et LED inversée"],
["Captures impossibles à écrire", "tcpdump abandonne les droits root", "option <code>-Z root</code>"],
["Première capture d'attaques trop courte (7 fenêtres)", "le brute-force Telnet bloquait la suite", "durée limitée par scénario"],
["Brute-force web en erreur", "la caméra répondait 401", "réponse 200 comme un formulaire (corrigé après la capture d'entraînement)"]])}

<h2>6. Limites</h2>
<ul>
<li><b>Peu de données</b> : 313 fenêtres collectées en une séance. Les fenêtres d'une même capture se retrouvent à l'entraînement et au test, ce qui rend le score optimiste.</li>
<li>Les essais en direct reprennent les types d'attaques appris ; la détection d'attaques inconnues n'est pas démontrée. Aucun jeu public (CICIoT2023, TON_IoT) n'a été intégré.</li>
<li>Un trafic lent ou irrégulier peut passer sous le seuil ou être détecté tard.</li>
<li>L'absence de faux positif n'a été vérifiée que sur de courtes durées.</li>
<li>La passerelle ne route pas le trafic : l'isolement coupe l'accès à la passerelle, pas aux autres machines du Wi-Fi.</li>
<li>Un blocage par adresse IP se contourne en changeant d'adresse.</li>
</ul>

<h2>7. Sécurité et vie privée</h2>
<ul>
<li><b>Minimisation</b> : le jeu de données ne contient que des métadonnées de flux. Les journaux des leurres et les captures brutes contiennent des adresses et des identifiants d'essai : ils sont à effacer après la soutenance.</li>
<li>Mots de passe Wi-Fi et du dashboard conservés hors du dépôt Git.</li>
<li>Dashboard protégé par authentification et échappement HTML des saisies des attaquants. En production : HTTPS et serveur WSGI.</li>
<li>Les droits <code>sudo</code> sans mot de passe et la clé SSH créés pour le laboratoire sont à retirer ensuite.</li>
<li>MQTT anonyme est un choix de leurre ; un broker réel doit utiliser TLS, l'authentification et des listes de contrôle d'accès.</li>
<li>Bonnes pratiques IoT : désactiver Telnet, mots de passe uniques, VLAN dédié, mises à jour signées.</li>
</ul>

<h2>8. Conclusion et perspectives</h2>
<p>La chaîne complète, de l'objet réel à l'isolement automatique, fonctionne dans le laboratoire : les leurres collectent les tentatives,
le modèle les détecte et chaque décision est expliquée. Les suites prioritaires sont d'élargir le jeu de données (durées, débits et
sessions différentes, jeu public), d'évaluer sur des captures séparées, de placer la passerelle en point d'accès pour filtrer réellement
le réseau des objets, et de sécuriser MQTT avec TLS.</p>

<h2>Annexe A — Reproduire la démonstration</h2>
<pre># passerelle
./scripts/demo.sh start
./scripts/demo.sh reset
# attaquant (cible : la passerelle du laboratoire uniquement)
./kali_attacks.sh IP_PASSERELLE scan|web|probe|mqtt|ssh|telnet
# test complet depuis le Mac
./scripts/test_demo.sh IP_PASSERELLE IP_KALI</pre>

<h2>Annexe B — Photos du montage</h2>
{photos}
"""

CSS = """
@page { size: A4; margin: 17mm 16mm 18mm; @bottom-center { content: counter(page); font: 9pt Helvetica; color:#6b7280 } }
body { font: 10.3pt/1.45 Helvetica, Arial, sans-serif; color:#111827; margin:0 }
h1 { font-size: 27pt; line-height:1.15; color:#1e3a8a; margin: 8px 0 14px }
h2 { font-size: 15pt; color:#1e3a8a; border-bottom:2px solid #1e3a8a; padding-bottom:3px; margin: 20px 0 9px; break-after:avoid }
h3 { font-size: 11.5pt; margin: 13px 0 6px; break-after:avoid }
.cover { break-after: page; padding-top: 38mm } .kicker { color:#6b7280; text-transform:uppercase; letter-spacing:.08em } .sub { font-size:14pt }
.summary { margin-top: 22mm; background:#eff6ff; border-left:4px solid #1d4ed8; padding: 2px 16px }
table { width:100%; border-collapse:collapse; margin:7px 0 11px; font-size:9.2pt; }
th,td { border:1px solid #d1d5db; padding:4px 7px; text-align:left; vertical-align:top } th { background:#e0e7ff } tr { break-inside:avoid }
.num td:not(:first-child) { text-align:center }
code, pre { font-family: Menlo, monospace; font-size:8.8pt } pre { background:#f3f4f6; padding:8px 10px; white-space:pre-wrap; break-inside:avoid }
figure { margin:9px 0; text-align:center; break-inside:avoid } img { max-width:100%; max-height:150mm }
figcaption, .legend { font-size:8.8pt; color:#4b5563 }
.row { display:flex; gap:10px; align-items:flex-end } .row figure { flex:1; min-width:0 }
.medium img { max-width:72% } .small img { max-width:52% } .photo img { max-height:105mm }
svg { break-inside:avoid } .todo { background:#fef3c7; padding:10px; border:1px dashed #b45309 }
"""

with tempfile.TemporaryDirectory() as tmp:
    page = Path(tmp) / "rapport.html"
    page.write_text(f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{BODY}</body></html>')
    OUT.unlink(missing_ok=True)
    try:
        subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", "--disable-gpu",
                        f"--user-data-dir={tmp}/profil", "--no-pdf-header-footer", f"--print-to-pdf={OUT}", page.as_uri()],
                       capture_output=True, timeout=60)
    except subprocess.TimeoutExpired:
        pass
print("PDF :", OUT, OUT.stat().st_size, "octets") if OUT.exists() else print("Échec de génération")
