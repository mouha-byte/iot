# Honeypot IoT & Détection d'Intrusion par IA sur Passerelle (Projet 10)

Passerelle de sécurité IoT qui **attire** les attaquants avec des honeypots (Telnet/SSH, MQTT, caméra IP),
**détecte** les comportements malveillants avec un modèle **Random Forest** expliqué par **SHAP**, et
**isole** automatiquement l'IP fautive avec `iptables`. Un objet IoT réel (**ESP8266** NodeMCU, firmware
compatible **ESP32**) produit le trafic légitime et peut simuler un objet compromis (botnet type Mirai).

## 1. Architecture

```
            Wi-Fi du labo (partage de connexion dédié, isolé)
 ┌───────────────────────────── Mac M3 (hôte UTM) ─────────────────────────────┐
 │  VM « rpi-gateway » : Raspberry Pi virtualisé       VM Kali (attaquante)    │
 │  Debian 12 ARM64 · 4 cœurs · 4 Go · Bridged en0     Bridged en0             │
 │   ├─ Docker : Cowrie (23, 2222) · Mosquitto (1883)   nmap · hydra · flood   │
 │   │           Caméra IP piégée (8080)                    │                  │
 │   ├─ IDS temps réel : Scapy → Random Forest → SHAP → iptables              │
 │   └─ Dashboard Flask (5000)  ◄────────────── attaques ───┘                  │
 └──────────────────────────────────▲──────────────────────────────────────────┘
                                    │ MQTT (télémétrie / flood)
                              ESP32 DevKit (Wi-Fi)
```

### Pourquoi un Raspberry Pi virtualisé ?
Raspberry Pi OS (Bookworm) est une Debian 12 ARM64. La passerelle tourne donc sur **Debian 12 ARM64** dans
UTM (virtualisation native sur Apple Silicon), dimensionnée comme un Pi 4 (4 cœurs, 4 Go) : mêmes paquets,
même architecture, même code. L'émulation du matériel Pi (QEMU `raspi3b`) a été écartée : environ 10× plus
lente, 1 Go de RAM au maximum et pas de pont réseau Wi-Fi, donc incompatible avec Docker et le modèle IA.
Le projet se déploie **sans modification** sur un vrai Raspberry Pi 4/5 (64 bits).

## 2. Câblage de la carte (ESP8266 ou ESP32)

| Élément | Broche | Rôle |
|---|---|---|
| Câble USB-C → Mac | — | Alimentation 5 V, flashage, moniteur série 115200 bauds |
| Bouton FLASH (ESP8266) / BOOT (ESP32) | GPIO 0 | Appui court : bascule mode NORMAL ⇄ FLOOD (objet compromis) |
| Capteur DHT11 (VCC → 3V3, GND → GND) | DATA → GPIO 5 (D1) | Température et humidité de la télémétrie (simulées et signalées si absent) |
| LED bleue intégrée | GPIO 2 | Flash = message envoyé · clignotement rapide = flood · lent = hors ligne |
| (option) LED externe | GPIO 2 → 220 Ω → GND | Même indication, plus visible en vidéo |

## 3. Mise en place

### 3.1 VMs dans UTM (Mac Apple Silicon)
1. **RPi-Gateway** : UTM → *Virtualize* → *Linux* → ISO `debian-12.x-arm64-netinst.iso`, 4 Go de RAM, 4 cœurs,
   32 Go de disque. *Network* → **Bridged (Advanced)** → `en0`. Pendant l'installation : hostname `rpi-gateway`,
   utilisateur `pi`, logiciels : **SSH server** et **standard system utilities** uniquement. Ensuite, éjectez l'ISO.
2. **Kali** : ISO Kali ARM64 (ou galerie UTM), 3 Go de RAM, 2 cœurs, **Bridged en0**.
3. Mac, ESP32 et les deux VMs sur **le même Wi-Fi de laboratoire** (partage de connexion d'un téléphone).
4. Clonez la VM une fois installée (clic droit → *Clone*) : c'est votre sauvegarde.

### 3.2 Passerelle
```bash
# Depuis le Mac : copier le projet sur la VM
scp -r iot-sec-lab pi@<IP_RPI>:~/
ssh pi@<IP_RPI>
cd ~/iot-sec-lab
./scripts/setup_rpi.sh          # Docker, venv Python, dossiers de logs, lab.env
nano lab.env                    # renseigner IFACE, IPs et mot de passe du dashboard
exit                            # se reconnecter pour le groupe docker
ssh pi@<IP_RPI> && cd ~/iot-sec-lab
docker compose up -d --build
docker ps                       # 3 conteneurs « Up »
```

### 3.3 Carte ESP8266 / ESP32
1. Copiez `esp32/esp32_iot_node/secrets.example.h` en `secrets.h` (ignoré par Git) et renseignez le Wi-Fi
   (2,4 GHz) et l'IP de la passerelle.
2. Installez la carte (*esp8266* ou *esp32*) et la bibliothèque *PubSubClient*, puis téléversez
   `esp32_iot_node.ino` (carte « NodeMCU 1.0 » pour l'ESP8266).
3. Reportez l'IP affichée sur le moniteur série (115200) dans `lab.env` (`ESP32_IP`). Vérification :
```bash
mosquitto_sub -h localhost -t 'iot/#' -v
```

### 3.4 Kali
```bash
scp iot-sec-lab/scripts/{kali_attacks.sh,mqtt_flood.py} kali@<IP_KALI>:~/
sudo apt install -y nmap hydra curl python3-paho-mqtt
```

## 4. Jeu de données et entraînement

L'IDS temps réel doit être **arrêté** pendant les captures. Chaque capture ne garde que les paquets émis par
l'appareil concerné, ce qui garantit des étiquettes propres.

```bash
sudo ./scripts/capture.sh normal 600        # ESP32 en mode normal, 10 min
sudo ./scripts/capture.sh normal_mac 180    # pendant ce temps : SSH et navigation sur le dashboard depuis le Mac
sudo ./scripts/capture.sh attack 300        # pendant ce temps sur Kali : ./kali_attacks.sh <IP_RPI> all
sudo ./scripts/capture.sh esp32_flood 120   # appuyez une fois sur BOOT (mode FLOOD), puis à nouveau à la fin

source venv/bin/activate
python ids/train_ids.py                      # entraîne sur logs/datasets/*.csv
```
Résultats : `ids/ids_model.joblib` et, pour le rapport, `logs/report/metrics.json`, `confusion_matrix.png`,
`feature_importance.png` et `shap_summary.png`.

**Variables (fenêtre de 2 s, par IP source)** : `pkt_count`, `byte_count`, `avg_pkt_len`, `syn_count`,
`unique_dst_ports`, `has_mqtt_port`, `has_honeypot_port`.

## 5. Démonstration et tests

Sur la passerelle :
```bash
./scripts/demo.sh start     # honeypots + IDS + dashboard (services)
./scripts/demo.sh logs      # alertes de l'IDS en direct
./scripts/demo.sh reset     # débloque tout et efface les alertes
./scripts/demo.sh stop
```
Dashboard : `http://<IP_PASSERELLE>:5000` (identifiants dans `lab.env`).

Test de bout en bout depuis le Mac (clé SSH installée sur les deux VMs) :
```bash
./scripts/test_demo.sh <IP_PASSERELLE> <IP_KALI>
```

Scénario de soutenance : télémétrie normale → attaques `./kali_attacks.sh <IP> scan|telnet|web|mqtt`
(alerte, raisons SHAP, blocage) → appui sur FLASH (la carte est isolée) → bouton **Débloquer**.
Le mode guidé et les résultats attendus sont décrits dans [docs/GUIDE_TEST_ET_RAPPORT.md](docs/GUIDE_TEST_ET_RAPPORT.md).

## 6. Choix techniques

- **Docker** : chaque honeypot est isolé dans un conteneur, et un compromis éventuel ne touche pas l'hôte.
- **Blocage dans `INPUT` et `DOCKER-USER`** : le trafic vers les ports publiés par Docker passe par la chaîne
  FORWARD, si bien qu'une règle dans `INPUT` seule ne protégerait pas les honeypots.
- **Random Forest** : inférence en moins d'une milliseconde par fenêtre sur processeur ARM, aucun GPU nécessaire,
  et compatible avec `TreeExplainer` (SHAP exact et rapide). Un réseau de neurones serait plus lourd et moins explicable.
- **SHAP** : chaque alerte indique les 3 variables qui ont le plus poussé la décision (exemple :
  `unique_dst_ports=412` pour un scan).

## 7. Sécurité et vie privée

- **Laboratoire isolé** : attaques uniquement vers la passerelle du labo, sur un Wi-Fi dédié. Le honeypot n'est jamais exposé sur Internet.
- **Liste blanche** (Mac, routeur, passerelle) : l'IDS ne peut jamais couper l'administration.
- **Minimisation (RGPD)** : on ne stocke que les métadonnées de flux (aucun contenu de paquet dans les CSV).
  Les identifiants capturés par les honeypots sont des données de test du labo. À supprimer après la soutenance (`logs/`).
- **Dashboard** protégé par authentification HTTP, avec échappement HTML des données saisies par les attaquants (anti-XSS).
  Débloquer une IP passe par une requête POST. En production : HTTPS (reverse proxy) en plus.
- **Bonnes pratiques IoT** : désactiver Telnet, MQTT sur TLS (8883) avec authentification et ACL, VLAN dédié aux objets,
  mots de passe uniques par appareil, mises à jour OTA signées.

## 8. Arborescence

```
iot-sec-lab/
├── docker-compose.yml          honeypots + broker
├── lab.env.example             IPs du labo, seuil, identifiants dashboard
├── requirements.txt
├── mosquitto/config/mosquitto.conf
├── camera_honeypot/            fausse caméra IP (Flask)
├── ids/
│   ├── config.py               lecture de lab.env, liste blanche
│   ├── extract_features.py     pcap / sniff → 7 variables
│   ├── train_ids.py            Random Forest + métriques + graphiques SHAP
│   ├── ids_realtime.py         détection temps réel + isolement
│   ├── firewall.py             iptables (INPUT + DOCKER-USER)
│   └── shap_utils.py
├── dashboard/dashboard.py      supervision web
├── esp32/esp32_iot_node/       firmware Arduino (secrets.h privé)
├── docs/                       guide de test et de rédaction du rapport
└── scripts/                    installation, captures, attaques, démo, test, déblocage
```
