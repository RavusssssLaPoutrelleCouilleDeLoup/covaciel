from rpi_hardware_pwm import HardwarePWM
import time

# Initialisation PWM ESC
pwm_vit = HardwarePWM(pwm_channel=0, hz=50)

# Démarrage au neutre
pwm_vit.start(7.5)

time.sleep(2)

print("Avance pendant 3 secondes")

# Vitesse avant
pwm_vit.change_duty_cycle(8.1)

time.sleep(3)

# Retour au neutre
pwm_vit.change_duty_cycle(7.5)

print("Arrêt")

time.sleep(2)

pwm_vit.stop()