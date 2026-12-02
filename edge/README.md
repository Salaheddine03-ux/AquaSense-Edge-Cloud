# Utiliser le traitement Edge

Prérequis : `.venv` et les dépendances du projet sont installées. Les commandes ci-dessous se lancent depuis la racine du projet dans PowerShell.

## Test de bout en bout

Terminal 1 — démarrer le broker local :

```powershell
& 'C:\Program Files\Mosquitto\mosquitto.exe' -c .\config\mosquitto.conf -v
```

Terminal 2 — démarrer le traitement Edge et attendre cinq messages :

```powershell
.\.venv\Scripts\python.exe -m edge.subscriber --limit 5
```

Terminal 3 — démarrer le publisher de mesures brutes :

```powershell
.\.venv\Scripts\python.exe .\simulator\publisher.py --sensor-count 15 --rate 100 --max-messages 5
```

L’ordre est important : démarrer l’Edge avant le publisher, car les messages MQTT ne sont pas conservés par défaut. L’Edge affiche un résultat JSON pour chaque message accepté. Il publie tous les résultats sur `water/sensors/processed` et les anomalies aussi sur `water/alerts`.

Pour écouter sans limite, omettre `--limit 5` et arrêter avec Ctrl+C. Après l’essai, arrêter le broker avec Ctrl+C.

## Recalculer les seuils

```powershell
.\.venv\Scripts\python.exe .\scripts\calibrate_baseline.py
```

Les seuils sont sauvegardés dans `models/baseline_thresholds.json`. Le calcul utilise les seules lignes NORMAL des jours 1 à 20 et la méthode Tukey 1,5×IQR; il ne constitue pas une norme de qualité sanitaire.
