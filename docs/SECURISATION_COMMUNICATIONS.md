# Sécurisation des communications — CoVaCiel

## Objectif

Cette partie répond aux tâches :

- **4.1 Implémenter des mécanismes de chiffrement** : TLS, HTTPS/WSS, MQTTS possible.
- **4.2 Garantir la confidentialité et l'intégrité des données échangées** : clé API et HMAC-SHA256.

## 1. Confidentialité avec TLS

TLS chiffre les échanges réseau entre le client et la Raspberry Pi.  
Sans TLS, les commandes TCP ou WebSocket peuvent être lues en clair sur le réseau.

Dans le projet, TLS est activé dans `config.py` :

```python
TLS_ENABLED = True
TLS_CERT_FILE = "certs/covaciel_cert.pem"
TLS_KEY_FILE = "certs/covaciel_key.pem"
```

Quand TLS est actif :

- le serveur TCP utilise une socket chiffrée ;
- le WebSocket devient un WebSocket sécurisé : `wss://` ;
- les données échangées ne circulent plus en clair.

### Générer le certificat

Depuis la racine du projet :

```bash
bash scripts/generer_certificat_tls.sh
```

Le script crée :

- `certs/covaciel_cert.pem`
- `certs/covaciel_key.pem`

## 2. Authentification par clé API

Une clé API permet de limiter l'accès aux commandes du véhicule.

Dans `config.py` :

```python
API_KEY = "covaciel-bts-2026"
```

Chaque commande reçue doit contenir :

```json
{
  "api_key": "covaciel-bts-2026"
}
```

Si la clé est absente ou incorrecte, la commande est refusée.

## 3. Intégrité avec HMAC-SHA256

Pour vérifier qu'un message n'a pas été modifié, le projet utilise une signature HMAC-SHA256.

Dans `security.py` :

- `calculer_signature()` calcule l'empreinte ;
- `signer_message()` ajoute la signature ;
- `verifier_message()` vérifie la clé API et la signature ;
- `nettoyer_message()` retire les champs de sécurité avant traitement.

HMAC est préférable à un SHA256 simple car il utilise un secret partagé :

```python
HMAC_SECRET = "change-moi-secret-hmac-covaciel-2026"
```

## 4. Message sécurisé attendu

Exemple de commande :

```json
{
  "type": "commande",
  "action": "stop",
  "api_key": "covaciel-bts-2026",
  "hmac_sha256": "signature_calculee"
}
```

## 5. Fichiers modifiés / ajoutés

- `config.py` : ajout des paramètres de sécurité.
- `security.py` : fonctions de signature et de vérification.
- `communication/comm_manager.py` : vérification des commandes TCP/WebSocket et publication de messages signés.
- `scripts/generer_certificat_tls.sh` : génération du certificat TLS.
- `exemples_client/envoyer_commande_tcp_securisee.py` : exemple d'envoi d'une commande signée.

## 6. Phrase à mettre dans le dossier de projet

Les communications du projet CoVaCiel sont sécurisées avec TLS afin d'assurer la confidentialité des échanges réseau. Les commandes reçues par la Raspberry Pi sont également protégées par une clé API et une signature HMAC-SHA256, ce qui permet de vérifier l'identité du client et l'intégrité des données transmises.
