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
Système de décision de navigation.
Il choisit le mode de conduite selon les distances LiDAR.
"""

# Importation des bibliothèques / modules nécessaires
import logging

# Importation des bibliothèques / modules nécessaires
from config import (
    D_CENTRE,
    D_MAX_DROITE,
    D_MAX_GAUCHE,
    D_LEGER_DROITE,
    D_LEGER_GAUCHE,
    V_NEUTRE,
    V_LENT,
    STOP_FRONTAL,
    STOP_LATERAL,
    DANGER_PROCHE,
    ANTICIPATION,
)

log = logging.getLogger("covaciel")


# Déclaration d\'une classe Python
# Une classe permet de regrouper des variables et des fonctions
class DecisionSystem:
    """Prend les décisions de conduite à partir des distances LiDAR."""

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def __init__(self, machine_etats) -> None:
        self.machine_etats = machine_etats

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def decider(
        self,
        f: float,
        l: float,
        r: float,
        dir_prec: str,
        maintenant: float,
        pwm,
    ) -> str:
        """
        Applique la logique de navigation.
        Priorité : STOP > danger immédiat > anticipation > libre.
        """

        # Gestion des concurrents sur la piste
        # variation = distance_precedente - distance_actuelle
        # if variation > nb   ---> c'est un mur, on fait comme d'hab
        # else c'est une voiture, on s'arrete pas on continue normal ou alors on se decale un peu sur un côté, à voir!

        # Arrêt d'urgence
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if f < STOP_FRONTAL or l < STOP_LATERAL or r < STOP_LATERAL:
            self.machine_etats.reset()
            pwm.stop_urgence()
            log.warning(f"STOP urgence | F={int(f)} L={int(l)} R={int(r)}")
            return "STOP"

        # Danger immédiat à gauche
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if l < DANGER_PROCHE:
            self.machine_etats.reset()
            pwm.braquer_max_gauche()
            pwm.avancer_lentement()
            return "MAX_GAUCHE"

        # Danger immédiat à droite
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if r < DANGER_PROCHE:
            self.machine_etats.reset()
            pwm.braquer_max_droite()
            pwm.avancer_lentement()
            return "MAX_DROITE"

        # Anticipation à gauche
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if l < ANTICIPATION:
            self.machine_etats.reset()
            pwm.braquer_leger_gauche()
            pwm.avancer_lentement()
            return "CORR_GAUCHE"

        # Anticipation à droite
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if r < ANTICIPATION:
            self.machine_etats.reset()
            pwm.braquer_leger_droite()
            pwm.avancer_lentement()
            return "CORR_DROITE"

        # Sortie d'esquive : lancement du contre-braquage une seule fois
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if ("MAX" in dir_prec or "CORR" in dir_prec) and self.machine_etats.etape == 0:
            self.machine_etats.lancer_contre_braquage(
                direction_precedente=dir_prec,
                maintenant=maintenant,
                pwm=pwm,
            )


        # Manoeuvre en cours
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self.machine_etats.etape > 0:
            # Condition : le code suivant s\'exécute uniquement si la condition est vraie
            if self.machine_etats.etape == 3:
                pwm.centrer_direction()

            pwm.avancer_lentement()
            return "MANOEUVRE"

        # Voie libre : on force aussi le centre
        pwm.centrer_direction()
        pwm.avancer_lentement()
        return "LIBRE"

    @staticmethod
    # Fonction / méthode principale
    # Cette fonction exécute une action précise du programme
    def valeurs_pwm_pour_mode(mode: str) -> tuple[float, float]:
        """Retourne les valeurs PWM à publier pour un mode donné."""

        vitesse = V_NEUTRE if mode == "STOP" else V_LENT

        direction = {
            "MAX_DROITE": D_MAX_DROITE,
            "MAX_GAUCHE": D_MAX_GAUCHE,
            "CORR_DROITE": D_LEGER_DROITE,
            "CORR_GAUCHE": D_LEGER_GAUCHE,
            "LIBRE": D_CENTRE,
            "MANOEUVRE": D_CENTRE,
            "STOP": D_CENTRE,
        }.get(mode, D_CENTRE)

        return vitesse, direction