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
Machine à états de manoeuvre.
Elle gère le contre-braquage après une esquive.
"""

# Importation des bibliothèques / modules nécessaires
import logging

# Importation des bibliothèques / modules nécessaires
from config import (
    D_MAX_DROITE,
    D_MAX_GAUCHE,
    T_CONTRE_BRAQUAGE,
    T_RETOUR_OPPOSE,
    T_RECENTRAGE,
)

log = logging.getLogger("covaciel")


# Déclaration d\'une classe Python
# Une classe permet de regrouper des variables et des fonctions
class MachineEtats:
    """Gère les étapes de manoeuvre automatique."""

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def __init__(self) -> None:
        self.etape = 0
        self.fin_etape = 0.0
        self.cote_manoeuvre = ""

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def reset(self) -> None:
        """Annule la manoeuvre en cours."""
        self.etape = 0
        self.fin_etape = 0.0
        self.cote_manoeuvre = ""

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def lancer_contre_braquage(
        self,
        direction_precedente: str,
        maintenant: float,
        pwm,
    ) -> None:
        """Lance une séquence de contre-braquage après une esquive."""

        self.etape = 1
        self.cote_manoeuvre = direction_precedente
        self.fin_etape = maintenant + T_CONTRE_BRAQUAGE

        # Condition : le code suivant s\'exécute uniquement si la condition est vraie

        if "DROITE" in self.cote_manoeuvre:
            cible = D_MAX_GAUCHE
        else:
            cible = D_MAX_DROITE

        pwm.set_direction(cible)
        pwm.avancer_lentement()

        log.debug(f"Contre-braquage lancé : {direction_precedente}")

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def avancer(self, maintenant: float, pwm) -> None:
        """Fait progresser la séquence si le timer est échu."""

        # Condition : le code suivant s\'exécute uniquement si la condition est vraie

        if self.etape == 0:
            return

        # Pendant l'étape 3, on force le centre en continu
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self.etape == 3:
            pwm.centrer_direction()
            pwm.avancer_lentement()

        # Condition : le code suivant s\'exécute uniquement si la condition est vraie

        if maintenant < self.fin_etape:
            return

        # Condition : le code suivant s\'exécute uniquement si la condition est vraie

        if self.etape == 1:
            self.etape = 2
            self.fin_etape = maintenant + T_RETOUR_OPPOSE

            # Condition : le code suivant s\'exécute uniquement si la condition est vraie

            if "DROITE" in self.cote_manoeuvre:
                cible = D_MAX_DROITE
            else:
                cible = D_MAX_GAUCHE

            pwm.set_direction(cible)
            pwm.avancer_lentement()

            log.debug("Manoeuvre étape 2 : braquage opposé")

        elif self.etape == 2:
            self.etape = 3
            self.fin_etape = maintenant + T_RECENTRAGE

            pwm.centrer_direction()
            pwm.avancer_lentement()

            log.debug("Manoeuvre étape 3 : recentrage")

        else:
            pwm.centrer_direction()
            pwm.avancer_lentement()

            self.reset()

            log.debug("Manoeuvre terminée")