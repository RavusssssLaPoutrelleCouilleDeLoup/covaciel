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
Contrôle des PWM de la voiture : moteur et direction.
"""

# Importation des bibliothèques / modules nécessaires
import time
# Importation des bibliothèques / modules nécessaires
import logging
# Importation des bibliothèques / modules nécessaires
import sys
# Importation des bibliothèques / modules nécessaires
from rpi_hardware_pwm import HardwarePWM

# Importation des bibliothèques / modules nécessaires
from config import (
    D_CENTRE,
    D_MAX_DROITE,
    D_MAX_GAUCHE,
    D_LEGER_DROITE,
    D_LEGER_GAUCHE,
    V_NEUTRE,
    V_LENT,
)

log = logging.getLogger("covaciel")


# Déclaration d\'une classe Python
# Une classe permet de regrouper des variables et des fonctions
class PWMController:
    """Gère les deux canaux PWM : vitesse et direction."""

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def __init__(self) -> None:
        self.pwm_vit: HardwarePWM | None = None
        self.pwm_dir: HardwarePWM | None = None

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def initialiser(self) -> None:
        """Initialise et démarre les canaux PWM."""
        # Bloc try : on tente d\'exécuter du code potentiellement risqué
        try:
            self.pwm_vit = HardwarePWM(pwm_channel=0, hz=50)
            self.pwm_dir = HardwarePWM(pwm_channel=1, hz=50)

            self.pwm_vit.start(V_NEUTRE)
            self.pwm_dir.start(D_CENTRE)

            log.info("PWM initialisés (vitesse ch0, direction ch1)")
        # Bloc except : gestion des erreurs du programme
        except Exception as e:
            log.critical(f"Échec initialisation PWM : {e}")
            sys.exit(1)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def set_vitesse(self, valeur: float) -> None:
        """Change le PWM de vitesse."""
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self.pwm_vit:
            self.pwm_vit.change_duty_cycle(valeur)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def set_direction(self, valeur: float) -> None:
        """Change le PWM de direction."""
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self.pwm_dir:
            self.pwm_dir.change_duty_cycle(valeur)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def stop_urgence(self) -> None:
        """Arrête la voiture immédiatement."""
        self.set_direction(D_CENTRE)
        self.set_vitesse(V_NEUTRE)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def avancer_lentement(self) -> None:
        """Fait avancer la voiture lentement."""
        self.set_vitesse(V_LENT)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def centrer_direction(self) -> None:
        """Remet les roues au centre."""
        self.set_direction(D_CENTRE)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def braquer_max_droite(self) -> None:
        """Braque fortement à droite."""
        self.set_direction(D_MAX_DROITE)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def braquer_max_gauche(self) -> None:
        """Braque fortement à gauche."""
        self.set_direction(D_MAX_GAUCHE)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def braquer_leger_droite(self) -> None:
        """Braque légèrement à droite."""
        self.set_direction(D_LEGER_DROITE)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def braquer_leger_gauche(self) -> None:
        """Braque légèrement à gauche."""
        self.set_direction(D_LEGER_GAUCHE)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def arreter(self) -> None:
        """Remet le véhicule au neutre puis coupe les PWM."""
        # Bloc try : on tente d\'exécuter du code potentiellement risqué
        try:
            self.centrer_direction()
            self.set_vitesse(V_NEUTRE)
            time.sleep(0.1)

            # Condition : le code suivant s\'exécute uniquement si la condition est vraie

            if self.pwm_vit:
                self.pwm_vit.stop()
            # Condition : le code suivant s\'exécute uniquement si la condition est vraie
            if self.pwm_dir:
                self.pwm_dir.stop()

            log.info("PWM arrêtés proprement")
        # Bloc except : gestion des erreurs du programme
        except Exception as e:
            log.error(f"Erreur à l'arrêt PWM : {e}")
