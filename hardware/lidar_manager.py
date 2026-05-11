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
Gestion du LiDAR : connexion, déconnexion et extraction des distances utiles.
"""

# Importation des bibliothèques / modules nécessaires
import time
# Importation des bibliothèques / modules nécessaires
import logging
# Importation des bibliothèques / modules nécessaires
import sys
# Importation des bibliothèques / modules nécessaires
from rplidar import RPLidar, RPLidarException

# Importation des bibliothèques / modules nécessaires
from config import (
    PORT_LIDAR,
    BAUDRATE,
    DIST_MIN_VALIDE,
    ZONE_FRONT_MIN,
    ZONE_FRONT_MAX,
    ZONE_GAUCHE_MIN,
    ZONE_GAUCHE_MAX,
    ZONE_DROITE_MIN,
    ZONE_DROITE_MAX,
)

log = logging.getLogger("covaciel")


# Déclaration d\'une classe Python
# Une classe permet de regrouper des variables et des fonctions
class LidarManager:
    """Gère la connexion au LiDAR et le traitement des scans."""

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def __init__(self, port: str = PORT_LIDAR, baudrate: int = BAUDRATE) -> None:
        self.port = port
        self.baudrate = baudrate
        self.lidar: RPLidar | None = None

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def connecter(self, retries: int = 3) -> None:
        """Tente de connecter le LiDAR avec plusieurs essais."""
        # Boucle for : permet de parcourir une liste ou répéter une action
        for tentative in range(1, retries + 1):
            # Bloc try : on tente d\'exécuter du code potentiellement risqué
            try:
                self.lidar = RPLidar(self.port, baudrate=self.baudrate)
                time.sleep(0.5)
                log.info(f"LiDAR connecté sur {self.port} (tentative {tentative})")
                return
            # Bloc except : gestion des erreurs du programme
            except RPLidarException as e:
                log.warning(f"Tentative {tentative}/{retries} échouée : {e}")
                time.sleep(1.0)

        log.critical("Impossible de connecter le LiDAR.")
        sys.exit(1)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def iter_scans(self, max_buf_meas: int):
        """Retourne l'itérateur de scans du LiDAR."""
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if not self.lidar:
            raise RuntimeError("LiDAR non connecté.")
        return self.lidar.iter_scans(max_buf_meas=max_buf_meas)

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def lire_distances(self, scan) -> tuple[float, float, float]:
        """
        Retourne les distances minimales détectées devant, à gauche et à droite.
        Résultat : (front, gauche, droite) en millimètres.
        """
        f = l = r = 3000.0

        # Boucle for : permet de parcourir une liste ou répéter une action

        for (_, angle, dist) in scan:
            # Condition : le code suivant s\'exécute uniquement si la condition est vraie
            if dist < DIST_MIN_VALIDE:
                continue

            a = (angle + 180.0) % 360.0

            # Condition : le code suivant s\'exécute uniquement si la condition est vraie

            if ZONE_FRONT_MIN < a < ZONE_FRONT_MAX:
                # Condition : le code suivant s\'exécute uniquement si la condition est vraie
                if dist < f:
                    f = dist
            elif ZONE_GAUCHE_MIN < a < ZONE_GAUCHE_MAX:
                # Condition : le code suivant s\'exécute uniquement si la condition est vraie
                if dist < l:
                    l = dist
            elif ZONE_DROITE_MIN < a < ZONE_DROITE_MAX:
                # Condition : le code suivant s\'exécute uniquement si la condition est vraie
                if dist < r:
                    r = dist

        return f, l, r

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def deconnecter(self) -> None:
        """Déconnecte proprement le LiDAR."""
        # Bloc try : on tente d\'exécuter du code potentiellement risqué
        try:
            # Condition : le code suivant s\'exécute uniquement si la condition est vraie
            if self.lidar:
                self.lidar.stop()
                self.lidar.disconnect()
            log.info("LiDAR déconnecté proprement")
        # Bloc except : gestion des erreurs du programme
        except Exception as e:
            log.error(f"Erreur déconnexion LiDAR : {e}")
