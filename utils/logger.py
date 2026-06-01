
"""
Configuration du logging COVACIEL.
"""

import logging
import sys

def configurer_logger() -> logging.Logger:  # Configure l’affichage des logs dans le terminal et dans un fichier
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
