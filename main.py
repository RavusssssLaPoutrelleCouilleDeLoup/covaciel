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
Point d'entrée du programme COVACIEL.
C'est l'équivalent du main.cpp en C++.
"""

# Importation des bibliothèques / modules nécessaires
from utils.logger import configurer_logger
# Importation des bibliothèques / modules nécessaires
from voiture_autonome import VoitureAutonome


# Fonction / méthode principale


# Cette fonction exécute une action précise du programme


def main() -> None:
    """Crée et démarre la voiture autonome."""
    configurer_logger()

    voiture = VoitureAutonome()
    voiture.demarrer()


# Condition : le code suivant s\'exécute uniquement si la condition est vraie


if __name__ == "__main__":
    main()
