
"""
Configuration globale du projet COVACIEL.
Toutes les constantes réglables sont centralisées ici.
"""

# ─────────────────────────────────────────────
# PWM : direction & vitesse
# ─────────────────────────────────────────────
D_CENTRE = 3.0
D_MAX_DROITE = 5.2
D_MAX_GAUCHE = 0.8
D_LEGER_DROITE = 4.0
D_LEGER_GAUCHE = 2.0

V_NEUTRE = 7.5
V_LENT    = 7.8   # vitesse en virage serré / obstacle proche (< DANGER_PROCHE)
V_MOYEN   = 7.85  # vitesse en anticipation / virage large  (< ANTICIPATION)
V_RAPIDE  = 7.9  # vitesse voie libre                      (>= ANTICIPATION)

# ─────────────────────────────────────────────
# Navigation entre murs (centrage actif)
# ─────────────────────────────────────────────
# Si la différence gauche/droite dépasse ce seuil (mm), on corrige la trajectoire
# pour se recentrer entre les deux bordures.
CENTRAGE_SEUIL_MM = 150

# Facteur de braquage proportionnel au déséquilibre (entre 0.0 et 1.0).
# 1.0 = braquage max dès que le seuil est atteint. 0.3 = braquage doux.
CENTRAGE_FACTEUR = 0.4

# ─────────────────────────────────────────────
# Budget marche arrière (règlement : 2 m max sur toute la course)
# ─────────────────────────────────────────────
# Vitesse de recul estimée en cm/s pour convertir le temps en distance.
# À calibrer avec la valeur réelle mesurée sur la voiture.
RECUL_VITESSE_CM_S = 12.0

# Quota total de recul autorisé sur toute la course, en centimètres.
RECUL_BUDGET_MAX_CM = 200.0

# Le SRF10 communique en I2C. Il n'est utilisé que pendant une marche arrière.
ULTRASON_ENABLED = True
ULTRASON_I2C_BUS = 1
ULTRASON_ADRESSE = 0x70
ULTRASON_TEMPS_MESURE = 0.07
ULTRASON_DISTANCE_MAX_CM = 300
ULTRASON_DISTANCE_MIN_CM = 5

# Seuils arrière en centimètres : si un obstacle est trop proche derrière,
# on interdit la marche arrière et on reste au neutre.
RECUL_DISTANCE_SECURITE_CM = 10
RECUL_DISTANCE_RALENTIR_CM = 60
V_RECUL_LENT = 7.1

# ─────────────────────────────────────────────
# LiDAR
# ─────────────────────────────────────────────
PORT_LIDAR = "/dev/ttyUSB0"
BAUDRATE = 256000
MAX_BUF_MEAS = 200
DIST_MIN_VALIDE = 100

# ─────────────────────────────────────────────
# Seuils de décision en millimètres
# ─────────────────────────────────────────────
STOP_FRONTAL = 250
STOP_LATERAL = 250
DANGER_PROCHE = 650
ANTICIPATION = 1400

# ─────────────────────────────────────────────
# Zones angulaires LiDAR
# ─────────────────────────────────────────────
ZONE_FRONT_MIN = 165
ZONE_FRONT_MAX = 195
ZONE_GAUCHE_MIN = 255
ZONE_GAUCHE_MAX = 285
ZONE_DROITE_MIN = 75
ZONE_DROITE_MAX = 105

# ─────────────────────────────────────────────
# Durées de manoeuvre
# ─────────────────────────────────────────────
T_CONTRE_BRAQUAGE = 0.25
T_RETOUR_OPPOSE = 0.10
T_RECENTRAGE = 1.50

# Durée du braquage de dégagement après une marche arrière (en secondes).
# La voiture tourne à fond dans le sens le plus libre pendant ce temps,
# puis reprend la navigation normale. À ajuster selon la piste.
T_DEGAGEMENT = 0.8

# ─────────────────────────────────────────────
# Réseau
# ─────────────────────────────────────────────
BROKER_HOST = "10.118.73.210"
MQTT_PORT = 1883
TCP_PORT = 4000
WS_PORT = 8765
