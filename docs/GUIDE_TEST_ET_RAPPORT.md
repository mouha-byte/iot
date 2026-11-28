# Guide de test et de rédaction du rapport — Projet 10

Les valeurs « attendues » ci-dessous sont des objectifs de fonctionnement. **Dans le rapport, ne recopiez
que les valeurs réellement mesurées** sur votre laboratoire.

## A. Préparer une séance
1. Activer le partage de connexion, puis connecter le Mac.
2. Démarrer les VMs **debian** (passerelle) et **kali**, brancher la carte ESP8266.
3. Vérifier les IPs (`ip a` sur chaque VM, moniteur série pour la carte). Si une IP a changé, corriger
   `lab.env` sur debian, et `secrets.h` si c'est celle de la passerelle (puis téléverser à nouveau).
4. Sur debian : `cd ~/iot-sec-lab && ./scripts/demo.sh start`

## B. Tests à réaliser

| # | Test | Commande ou action | Résultat attendu | Preuve à capturer |
|---|---|---|---|---|
| 1 | Honeypots actifs | `docker ps` | 3 conteneurs « Up » | capture du terminal |
| 2 | Télémétrie | `mosquitto_sub -h localhost -t 'iot/#' -v` | 1 message toutes les 5 s | capture |
| 3 | Dashboard | ouvrir `http://<IP>:5000` | demande de mot de passe, puis état « IDS actif » | capture |
| 4 | Pas de faux positif | laisser tourner 5 min sans attaque | aucune alerte, aucune IP isolée | capture, durée |
| 5 | Fausse caméra | navigateur sur `http://<IP>:8080`, saisir un identifiant fictif | « Identifiants invalides », tentative journalisée | capture du dashboard |
| 6 | Scan de ports | Kali : `./kali_attacks.sh <IP> scan` | alerte en quelques secondes, Kali isolée | alerte + SHAP |
| 7 | Brute-force Telnet | `telnet` (après déblocage) | tentatives dans Cowrie, alerte | `logs/cowrie/cowrie.json` |
| 8 | Brute-force web | `web` | tentatives caméra, alerte | dashboard |
| 9 | Flood MQTT | `mqtt` | alerte, isolement | alerte |
| 10 | Objet compromis | appui sur FLASH | carte isolée, LED en clignotement lent | vidéo |
| 11 | Preuve du blocage | `sudo iptables -L DOCKER-USER -n` | règle DROP sur l'IP | capture |
| 12 | Déblocage | bouton « Débloquer » (relâcher d'abord le mode flood) | la carte se reconnecte seule | vidéo |

Test automatique (tests 1, 3, 4, 6, 11, 12) depuis le Mac : `./scripts/test_demo.sh <IP_PASSERELLE> <IP_KALI>`

Entre deux attaques : bouton « Tout débloquer » ou `./scripts/demo.sh reset`. Une IP bloquée ne produit
plus de journaux dans les honeypots : pour montrer les identifiants capturés (tests 7 et 8) en entier,
lancez l'attaque IDS arrêté (`sudo systemctl stop iot-ids`), puis relancez `./scripts/demo.sh start`.

## C. Métriques à relever

| Mesure | Où la trouver | Ordre de grandeur attendu |
|---|---|---|
| Nombre de fenêtres normales / attaque | `logs/report/metrics.json` | au moins 100 par classe |
| Précision, rappel, F1 | idem | supérieurs à 0,90 |
| F1 en validation croisée | idem | proche du F1 de test |
| Matrice de confusion | `logs/report/confusion_matrix.png` | peu d'erreurs hors diagonale |
| Latence d'inférence | `metrics.json` | quelques millisecondes par fenêtre |
| Temps de détection et blocage | champ `response_ms` des alertes | environ 2 à 3 s (fenêtre de 2 s comprise) |
| Importance des variables, SHAP | `feature_importance.png`, `shap_summary.png` | ports, SYN et débit dominants |

Récupérer les graphiques sur le Mac :
`scp -r -i ~/.ssh/iot_lab kali@<IP_PASSERELLE>:~/iot-sec-lab/logs/report ./rapport_resultats`

**Un score proche de 100 % doit être commenté** : les classes viennent d'un petit laboratoire et de peu de
scénarios, il ne prouve pas que le modèle détecterait des attaques inconnues.

## D. Plan du rapport PDF
1. **Introduction** : botnets IoT (Mirai), objectifs, cadre éthique (laboratoire isolé, cibles personnelles).
2. **Architecture** : schéma Mac / UTM / debian ARM64 (à la place du Raspberry Pi) / Kali / ESP8266 ;
   tableau des IPs ; justification de la virtualisation et du remplacement de l'ESP32.
3. **Réalisation** : VMs en réseau Bridged ; honeypots Docker ; firmware (modes normal et flood) ;
   capture et 7 variables par fenêtre de 2 s ; Random Forest ; SHAP ; blocage `INPUT` + `DOCKER-USER` ; dashboard.
4. **Difficultés rencontrées** : écran noir de l'installateur Kali (console série) ; dépôt `cdrom` d'APT ;
   interface réseau désactivée après retrait de l'ISO ; carte ESP8266 (LED inversée, bibliothèque Wi-Fi) ;
   droits d'écriture de `tcpdump`.
5. **Tests et résultats** : tableau B complété avec « obtenu », métriques C, captures.
6. **Limites** : peu de données, scénarios connus ; la passerelle ne route pas le trafic (l'isolement coupe
   l'accès à la passerelle, pas à tout le Wi-Fi) ; blocage par IP contournable en changeant d'adresse ;
   MQTT sans authentification (volontaire pour le leurre).
7. **Sécurité et vie privée** : liste blanche, minimisation des données, identifiants de test uniquement,
   effacement des journaux après la soutenance, dashboard protégé (HTTP : ajouter HTTPS en production),
   bonnes pratiques IoT (désactiver Telnet, MQTT sur TLS, VLAN, mises à jour signées).
8. **Conclusion et perspectives** : jeu public CICIoT2023 / TON_IoT, MQTT sur TLS, blocage au niveau du routeur.

## E. Photos et vidéo (2 à 3 minutes)
Photos : la carte branchée ; l'écran avec les deux VMs ; le dashboard au calme puis en alerte.

| Temps | Contenu |
|---|---|
| 0:00 – 0:30 | architecture et matériel |
| 0:30 – 1:10 | télémétrie normale, dashboard calme |
| 1:10 – 2:00 | attaques Kali, alerte, explication SHAP, preuve `iptables` |
| 2:00 – 2:45 | appui sur FLASH, isolement de la carte, déblocage, métriques |

Ne montrez pas à l'écran le mot de passe Wi-Fi (`secrets.h`) ni celui du dashboard.

## F. Après la soutenance
Sur chaque VM : `sudo rm /etc/sudoers.d/lab`. Sur le Mac : supprimer la clé `~/.ssh/iot_lab`.
Sur debian : effacer `logs/`.
