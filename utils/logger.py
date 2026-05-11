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

"""
Configuration du logging COVACIEL.
"""

# Importation des bibliothèques / modules nécessaires
import logging
# Importation des bibliothèques / modules nécessaires
import sys


# Fonction / méthode principale


# Cette fonction exécute une action précise du programme


def configurer_logger() -> logging.Logger:
    """Configure et retourne le logger principal du projet."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("covaciel.log"),
        ],
    )
    return logging.getLogger("covaciel")
