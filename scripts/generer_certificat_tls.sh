#!/bin/bash
# Génère un certificat TLS auto-signé pour le projet CoVaCiel.
# À lancer depuis la racine du projet :
# bash scripts/generer_certificat_tls.sh

set -e
mkdir -p certs

openssl req -x509 -newkey rsa:4096 \
  -keyout certs/covaciel_key.pem \
  -out certs/covaciel_cert.pem \
  -days 365 \
  -nodes \
  -subj "/C=FR/ST=Normandie/L=Caen/O=CoVaCiel/OU=BTS-CIEL/CN=covaciel.local"

chmod 600 certs/covaciel_key.pem
chmod 644 certs/covaciel_cert.pem

echo "Certificat TLS généré dans certs/"
echo "- certs/covaciel_cert.pem"
echo "- certs/covaciel_key.pem"
