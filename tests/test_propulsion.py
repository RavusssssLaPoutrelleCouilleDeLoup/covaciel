"""
Test de la propulsion — COVACIEL
=================================
Contrôle le moteur uniquement (direction au centre).

Touches :
  Z  →  Avancer lentement
  A  →  Avancer vite
  S  →  Neutre (arrêt)
  X  →  Reculer lentement
  +  →  +0.1 (réglage fin)
  -  →  -0.1 (réglage fin)
  Esc / Ctrl+C  →  quitte

La valeur PWM en cours est affichée en permanence.
"""

from rpi_hardware_pwm import HardwarePWM
from curtsies import Input

# ── Valeurs moteur ────────────────────────────────────────────────────────────
V_NEUTRE      = 7.4
V_LENT        = 7.9
V_RAPIDE      = 8.0
V_RECUL_LENT  = 6.9

# Direction au centre pendant tout le test
D_CENTRE = 3.0

# ── Init PWM ──────────────────────────────────────────────────────────────────
pwm_vit = HardwarePWM(pwm_channel=0, hz=50)
pwm_dir = HardwarePWM(pwm_channel=1, hz=50)

pwm_dir.start(D_CENTRE)
pwm_vit.start(V_NEUTRE)

valeur_actuelle = V_NEUTRE

def appliquer(valeur: float, label: str) -> float:
    valeur = round(max(0.0, min(15.0, valeur)), 2)
    pwm_vit.change_duty_cycle(valeur)
    print(f"  {label:<22} → PWM vit = {valeur:.2f}%    ", end="\r")
    return valeur

print("╔════════════════════════════════════╗")
print("║   TEST PROPULSION — COVACIEL       ║")
print("╠════════════════════════════════════╣")
print(f"║  Z  →  Avancer lentement ({V_LENT})   ║")
print(f"║  A  →  Avancer vite      ({V_RAPIDE})    ║")
print(f"║  S  →  Neutre            ({V_NEUTRE})    ║")
print(f"║  X  →  Reculer lentement ({V_RECUL_LENT})    ║")
print("║  +  →  +0.1  (réglage fin)         ║")
print("║  -  →  -0.1  (réglage fin)         ║")
print("║  Esc →  Quitter                    ║")
print("╚════════════════════════════════════╝")
print()

try:
    with Input() as input_generator:
        while True:
            key = input_generator.send(0.5)

            if key is None:
                continue
            elif key == 'z':
                valeur_actuelle = appliquer(V_LENT,       "AVANCER LENTEMENT")
            elif key == 'a':
                valeur_actuelle = appliquer(V_RAPIDE,     "AVANCER VITE")
            elif key == 's':
                valeur_actuelle = appliquer(V_NEUTRE,     "NEUTRE")
            elif key == 'x':
                valeur_actuelle = appliquer(V_RECUL_LENT, "RECULER LENTEMENT")
            elif key == '+':
                valeur_actuelle = appliquer(valeur_actuelle + 0.1, "réglage fin +0.1")
            elif key == '-':
                valeur_actuelle = appliquer(valeur_actuelle - 0.1, "réglage fin -0.1")
            elif key == '<ESC>':
                break

except KeyboardInterrupt:
    pass

finally:
    pwm_vit.change_duty_cycle(V_NEUTRE)
    pwm_dir.change_duty_cycle(D_CENTRE)
    pwm_vit.stop()
    pwm_dir.stop()
    print("\n\nArrêt propre — moteur au neutre.")