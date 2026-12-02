# Phase 4 — Modèle supervisé

Mise à jour : 1 décembre 2026

## Objectif

Comparer un modèle entraîné sur les mesures de capteurs à la baseline statistique de la Phase 3. La cible est `actionable_alert`. Les labels restent dans un fichier séparé et sont sélectionnés uniquement pour l’entraînement, le réglage du seuil de décision et l’évaluation. Ils ne figurent jamais dans les six variables d’entrée.

## Modèle et découpage temporel

Modèle utilisé : pipeline `StandardScaler` + régression logistique avec `class_weight="balanced"`, pour tenir compte du faible nombre d’alertes.

- Jours 1–15 : premier entraînement (5 400 lignes, 41 alertes).
- Jours 16–20 : réglage du seuil de probabilité en maximisant le F1 (1 800 lignes, 27 alertes). Seuil retenu : **0,9153**.
- Jours 1–20 : réentraînement final (7 200 lignes, 68 alertes).
- Jours 21–30 : test temporel tenu à l’écart jusqu’à l’évaluation (3 600 lignes, 129 alertes).

Les variables d’entrée sont les six mesures : oxygène dissous, pH, température, ammoniac, turbidité et salinité. Les dates, les identifiants de bassin et tous les champs de labels sont exclus.

## Résultats sur les jours 21–30

| Méthode | Précision | Rappel | F1 | Vrais positifs | Fausses alertes | Alertes manquées |
|---|---:|---:|---:|---:|---:|---:|
| Régression logistique supervisée | 0,9375 | 0,9302 | **0,9339** | 120 | 8 | 9 |
| Baseline Edge Tukey IQR | 0,4912 | 0,8682 | 0,6275 | 112 | 116 | 17 |

La baseline statistique a produit 228 alertes sur 3 600 observations; le modèle supervisé en a produit 128, pour 129 alertes réelles selon le label de référence. Sur ce découpage précis, le modèle conserve un rappel élevé et produit beaucoup moins de fausses alertes.

## Interprétation et limites

Le jeu est synthétique et ne représente pas des mesures réelles. Les labels ont été créés avec ce jeu de données et les mesures contiennent des motifs artificiels; le modèle peut apprendre ces motifs sans être fiable en conditions réelles. Le seuil retenu vient d’une validation de cinq jours contenant seulement 27 alertes, donc il peut varier avec un autre échantillon. Ces scores ne sont ni une validation sanitaire, ni une promesse de détection sur un étang réel. Avant tout usage réel, il faudra des données réelles, une validation métier et un suivi de dérive.

Le modèle est sauvegardé dans `models/supervised_logistic_regression.joblib`. Le détail reproductible des métriques est dans `outputs/phase4-ml-evaluation.json`.

## Reproduire l’expérience

Depuis la racine du projet :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\scripts\train_supervised_model.py
```

Le script recrée le modèle et le rapport JSON. Il sélectionne les mesures dans `sensor_readings.csv`, joint uniquement la cible `actionable_alert` du fichier de labels, vérifie les périodes temporelles et écrit les métriques de comparaison.

## Prochaine phase

La Phase 5 intégrera le modèle retenu dans le pipeline Edge. Il faudra prévoir un mode de décision explicite, publier la version du modèle dans les résultats, garder un mécanisme de repli et comparer en continu les alertes du modèle avec la baseline avant de remplacer celle-ci.
