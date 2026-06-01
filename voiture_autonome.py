
"""
Classe principale de la voiture autonome.
Elle remplace le gros fichier pilotage-auto.py.
"""

import time
import logging
from rplidar import RPLidarException

from config import MAX_BUF_MEAS, STOP_FRONTAL
from hardware.pwm_controller import PWMController
from hardware.lidar_manager import LidarManager
from hardware.ultrason import UltrasonManager
from navigation.machine_etats import MachineEtats
from navigation.decision import DecisionSystem
from communication.comm_manager import CommManager

log = logging.getLogger("covaciel")

# Déclaration d\'une classe Python
# Une classe permet de regrouper des variables et des fonctions
class VoitureAutonome:  # Classe principale qui coordonne les capteurs, la décision, les actionneurs et la communication
    """Orchestre le LiDAR, les PWM, la décision et la communication."""

    
    
    def __init__(self) -> None:  # Fonction du programme
        self.pwm = PWMController()
        self.lidar = LidarManager()
        self.ultrason = UltrasonManager()
        self.machine_etats = MachineEtats()
        self.decision = DecisionSystem(self.machine_etats)
        self.comm = CommManager()

        self.dir_prec = "LIBRE"
        self.scans_sans_data = 0
        self.max_scans_vides = 10

    
    
    def initialiser(self) -> None:  # Initialise les composants nécessaires avant le démarrage
        """Initialise tous les composants matériels et réseau."""
        log.info("=== COVACIEL v2.0 — démarrage ===")
        self.pwm.initialiser()

        # Mise au centre au démarrage (avant la première mesure LiDAR)
        self.pwm.centrer_direction()
        self.pwm.avancer_lentement()

        self.lidar.connecter()
        self.ultrason.connecter()
        self.comm.start()

    
    
    def boucle_navigation(self) -> None:  # Fonction du programme
        """Boucle principale de navigation autonome."""
        log.info("Démarrage boucle de navigation")

        
        for scan in self.lidar.iter_scans(max_buf_meas=MAX_BUF_MEAS):
            maintenant = time.time()

            # Condition : le code suivant s\'exécute uniquement si la condition est vraie

            if not self._scan_valide(scan):
                continue

            self.machine_etats.avancer(maintenant, self.pwm)

            f, l, r = self.lidar.lire_distances(scan)

            # L'ultrason arrière est volontairement lu uniquement si l'avant est bloqué.
            # Comme ça, il ne perturbe pas la navigation normale au LiDAR.
            distance_arriere_cm = None
            if f < STOP_FRONTAL:
                distance_arriere_cm = self.ultrason.lire_distance_cm()

            mode = self.decision.decider(
                f=f,
                l=l,
                r=r,
                dir_prec=self.dir_prec,
                maintenant=maintenant,
                pwm=self.pwm,
                distance_arriere_cm=distance_arriere_cm,
            )

            self.dir_prec = mode

            vitesse_pwm, direction_pwm = self.decision.valeurs_pwm_pour_mode(mode)

            self.comm.publier_lidar(f, l, r)
            self.comm.publier_etat(mode, vitesse_pwm, direction_pwm, self.machine_etats.etape)

            print(
                f"F:{int(f):4} L:{int(l):4} R:{int(r):4} | "
                f"{mode:<12} | etape={self.machine_etats.etape} | "
                f"recul={self.decision.recul_consomme_cm:5.1f}/200cm",
                end="\r",
            )

    
    
    def _scan_valide(self, scan) -> bool:  # Fonction du programme
        """Vérifie qu'un scan LiDAR contient des données."""
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if scan:
            self.scans_sans_data = 0
            return True

        self.scans_sans_data += 1
        log.warning(f"Scan vide ({self.scans_sans_data}/{self.max_scans_vides})")

        # Condition : le code suivant s\'exécute uniquement si la condition est vraie

        if self.scans_sans_data >= self.max_scans_vides:
            log.error("Trop de scans vides — arrêt sécurisé")
            raise RuntimeError("Trop de scans LiDAR vides")

        return False

    
    
    def demarrer(self) -> None:  # Fonction du programme
        """Lance la voiture et garantit l'arrêt propre."""
        self.initialiser()

        # Bloc try : on tente d\'exécuter du code potentiellement risqué

        try:
            self.boucle_navigation()

        
        except KeyboardInterrupt:
            log.info("Arrêt demandé par l'utilisateur (Ctrl+C)")

        
        except RPLidarException as e:
            log.error(f"Erreur LiDAR critique : {e}")

        
        except Exception as e:
            log.critical(f"Erreur inattendue : {e}", exc_info=True)

        finally:
            self.arreter()

    
    
    def arreter(self) -> None:  # Arrête proprement les PWM et remet le véhicule en état sûr
        """Arrête tous les composants proprement."""
        self.pwm.arreter()
        self.lidar.deconnecter()
        self.ultrason.deconnecter()
        self.comm.stop()
        log.info("=== COVACIEL arrêté proprement ===")
