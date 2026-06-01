"""
COVACIEL — Module de communication réseau
MQTT / TCP / WebSocket

Ce module gère toutes les communications réseau de la voiture :
- MQTT : publication de l'état et des distances LiDAR vers le broker
- TCP  : réception de commandes JSON depuis un client externe (port 4000)
- WebSocket : diffusion en temps réel vers un dashboard (port 8765)
"""

import json
import threading
import time
import logging
import socket

try:
    import paho.mqtt.client as mqtt
    PAHO_MQTT_AVAILABLE = True
except ImportError:
    PAHO_MQTT_AVAILABLE = False
    mqtt = None

log = logging.getLogger("covaciel.comm")

# ─────────────────────────────────────────────
#  LECTURE BATTERIE
# ─────────────────────────────────────────────

def _lire_batterie() -> float:
    """
    Lit le niveau de batterie depuis batterie_status.txt.
    Retourne 100.0 si le fichier est absent ou illisible.
    """
    try:
        with open("batterie_status.txt", "r") as f:
            val = float(f.read().strip())
            return max(0.0, min(100.0, val))
    except Exception:
        return 100.0

# ─────────────────────────────────────────────
#  SERVEUR TCP (Commandes brutes JSON)
# ─────────────────────────────────────────────

class _TcpServer(threading.Thread):
    """
    Serveur TCP qui tourne dans un thread séparé.
    Il écoute en continu sur le port 4000 et transmet les commandes JSON
    reçues à la fonction on_commande() de CommManager.
    """

    def __init__(self, port: int, on_commande):
        super().__init__(daemon=True)
        self._port = port
        self._on_commande = on_commande
        self._sock = None
        self._actif = False

    def run(self):
        """
        Boucle principale du serveur TCP.
        Attend les connexions entrantes et crée un thread par client.
        """
        self._actif = True
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            # SO_REUSEADDR : permet de redémarrer sans attendre la fin du délai TCP
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._sock.bind(("0.0.0.0", self._port))
            self._sock.listen(5)
            log.info(f"Serveur TCP en écoute sur :{self._port}")
            while self._actif:
                try:
                    self._sock.settimeout(1.0)
                    client, addr = self._sock.accept()
                    log.debug(f"Client TCP connecté : {addr}")
                    # Chaque client est traité dans un thread dédié pour ne pas bloquer
                    handler = threading.Thread(
                        target=self._handle_client, args=(client,), daemon=True
                    )
                    handler.start()
                except socket.timeout:
                    continue  # timeout normal, on reboucle
                except OSError:
                    break
        except Exception as e:
            log.error(f"Erreur serveur TCP : {e}")

    def _handle_client(self, client: socket.socket):
        """
        Traite une connexion TCP.
        Reçoit jusqu'à 4096 octets, décode le JSON, transmet la commande.
        """
        try:
            with client:
                data = client.recv(4096)
                if data:
                    try:
                        commande = json.loads(data.decode("utf-8"))
                        log.info(f"Commande TCP reçue : {commande}")
                        if self._on_commande:
                            self._on_commande(commande)
                        client.sendall(b'{"status":"ok"}\n')
                    except json.JSONDecodeError:
                        client.sendall(b'{"status":"error","msg":"invalid json"}\n')
        except Exception as e:
            log.error(f"Erreur client TCP : {e}")

    def stop(self):
        self._actif = False
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass

# ─────────────────────────────────────────────
#  SERVEUR WEBSOCKET (Dashboard temps réel)
# ─────────────────────────────────────────────

class _WebSocketServer(threading.Thread):
    """
    Serveur WebSocket minimal implémentant le handshake RFC 6455.
    Permet à un dashboard HTML de recevoir les données en temps réel
    sans bibliothèque externe.
    """

    def __init__(self, port: int, on_commande):
        super().__init__(daemon=True)
        self._port = port
        self._on_commande = on_commande
        self._sock = None
        self._actif = False
        self._clients = []       # liste des clients WebSocket connectés
        self._lock = threading.Lock()  # verrou pour accès thread-safe à _clients

    def run(self):
        """Boucle principale : accepte les nouvelles connexions WebSocket."""
        self._actif = True
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._sock.bind(("0.0.0.0", self._port))
            self._sock.listen(5)
            log.info(f"Serveur WebSocket en écoute sur :{self._port}")
            while self._actif:
                try:
                    self._sock.settimeout(1.0)
                    client, addr = self._sock.accept()
                    handler = threading.Thread(
                        target=self._handle_ws_client, args=(client, addr), daemon=True
                    )
                    handler.start()
                except socket.timeout:
                    continue
                except OSError:
                    break
        except Exception as e:
            log.error(f"Erreur serveur WebSocket : {e}")

    def _handle_ws_client(self, client: socket.socket, addr):
        """
        Gère un client WebSocket :
        1. Handshake HTTP → WebSocket (RFC 6455)
        2. Lecture des trames entrantes (commandes JSON)
        3. Retrait du client à la déconnexion
        """
        try:
            with client:
                # Étape 1 : handshake — réponse HTTP 101 Switching Protocols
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

                # Étape 2 : lecture des trames
                while self._actif:
                    try:
                        client.settimeout(2.0)
                        frame = client.recv(2)
                        if not frame or len(frame) < 2:
                            break
                        opcode = frame[0] & 0x0F
                        if opcode == 8:   # trame de fermeture
                            break
                        if opcode == 1:   # trame texte
                            payload_len = frame[1] & 0x7F
                            if payload_len == 126:
                                ext = client.recv(2)
                                payload_len = int.from_bytes(ext, "big")
                            elif payload_len == 127:
                                ext = client.recv(8)
                                payload_len = int.from_bytes(ext, "big")
                            # Les trames client sont masquées (RFC 6455) : on démasque
                            mask = client.recv(4)
                            payload = bytearray(client.recv(payload_len))
                            for i in range(len(payload)):
                                payload[i] ^= mask[i % 4]
                            msg = payload.decode("utf-8")
                            try:
                                commande = json.loads(msg)
                                log.info(f"Commande WebSocket reçue : {commande}")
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
        """
        Envoie un message JSON à tous les clients WebSocket connectés.
        Les clients déconnectés sont retirés de la liste.
        """
        data = json.dumps(message)
        frame = self._encode_text_frame(data)
        with self._lock:
            dead = []
            for client in self._clients:
                try:
                    client.sendall(frame)
                except Exception:
                    dead.append(client)
            for d in dead:
                self._clients.remove(d)

    @staticmethod
    def _extract_key(request: str) -> str:
        """Extrait la clé Sec-WebSocket-Key du handshake HTTP."""
        for line in request.split("\r\n"):
            if line.startswith("Sec-WebSocket-Key:"):
                return line.split(":", 1)[1].strip()
        return ""

    @staticmethod
    def _compute_accept(key: str) -> str:
        """
        Calcule la valeur Sec-WebSocket-Accept selon RFC 6455 :
        SHA1(key + magic_string) encodé en base64.
        """
        import hashlib
        import base64
        magic = key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
        sha1 = hashlib.sha1(magic.encode()).digest()
        return base64.b64encode(sha1).decode()

    @staticmethod
    def _encode_text_frame(text: str) -> bytes:
        """
        Encode un texte en trame WebSocket (RFC 6455).
        Le premier octet 0x81 = FIN + opcode texte.
        La taille est encodée sur 1, 2 ou 8 octets selon la longueur.
        """
        payload = text.encode("utf-8")
        length = len(payload)
        if length <= 125:
            header = bytes([0x81, length])
        elif length <= 65535:
            header = bytes([0x81, 126]) + length.to_bytes(2, "big")
        else:
            header = bytes([0x81, 127]) + length.to_bytes(8, "big")
        return header + payload

    def stop(self):
        self._actif = False
        with self._lock:
            for c in list(self._clients):
                try:
                    c.close()
                except Exception:
                    pass
            self._clients.clear()
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass

# ─────────────────────────────────────────────
#  COMM MANAGER
# ─────────────────────────────────────────────

class CommManager:
    """
    Point d'entrée unique pour toutes les communications réseau.
    Démarre et arrête les serveurs TCP, WebSocket et le client MQTT.
    """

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

        # Délai de reconnexion MQTT avec backoff exponentiel (1s → 2s → 4s… max 30s)
        self._reconnect_delay = 1.0
        self._max_reconnect_delay = 30.0

    # ── Callbacks MQTT ──────────────────────────────────────────────

    def _on_mqtt_connect(self, client, userdata, flags, rc, properties=None):
        """
        Appelé automatiquement par paho-mqtt quand la connexion au broker aboutit.
        rc == 0 signifie succès. On s'abonne alors au topic de commandes.
        """
        if rc == 0:
            self._mqtt_connected = True
            self._reconnect_delay = 1.0
            log.info("MQTT connecté au broker")
            client.subscribe("covaciel/commande")
            log.info("Souscrit à covaciel/commande")
        else:
            log.error(f"Connexion MQTT refusée (code {rc})")

    def _on_mqtt_message(self, client, userdata, msg):
        """
        Appelé par paho-mqtt à chaque message reçu sur covaciel/commande.
        Décode le JSON et transmet la commande au reste du programme.
        """
        try:
            payload = json.loads(msg.payload.decode())
            log.info(f"Commande MQTT reçue : {payload}")
            if self._on_commande:
                self._on_commande(payload)
        except Exception as e:
            log.error(f"Erreur traitement message MQTT : {e}")

    def _on_mqtt_disconnect(self, client, userdata, rc, properties=None):
        """Appelé quand la connexion MQTT est perdue. Le thread de reconnexion prend le relais."""
        self._mqtt_connected = False
        log.warning("MQTT déconnecté")

    # ── Démarrage ───────────────────────────────────────────────────

    def start(self):
        """
        Démarre les trois services réseau :
        - Client MQTT (publication + souscription)
        - Serveur TCP  (port 4000)
        - Serveur WebSocket (port 8765)
        """
        self._actif = True

        # Client MQTT
        if PAHO_MQTT_AVAILABLE:
            try:
                import inspect
                sig = inspect.signature(mqtt.Client.__init__)
                if "callback_api_version" in sig.parameters:
                    self._mqtt = mqtt.Client(
                        callback_api_version=mqtt.CallbackAPIVersion.VERSION1,
                        client_id=f"car_{int(time.time() % 100)}"
                    )
                else:
                    self._mqtt = mqtt.Client(client_id=f"car_{int(time.time() % 100)}")
                self._mqtt.on_connect    = self._on_mqtt_connect
                self._mqtt.on_message    = self._on_mqtt_message
                self._mqtt.on_disconnect = self._on_mqtt_disconnect
                log.info(f"Connexion MQTT vers {self._broker_host}:{self._mqtt_port}...")
                self._mqtt.connect(self._broker_host, self._mqtt_port, 60)
                # loop_start() lance un thread interne pour gérer les messages MQTT
                self._mqtt.loop_start()
            except Exception as e:
                log.error(f"Erreur initialisation MQTT (non bloquant) : {e}")
                self._mqtt = None
        else:
            log.warning("paho-mqtt non installé — MQTT désactivé")

        # Serveurs TCP et WebSocket
        self._tcp_server = _TcpServer(self._tcp_port, self._on_commande)
        self._tcp_server.start()

        self._ws_server = _WebSocketServer(self._ws_port, self._on_commande)
        self._ws_server.start()

        # Thread de reconnexion MQTT automatique
        if self._mqtt:
            self._reconnect_thread = threading.Thread(
                target=self._mqtt_reconnect_loop, daemon=True
            )
            self._reconnect_thread.start()

    def _mqtt_reconnect_loop(self):
        """
        Tente de reconnecter le client MQTT si la connexion est perdue.
        Utilise un backoff exponentiel pour ne pas surcharger le réseau.
        """
        while self._actif and self._mqtt:
            if not self._mqtt_connected:
                try:
                    log.info(f"Reconnexion MQTT dans {self._reconnect_delay:.0f}s...")
                    time.sleep(self._reconnect_delay)
                    if not self._actif:
                        break
                    self._mqtt.reconnect()
                    # Délai doublé à chaque échec (backoff exponentiel)
                    self._reconnect_delay = min(
                        self._reconnect_delay * 2, self._max_reconnect_delay
                    )
                except Exception as e:
                    log.debug(f"Échec reconnexion MQTT : {e}")
            time.sleep(1.0)

    # ── Publication ─────────────────────────────────────────────────

    def publier_etat(self, mode: str, vit: float, dir: float, etape: int = 0):
        """
        Publie l'état courant de la voiture sur MQTT (covaciel/etat)
        et le diffuse via WebSocket aux clients dashboard.
        """
        payload = {
            "timestamp":       time.time(),
            "mode":            mode,
            "vitesse_pwm":     vit,
            "direction_pwm":   dir,
            "etape_manoeuvre": etape,
            "batterie":        _lire_batterie(),
        }
        if self._mqtt and self._mqtt_connected:
            try:
                self._mqtt.publish("covaciel/etat", json.dumps(payload))
            except Exception as e:
                log.debug(f"Échec publication MQTT état : {e}")
        if self._ws_server:
            self._ws_server.broadcast({"type": "etat", "data": payload})

    def publier_lidar(self, f: float, l: float, r: float):
        """
        Publie les distances LiDAR sur MQTT (covaciel/lidar)
        et les diffuse via WebSocket.
        """
        payload = {
            "timestamp":  time.time(),
            "avant_mm":   f,
            "gauche_mm":  l,
            "droite_mm":  r,
        }
        if self._mqtt and self._mqtt_connected:
            try:
                self._mqtt.publish("covaciel/lidar", json.dumps(payload))
            except Exception as e:
                log.debug(f"Échec publication MQTT lidar : {e}")
        if self._ws_server:
            self._ws_server.broadcast({"type": "lidar", "data": payload})

    # ── Arrêt ───────────────────────────────────────────────────────

    def stop(self):
        """Arrête proprement tous les services réseau."""
        self._actif = False
        if self._tcp_server:
            self._tcp_server.stop()
        if self._ws_server:
            self._ws_server.stop()
        if self._mqtt:
            try:
                self._mqtt.loop_stop()
                self._mqtt.disconnect()
            except Exception as e:
                log.debug(f"Erreur arrêt MQTT : {e}")
        log.info("CommManager arrêté")
