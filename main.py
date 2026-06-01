
"""
Point d'entrée du programme COVACIEL.
C'est l'équivalent du main.cpp en C++.
"""

from utils.logger import configurer_logger
from voiture_autonome import VoitureAutonome

def main() -> None:  # Point d’entrée du programme
    """Crée et démarre la voiture autonome."""
    configurer_logger()

    voiture = VoitureAutonome()
    voiture.demarrer()

# Condition : le code suivant s\'exécute uniquement si la condition est vraie

if __name__ == "__main__":
    main()
