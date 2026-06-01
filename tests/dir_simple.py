"""
Test direction minimal — sans curtsies
Tape une valeur PWM et appuie sur Entrée.
"""
from rpi_hardware_pwm import HardwarePWM

pwm_dir = HardwarePWM(pwm_channel=1, hz=50)
pwm_vit = HardwarePWM(pwm_channel=0, hz=50)

pwm_vit.start(7.4)
pwm_dir.start(3.0)

print("Tape une valeur PWM (ex: 3.0, 4.5, 5.5) + Entrée")
print("'q' pour quitter\n")

try:
    while True:
        saisie = input("PWM dir > ").strip()
        if saisie == 'q':
            break
        try:
            valeur = float(saisie)
            pwm_dir.change_duty_cycle(valeur)
            print(f"  → appliqué : {valeur}")
        except ValueError:
            print("  valeur invalide, tape un nombre ex: 4.5")

finally:
    pwm_dir.change_duty_cycle(3.0)
    pwm_vit.change_duty_cycle(7.4)
    pwm_dir.stop()
    pwm_vit.stop()
    print("Arrêt propre.")