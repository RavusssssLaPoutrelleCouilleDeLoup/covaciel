"""
Exemple client TCP sécurisé pour CoVaCiel.

Il montre comment envoyer une commande avec :
- api_key : authentification simple ;
- hmac_sha256 : vérification d'intégrité ;
- TLS : chiffrement du transport réseau.

À adapter :
- RASPBERRY_IP
- commande envoyée
"""

import hashlib
import hmac
import json
import socket
import ssl

RASPBERRY_IP = "192.168.1.50"  # Remplace par l'adresse IP de ta Raspberry
TCP_PORT = 4000
API_KEY = "covaciel-bts-2026"
HMAC_SECRET = "change-moi-secret-hmac-covaciel-2026"
TLS_ENABLED = True
CERT_FILE = "../certs/covaciel_cert.pem"


def json_canonique(payload: dict) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def signer(payload: dict) -> dict:
    message = dict(payload)
    message["api_key"] = API_KEY
    texte = json_canonique(message).encode("utf-8")
    secret = HMAC_SECRET.encode("utf-8")
    message["hmac_sha256"] = hmac.new(secret, texte, hashlib.sha256).hexdigest()
    return message


commande = signer({
    "type": "commande",
    "action": "stop"
})

sock = socket.create_connection((RASPBERRY_IP, TCP_PORT), timeout=5)

if TLS_ENABLED:
    contexte = ssl.create_default_context(cafile=CERT_FILE)
    sock = contexte.wrap_socket(sock, server_hostname="covaciel.local")

with sock:
    sock.sendall(json.dumps(commande).encode("utf-8"))
    reponse = sock.recv(4096)
    print(reponse.decode("utf-8"))
