# Suivi du projet AquaSense — Data + AI

Dernière mise à jour : 1 décembre 2026

## Avancement

| Phase | État | Résumé |
|---|---|---|
| Phase 0 — Environment Setup | Terminée | Python 3.13.12 géré par uv; environnement `.venv` préparé. |
| Phase 1 — Dataset and EDA | Terminée | Provenance, licence et structure vérifiées; données brutes conservées et labels séparés des mesures. |
| Phase 2 — MQTT Simulation | Terminée | Broker Mosquitto local; publisher/subscriber testés; replay complet de 10 800 messages validé. Captures classées dans `capture/`. |
| Phase 3 — Edge Processing | Terminée | Validation MQTT, baseline Tukey, détection et publication d’alertes testées. |
| Phase 4 — Machine Learning | Terminée | Régression logistique entraînée avec découpage temporel; F1 de 0,9339 sur les jours 21–30 contre 0,6275 pour la baseline. Résultat exploratoire sur données synthétiques. |
| Phase 5 — Integration | À commencer | Intégrer le modèle entraîné au traitement Edge et conserver la baseline pour comparaison/repli. |

## Phases terminées

- **Phase 0 — environnement :** Python 3.13.12 et pip sont disponibles dans `.venv`. Dépendances de données, MQTT et apprentissage automatique consignées dans `requirements.txt`.
- **Phase 1 — données :** dataset synthétique de 10 800 lignes, 17 colonnes, 15 bassins et 30 jours. Voir le [rapport EDA](phase1-data-eda.md).
- **Phase 2 — MQTT :** publisher et subscriber ont échangé 10 800 messages. Les captures et commandes sont dans `phase2-mqtt.md` et `capture/README.md`.
- **Phase 3 — Edge :** validation, baseline IQR et publication sur `water/sensors/processed` et `water/alerts`. Voir le [rapport de Phase 3](phase3-edge.md).
- **Phase 4 — ML :** modèle supervisé, seuil réglé uniquement sur les jours 16–20, test final sur les jours 21–30. Voir le [rapport de Phase 4](phase4-ml.md) et les [métriques détaillées](phase4-ml-evaluation.json).

## Limites générales

Les données et leurs labels sont synthétiques. Les seuils et les modèles présentés sont des expériences comparatives, pas des limites réglementaires ou une garantie de qualité d’eau réelle. Toute utilisation réelle nécessiterait des données provenant de capteurs calibrés, une validation par des spécialistes et un suivi de performance dans le temps.

## Prochaine étape — Phase 5

Intégrer le pipeline supervisé au subscriber Edge. Le résultat devra inclure le statut, le score, le seuil et la version du modèle. Avant d’envisager un remplacement de la baseline, observer les deux méthodes côte à côte sur le flux MQTT et conserver une option de retour à la baseline.
