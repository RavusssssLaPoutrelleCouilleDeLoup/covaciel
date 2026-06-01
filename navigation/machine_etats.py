
"""
Machine à états de manoeuvre.
Elle gère le contre-braquage après une esquive.
"""

import logging

from config import (
    D_MAX_DROITE,
    D_MAX_GAUCHE,
    T_CONTRE_BRAQUAGE,
    T_RETOUR_OPPOSE,
    T_RECENTRAGE,
    T_DEGAGEMENT,
)

log = logging.getLogger("covaciel")

# Déclaration d\'une classe Python
# Une classe permet de regrouper des variables et des fonctions
class MachineEtats:  # Classe qui gère les étapes de contre-braquage et de recentrage
    """Gère les étapes de manoeuvre automatique."""

    @staticmethod
    def _normaliser_cote(dir_prec: str) -> str:  # Convertit le mode précédent en côté gauche ou droite
        """Normalise la direction précédente en "GAUCHE" ou "DROITE".

        Le code appelant passe actuellement des chaînes comme MAX_DROITE/CORR_GAUCHE.
        On évite le piège "si 'DROITE' in dir_prec" qui peut créer des incohérences
        si jamais le format évolue.
        """
        if not dir_prec:
            return "LIBRE"
        if "GAUCHE" in dir_prec:
            return "GAUCHE"
        if "DROITE" in dir_prec:
            return "DROITE"
        return "LIBRE"

    
    
    def __init__(self) -> None:  # Fonction du programme
        self.etape = 0
        self.fin_etape = 0.0
        self.cote_manoeuvre = ""

    
    
    def reset(self) -> None:  # Annule la manœuvre en cours
        """Annule la manoeuvre en cours."""
        self.etape = 0
        self.fin_etape = 0.0
        self.cote_manoeuvre = ""

    
    
    def lancer_degagement(self, l: float, r: float, maintenant: float, pwm) -> None:
        """Lance un braquage de dégagement après une marche arrière.

        Choisit le côté qui a le plus d'espace (l vs r) et braque à fond
        pendant T_DEGAGEMENT secondes pour s'éloigner de l'obstacle frontal.
        L'étape 10 est réservée à ce dégagement (distinct des étapes 1/2/3
        du contre-braquage normal).
        """
        self.etape = 10
        self.fin_etape = maintenant + T_DEGAGEMENT

        # On tourne du côté le plus dégagé.
        if l >= r:
            # Plus de place à gauche → braque à gauche pour s'éloigner du mur droit.
            self.cote_manoeuvre = "GAUCHE"
            pwm.braquer_max_gauche()
        else:
            self.cote_manoeuvre = "DROITE"
            pwm.braquer_max_droite()

        pwm.avancer_lentement()
        log.info(f"Dégagement lancé vers {self.cote_manoeuvre} (L={int(l)} R={int(r)})")

    @property
    def degagement_actif(self) -> bool:
        """Vrai si un dégagement post-recul est en cours."""
        return self.etape == 10

    def lancer_contre_braquage(
        self,
        direction_precedente: str,
        maintenant: float,
        pwm,
    ) -> None:
        """Lance une séquence de contre-braquage après une esquive."""

        self.etape = 1
        self.cote_manoeuvre = self._normaliser_cote(direction_precedente)

        self.fin_etape = maintenant + T_CONTRE_BRAQUAGE

        # Condition : le code suivant s\'exécute uniquement si la condition est vraie

        if self.cote_manoeuvre == "DROITE":
            cible = D_MAX_GAUCHE
        else:
            cible = D_MAX_DROITE

        pwm.set_direction(cible)
        pwm.avancer_lentement()

        log.debug(f"Contre-braquage lancé : {direction_precedente}")

    
    
    def avancer(self, maintenant: float, pwm) -> None:  # Fait avancer les étapes de la machine d’états selon les temporisations
        """Fait progresser la séquence si le timer est échu.

        Important : on force le centre pendant et à la fin de la séquence,
        pour éviter un recentrage trop court/asymétrique selon le sens.
        """

        # Condition : le code suivant s\'exécute uniquement si la condition est vraie

        if self.etape == 0:
            return

        # Étape 10 : dégagement post-recul — on maintient le braquage.
        if self.etape == 10:
            if self.cote_manoeuvre == "GAUCHE":
                pwm.braquer_max_gauche()
            else:
                pwm.braquer_max_droite()
            pwm.avancer_lentement()

            if maintenant >= self.fin_etape:
                pwm.centrer_direction()
                self.reset()
                log.info("Dégagement terminé — reprise navigation normale")
            return

        # Pendant l'étape 3, on force le centre en continu.
        # Ensuite (timer échu), on redemande aussi le centre une dernière fois
        # avant de passer à la suite, pour limiter un recentrage incomplet.
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self.etape == 3:
            pwm.centrer_direction()
            pwm.avancer_lentement()

        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if maintenant < self.fin_etape:
            return

        # Ici : timer échu, on force le centre avant de changer d'étape.
        pwm.centrer_direction()
        pwm.avancer_lentement()

        # Condition : le code suivant s\'exécute uniquement si la condition est vraie

        if self.etape == 1:
            self.etape = 2
            self.fin_etape = maintenant + T_RETOUR_OPPOSE

            # Condition : le code suivant s\'exécute uniquement si la condition est vraie

            if self.cote_manoeuvre == "DROITE":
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
