# Phase 1 — Analyse du dataset AquaSense

Mise à jour : 1 décembre 2026

## Source et limites d’interprétation

La source officielle est [AquaSense_Dataset, Mendeley Data, version 1](https://data.mendeley.com/datasets/fhnb2h7hyc/1), DOI [10.17632/fhnb2h7hyc.1](https://doi.org/10.17632/fhnb2h7hyc.1), publiée le 5 août 2026 par Chinecherem Umezuruike, Oluwadarasimi Salau et Ogechukwu Obarakpo. La fiche accorde la licence **CC BY 4.0** : conserver cette attribution si les données sont redistribuées.

La documentation précise que les 10 800 lectures horaires de 15 bassins hypothétiques sur 30 jours sont **générées par ordinateur**, et ne sont pas des mesures réelles de capteurs. Elles conviennent à une simulation de pipeline et à des expériences contrôlées sur les labels fournis, mais ne valident pas à elles seules des seuils ou des performances en conditions réelles.

La page décrit également des valeurs lissées par EWMA. Le CSV local inspecté ne contient pas de colonnes EWMA : il comporte les six paramètres bruts et des indicateurs/labels. La correspondance de taille, de période, de nombre de bassins et de paramètres est cohérente avec la description, mais cette différence de colonnes doit être clarifiée si les valeurs lissées sont nécessaires.

## Contrôles réalisés

- **Taille et structure :** 10 800 lignes, 17 colonnes; 15 bassins, exactement 720 lignes par bassin.
- **Temps :** du 2026-01-01 00:00 au 2026-01-30 23:00; zéro horodatage invalide et zéro intervalle différent d’une heure dans chaque série.
- **Clés :** zéro doublon de ligne complète et zéro doublon `(pond_id, timestamp)`.
- **Mesures :** aucune valeur manquante dans les six colonnes numériques.
- **Labels :** aucune valeur manquante dans les champs de labels/alertes. `incident_type` est vide sur 10 486 lignes, exactement le nombre de lignes `NORMAL`; ces blancs sont cohérents avec l’absence d’incident et ne sont pas imputés.
- **Types lus par pandas :** identifiants et labels textuels; `day`, `hour_of_day`, `ground_truth_rank` et les indicateurs d’alerte entiers; mesures et score numériques; `timestamp` lu comme texte puis converti en date uniquement pour contrôler la chronologie.

## Répartition des labels

| `ground_truth_tier` | Lignes | Part |
|---|---:|---:|
| NORMAL | 10 486 | 97,09 % |
| WATCH | 117 | 1,08 % |
| WARNING | 183 | 1,69 % |
| CRITICAL | 14 | 0,13 % |

`actionable_alert=1` apparaît sur 197 lignes (1,82 %) et correspond ici aux niveaux WARNING et CRITICAL. La classe positive est donc minoritaire. Lors des évaluations futures, la précision, le rappel et le F1 devront accompagner la matrice de confusion; l’exactitude seule serait peu informative.

Le CSV fournit aussi `baseline_alert`, `reasoning_proxy_alert` et `reasoning_proxy_score`. Ce sont des sorties ou variables dérivées déjà présentes dans le dataset, pas des entrées de capteur. `incident_type`, `ground_truth_tier`, `ground_truth_rank` et `actionable_alert` servent à l’analyse/évaluation. Ces colonnes sont séparées pour éviter la fuite de labels dans les entrées du détecteur.

## Résumé des six mesures

Valeurs calculées sur les 10 800 lignes. Les extrêmes décrivent ce jeu synthétique et ne sont pas interprétés ici comme des limites réglementaires.

| Mesure | Moyenne | Médiane | Minimum | Maximum |
|---|---:|---:|---:|---:|
| DO (mg/L) | 6,4859 | 6,4820 | 0,0500 | 8,2610 |
| pH | 7,4972 | 7,4990 | 5,9560 | 8,0150 |
| Température (°C) | 28,2198 | 28,2620 | 21,2480 | 31,3090 |
| NH₃ (mg/L) | 0,0240 | 0,0229 | 0,0048 | 0,2081 |
| Turbidité (NTU) | 22,2239 | 21,9400 | 11,5100 | 112,1700 |
| Salinité (ppt) | 0,4084 | 0,4100 | 0,1110 | 0,6820 |

La corrélation de Pearson entre DO et pH vaut **0,920**. Vu le caractère généré des données, cette relation peut refléter les règles du simulateur; elle ne doit pas être présentée comme une conclusion écologique sur des mesures réelles.

## Préparation reproductible

Le fichier brut a été conservé sous `data/raw/AquaSense_Dataset.csv`. Le script `scripts/prepare_dataset.py` produit :

- `data/processed/sensor_readings.csv` : 10 colonnes (`pond_id`, horodatage, jour/heure et six mesures), sans labels;
- `data/processed/evaluation_labels.csv` : 9 colonnes (`pond_id`, horodatage, type d’incident, niveaux de référence, alertes et score), sans mesures.

Les deux fichiers proviennent des mêmes lignes dans le même ordre. Le script vérifie les colonnes attendues, l’unicité de la clé bassin/horodatage et l’absence de valeurs manquantes dans les mesures et le label de référence.

Pour recréer les fichiers préparés depuis la racine du projet :

```powershell
.\.venv\Scripts\python.exe .\scripts\prepare_dataset.py
```

Dépendances installées dans `.venv` pour cette phase : `pandas==3.1.2`, `numpy==2.5.5`, `matplotlib==3.11.2`. Elles sont consignées dans `requirements.txt`.

## Choix à retenir pour les phases suivantes

1. Envoyer au détecteur uniquement les six mesures (et les métadonnées explicitement utiles); joindre les labels séparément lors de l’évaluation.
2. Garder l’ordre temporel et le bassin dans les découpages; éviter une séparation aléatoire ligne par ligne qui mélangerait des heures voisines entre entraînement et test.
3. Ne pas retirer automatiquement les valeurs extrêmes : elles peuvent être les événements synthétiques que le système doit détecter.
4. Justifier les seuils de la baseline par une source scientifique pertinente ou une méthode statistique documentée, pas par une valeur inventée.
5. Avant d’interpréter les résultats comme applicables au monde réel, obtenir des données de capteurs réelles et les informations de calibration/qualité correspondantes.

## Vérifications effectuées et limites

L’analyse descriptive et les contrôles de structure ont été exécutés sur le CSV local avec pandas. Le script de préparation a généré les deux fichiers et confirmé 10 800 lignes ainsi qu’aucun chevauchement entre mesures capteur et colonnes de labels. Aucun modèle, seuil scientifique ou résultat de détection n’a été évalué pendant cette phase.
