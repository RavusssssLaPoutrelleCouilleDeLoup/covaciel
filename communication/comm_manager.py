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
COVACIEL — Module de communication réseau
MQTT / TCP / WebSocket
Version 2.2 — Import circulaire supprimé (ligne parasite retirée)
"""
# Importation des bibliothèques / modules nécessaires
import json
# Importation des bibliothèques / modules nécessaires
import threading
# Importation des bibliothèques / modules nécessaires
import time
# Importation des bibliothèques / modules nécessaires
import logging
# Importation des bibliothèques / modules nécessaires
import socket
# Importation des bibliothèques / modules nécessaires
import os
import ssl

from config import TLS_ENABLED, TLS_CERT_FILE, TLS_KEY_FILE, MQTT_TLS_ENABLED, MQTT_TLS_CA_CERT
from security import verifier_message, nettoyer_message, signer_message

# NOTE : ce fichier ne doit PAS contenir "from covaciel_comm import ..."
# Cette ligne causait l'ImportError circulaire. Elle a été supprimée.

# Bloc try : on tente d\'exécuter du code potentiellement risqué

try:
    import paho.mqtt.client as mqtt
    PAHO_MQTT_AVAILABLE = True
# Bloc except : gestion des erreurs du programme
except ImportError:
    PAHO_MQTT_AVAILABLE = False
    mqtt = None

# Bloc try : on tente d\'exécuter du code potentiellement risqué

try:
    import websocket
    WEBSOCKET_AVAILABLE = True
# Bloc except : gestion des erreurs du programme
except ImportError:
    WEBSOCKET_AVAILABLE = False
    websocket = None

log = logging.getLogger("covaciel.comm")

# ─────────────────────────────────────────────
#  LECTURE BATTERIE
# ─────────────────────────────────────────────
# Fonction / méthode principale
# Cette fonction exécute une action précise du programme
def _lire_batterie() -> float:
    """Lit le pourcentage batterie depuis batterie_status.txt, sinon 100.0."""
    # Bloc try : on tente d\'exécuter du code potentiellement risqué
    try:
        with open("batterie_status.txt", "r") as f:
            val = float(f.read().strip())
            return max(0.0, min(100.0, val))
    # Bloc except : gestion des erreurs du programme
    except Exception:
        return 100.0


# ─────────────────────────────────────────────
#  SERVEUR TCP (Commandes brutes JSON)
# ─────────────────────────────────────────────
# Déclaration d\'une classe Python
# Une classe permet de regrouper des variables et des fonctions
class _TcpServer(threading.Thread):
    # Fonction / méthode principale
    # Cette fonction exécute une action précise du programme
    def __init__(self, port: int, on_commande, tls_enabled: bool = False):
        super().__init__(daemon=True)
        self._port = port
        self._on_commande = on_commande
        self._tls_enabled = tls_enabled
        self._sock = None
        self._actif = False

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def run(self):
        self._actif = True
        # Bloc try : on tente d\'exécuter du code potentiellement risqué
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._sock.bind(("0.0.0.0", self._port))
            self._sock.listen(5)
            log.info(f"Serveur TCP en écoute sur :{self._port} | TLS={self._tls_enabled}")
            # Boucle while : le code tourne tant que la condition est vraie
            while self._actif:
                # Bloc try : on tente d\'exécuter du code potentiellement risqué
                try:
                    self._sock.settimeout(1.0)
                    client, addr = self._sock.accept()
                    log.debug(f"Client TCP connecté : {addr}")
                    handler = threading.Thread(
                        target=self._handle_client, args=(client,), daemon=True
                    )
                    handler.start()
                # Bloc except : gestion des erreurs du programme
                except socket.timeout:
                    continue
                # Bloc except : gestion des erreurs du programme
                except OSError:
                    break
        # Bloc except : gestion des erreurs du programme
        except Exception as e:
            log.error(f"Erreur serveur TCP : {e}")

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def _handle_client(self, client: socket.socket):
        """Traite une commande TCP reçue par le Raspberry.

        Sécurité mise en place :
        - TLS chiffre le canal réseau si TLS_ENABLED = True ;
        - API_KEY vérifie que le client est autorisé ;
        - HMAC-SHA256 vérifie que le message n'a pas été modifié.
        """
        try:
            # Si TLS est activé, la socket normale est transformée en socket chiffrée.
            # Les données ne circulent donc plus en clair sur le réseau.
            if self._tls_enabled:
                contexte_tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                contexte_tls.load_cert_chain(certfile=TLS_CERT_FILE, keyfile=TLS_KEY_FILE)
                client = contexte_tls.wrap_socket(client, server_side=True)

            with client:
                data = client.recv(4096)
                if data:
                    try:
                        payload = json.loads(data.decode("utf-8"))

                        # Vérification sécurité : clé API + intégrité HMAC-SHA256.
                        valide, raison = verifier_message(payload)
                        if not valide:
                            log.warning(f"Commande TCP refusée : {raison}")
                            client.sendall(json.dumps({"status": "error", "msg": raison}).encode() + b"\n")
                            return

                        # On retire les champs techniques avant de transmettre la commande.
                        commande = nettoyer_message(payload)
                        log.info(f"Commande TCP validée : {commande}")
                        if self._on_commande:
                            self._on_commande(commande)
                        client.sendall(b'{"status":"ok"}\n')
                    except json.JSONDecodeError:
                        client.sendall(b'{"status":"error","msg":"invalid json"}\n')
        except Exception as e:
            log.error(f"Erreur client TCP : {e}")

    def stop(self):
        self._actif = False
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self._sock:
            # Bloc try : on tente d\'exécuter du code potentiellement risqué
            try:
                self._sock.close()
            # Bloc except : gestion des erreurs du programme
            except Exception:
                pass


# ─────────────────────────────────────────────
#  SERVEUR WEBSOCKET (Dashboard temps réel)
# ─────────────────────────────────────────────
# Déclaration d\'une classe Python
# Une classe permet de regrouper des variables et des fonctions
class _WebSocketServer(threading.Thread):
    """
    WebSocket minimaliste sans dépendance externe lourde.
    Implémente le handshake RFC 6455 et l'encodage de base.
    """
    # Fonction / méthode principale
    # Cette fonction exécute une action précise du programme
    def __init__(self, port: int, on_commande, tls_enabled: bool = False):
        super().__init__(daemon=True)
        self._port = port
        self._on_commande = on_commande
        self._tls_enabled = tls_enabled
        self._sock = None
        self._actif = False
        self._clients = []
        self._lock = threading.Lock()

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def run(self):
        self._actif = True
        # Bloc try : on tente d\'exécuter du code potentiellement risqué
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._sock.bind(("0.0.0.0", self._port))
            self._sock.listen(5)
            log.info(f"Serveur WebSocket en écoute sur :{self._port} | TLS={self._tls_enabled}")
            # Boucle while : le code tourne tant que la condition est vraie
            while self._actif:
                # Bloc try : on tente d\'exécuter du code potentiellement risqué
                try:
                    self._sock.settimeout(1.0)
                    client, addr = self._sock.accept()
                    handler = threading.Thread(
                        target=self._handle_ws_client, args=(client, addr), daemon=True
                    )
                    handler.start()
                # Bloc except : gestion des erreurs du programme
                except socket.timeout:
                    continue
                # Bloc except : gestion des erreurs du programme
                except OSError:
                    break
        # Bloc except : gestion des erreurs du programme
        except Exception as e:
            log.error(f"Erreur serveur WebSocket : {e}")

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def _handle_ws_client(self, client: socket.socket, addr):
        """Traite un client WebSocket.

        Avec TLS activé, l'URL côté client devient : wss://adresse_ip:8765
        Les commandes reçues sont ensuite contrôlées avec API_KEY + HMAC-SHA256.
        """
        try:
            # Si TLS est actif, le WebSocket devient un WebSocket sécurisé : wss://
            if self._tls_enabled:
                contexte_tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                contexte_tls.load_cert_chain(certfile=TLS_CERT_FILE, keyfile=TLS_KEY_FILE)
                client = contexte_tls.wrap_socket(client, server_side=True)

            with client:
                # Handshake RFC 6455
                data = client.recv(2048)
                if not data:
                    return
                request = data.decode("utf-8", errors="ignore")
                key = self._extract_key(request)
                if not key:
                    return
                accept = self._compute_accept(key)
                response = (
                    "HTTP/1.1 101 Switching Protocols\r\n"
                    "Upgrade: websocket\r\n"
                    "Connection: Upgrade\r\n"
                    f"Sec-WebSocket-Accept: {accept}\r\n"
                    "\r\n"
                )
                client.sendall(response.encode())
                with self._lock:
                    self._clients.append(client)
                log.info(f"Client WebSocket connecté : {addr}")

                while self._actif:
                    try:
                        client.settimeout(2.0)
                        frame = client.recv(2)
                        if not frame or len(frame) < 2:
                            break
                        opcode = frame[0] & 0x0F
                        if opcode == 8:   # close frame
                            break
                        if opcode == 1:   # text frame
                            payload_len = frame[1] & 0x7F
                            if payload_len == 126:
                                ext = client.recv(2)
                                payload_len = int.from_bytes(ext, "big")
                            elif payload_len == 127:
                                ext = client.recv(8)
                                payload_len = int.from_bytes(ext, "big")
                            mask = client.recv(4)
                            payload = bytearray(client.recv(payload_len))
                            for i in range(len(payload)):
                                payload[i] ^= mask[i % 4]
                            msg = payload.decode("utf-8")
                            try:
                                cmd = json.loads(msg)

                                # Vérification sécurité : clé API + intégrité HMAC-SHA256.
                                valide, raison = verifier_message(cmd)
                                if not valide:
                                    log.warning(f"Commande WebSocket refusée : {raison}")
                                    continue

                                commande = nettoyer_message(cmd)
                                log.info(f"Commande WebSocket validée : {commande}")
                                if self._on_commande:
                                    self._on_commande(commande)
                            except json.JSONDecodeError:
                                pass
                    except socket.timeout:
                        continue
                    except Exception:
                        break
        except Exception as e:
            log.debug(f"Déconnexion WebSocket {addr} : {e}")
        finally:
            with self._lock:
                if client in self._clients:
                    self._clients.remove(client)

    def broadcast(self, message: dict):
        """Envoie un message JSON à tous les clients WebSocket connectés."""
        data = json.dumps(message)
        frame = self._encode_text_frame(data)
        with self._lock:
            dead = []
            # Boucle for : permet de parcourir une liste ou répéter une action
            for client in self._clients:
                # Bloc try : on tente d\'exécuter du code potentiellement risqué
                try:
                    client.sendall(frame)
                # Bloc except : gestion des erreurs du programme
                except Exception:
                    dead.append(client)
            # Boucle for : permet de parcourir une liste ou répéter une action
            for d in dead:
                self._clients.remove(d)

    @staticmethod
    # Fonction / méthode principale
    # Cette fonction exécute une action précise du programme
    def _extract_key(request: str) -> str:
        # Boucle for : permet de parcourir une liste ou répéter une action
        for line in request.split("\r\n"):
            # Condition : le code suivant s\'exécute uniquement si la condition est vraie
            if line.startswith("Sec-WebSocket-Key:"):
                return line.split(":", 1)[1].strip()
        return ""

    @staticmethod
    # Fonction / méthode principale
    # Cette fonction exécute une action précise du programme
    def _compute_accept(key: str) -> str:
        import hashlib
        import base64
        magic = key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
        sha1 = hashlib.sha1(magic.encode()).digest()
        return base64.b64encode(sha1).decode()

    @staticmethod
    # Fonction / méthode principale
    # Cette fonction exécute une action précise du programme
    def _encode_text_frame(text: str) -> bytes:
        payload = text.encode("utf-8")
        length = len(payload)
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if length <= 125:
            header = bytes([0x81, length])
        elif length <= 65535:
            header = bytes([0x81, 126]) + length.to_bytes(2, "big")
        else:
            header = bytes([0x81, 127]) + length.to_bytes(8, "big")
        return header + payload

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def stop(self):
        self._actif = False
        with self._lock:
            # Boucle for : permet de parcourir une liste ou répéter une action
            for c in list(self._clients):
                # Bloc try : on tente d\'exécuter du code potentiellement risqué
                try:
                    c.close()
                # Bloc except : gestion des erreurs du programme
                except Exception:
                    pass
            self._clients.clear()
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self._sock:
            # Bloc try : on tente d\'exécuter du code potentiellement risqué
            try:
                self._sock.close()
            # Bloc except : gestion des erreurs du programme
            except Exception:
                pass


# ─────────────────────────────────────────────
#  COMM MANAGER
# ─────────────────────────────────────────────
# Déclaration d\'une classe Python
# Une classe permet de regrouper des variables et des fonctions
class CommManager:
    # Fonction / méthode principale
    # Cette fonction exécute une action précise du programme
    def __init__(self, broker_host: str = "10.118.73.210",
                 mqtt_port: int = 1883,
                 tcp_port: int = 4000,
                 ws_port: int = 8765,
                 on_commande=None):
        self._broker_host = broker_host
        self._mqtt_port = mqtt_port
        self._tcp_port = tcp_port
        self._ws_port = ws_port
        self._on_commande = on_commande
        self._actif = False

        self._mqtt = None
        self._mqtt_connected = False
        self._tcp_server = None
        self._ws_server = None

        # Backoff reconnexion MQTT
        self._reconnect_delay = 1.0
        self._max_reconnect_delay = 30.0

    # ── Callbacks MQTT ──────────────────────────────────────────────
    # Fonction / méthode principale
    # Cette fonction exécute une action précise du programme
    def _on_mqtt_connect(self, client, userdata, flags, rc, properties=None):
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if rc == 0:
            self._mqtt_connected = True
            self._reconnect_delay = 1.0
            log.info("MQTT connecté au broker")
            client.subscribe("covaciel/commande")
            log.info("Souscrit à covaciel/commande")
        else:
            log.error(f"Connexion MQTT refusée (code {rc})")

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def _on_mqtt_message(self, client, userdata, msg):
        # Bloc try : on tente d\'exécuter du code potentiellement risqué
        try:
            payload = json.loads(msg.payload.decode())
            log.info(f"Commande MQTT reçue : {payload}")
            # Condition : le code suivant s\'exécute uniquement si la condition est vraie
            if self._on_commande:
                self._on_commande(payload)
        # Bloc except : gestion des erreurs du programme
        except Exception as e:
            log.error(f"Erreur traitement message MQTT : {e}")

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def _on_mqtt_disconnect(self, client, userdata, rc, properties=None):
        self._mqtt_connected = False
        log.warning("MQTT déconnecté")

    # ── Démarrage ───────────────────────────────────────────────────
    # Fonction / méthode principale
    # Cette fonction exécute une action précise du programme
    def start(self):
        self._actif = True

        # MQTT
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if PAHO_MQTT_AVAILABLE:
            # Bloc try : on tente d\'exécuter du code potentiellement risqué
            try:
                import inspect
                sig = inspect.signature(mqtt.Client.__init__)
                # Condition : le code suivant s\'exécute uniquement si la condition est vraie
                if "callback_api_version" in sig.parameters:
                    self._mqtt = mqtt.Client(
                        callback_api_version=mqtt.CallbackAPIVersion.VERSION1,
                        client_id=f"car_{int(time.time() % 100)}"
                    )
                else:
                    self._mqtt = mqtt.Client(
                        client_id=f"car_{int(time.time() % 100)}"
                    )
                self._mqtt.on_connect    = self._on_mqtt_connect
                self._mqtt.on_message    = self._on_mqtt_message
                self._mqtt.on_disconnect = self._on_mqtt_disconnect

                # MQTTS optionnel : à activer seulement si le broker accepte TLS.
                if MQTT_TLS_ENABLED:
                    self._mqtt.tls_set(ca_certs=MQTT_TLS_CA_CERT)
                    log.info("MQTT TLS activé")

                log.info(f"Connexion MQTT vers {self._broker_host}:{self._mqtt_port}...")
                self._mqtt.connect(self._broker_host, self._mqtt_port, 60)
                self._mqtt.loop_start()
            # Bloc except : gestion des erreurs du programme
            except Exception as e:
                log.error(f"Erreur initialisation MQTT (non bloquant) : {e}")
                self._mqtt = None
        else:
            log.warning("paho-mqtt non installé — MQTT désactivé")

        # TCP
        self._tcp_server = _TcpServer(self._tcp_port, self._on_commande, tls_enabled=TLS_ENABLED)
        self._tcp_server.start()

        # WebSocket
        self._ws_server = _WebSocketServer(self._ws_port, self._on_commande, tls_enabled=TLS_ENABLED)
        self._ws_server.start()

        # Thread de reconnexion MQTT
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self._mqtt:
            self._reconnect_thread = threading.Thread(
                target=self._mqtt_reconnect_loop, daemon=True
            )
            self._reconnect_thread.start()

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def _mqtt_reconnect_loop(self):
        # Boucle while : le code tourne tant que la condition est vraie
        while self._actif and self._mqtt:
            # Condition : le code suivant s\'exécute uniquement si la condition est vraie
            if not self._mqtt_connected:
                # Bloc try : on tente d\'exécuter du code potentiellement risqué
                try:
                    log.info(f"Reconnexion MQTT dans {self._reconnect_delay:.0f}s...")
                    time.sleep(self._reconnect_delay)
                    # Condition : le code suivant s\'exécute uniquement si la condition est vraie
                    if not self._actif:
                        break
                    self._mqtt.reconnect()
                    self._reconnect_delay = min(
                        self._reconnect_delay * 2, self._max_reconnect_delay
                    )
                # Bloc except : gestion des erreurs du programme
                except Exception as e:
                    log.debug(f"Échec reconnexion MQTT : {e}")
            time.sleep(1.0)

    # ── Publication ─────────────────────────────────────────────────
    # Fonction / méthode principale
    # Cette fonction exécute une action précise du programme
    def publier_etat(self, mode: str, vit: float, dir: float, etape: int = 0):
        payload = signer_message({
            "timestamp":        time.time(),
            "mode":             mode,
            "vitesse_pwm":      vit,
            "direction_pwm":    dir,
            "etape_manoeuvre":  etape,
            "batterie":         _lire_batterie(),
        })
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self._mqtt and self._mqtt_connected:
            # Bloc try : on tente d\'exécuter du code potentiellement risqué
            try:
                self._mqtt.publish("covaciel/etat", json.dumps(payload))
            # Bloc except : gestion des erreurs du programme
            except Exception as e:
                log.debug(f"Échec publication MQTT état : {e}")
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self._ws_server:
            self._ws_server.broadcast({"type": "etat", "data": payload})

    # Fonction / méthode principale

    # Cette fonction exécute une action précise du programme

    def publier_lidar(self, f: float, l: float, r: float):
        payload = signer_message({
            "timestamp":  time.time(),
            "avant_mm":   f,
            "gauche_mm":  l,
            "droite_mm":  r,
        })
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self._mqtt and self._mqtt_connected:
            # Bloc try : on tente d\'exécuter du code potentiellement risqué
            try:
                self._mqtt.publish("covaciel/lidar", json.dumps(payload))
            # Bloc except : gestion des erreurs du programme
            except Exception as e:
                log.debug(f"Échec publication MQTT lidar : {e}")
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self._ws_server:
            self._ws_server.broadcast({"type": "lidar", "data": payload})

    # ── Arrêt ───────────────────────────────────────────────────────
    # Fonction / méthode principale
    # Cette fonction exécute une action précise du programme
    def stop(self):
        self._actif = False
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self._tcp_server:
            self._tcp_server.stop()
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self._ws_server:
            self._ws_server.stop()
        # Condition : le code suivant s\'exécute uniquement si la condition est vraie
        if self._mqtt:
            # Bloc try : on tente d\'exécuter du code potentiellement risqué
            try:
                self._mqtt.loop_stop()
                self._mqtt.disconnect()
            # Bloc except : gestion des erreurs du programme
            except Exception as e:
                log.debug(f"Erreur arrêt MQTT : {e}")
        log.info("CommManager arrêté")