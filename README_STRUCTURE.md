# Structure Python du projet COVACIEL

Cette version découpe les anciens fichiers `pilotage-auto.py` et `covaciel_comm.py` en modules plus propres.

## Équivalent C++ / Python

En C++ :

```text
main.cpp
programme.cpp
programme.h
```

En Python :

```text
main.py
voiture_autonome.py
config.py
hardware/
navigation/
communication/
utils/
```

Python n'a pas besoin de fichiers `.h`.

## Fichiers principaux

- `main.py` : point d'entrée du programme.
- `voiture_autonome.py` : classe principale qui orchestre tout.
- `config.py` : constantes et réglages.
- `hardware/pwm_controller.py` : gestion moteur et direction.
- `hardware/lidar_manager.py` : gestion du LiDAR.
- `navigation/decision.py` : logique de décision.
- `navigation/machine_etats.py` : machine à états de manoeuvre.
- `communication/comm_manager.py` : MQTT, TCP et WebSocket.
- `utils/logger.py` : configuration des logs.

## Lancement

Depuis le dossier `covaciel_refactorise` :

```bash
python3 main.py
```
