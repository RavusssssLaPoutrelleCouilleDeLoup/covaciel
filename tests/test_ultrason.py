"""Test rapide du capteur ultrason SRF10 arrière."""

import time
from utils.logger import configurer_logger
from hardware.ultrason import UltrasonManager

def main() -> None:  # Point d’entrée du programme
    configurer_logger()
    ultrason = UltrasonManager()
    ultrason.connecter()

    try:
        while True:
            distance = ultrason.lire_distance_cm()
            if distance is None:
                print("Distance arrière : invalide")
            else:
                print(f"Distance arrière : {distance} cm")
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("Arrêt test ultrason")
    finally:
        ultrason.deconnecter()

if __name__ == "__main__":
    main()
