import socket
import threading
import time
import json
import uuid

# Configuración por defecto
DEFAULT_PORT = 12345

# Estructuras globales
peers = set()            # sockets (both incoming and outgoing)
peers_lock = threading.Lock()
seen_msgs = set()        # ids de mensajes ya vistos
seen_lock = threading.Lock()
stop_event = threading.Event()


def obtener_ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip


def safe_send(conn, data_dict):
    try:
        payload = (json.dumps(data_dict) + "\n").encode('utf-8')
        conn.sendall(payload)
    except Exception:
        with peers_lock:
            try:
                if conn in peers:
                    peers.remove(conn)
            except Exception:
                pass
        try:
            conn.close()
        except Exception:
            pass


def handle_peer(conn, addr, display_name):
    """Recibe mensajes de una conexión y los reenvía a los demás (evita loops)."""
    with peers_lock:
        peers.add(conn)

    buffer = ""
    try:
        while not stop_event.is_set():
            data = conn.recv(4096)
            if not data:
                break
            buffer += data.decode('utf-8')
            while '\n' in buffer:
                line, buffer = buffer.split('\n', 1)
                if not line.strip():
                    continue
                try:
                    msg = json.loads(line)
                except Exception:
                    continue

                msg_id = msg.get('id')
                if not msg_id:
                    continue
                with seen_lock:
                    if msg_id in seen_msgs:
                        continue
                    seen_msgs.add(msg_id)

                # Mostrar el mensaje
                when = msg.get('time', '')
                nombre = msg.get('name', 'desconocido')
                texto = msg.get('text', '')
                print(f"\n[{when}] {nombre}: {texto}\n")

                # Reenviar a los demás peers (salvo la conexión origen)
                with peers_lock:
                    for p in list(peers):
                        if p is conn:
                            continue
                        try:
                            safe_send(p, msg)
                        except Exception:
                            pass
    except Exception:
        pass
    finally:
        with peers_lock:
            try:
                if conn in peers:
                    peers.remove(conn)
            except Exception:
                pass
        try:
            conn.close()
        except Exception:
            pass


def start_server(listen_port, display_name):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('0.0.0.0', listen_port))
    s.listen(10)
    s.settimeout(1.0)

    ip_local = obtener_ip_local()
    print(f"\nServidor P2P escuchando en {ip_local}:{listen_port}")

    def accept_loop():
        while not stop_event.is_set():
            try:
                conn, addr = s.accept()
            except socket.timeout:
                continue
            except Exception:
                break

            threading.Thread(target=handle_peer, args=(conn, addr, display_name), daemon=True).start()

    t = threading.Thread(target=accept_loop, daemon=True)
    t.start()
    return s


def connect_to_peer(host, port, display_name):
    try:
        conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        conn.settimeout(5)
        conn.connect((host, port))
        conn.settimeout(None)
        threading.Thread(target=handle_peer, args=(conn, (host, port), display_name), daemon=True).start()
        return True
    except Exception:
        return False


def send_user_message(display_name, text):
    msg = {
        'id': str(uuid.uuid4()),
        'name': display_name,
        'time': time.strftime('%H:%M:%S'),
        'text': text
    }
    with seen_lock:
        seen_msgs.add(msg['id'])

    with peers_lock:
        for p in list(peers):
            safe_send(p, msg)


def run_p2p():
    print('\n=== CHAT P2P (cada equipo actúa como servidor y cliente) ===')
    nombre = input('Nombre para mostrar al enviar mensajes: ').strip()
    if not nombre:
        nombre = 'Anon'

    puerto = input(f'Puerto local para escuchar [{DEFAULT_PORT}]: ').strip()
    try:
        puerto = int(puerto) if puerto else DEFAULT_PORT
    except Exception:
        puerto = DEFAULT_PORT

    # Iniciar servidor local
    server_sock = start_server(puerto, nombre)

    # Pedir peers iniciales (opcional)
    peers_input = input('Peers iniciales (ip:port separados por comas), o ENTER para omitir: ').strip()
    if peers_input:
        for p in peers_input.split(','):
            p = p.strip()
            if not p:
                continue
            if ':' in p:
                host, port = p.split(':', 1)
                try:
                    port = int(port)
                except Exception:
                    port = DEFAULT_PORT
            else:
                host = p
                port = DEFAULT_PORT

            ok = connect_to_peer(host, port, nombre)
            if ok:
                print(f'Conectado a {host}:{port}')
            else:
                print(f'No se pudo conectar a {host}:{port}')

    print('\nEscribe mensajes y se enviarán a los peers conectados. Escribe "salir" para terminar.')
    try:
        while True:
            texto = input().strip()
            if not texto:
                continue
            if texto.lower() == 'salir':
                print('Saliendo y cerrando conexiones...')
                break
            send_user_message(nombre, texto)
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        # cerrar peers
        with peers_lock:
            for p in list(peers):
                try:
                    p.close()
                except Exception:
                    pass
            peers.clear()
        try:
            server_sock.close()
        except Exception:
            pass


if __name__ == '__main__':
    run_p2p()