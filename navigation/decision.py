
"""
Système de décision de navigation.
Il choisit le mode de conduite selon les distances LiDAR.
"""

import logging
import time
from typing import Optional

from config import (
    D_CENTRE,
    D_MAX_DROITE,
    D_MAX_GAUCHE,
    D_LEGER_DROITE,
    D_LEGER_GAUCHE,
    V_NEUTRE,
    V_LENT,
    V_MOYEN,
    V_RAPIDE,
    V_RECUL_LENT,
    STOP_FRONTAL,
    STOP_LATERAL,
    DANGER_PROCHE,
    ANTICIPATION,
    RECUL_DISTANCE_SECURITE_CM,
    RECUL_DISTANCE_RALENTIR_CM,
    CENTRAGE_SEUIL_MM,
    CENTRAGE_FACTEUR,
    RECUL_VITESSE_CM_S,
    RECUL_BUDGET_MAX_CM,
)

log = logging.getLogger("covaciel")

class DecisionSystem:
    """Prend les décisions de conduite à partir des distances LiDAR.

    Fonctionnalités principales :
    - Évitement d'obstacles (STOP, DANGER, ANTICIPATION)
    - Centrage actif entre les deux murs de la piste
    - Compteur de recul : le règlement limite la marche arrière à 2 m sur toute la course
    """

    def __init__(self, machine_etats) -> None:
        self.machine_etats = machine_etats

        # Budget marche arrière : on cumule le temps de recul et on en déduit la distance.
        self._recul_budget_consomme_cm: float = 0.0
        self._recul_debut_ts: Optional[float] = None  # timestamp du début du recul en cours

    # ── Vitesse ──────────────────────────────────────────────────────────────

    def _vitesse_selon_front(self, f: float) -> float:
        """Retourne la vitesse PWM adaptée à la distance frontale.

        Plus l'obstacle est loin devant, plus on accélère :
          - f < DANGER_PROCHE  → V_LENT   (virage serré, obstacle immédiat)
          - f < ANTICIPATION   → V_MOYEN  (anticipation, virage large)
          - f >= ANTICIPATION  → V_RAPIDE (voie dégagée)
        """
        if f < DANGER_PROCHE:
            return V_LENT
        if f < ANTICIPATION:
            return V_MOYEN
        return V_RAPIDE

    # ── Centrage actif entre les murs ─────────────────────────────────────────

    def _direction_centrage(self, l: float, r: float) -> Optional[float]:
        """Calcule un angle de correction pour rester centré entre les deux murs.

        Principe : si la voiture est plus proche du mur gauche, elle braque à droite
        (et inversement). La correction est proportionnelle au déséquilibre.

        Retourne une valeur PWM de direction, ou None si aucune correction n'est nécessaire.
        """
        desequilibre = l - r  # positif = trop proche du mur gauche → corriger à droite

        if abs(desequilibre) < CENTRAGE_SEUIL_MM:
            return None  # centré, pas de correction

        # On interpole linéairement entre D_CENTRE et D_MAX selon le facteur.
        if desequilibre > 0:
            # Trop près du mur gauche → corriger vers la droite
            correction = D_CENTRE + (D_MAX_DROITE - D_CENTRE) * CENTRAGE_FACTEUR
        else:
            # Trop près du mur droit → corriger vers la gauche
            correction = D_CENTRE - (D_CENTRE - D_MAX_GAUCHE) * CENTRAGE_FACTEUR

        return correction

    # ── Budget recul ──────────────────────────────────────────────────────────

    def _budget_recul_disponible(self) -> bool:
        """Retourne True si le quota de marche arrière n'est pas encore épuisé."""
        return self._recul_budget_consomme_cm < RECUL_BUDGET_MAX_CM

    def _commencer_recul(self) -> None:
        """Démarre le chrono de recul si ce n'est pas déjà fait."""
        if self._recul_debut_ts is None:
            self._recul_debut_ts = time.time()

    def _arreter_recul(self) -> None:
        """Arrête le chrono et cumule la distance parcourue en marche arrière."""
        if self._recul_debut_ts is not None:
            duree_s = time.time() - self._recul_debut_ts
            distance_cm = duree_s * RECUL_VITESSE_CM_S
            self._recul_budget_consomme_cm += distance_cm
            log.info(
                f"Recul terminé : {distance_cm:.1f} cm — "
                f"total consommé : {self._recul_budget_consomme_cm:.1f} / {RECUL_BUDGET_MAX_CM} cm"
            )
            self._recul_debut_ts = None

    @property
    def recul_consomme_cm(self) -> float:
        """Distance totale reculée depuis le début de la course (en cm)."""
        return self._recul_budget_consomme_cm

    def decider(
        self,
        f: float,
        l: float,
        r: float,
        dir_prec: str,
        maintenant: float,
        pwm,
        distance_arriere_cm: Optional[int] = None,
    ) -> str:
        """
        Applique la logique de navigation.

        Ordre de priorité :
          1. STOP/RECUL si avant bloqué (avec budget recul limité à 2 m)
          2. STOP urgence si côté bloqué
          3. Évitement danger immédiat gauche/droite
          4. Anticipation virage gauche/droite
          5. Manoeuvre de contre-braquage
          6. LIBRE avec centrage actif entre les murs

        Le capteur ultrason arrière n'est lu par voiture_autonome.py
        que lorsque l'avant est bloqué.
        """

        avant_bloque = f < STOP_FRONTAL
        cote_bloque = l < STOP_LATERAL or r < STOP_LATERAL

        # ── 0. DÉGAGEMENT EN COURS : on laisse la machine à états finir ────────
        # Pendant le dégagement, on ignore tous les autres critères sauf STOP_LATERAL.
        # Cela évite que la voiture reparte droit vers le mur qu'elle vient de quitter.
        if self.machine_etats.degagement_actif:
            if cote_bloque:
                # Danger immédiat sur le côté : on annule le dégagement et on stoppe.
                self.machine_etats.reset()
                pwm.stop_urgence()
                return "STOP"
            # La machine à états gère elle-même le PWM pendant le dégagement.
            return "DEGAGEMENT"

        # ── 1. AVANT BLOQUÉ : tentative de recul ──────────────────────────────
        if avant_bloque:
            # Si un dégagement vient juste de se terminer et que l'avant est
            # encore bloqué, on relance directement un nouveau recul sans osciller.
            self.machine_etats.reset()
            pwm.centrer_direction()

            # Capteur arrière non disponible → arrêt de sécurité.
            if distance_arriere_cm is None:
                self._arreter_recul()
                pwm.stop_urgence()
                log.warning("STOP : avant bloqué et distance arrière inconnue")
                return "STOP"

            # Obstacle trop proche derrière → recul interdit.
            if distance_arriere_cm <= RECUL_DISTANCE_SECURITE_CM:
                self._arreter_recul()
                pwm.stop_urgence()
                log.warning(
                    f"STOP : obstacle arrière à {distance_arriere_cm} cm, recul interdit"
                )
                return "STOP"

            # Budget épuisé (2 m réglementaires atteints) → arrêt total.
            if not self._budget_recul_disponible():
                self._arreter_recul()
                pwm.stop_urgence()
                log.warning(
                    f"STOP : quota recul épuisé "
                    f"({self._recul_budget_consomme_cm:.1f} cm / {RECUL_BUDGET_MAX_CM} cm)"
                )
                return "STOP"

            # Recul autorisé : on démarre (ou continue) le chrono.
            self._commencer_recul()
            pwm.reculer_lentement()

            if distance_arriere_cm <= RECUL_DISTANCE_RALENTIR_CM:
                log.info(
                    f"RECUL_SECURISÉ : arrière proche ({distance_arriere_cm} cm) — "
                    f"consommé {self._recul_budget_consomme_cm:.1f} cm"
                )
                return "RECUL_SECURISÉ"

            log.info(
                f"RECUL : arrière libre ({distance_arriere_cm} cm) — "
                f"consommé {self._recul_budget_consomme_cm:.1f} cm"
            )
            return "RECUL"

        # L'avant n'est plus bloqué.
        # Si on était en train de reculer, on lance le dégagement plutôt que
        # de repartir tout droit (ce qui reproduirait l'oscillation).
        if self._recul_debut_ts is not None:
            self._arreter_recul()
            self.machine_etats.lancer_degagement(l, r, maintenant, pwm)
            return "DEGAGEMENT"

        self._arreter_recul()

        # ── 2. CÔTÉ BLOQUÉ ────────────────────────────────────────────────────
        if cote_bloque:
            self.machine_etats.reset()
            pwm.stop_urgence()
            log.warning(f"STOP urgence | F={int(f)} L={int(l)} R={int(r)}")
            return "STOP"

        # ── 3. DANGER IMMÉDIAT ────────────────────────────────────────────────
        if l < DANGER_PROCHE:
            self.machine_etats.reset()
            pwm.braquer_max_gauche()
            pwm.set_vitesse(self._vitesse_selon_front(f))
            return "MAX_GAUCHE"

        if r < DANGER_PROCHE:
            self.machine_etats.reset()
            pwm.braquer_max_droite()
            pwm.set_vitesse(self._vitesse_selon_front(f))
            return "MAX_DROITE"

        # ── 4. ANTICIPATION ───────────────────────────────────────────────────
        if l < ANTICIPATION:
            self.machine_etats.reset()
            pwm.braquer_leger_gauche()
            pwm.set_vitesse(self._vitesse_selon_front(f))
            return "CORR_GAUCHE"

        if r < ANTICIPATION:
            self.machine_etats.reset()
            pwm.braquer_leger_droite()
            pwm.set_vitesse(self._vitesse_selon_front(f))
            return "CORR_DROITE"

        # ── 5. MANOEUVRE DE CONTRE-BRAQUAGE ───────────────────────────────────
        if ("MAX" in dir_prec or "CORR" in dir_prec) and self.machine_etats.etape == 0:
            self.machine_etats.lancer_contre_braquage(
                direction_precedente=dir_prec,
                maintenant=maintenant,
                pwm=pwm,
            )

        if self.machine_etats.etape > 0:
            if self.machine_etats.etape == 3:
                pwm.centrer_direction()
            pwm.set_vitesse(self._vitesse_selon_front(f))
            return "MANOEUVRE"

        # ── 6. VOIE LIBRE avec centrage actif entre les murs ──────────────────
        # On n'applique le centrage que si les deux murs sont visibles (l et r
        # sont des valeurs réelles, pas la valeur par défaut 3000).
        correction = self._direction_centrage(l, r)
        if correction is not None:
            pwm.set_direction(correction)
            pwm.set_vitesse(self._vitesse_selon_front(f))
            return "CENTRAGE"

        pwm.centrer_direction()
        pwm.set_vitesse(self._vitesse_selon_front(f))
        return "LIBRE"

    @staticmethod
    def valeurs_pwm_pour_mode(mode: str) -> tuple[float, float]:  # Associe un mode de navigation à des valeurs PWM indicatives
        """Retourne les valeurs PWM à publier pour un mode donné.

        Note : pour les modes avant, la vitesse réelle est calculée dynamiquement
        par _vitesse_selon_front(). Cette méthode retourne une valeur indicative
        (utilisée uniquement pour la publication MQTT/TCP).
        """
        if mode == "STOP":
            vitesse = V_NEUTRE
        elif mode in ("RECUL", "RECUL_SECURISÉ"):
            vitesse = V_RECUL_LENT
        elif mode == "LIBRE":
            vitesse = V_RAPIDE
        elif mode in ("CORR_GAUCHE", "CORR_DROITE", "MANOEUVRE", "CENTRAGE"):
            vitesse = V_MOYEN
        else:
            vitesse = V_LENT

        direction = {
            "MAX_DROITE":     D_MAX_DROITE,
            "MAX_GAUCHE":     D_MAX_GAUCHE,
            "CORR_DROITE":    D_LEGER_DROITE,
            "CORR_GAUCHE":    D_LEGER_GAUCHE,
            "CENTRAGE":       D_CENTRE,
            "DEGAGEMENT":     D_CENTRE,   # direction réelle gérée par machine_etats
            "LIBRE":          D_CENTRE,
            "MANOEUVRE":      D_CENTRE,
            "RECUL":          D_CENTRE,
            "RECUL_SECURISÉ": D_CENTRE,
            "STOP":           D_CENTRE,
        }.get(mode, D_CENTRE)

        return vitesse, direction
