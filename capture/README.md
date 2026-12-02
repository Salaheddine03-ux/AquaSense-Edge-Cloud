# Captures de la Phase 2 — MQTT

Ces images documentent les essais manuels du publisher, du subscriber et du broker Mosquitto.

| Fichier | Signification |
|---|---|
| `01_broker_mosquitto_et_echanges_qos1.png` | Le service Mosquitto est arrêté puis mis en démarrage manuel; le broker local démarre sur le port 1883. Les journaux montrent l’abonnement au topic `water/sensors/raw`, des publications du simulateur et des accusés de réception QoS 1. |
| `02_subscriber_tests_courts_et_attente_replay_complet.png` | Le subscriber valide d’abord cinq messages. Une tentative avec `--limit 10800` reste ensuite en attente et est interrompue avec zéro message; une nouvelle écoute reçoit cinq messages. Cette capture illustre pourquoi le subscriber doit être lancé avant le publisher pour le replay complet. |
| `03_publisher_deux_replays_de_5_messages.png` | Deux exécutions courtes du publisher envoient chacune cinq messages. La commande du subscriber `--limit 10800` apparaît après ces essais, mais la capture ne montre pas le replay complet. |

Les captures montrent des essais courts et leur préparation. Elles ne constituent pas une preuve visuelle du replay complet de 10 800 messages.
