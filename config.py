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
V_LENT = 8.05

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

# ─────────────────────────────────────────────
# Réseau
# ─────────────────────────────────────────────
BROKER_HOST = "10.118.73.210"
MQTT_PORT = 1883
TCP_PORT = 4000
WS_PORT = 8765

# ─────────────────────────────────────────────
# Sécurité des communications
# ─────────────────────────────────────────────
# SECURITY_ENABLED = True active la vérification des commandes réseau.
# Pour les tests locaux, tu peux temporairement mettre False.
SECURITY_ENABLED = True

# Clé API simple : elle permet d'éviter qu'un client inconnu envoie des commandes.
# En vrai projet, cette valeur doit être changée et gardée secrète.
API_KEY = "covaciel-bts-2026"

# Secret utilisé pour calculer les signatures HMAC-SHA256.
# Il doit être plus long qu'un simple mot de passe.
HMAC_SECRET = "change-moi-secret-hmac-covaciel-2026"

# TLS permet de chiffrer les échanges TCP/WebSocket.
# Le certificat peut être généré avec scripts/generer_certificat_tls.sh.
TLS_ENABLED = True
TLS_CERT_FILE = "certs/covaciel_cert.pem"
TLS_KEY_FILE = "certs/covaciel_key.pem"

# MQTT sécurisé : port 8883 = MQTTS.
# Mets MQTT_TLS_ENABLED à True uniquement si ton broker MQTT accepte TLS.
MQTT_TLS_ENABLED = False
MQTT_TLS_CA_CERT = "certs/covaciel_cert.pem"
