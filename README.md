# Documentación de `ejercicio.py`

Esta documentación describe las funciones, variables globales y las palabras reservadas de Python que se usan en `ejercicio.py`. El objetivo del script es implementar un chat P2P donde cada equipo actúa como servidor y cliente al mismo tiempo.

**Estructura rápida**
- **Archivo:** `ejercicio.py` — implementa un nodo P2P simple.
- **Ejecutar:** `python ejercicio.py`.

**Variables globales**
- **`DEFAULT_PORT`**: entero. Puerto por defecto (12345) usado si el usuario no especifica otro.
- **`peers`**: conjunto (`set`) de sockets. Contiene las conexiones activas (entrantes y salientes).
- **`peers_lock`**: `threading.Lock()` — bloqueo para sincronizar acceso a `peers`.
- **`seen_msgs`**: conjunto (`set`) de IDs (strings). Guarda los ids de mensajes ya procesados para evitar reenvíos infinitos (bucles).
- **`seen_lock`**: `threading.Lock()` — bloqueo para sincronizar acceso a `seen_msgs`.
- **`stop_event`**: `threading.Event()` — bandera para indicar que el programa debe terminar y cerrar sockets.

**Funciones (firma, parámetros y comportamiento)**

- **`obtener_ip_local()`**
  - Parámetros: ninguno.
  - Devuelve: string con la IP local detectada (p. ej. `"192.168.1.10"`) o `'127.0.0.1'` si falla.
  - Descripción: abre un socket UDP temporal para averiguar la IP local mediante una conexión simulada a `8.8.8.8`.

- **`safe_send(conn, data_dict)`**
  - Parámetros:
    - `conn`: socket conectado (objeto socket).
    - `data_dict`: diccionario (serializable a JSON) que representa el mensaje.
  - Devuelve: `None`.
  - Descripción: convierte `data_dict` a JSON, añade un salto de línea y envía con `sendall`. Si falla, elimina la conexión de `peers` y la cierra.

- **`handle_peer(conn, addr, display_name)`**
  - Parámetros:
    - `conn`: socket conectado (objeto socket) del peer.
    - `addr`: tupla `(host, port)` del peer.
    - `display_name`: string (nombre local del usuario; solo para contexto de hilo).
  - Devuelve: `None`.
  - Comportamiento:
    - Añade `conn` a `peers` (con `peers_lock`).
    - Lee datos del socket en un buffer, espera líneas terminadas en `\n`.
    - Por cada línea intenta parsear JSON; espera un diccionario con al menos la clave `'id'`.
    - Usa `seen_msgs` para ignorar mensajes ya procesados (evita rebotes).
    - Muestra `time`, `name` y `text` en consola.
    - Reenvía (flood) el mensaje a todos los demás peers con `safe_send` (salvo la conexión origen).
    - Al desconectar o error elimina la conexión y la cierra.

- **`start_server(listen_port, display_name)`**
  - Parámetros:
    - `listen_port`: entero. Puerto en el que escuchar conexiones entrantes.
    - `display_name`: string.
  - Devuelve: el socket de escucha (`socket`) ya arrancado.
  - Comportamiento:
    - Crea un socket TCP en `0.0.0.0:listen_port`, lo pone en modo escucha y lanza un hilo `accept_loop`.
    - `accept_loop` acepta conexiones y arranca un hilo `handle_peer` por cada cliente entrante.

- **`connect_to_peer(host, port, display_name)`**
  - Parámetros:
    - `host`: string con IP o nombre.
    - `port`: entero.
    - `display_name`: string.
  - Devuelve: booleano. `True` si la conexión fue exitosa, `False` en caso contrario.
  - Comportamiento:
    - Crea socket cliente, conecta al peer y arranca `handle_peer` en un hilo para esa conexión.

- **`send_user_message(display_name, text)`**
  - Parámetros:
    - `display_name`: string con el nombre del remitente.
    - `text`: string con el texto del mensaje a enviar.
  - Devuelve: `None`.
  - Comportamiento:
    - Crea un diccionario con `'id'` (UUID string), `'name'`, `'time'`, `'text'`.
    - Añade el `id` a `seen_msgs` (para que el propio nodo no reprocese su mensaje) y lo envía a todos los `peers` usando `safe_send`.

- **`run_p2p()`**
  - Parámetros: ninguno.
  - Devuelve: `None` (termina al salir).
  - Comportamiento:
    - Pide por consola el `nombre` a utilizar y el `puerto` local.
    - Arranca `start_server` para escuchar en el puerto elegido.
    - Pregunta por peers iniciales (opcional) en formato `ip:port` separados por comas y llama a `connect_to_peer` para cada uno.
    - Bucle principal: lee líneas del usuario; si escribe `salir` sale; por cada otra línea llama a `send_user_message`.

**Formato de mensajes en la red**
- Cada mensaje enviado por red es un objeto JSON con las claves:
  - `'id'`: string UUID único por mensaje (evita bucles).
  - `'name'`: nombre del remitente (string).
  - `'time'`: hora de envío (string `HH:MM:SS`).
  - `'text'`: contenido del mensaje (string).

**Palabras reservadas / construcciones de Python usadas y su rol**

- **`import`**: importa módulos (`socket`, `threading`, `time`, `json`, `uuid`). No recibe parámetros; la palabra es seguida por el nombre del módulo. Carga el módulo en el espacio de nombres del script.

- **`def`**: define una función. Sintaxis: `def nombre(param1, param2):`. Los parámetros son variables locales; la función puede usar `return` para devolver un valor (si no se usa `return` devuelve `None`).

- **`return`**: devuelve un valor desde una función. Si se invoca sin valor devuelve `None`.

- **`try` / `except` / `finally`**: manejo de excepciones.
  - `try` contiene el bloque que puede lanzar excepciones.
  - `except Exception:` captura el error y permite ejecutar código alternativo.
  - `finally` (cuando aparece) ejecuta código siempre, haya o no excepción (útil para cerrar sockets).

- **`with`**: gestor de contexto (ej.: `with peers_lock:`). Llama internamente a `__enter__` y `__exit__`. En `ejercicio.py` se usa para adquirir y liberar `Lock` automáticamente.

- **`while`**: bucle que se repite mientras la condición sea verdadera (ej.: `while not stop_event.is_set():`). No devuelve valor.

- **`for`**: bucle de iteración sobre un iterable (ej.: `for p in list(peers):`).

- **`if` / `elif` / `else`**: condicionales. Evalúan expresiones booleanas y ejecutan bloques según el resultado.

- **`break`**: rompe el bucle más cercano (`for` o `while`) y continúa la ejecución después del bucle.

- **`continue`**: salta a la siguiente iteración del bucle.

- **`pass`**: instrucción nula; no hace nada (se usa como placeholder en bloques vacíos).

Nota sobre “valores que reciben y devuelven”: las palabras reservadas en sí no “reciben” parámetros como funciones; modifican el flujo del programa. Las funciones definidas sí reciben los parámetros listados y pueden devolver valores con `return`.

**Ejemplos de uso rápidos**

- Arrancar un nodo en el puerto por defecto:
```
python ejercicio.py
```
Luego ingresa tu `Nombre` y presiona ENTER para usar el puerto por defecto.

- Conectar manualmente a peers al inicio (ejemplo de entrada):
```
192.168.1.10:12345,192.168.1.11:12345
```

**Consideraciones y limitaciones**
- El reenvío es simple: cuando un nodo recibe un mensaje nuevo lo reenvía a todos los peers conectados. Para evitar bucles se emplea `id` único por mensaje y `seen_msgs`.
- No hay autenticación ni cifrado; no usar en redes no confiables.
- Manejo de errores básico: si una conexión falla, se elimina de `peers`.

Si quieres, puedo añadir ejemplos más detallados (trazas de ejecución), diagramas de mensajes o tests automáticos para validar el comportamiento de reenvío y tolerancia a desconexiones.

*** Fin de la documentación ***
