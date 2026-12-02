# AquaSense — surveillance intelligente de la qualité de l’eau

Prototype de pipeline Edge–Cloud qui rejoue les mesures d’un jeu de données AquaSense via MQTT, valide les messages capteurs, détecte les valeurs inhabituelles et compare une baseline statistique à un modèle supervisé.

> **Limite importante :** les données sont synthétiques. Les seuils et résultats du projet ne sont pas des recommandations sanitaires et ne garantissent pas la détection d’un problème réel.

## Ouvrir dans VS Code

1. Dans VS Code, choisir **Fichier → Ouvrir un dossier…** et sélectionner le dossier racine `je-veu`.
2. Installer l’extension Microsoft **Python** si VS Code le propose.
3. Choisir l’interpréteur du projet : `.venv\Scripts\python.exe` (Windows).

Dans PowerShell intégré de VS Code, depuis la racine du projet :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Structure

- `simulator/` — publisher CSV→MQTT et subscriber de contrôle.
- `edge/` — validation, détection Edge et sortie MQTT.
- `scripts/` — préparation des données, calibration IQR et entraînement ML.
- `data/raw/` — jeu de données source; `data/processed/` sépare mesures et labels.
- `models/` — seuils statistiques et pipeline supervisé sérialisé.
- `outputs/` — rapports d’avancement et résultats de chaque phase.
- `capture/` — captures des essais MQTT et leur signification.
- `config/mosquitto.conf` — broker de démonstration limité à `127.0.0.1:1883`.

## Reproduire le pipeline

### Préparer les fichiers de données

```powershell
.\.venv\Scripts\python.exe .\scripts\prepare_dataset.py
```

### Calibration de la baseline Edge

```powershell
.\.venv\Scripts\python.exe .\scripts\calibrate_baseline.py
```

### Entraînement et évaluation du modèle supervisé

```powershell
.\.venv\Scripts\python.exe .\scripts\train_supervised_model.py
```

Les mesures d’entrée du modèle sont les six paramètres capteurs. La cible `actionable_alert` reste dans le fichier de labels; le découpage est temporel : jours 1–15 pour le premier entraînement, jours 16–20 pour choisir le seuil et jours 21–30 pour le test final.

### Démonstration MQTT locale

Démarrer Mosquitto dans un premier terminal :

```powershell
& 'C:\Program Files\Mosquitto\mosquitto.exe' -c .\config\mosquitto.conf -v
```

Démarrer le subscriber Edge dans le deuxième terminal :

```powershell
.\.venv\Scripts\python.exe -m edge.subscriber --limit 5
```

Puis le publisher dans un troisième terminal :

```powershell
.\.venv\Scripts\python.exe .\simulator\publisher.py --sensor-count 15 --rate 100 --max-messages 5
```

Démarrer le subscriber **avant** le publisher : les messages MQTT ne sont pas conservés par défaut. Arrêter le broker avec `Ctrl+C` après l’essai.

## Documentation du projet

- [Suivi d’avancement](outputs/avancement-projet.md)
- [Phase 1 — données et EDA](outputs/phase1-data-eda.md)
- [Phase 2 — MQTT](outputs/phase2-mqtt.md)
- [Phase 3 — traitement Edge](outputs/phase3-edge.md)
- [Phase 4 — apprentissage automatique](outputs/phase4-ml.md)
- [Guide explicatif à partager avec le groupe (Word)](outputs/guide-presentation-aquasense.docx)
- [Évaluation Phase 4 en JSON](outputs/phase4-ml-evaluation.json)

## Source et attribution des données

Le fichier `data/raw/AquaSense_Dataset.csv` provient de [AquaSense Dataset, Mendeley Data, version 1](https://data.mendeley.com/datasets/fhnb2h7hyc/1), DOI [10.17632/fhnb2h7hyc.1](https://doi.org/10.17632/fhnb2h7hyc.1), par Chinecherem Umezuruike, Oluwadarasimi Salau et Ogechukwu Obarakpo. Licence **CC BY 4.0**. Le rapport de Phase 1 détaille la provenance et les limites.

Le projet ne déclare pas encore de licence de réutilisation du code.
