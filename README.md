# Honeypot IoT et détection d'intrusion par IA sur passerelle (Projet 10)

**Auteurs :** Mouhanned Maliki et Ahlem Horcheni · **Encadrante :** Lamia Chaari

Un **gardien intelligent pour objets connectés** : il attire les attaquants avec de faux services, observe le réseau,
reconnaît les comportements anormaux avec une intelligence artificielle, **explique** sa décision et **bloque**
automatiquement la machine fautive. Un tableau de bord montre tout en direct.

![Tableau de bord](docs/images/dashboard.png)

📄 **Rapport expliqué pour débutants :** [Rapport_Global_Projet10.pdf](docs/rapports/Rapport_Global_Projet10.pdf) ·
**Rapport technique :** [Rapport_Projet10.pdf](docs/rapports/Rapport_Projet10.pdf)

## Sommaire
1. [Comprendre en deux minutes](#1-comprendre-en-deux-minutes) · 2. [Architecture](#2-architecture) ·
3. [Matériel et câblage](#3-matériel-et-câblage) · 4. [Installation](#4-installation-pas-à-pas) ·
5. [Utilisation](#5-utilisation-au-quotidien) · 6. [Intelligence artificielle](#6-comment-lia-fonctionne) ·
7. [Tests et résultats](#7-tests-et-résultats) · 8. [Raspberry Pi](#8-utiliser-un-vrai-raspberry-pi) ·
9. [Dépannage](#9-dépannage) · 10. [Limites](#10-limites) · 11. [Sécurité](#11-sécurité-éthique-et-vie-privée) ·
12. [Fichiers](#12-contenu-du-dépôt)

## 1. Comprendre en deux minutes

Les objets connectés (caméras, capteurs...) sont souvent mal protégés. Des pirates les détournent et les regroupent
en réseaux de machines infectées (comme **Mirai**). Trop faibles pour se défendre, on place un **gardien** à côté d'eux.

| Étape | Ce qui se passe |
|---|---|
| 1. Fonctionnement normal | Des cartes envoient température et humidité toutes les 5 secondes |
| 2. Pièges | De faux services (Telnet/SSH, caméra, messagerie ouverte) attirent l'attaquant et notent ses actions |
| 3. Détection | Toutes les 2 secondes, l'IA donne à chaque adresse un score entre 0 et 1 |
| 4. Explication | SHAP indique les 3 raisons principales de la décision |
| 5. Réaction | À partir de 0,70, le pare-feu bloque l'adresse ; un bouton permet de la débloquer |

| Mot | Sens |
|---|---|
| Honeypot | Faux service servant d'appât |
| Passerelle | Ordinateur placé entre les objets et le reste du réseau |
| MQTT / broker | Messagerie légère des objets ; le broker est la boîte aux lettres |
| Flood | Envoi massif de messages |
| iptables | Pare-feu de Linux |
| Random Forest | Modèle d'IA formé de nombreux arbres de décision qui votent |
| SHAP | Méthode qui explique une prédiction |

## 2. Architecture

```text
                      Wi-Fi du laboratoire (partage de connexion)
   ESP8266 + DHT11 ─┐                                        ┌─ Kali Linux (attaquant)
                    │  MQTT   ┌───────────────────────────┐  │
   ESP32 ───────────┴───────► │ Passerelle (Debian ARM64) │ ◄┘ attaques contrôlées
                              │  Cowrie      23, 2222     │
                              │  Mosquitto   1883         │
                              │  Fausse caméra 8080       │
                              │  IDS : Scapy → RF → SHAP  │
                              │  Pare-feu : iptables      │
                              │  Dashboard   5000         │ ◄── navigateur du Mac
                              └───────────────────────────┘
```

| Machine | Rôle | Configuration utilisée | Adresse pendant les essais |
|---|---|---|---|
| Mac M3 Pro | héberge les VMs, administration | UTM | 10.122.232.252 |
| VM `debian` | passerelle (rôle du Raspberry Pi) | Debian 13 ARM64, 4 cœurs, 4 Go, 32 Go | 10.122.232.254 |
| VM `kali` | attaquant autorisé | Kali 2026.3 ARM64, 2 cœurs, 3 Go | 10.122.232.253 |
| NodeMCU ESP8266 | objet n°1, capteur DHT11 | cœur Arduino 3.1.2 | 10.122.232.144 |
| ESP32 | objet n°2, sans capteur | cœur Arduino 2.0.17 | 10.122.232.99 |

> Les adresses sont attribuées automatiquement : **vérifiez les vôtres** et remplacez celles des exemples.

**Pourquoi une Debian virtualisée ?** Aucun Raspberry Pi n'était disponible pendant la réalisation. Debian ARM64 offre
la même famille de processeur et la même base logicielle que Raspberry Pi OS.

## 3. Matériel et câblage

| Élément | Branchement | Rôle |
|---|---|---|
| DHT11 VCC | 3V3 de l'ESP8266 | alimentation |
| DHT11 GND | GND | masse |
| DHT11 DATA | **D1 (GPIO 5)** | température et humidité |
| Bouton FLASH (ESP8266) ou BOOT (ESP32) | GPIO 0, intégré | appui court : normal ⇄ flood |
| LED intégrée | GPIO 2 | éclair = envoi · rapide = flood · lent = hors ligne |
| USB | vers le Mac | programmation, câble **de données** |

Un capteur nu à 4 broches demande une résistance de 10 kΩ entre DATA et 3V3. Sans capteur, la carte envoie des valeurs
inventées, signalées par `"capteur":"simule"`.

## 4. Installation pas à pas

### 4.1 Préparer
- [UTM](https://mac.getutm.app), les images **ARM64** de Debian (netinst) et de Kali (Installer).
- Un partage de connexion en **2,4 GHz** ; Mac, VMs et cartes sur ce même réseau.

### 4.2 VM passerelle
UTM → *Virtualize* → *Linux* → image Debian, réseau **Bridged** sur `en0`. Utilisateur **`kali`** (nom attendu par les
scripts de test), logiciels : *SSH server* et *standard system utilities*. Ensuite, **éjecter l'ISO**.

| Problème rencontré | Solution |
|---|---|
| La VM relance l'installateur | éjecter l'ISO |
| `apt update` cherche un CD-ROM | commenter la ligne `cdrom` de `/etc/apt/sources.list`, ajouter `deb http://deb.debian.org/debian trixie main` |
| Pas de réseau (`enp0s1` DOWN) | dans `/etc/network/interfaces` : `allow-hotplug enp0s1` et `iface enp0s1 inet dhcp` |

### 4.3 VM Kali
Même réseau Bridged. Si l'installateur affiche un **écran noir**, ajouter un port série à la VM et installer par ce port
(dans GRUB, remplacer `console=tty0` par `console=ttyAMA0`). Puis :
```bash
sudo apt update && sudo apt install -y nmap hydra curl python3-paho-mqtt git openssh-server
sudo systemctl enable --now ssh
git clone https://github.com/mouha-byte/iot.git && cp iot/scripts/kali_attacks.sh iot/scripts/mqtt_flood.py ~/
```

### 4.4 Installer la passerelle (sur la VM Debian)
```bash
sudo apt update && sudo apt install -y git
git clone https://github.com/mouha-byte/iot.git ~/iot-sec-lab
cd ~/iot-sec-lab
./scripts/setup_rpi.sh        # Docker, Python, bibliothèques, lab.env
nano lab.env                  # interface, adresses, mot de passe du dashboard
exit                          # se reconnecter pour utiliser Docker
cd ~/iot-sec-lab && docker compose up -d --build && docker ps     # 3 conteneurs « Up »
```
`lab.env` :

| Variable | Sens |
|---|---|
| `IFACE` | interface réseau (`ip a`) |
| `GATEWAY_IP`, `MAC_IP`, `ROUTER_IP` | **liste blanche** : jamais bloquées |
| `KALI_IP`, `ESP32_IP` | utilisées pour étiqueter les captures |
| `IDS_THRESHOLD` | seuil de blocage (0,70) |
| `DASHBOARD_USER`, `DASHBOARD_PASSWORD` | accès au tableau de bord, **à changer** |

### 4.5 Programmer les cartes
```bash
cd esp32/esp32_iot_node && cp secrets.example.h secrets.h     # Wi-Fi + adresse de la passerelle
```
Installer la carte (`esp8266` ou `esp32`) et la bibliothèque **PubSubClient** dans l'IDE Arduino, ou avec `arduino-cli` :
```bash
arduino-cli compile -u -p <PORT> -b esp8266:esp8266:nodemcuv2 esp32/esp32_iot_node
arduino-cli compile -u -p <PORT> -b esp32:esp32:esp32:UploadSpeed=115200 esp32/esp32_iot_node
```
Moniteur série à **115200** bauds. Vérification sur la passerelle :
```bash
mosquitto_sub -h localhost -t 'iot/#' -v
```

### 4.6 Collecter les données et entraîner (obligatoire la première fois)
Le modèle n'est pas fourni : il se construit avec **vos** captures, IDS arrêté.
```bash
sudo ./scripts/capture.sh normal 600        # carte en mode normal
sudo ./scripts/capture.sh normal_mac 180    # trafic d'administration depuis le Mac
sudo ./scripts/capture.sh attack 240        # pendant les attaques Kali (scénarios un par un, durée limitée)
sudo ./scripts/capture.sh esp32_flood 110   # carte en mode flood (renseigner son adresse dans ESP32_IP)
./venv/bin/python ids/train_ids.py
```
Le brute-force Telnet peut rester bloqué : limitez-le avec `timeout 20 ./kali_attacks.sh <IP> telnet`.

## 5. Utilisation au quotidien

```bash
./scripts/demo.sh start     # honeypots + IDS + dashboard
./scripts/demo.sh status    # état et adresses bloquées
./scripts/demo.sh logs      # alertes en direct
./scripts/demo.sh reset     # tout débloquer et effacer les alertes
./scripts/demo.sh stop
```
- **Dashboard :** `http://<IP_PASSERELLE>:5000`
- **Fausse caméra :** `http://<IP_PASSERELLE>:8080`. Aucun mot de passe ne fonctionne, c'est un piège.
  **N'y saisissez jamais un vrai mot de passe**, tout est enregistré.
- **Attaques (depuis Kali, vers votre passerelle uniquement) :**
```bash
./kali_attacks.sh <IP_PASSERELLE> scan     # ou web, probe, mqtt, ssh, telnet
```

![Fausse caméra](docs/images/camera_honeypot.png)

## 6. Comment l'IA fonctionne

Pour chaque adresse et chaque tranche de 2 secondes, 7 variables sont calculées :

| Variable | Signification |
|---|---|
| `pkt_count` | nombre de paquets |
| `byte_count` | volume en octets |
| `avg_pkt_len` | taille moyenne |
| `syn_count` | ouvertures de connexion |
| `unique_dst_ports` | ports différents visés |
| `has_mqtt_port` | port 1883 visé |
| `has_honeypot_port` | port piège visé |

Une **Random Forest** (100 arbres) donne la probabilité d'attaque ; **SHAP** classe les variables qui ont pesé.
Le blocage est posé dans `INPUT` **et** `DOCKER-USER` : le trafic vers les conteneurs ne passe pas par `INPUT`.
Seul le trafic du réseau local destiné à la passerelle est analysé.

## 7. Tests et résultats

Données du laboratoire : **313 tranches** (203 normales, 110 attaques), 75 % apprentissage, 25 % test.

| Mesure (79 tranches de test) | Valeur |
|---|---|
| Exactitude | 96,2 % |
| Précision | 96,3 % |
| Rappel | 92,9 % |
| F1 | **94,6 %** |
| F1 en validation croisée | 95,3 % ± 7,2 |
| Inférence | 1,85 ms par tranche |

| ![Matrice](docs/images/confusion_matrix.png) | ![Importance](docs/images/feature_importance.png) |
|---|---|

![SHAP](docs/images/shap_summary.png)

### Test global automatique : 23 / 23
Services, 60 s d'usage normal avec les deux cartes, six attaques détectées et bloquées, isolement sélectif et déblocage
([journal](docs/resultats/test_global_auto.txt)).

| Essai en direct | Score | Paquets | Résultat |
|---|---|---|---|
| Scan | 1,00 | 1234 | isolée |
| Brute-force web | 1,00 | 388 | isolée |
| Sondage d'URL | 0,99 | 49 | isolée |
| Flood MQTT | 1,00 | 323 | isolée |
| Brute-force SSH | 0,82 | 216 | isolée |
| Brute-force Telnet | 1,00 | 24 | isolée |
| Flood ESP8266 | 0,88 | 61 | isolé, **avec retard** (réseau chargé) |
| Flood ESP32 | 1,00 | 83 | isolé, l'ESP8266 continuait d'émettre |

Le traitement d'une tranche jusqu'au blocage prend environ **2,1 s** (observation de 2 s comprise). Ce n'est pas le délai
depuis le début de l'attaque.

### Rejouer les tests (depuis le Mac, avec une clé SSH installée sur les deux VMs)
```bash
./scripts/test_demo.sh   <IP_PASSERELLE> <IP_KALI>                                  # test court
./scripts/test_global.sh <IP_PASSERELLE> <IP_KALI> <IP_ESP8266> <IP_ESP32>          # complet, avec boutons
AUTO=1 ./scripts/test_global.sh <IP_PASSERELLE> <IP_KALI> <IP_ESP8266> <IP_ESP32>   # sans les boutons
```
Les scripts demandent un accès `sudo` sans mot de passe sur les VMs de laboratoire ; **retirez-le ensuite**.

## 8. Utiliser un vrai Raspberry Pi

> **Non testé** sur du matériel réel à la date de ce dépôt. Le code est prévu pour fonctionner sans réécriture.

1. Pi 3, 4 ou 5 avec **Raspberry Pi OS Lite 64 bits** (2 Go de RAM ou plus conseillés), utilisateur `kali`, SSH activé.
2. Suivre la section 4.4 sur le Pi.
3. Dans `lab.env` : `IFACE=wlan0` (ou `eth0`) et `GATEWAY_IP` = adresse du Pi. Désactiver l'économie d'énergie Wi-Fi :
   `sudo iw wlan0 set power_save off`.
4. Réentraîner le modèle sur le Pi (section 4.6).
5. Mettre l'adresse du Pi dans `secrets.h` et reprogrammer les cartes.
6. Lancer `test_global.sh` avant de considérer l'installation valide.

## 9. Dépannage

| Symptôme | Piste |
|---|---|
| Dashboard inaccessible | adresse en `http://`, même Wi-Fi, `./scripts/demo.sh status` |
| LED qui clignote lentement | Wi-Fi ou adresse de la passerelle incorrects, ou carte bloquée |
| Carte rebloquée après déblocage | elle est encore en mode flood : second appui ou bouton RST / EN |
| `capteur: simule` avec un DHT11 | vérifier les trois fils, DATA sur D1 |
| Échec de téléversement ESP32 | vitesse 115200, maintenir BOOT |
| Port USB absent | utiliser un câble de données |
| Plus rien après redémarrage | les adresses ont changé : corriger `lab.env` et `secrets.h` |

## 10. Limites
- Peu de données, collectées en une séance ; les tranches d'une même capture se retrouvent à l'apprentissage et au test.
- La détection d'attaques inconnues n'est pas démontrée ; aucun jeu public n'a été intégré.
- Un trafic lent ou irrégulier peut être détecté tard ou échapper au modèle.
- La passerelle ne route pas le Wi-Fi : elle protège ses propres services.
- Un changement d'adresse contourne le blocage. MQTT et le dashboard ne sont pas chiffrés.

## 11. Sécurité, éthique et vie privée
- **N'attaquez que vos propres machines de laboratoire.** Ne pas exposer le honeypot sur Internet.
- `secrets.h`, `lab.env`, les journaux et les captures sont exclus de Git.
- Effacer les journaux après la démonstration ; retirer la clé SSH et les droits `sudo` temporaires.
- En production : MQTT sur TLS avec authentification, HTTPS, VLAN dédié, mots de passe uniques, mises à jour signées.

## 12. Contenu du dépôt
```text
├── docker-compose.yml, mosquitto/, camera_honeypot/   les trois pièges
├── ids/              extraction, entraînement, détection, pare-feu
├── dashboard/        tableau de bord Flask
├── esp32/            firmware commun ESP8266 / ESP32
├── scripts/          installation, captures, attaques, démo, tests, collecte de preuves
├── docs/             images, résultats, rapports PDF et guide de test
├── rapport/          scripts qui génèrent les rapports (à partir de preuves locales)
├── lab.env.example   modèle de configuration
└── requirements.txt  bibliothèques Python
```
Guide de test détaillé : [docs/GUIDE_TEST_ET_RAPPORT.md](docs/GUIDE_TEST_ET_RAPPORT.md).
