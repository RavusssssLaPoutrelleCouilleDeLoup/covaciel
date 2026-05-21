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
Classe principale de la voiture autonome.
Elle remplace le gros fichier pilotage-auto.py.
"""

# Importation des bibliothèques / modules nécessaires
import time
# Importation des bibliothèques / modules nécessaires
import logging
# Importation des bibliothèques / modules nécessaires
from rplidar import RPLidarException

# Importation des bibliothèques / modules nécessaires
from config import MAX_BUF_MEAS
# Importation des bibliothèques / modules nécessaires
from hardware.pwm_controller import PWMController
# Importation des bibliothèques / modules nécessaires
from hardware.lidar_manager import LidarManager
# Importation des bibliothèques / modules nécessaires
from navigation.machine_etats import MachineEtats
# Importation des bibliothèques / modules nécessaires
from navigation.decision import DecisionSystem
# Importation des bibliothèques / modules nécessaires
from communication.comm_manager import CommManager

log = logging.getLogger("covaciel")


# Déclaration d\'une classe Python
# Une classe permet de regrouper des variables et des fonctions
class VoitureAutonome:
    """Orchestre le LiDAR, les PWM, la décision et la communication."""

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def __init__(self) -> None:
        self.pwm = PWMController()
        self.lidar = LidarManager()
        self.machine_etats = MachineEtats()
        self.decision = DecisionSystem(self.machine_etats)
        self.comm = CommManager()

        self.dir_prec = "LIBRE"
        self.scans_sans_data = 0
        self.max_scans_vides = 10

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def initialiser(self) -> None:
        """Initialise tous les composants matériels et réseau."""
        log.info("=== COVACIEL v2.0 — démarrage ===")
        self.pwm.initialiser()

        # Mise au centre au démarrage (avant la première mesure LiDAR)
        self.pwm.centrer_direction()
        self.pwm.avancer_lentement()

        self.lidar.connecter()
        self.comm.start()

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def boucle_navigation(self) -> None:
        """Boucle principale de navigation autonome."""
        log.info("Démarrage boucle de navigation")

        # Boucle for : permet de parcourir une liste ou répéter une action

        for scan in self.lidar.iter_scans(max_buf_meas=MAX_BUF_MEAS):
            maintenant = time.time()

            # Condition : le code suivant s\'exécute uniquement si la condition est vraie

            if not self._scan_valide(scan):
                continue

            self.machine_etats.avancer(maintenant, self.pwm)

            f, l, r = self.lidar.lire_distances(scan)

            mode = self.decision.decider(
                f=f,
                l=l,
                r=r,
                dir_prec=self.dir_prec,
                maintenant=maintenant,
                pwm=self.pwm,
            )

            self.dir_prec = mode

            vitesse_pwm, direction_pwm = self.decision.valeurs_pwm_pour_mode(mode)

            self.comm.publier_lidar(f, l, r)
            self.comm.publier_etat(mode, vitesse_pwm, direction_pwm, self.machine_etats.etape)

            print(
                f"F:{int(f):4} L:{int(l):4} R:{int(r):4} | "
                f"{mode:<12} | etape={self.machine_etats.etape}",
                end="\r",
            )

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def _scan_valide(self, scan) -> bool:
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

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def demarrer(self) -> None:
        """Lance la voiture et garantit l'arrêt propre."""
        self.initialiser()

        # Bloc try : on tente d\'exécuter du code potentiellement risqué

        try:
            self.boucle_navigation()

        # Bloc except : gestion des erreurs du programme

        except KeyboardInterrupt:
            log.info("Arrêt demandé par l'utilisateur (Ctrl+C)")

        # Bloc except : gestion des erreurs du programme

        except RPLidarException as e:
            log.error(f"Erreur LiDAR critique : {e}")

        # Bloc except : gestion des erreurs du programme

        except Exception as e:
            log.critical(f"Erreur inattendue : {e}", exc_info=True)

        finally:
            self.arreter()

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def arreter(self) -> None:
        """Arrête tous les composants proprement."""
        self.pwm.arreter()
        self.lidar.deconnecter()
        self.comm.stop()
        log.info("=== COVACIEL arrêté proprement ===")
