"""
Gestion du capteur ultrason SRF10.

Important pour COVACIEL : ce capteur ne sert pas à conduire en permanence.
Il est utilisé uniquement comme sécurité arrière quand la voiture doit reculer.
"""

import logging
import time
from typing import Optional

try:
    from smbus2 import SMBus
except ImportError:  # Permet au projet de se lancer même sur un PC sans smbus2.
    SMBus = None

from config import (
    ULTRASON_ADRESSE,
    ULTRASON_DISTANCE_MAX_CM,
    ULTRASON_DISTANCE_MIN_CM,
    ULTRASON_ENABLED,
    ULTRASON_I2C_BUS,
    ULTRASON_TEMPS_MESURE,
)

log = logging.getLogger("covaciel")

class UltrasonManager:  # Classe qui gère le capteur ultrason arrière
    """Lit la distance arrière avec un capteur SRF10 en I2C."""

    def __init__(
        self,
        bus_id: int = ULTRASON_I2C_BUS,
        adresse: int = ULTRASON_ADRESSE,
    ) -> None:
        self.bus_id = bus_id
        self.adresse = adresse
        self.bus = None
        self.actif = False

    def connecter(self) -> None:  # Ouvre la connexion avec le matériel ou le service concerné
        """Ouvre le bus I2C du Raspberry Pi."""
        if not ULTRASON_ENABLED:
            log.info("Ultrason désactivé dans config.py")
            return

        if SMBus is None:
            log.warning("Module smbus2 absent : ultrason indisponible")
            return

        try:
            self.bus = SMBus(self.bus_id)
            self.actif = True
            log.info(f"Ultrason SRF10 connecté en I2C bus {self.bus_id}, adresse 0x{self.adresse:02X}")
        except Exception as e:
            self.bus = None
            self.actif = False
            log.warning(f"Impossible d'initialiser l'ultrason SRF10 : {e}")

    def lire_distance_cm(self) -> Optional[int]:  # Lit la distance mesurée par le capteur ultrason en centimètres
        """Retourne la distance arrière en cm, ou None si la mesure est invalide."""
        if not self.actif or self.bus is None:
            return None

        try:
            # 0x51 = lancement d'une mesure en centimètres sur le SRF10.
            self.bus.write_byte_data(self.adresse, 0, 0x51)
            time.sleep(ULTRASON_TEMPS_MESURE)

            high = self.bus.read_byte_data(self.adresse, 2)
            low = self.bus.read_byte_data(self.adresse, 3)
            distance = (high << 8) + low

            if distance < ULTRASON_DISTANCE_MIN_CM or distance > ULTRASON_DISTANCE_MAX_CM:
                return None

            return distance
        except Exception as e:
            log.warning(f"Erreur lecture ultrason : {e}")
            return None

    def obstacle_arriere(self, seuil_cm: int) -> bool:  # Fonction du programme
        """Indique si un obstacle est détecté derrière sous le seuil donné."""
        distance = self.lire_distance_cm()

        # Par sécurité : si le capteur ne répond pas, on considère que reculer est dangereux.
        if distance is None:
            log.warning("Distance arrière inconnue : marche arrière refusée")
            return True

        return distance <= seuil_cm

    def deconnecter(self) -> None:  # Ferme proprement la connexion avec le matériel ou le service concerné
        """Ferme le bus I2C proprement."""
        try:
            if self.bus is not None:
                self.bus.close()
            log.info("Ultrason déconnecté proprement")
        except Exception as e:
            log.error(f"Erreur déconnexion ultrason : {e}")
        finally:
            self.bus = None
            self.actif = False
