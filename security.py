"""
COVACIEL — Sécurisation des communications

Objectif BTS CIEL : répondre aux exigences SCRUM-89 et SCRUM-90.
Ce module ajoute :
- une clé API pour authentifier les commandes reçues ;
- une empreinte HMAC-SHA256 pour vérifier l'intégrité des messages ;
- des outils pour signer et vérifier les messages JSON.

Principe :
1. L'émetteur envoie un message JSON contenant les données utiles.
2. Il ajoute une clé API : api_key.
3. Il ajoute une signature : hmac_sha256.
4. Le Raspberry vérifie la clé API et recalcule la signature.
5. Si la signature ne correspond pas, le message est rejeté.
"""

import hashlib
import hmac
import json
import logging
from typing import Any, Dict, Tuple

from config import API_KEY, HMAC_SECRET, SECURITY_ENABLED

log = logging.getLogger("covaciel.security")


def _json_canonique(payload: Dict[str, Any]) -> str:
    """
    Transforme un dictionnaire Python en JSON stable.

    Pourquoi ?
    Pour que la signature soit toujours calculée sur le même texte,
    même si l'ordre des clés change dans le dictionnaire.
    """
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def calculer_signature(payload: Dict[str, Any]) -> str:
    """
    Calcule une signature HMAC-SHA256.

    HMAC est plus adapté qu'un simple SHA256 car il utilise un secret partagé.
    Une personne qui ne connaît pas HMAC_SECRET ne peut pas fabriquer
    une signature valide.
    """
    message = _json_canonique(payload).encode("utf-8")
    secret = HMAC_SECRET.encode("utf-8")
    return hmac.new(secret, message, hashlib.sha256).hexdigest()


def signer_message(donnees: Dict[str, Any]) -> Dict[str, Any]:
    """
    Ajoute api_key et hmac_sha256 à un message sortant.

    Utilisé pour les messages publiés par la voiture : état, LiDAR, etc.
    """
    message = dict(donnees)
    message["api_key"] = API_KEY
    contenu_a_signer = {k: v for k, v in message.items() if k != "hmac_sha256"}
    message["hmac_sha256"] = calculer_signature(contenu_a_signer)
    return message


def verifier_message(message: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Vérifie l'authenticité et l'intégrité d'un message reçu.

    Retourne :
    - True, "ok" si le message est accepté ;
    - False, raison si le message est refusé.
    """
    if not SECURITY_ENABLED:
        return True, "securite_desactivee"

    if not isinstance(message, dict):
        return False, "message_non_json"

    api_key = message.get("api_key")
    if api_key != API_KEY:
        return False, "cle_api_invalide"

    signature_recue = message.get("hmac_sha256")
    if not signature_recue:
        return False, "signature_absente"

    contenu_a_signer = {
        k: v for k, v in message.items()
        if k not in ("hmac_sha256",)
    }
    signature_calculee = calculer_signature(contenu_a_signer)

    if not hmac.compare_digest(signature_recue, signature_calculee):
        return False, "signature_invalide"

    return True, "ok"


def nettoyer_message(message: Dict[str, Any]) -> Dict[str, Any]:
    """
    Retire les champs de sécurité avant d'envoyer la commande au reste du programme.

    Le module de navigation n'a pas besoin de connaître api_key ou hmac_sha256.
    """
    return {
        k: v for k, v in message.items()
        if k not in ("api_key", "hmac_sha256")
    }
