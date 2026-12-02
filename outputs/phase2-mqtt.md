# Phase 2 — Simulation MQTT

Mise à jour : 1 décembre 2026

## Objectif

Rejouer le CSV AquaSense comme messages JSON sur MQTT, puis recevoir les messages avec un subscriber Python. Le publisher transmet uniquement les mesures de capteur; les labels restent séparés pour éviter toute fuite vers le détecteur.

## Composants

- `simulator/publisher.py` : lecture ligne par ligne de `data/processed/sensor_readings.csv`; publication QoS 1; configuration de l’hôte, du port, du topic, de la cadence et du nombre de bassins.
- `simulator/subscriber.py` : abonnement à `water/sensors/raw`, validation du JSON et affichage des messages.
- `config/mosquitto.conf` : écoute uniquement sur `127.0.0.1:1883` pour la démo locale.
- `simulator/README.md` : commandes pour lancer le broker, le subscriber et le publisher.
- `requirements.txt` : `paho-mqtt==2.2.0` ajouté aux dépendances.

Le message inclut un identifiant déterministe, un identifiant de capteur, le bassin, l’heure de mesure, l’heure réelle d’émission UTC et six mesures numériques. Pour comparer les architectures, utiliser la même source, la même cadence et le même nombre de bassins.

## Vérifications

- Aide CLI des deux scripts : réussie.
- Validation du JSON : six mesures numériques et aucun label.
- Essai court : 5 publiés, 5 reçus et validés.
- Replay complet exécuté : **10 800 publiés, 10 800 reçus et validés**.
- Les journaux Mosquitto montrent l’abonnement au topic, les messages PUBLISH et leurs accusés PUBACK QoS 1.
- Un défaut initial du callback Paho (tentative de convertir `ReasonCode` en entier) a été corrigé en comparant directement à `0`; le replay complet a ensuite réussi.

## État Windows

Mosquitto 2.1.4 a été installé depuis le [site officiel](https://mosquitto.org/download/). Authenticode le signale `NotSigned`; SHA-256 du programme d’installation : `034017C8F8E3B5B86BDBD971F6C5184370311058E4DE7B96A0F10204BBB9E7C8`. L’installateur a défini `MOSQUITTO_DIR` et créé le service Windows `mosquitto`.

Les captures reçues ensuite montrent l’exécution de `Stop-Service -Name mosquitto` et `Set-Service -Name mosquitto -StartupType Manual`, avec l’état final **Stopped**. Le broker de démo est lancé manuellement avec la configuration du projet, puis arrêté avec Ctrl+C.

## Captures

Les fichiers sont dans `capture/`; leurs descriptions complètes sont dans `capture/README.md`.

| Fichier | Ce qu’il montre |
|---|---|
| `01_broker_mosquitto_et_echanges_qos1.png` | Service arrêté/manuel, broker démarré sur 1883, abonnement et échanges QoS 1. |
| `02_subscriber_tests_courts_et_attente_replay_complet.png` | Réception d’essais courts; une écoute `--limit 10800` attend lorsqu’aucun replay complet ne tourne. |
| `03_publisher_deux_replays_de_5_messages.png` | Deux exécutions limitées à cinq messages. |

Ces captures illustrent des essais courts. Le résultat du replay complet de 10 800 messages a été confirmé séparément dans les sorties d’exécution.

## Commandes de démonstration

Terminal 1 — broker :

```powershell
& 'C:\Program Files\Mosquitto\mosquitto.exe' -c .\config\mosquitto.conf -v
```

Terminal 2 — subscriber :

```powershell
.\.venv\Scripts\python.exe .\simulator\subscriber.py --limit 5
```

Terminal 3 — publisher court :

```powershell
.\.venv\Scripts\python.exe .\simulator\publisher.py --sensor-count 15 --rate 100 --max-messages 5
```

Pour le dataset complet, démarrer d’abord le subscriber avec `--limit 10800`, puis lancer le publisher sans `--max-messages`. Arrêter le broker après que le subscriber affiche `Valid messages received: 10800`.

La configuration accepte les connexions anonymes seulement sur la boucle locale; ne pas l’exposer sur un réseau public ou partagé.
