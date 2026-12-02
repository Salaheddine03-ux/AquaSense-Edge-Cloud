# Phase 3 — Traitement Edge

Mise à jour : 1 décembre 2026

## But

Recevoir les mesures brutes via MQTT, vérifier qu’elles sont exploitables, détecter des valeurs inhabituelles sur le nœud Edge, puis publier un résultat structuré. Le traitement ne supprime ni ne corrige les valeurs extrêmes : il les conserve et les signale.

## Chaîne de traitement

1. `edge/subscriber.py` s’abonne à `water/sensors/raw`.
2. `edge/preprocessing.py` valide la structure JSON, les identifiants, les dates et les six mesures numériques finies. Les champs de labels (`incident_type`, `actionable_alert`, etc.) sont refusés pour éviter d’exposer la réponse attendue au détecteur.
3. `edge/detector.py` compare chaque mesure aux bornes statistiques chargées depuis `models/baseline_thresholds.json`.
4. Chaque message valide est publié sur `water/sensors/processed`. Si son statut est `ANOMALY`, le même résultat est aussi publié sur `water/alerts`.

## Justification de la baseline

Aucun seuil de sécurité pour l’eau n’est déduit de cette méthode. Les bornes sont des clôtures de Tukey, calculées séparément pour chaque mesure avec `Q1 − 1,5 × IQR` et `Q3 + 1,5 × IQR`, sur les seules observations étiquetées NORMAL des jours 1 à 20. Les labels servent uniquement à constituer la période de calibration; ils ne sont jamais transmis par MQTT ni consultés à l’exécution Edge. C’est une baseline statistique expérimentale sur un jeu synthétique, pas une norme sanitaire.

- Observations NORMAL de calibration : 7 063.
- Période de calibration : jours 1 à 20.
- Bornes produites :

| Mesure | Borne basse | Borne haute |
|---|---:|---:|
| Oxygène dissous (`DO_mgL`) | 2,902 | 10,094 |
| Ammoniac (`NH3_mgL`) | 0,00725 | 0,03885 |
| Salinité (`Salinity_ppt`) | 0,011 | 0,811 |
| Température (`Temperature_C`) | 25,474 | 30,834 |
| Turbidité (`Turbidity_NTU`) | 13,985 | 29,865 |
| pH | 6,536 | 8,464 |

## Vérifications réalisées

- Détecteur local : un message au centre des bornes reçoit `NORMAL`; une turbidité à 30,865 reçoit `ANOMALY` et indique `Turbidity_NTU / HIGH`.
- Prévention de fuite : un champ d’évaluation tel que `actionable_alert` est rejeté par la validation.
- Intégration MQTT locale : deux messages ont été publiés vers `water/sensors/raw` et reçus par l’Edge; bilan observé : `valid=2`, `rejected=0`, `alerts=1`. Le message normal a été classé `NORMAL`, le message de turbidité élevée `ANOMALY`.
- Validation temporelle exploratoire sur les jours 21 à 30 (3 600 observations), comparée au label `actionable_alert` conservé à part : TN=3 355, FP=116, FN=17, TP=112; précision=0,4912, rappel=0,8682, F1=0,6275. La baseline détecte la plupart des alertes du jeu, mais produit aussi des faux positifs. Ces scores décrivent uniquement ce dataset synthétique et ne démontrent pas une performance opérationnelle.

## Fichiers

- `edge/preprocessing.py` — validation et exclusion des champs de labels.
- `edge/detector.py` — détection à bornes statistiques.
- `edge/subscriber.py` — consommateur MQTT et publication des résultats/alertes.
- `scripts/calibrate_baseline.py` — calcul des bornes avec la période normale de calibration.
- `models/baseline_thresholds.json` — bornes calculées et métadonnées.
- `edge/README.md` — commandes pour reproduire le test local.

## Limites

Le dataset est synthétique et les clôtures IQR signalent des écarts statistiques, pas nécessairement un danger pour la santé. Les paramètres n’ont pas tous la même forme de distribution, et les seuils globaux ne modélisent pas les différences entre bassins ni la dérive temporelle. La Phase 4 évaluera si un modèle d’apprentissage supervisé apporte une meilleure détection sur la même période temporelle de validation.
