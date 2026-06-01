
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
    V_RECUL_LENT,
)

log = logging.getLogger("covaciel")

class PWMController:  # Classe qui regroupe le pilotage PWM du moteur et du servo de direction

    def __init__(self) -> None:  # Fonction du programme
        self.pwm_vit: HardwarePWM | None = None
        self.pwm_dir: HardwarePWM | None = None

    def initialiser(self) -> None:  # Initialise les composants nécessaires avant le démarrage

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

    def set_vitesse(self, valeur: float) -> None:  # Modifie le signal PWM envoyé à l’ESC pour gérer la propulsion
        """Change le PWM de vitesse."""
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self.pwm_vit:
            self.pwm_vit.change_duty_cycle(valeur)

    def set_direction(self, valeur: float) -> None:  # Modifie le signal PWM envoyé au servo pour gérer la direction
        """Change le PWM de direction."""
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self.pwm_dir:
            self.pwm_dir.change_duty_cycle(valeur)

    def stop_urgence(self) -> None:  # Remet la direction au centre et le moteur au neutre en cas de danger
        """Arrête la voiture immédiatement."""
        self.set_direction(D_CENTRE)
        self.set_vitesse(V_NEUTRE)

    def avancer_lentement(self) -> None:  # Envoie une consigne de marche avant lente
        """Fait avancer la voiture lentement."""
        self.set_vitesse(V_LENT)
        
    def centrer_direction(self) -> None:  # Replace les roues avant au centre
        """Remet les roues au centre."""
        self.set_direction(D_CENTRE)

    def reculer_lentement(self) -> None:  # Envoie une consigne de marche arrière lente
        """Fait reculer la voiture lentement."""
        self.set_vitesse(V_RECUL_LENT)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def braquer_max_droite(self) -> None:  # Braque fortement vers la droite
        """Braque fortement à droite."""
        self.set_direction(D_MAX_DROITE)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def braquer_max_gauche(self) -> None:  # Braque fortement vers la gauche
        """Braque fortement à gauche."""
        self.set_direction(D_MAX_GAUCHE)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def braquer_leger_droite(self) -> None:  # Braque légèrement vers la droite
        """Braque légèrement à droite."""
        self.set_direction(D_LEGER_DROITE)
    def braquer_leger_gauche(self) -> None:  # Braque légèrement vers la gauche
        """Braque légèrement à gauche."""
        self.set_direction(D_LEGER_GAUCHE)

    def arreter(self) -> None:  # Arrêt propre : recentre la direction et coupe les PWM
        """Recentre la direction, met le moteur au neutre puis stoppe les PWM."""
        try:
            self.set_direction(D_CENTRE)
            self.set_vitesse(V_NEUTRE)
            import time as _t; _t.sleep(0.1)
        finally:
            self.pwm_vit.stop()
            self.pwm_dir.stop()
            log.info("PWMController arrêté proprement.")
