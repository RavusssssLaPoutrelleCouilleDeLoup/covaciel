"""
========================================================
VERSION COMMENTÉE POUR RÉVISION BTS CIEL / PYTHON
========================================================
Ce fichier a été enrichi avec des commentaires afin de :
- comprendre le rôle des imports
- revoir la logique des classes et fonctions
- comprendre les variables et états
- réviser la structure d'un projet Python modulaire
========================================================
"""

# Importation des bibliothèques / modules nécessaires
from pyrplidar import PyRPlidar
# Importation des bibliothèques / modules nécessaires
import time

PORT = "/dev/ttyUSB0"

lidar = PyRPlidar()

# Connexion
lidar.connect(port=PORT, baudrate=256000)

# Arrêt du LiDAR
lidar.set_motor_pwm(0)
lidar.stop()
lidar.disconnect()

print(" LiDAR arrêté")