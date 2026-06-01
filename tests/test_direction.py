"""
Test de la direction — COVACIEL
================================
Contrôle le servo de direction uniquement (moteur au neutre).

Touches :
  Q  →  MAX GAUCHE
  Z  →  LEGER GAUCHE
  S  →  CENTRE
  X  →  LEGER DROITE
  D  →  MAX DROITE
  +  →  +0.1 (réglage fin)
  -  →  -0.1 (réglage fin)
  Esc / Ctrl+C  →  quitte
"""

from rpi_hardware_pwm import HardwarePWM
from curtsies import Input

D_MAX_GAUCHE   = 2.0
D_LEGER_GAUCHE = 2.5
D_CENTRE       = 3.0
D_LEGER_DROITE = 3.5
D_MAX_DROITE   = 4.0

V_NEUTRE = 7.35

pwm_dir = HardwarePWM(pwm_channel=1, hz=50)
pwm_vit = HardwarePWM(pwm_channel=0, hz=50)

pwm_vit.start(V_NEUTRE)
pwm_dir.start(D_CENTRE)

valeur_actuelle = D_CENTRE

def appliquer(valeur, label):
    valeur = round(max(0.0, min(10.0, valeur)), 2)
    pwm_dir.change_duty_cycle(valeur)
    print("  {:<20} -> PWM dir = {:.2f}%    ".format(label, valeur), end="\r")
    return valeur

print("╔══════════════════════════════════╗")
print("║    TEST DIRECTION — COVACIEL     ║")
print("╠══════════════════════════════════╣")
print("║  Q  →  Max gauche               ║")
print("║  Z  →  Léger gauche             ║")
print("║  S  →  Centre                   ║")
print("║  X  →  Léger droite             ║")
print("║  D  →  Max droite               ║")
print("║  +  →  +0.1  (réglage fin)      ║")
print("║  -  →  -0.1  (réglage fin)      ║")
print("║  Esc →  Quitter                 ║")
print("╚══════════════════════════════════╝")
print()
print("Valeur actuelle : {:.2f}%".format(valeur_actuelle))

try:
    with Input() as input_generator:
        while True:
            key = input_generator.send(0.5)

            if key is None:
                continue
            elif key == 'q':
                valeur_actuelle = appliquer(D_MAX_GAUCHE,   "MAX GAUCHE")
            elif key == 'z':
                valeur_actuelle = appliquer(D_LEGER_GAUCHE, "LEGER GAUCHE")
            elif key == 's':
                valeur_actuelle = appliquer(D_CENTRE,       "CENTRE")
            elif key == 'x':
                valeur_actuelle = appliquer(D_LEGER_DROITE, "LEGER DROITE")
            elif key == 'd':
                valeur_actuelle = appliquer(D_MAX_DROITE,   "MAX DROITE")
            elif key == '+':
                valeur_actuelle = appliquer(valeur_actuelle + 0.1, "reglage +0.1")
            elif key == '-':
                valeur_actuelle = appliquer(valeur_actuelle - 0.1, "reglage -0.1")
            elif key == '<ESC>':
                break

except KeyboardInterrupt:
    pass

finally:
    pwm_dir.change_duty_cycle(D_CENTRE)
    pwm_vit.change_duty_cycle(V_NEUTRE)
    pwm_dir.stop()
    pwm_vit.stop()
    print("\n\nArret propre — direction recentree.")
