---
titulo: "Detección y respuesta a incidentes"
curso: "Seguridad informática"
posicion: "Capítulo 12 de 14"
url: https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Detección y respuesta a incidentes

*El sábado 12 de diciembre de 2026, a las 02:11 de la madrugada, alguien empezó a tocar la tienda del curso. A las 02:40 había leído los hashes de las doce cuentas, entrado como administrador, exportado los pedidos y pedido las credenciales de la nube. Todo quedó escrito, línea por línea, en un archivo de texto. Este capítulo enseña a leer ese archivo como lo haría el operador de guardia: qué registrar, cómo convertir miles de líneas en una alerta que no ahogue a nadie, qué hacer en los minutos siguientes y cómo contarlo después sin buscar culpables.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html.

El material de Computación está en proceso de curado: puede tener errores.

Los capítulos anteriores se pusieron del lado del atacante. Este se pone del lado de quien **está de guardia**: la persona (o el sistema) que a las dos de la mañana recibe una alerta y tiene que decidir si es real. Parte de una suposición incómoda que el curso viene repitiendo desde el [modelo de amenazas](https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html): algún día una defensa va a fallar. La pregunta deja de ser «¿cómo evito que entren?» y pasa a ser «¿cuánto tardo en enterarme, y qué hago cuando me entero?».

El caso es el de la tienda del curso, y las horas son las de la tabla que usan todos los capítulos de este curso.

| Hora (Quito) | Qué pasa | Qué queda en el registro |
|---|---|---|
| 02:11:05 a 02:11:45 | reconocimiento: rutas que no existen (`/.env`, `/backup.zip`, `/wp-login.php`…) | 37 líneas con 404 |
| 02:14:30 a 02:19:58 | relleno de credenciales contra `/login`; entran `cliente.3001` y `cliente.3003` | 1.240 intentos: 1.238 con 401 y 2 con 303 |
| 02:23:10 | `/buscar?q='` | 500 |
| 02:24:41 | `/buscar?q=' UNION SELECT usuario, hash, 0 FROM usuarios --` | 200 |
| 02:31:02 | `POST /login` como `admin` (la clave, rota fuera de línea) | 303, y desde ahí `usuario=admin` |
| 02:31:40 | `GET /admin` | 200 |
| 02:33:15 | `GET /admin/exportar?tabla=pedidos` | 200 |
| 02:35:20 | `POST /importar-imagen` contra el servicio de metadatos | 200 |
| 02:40:00 | última petición |  |

El atacante es `192.0.2.66`.

## Qué registrar y dónde: autenticación, cambios de permisos, errores y accesos a datos

Un **registro** (*log*) es el diario de un sistema: una línea por cosa que pasó. La tienda escribe uno en `registro-tienda.log`, con el formato que fija la función `anotar()` de `tienda_lab.py`, una línea por petición:

```
2026-12-12T02:24:41-05:00 192.0.2.66 GET /buscar?q=%27%20UNION%20SELECT%20usuario%2C%20hash%2C%200%20FROM%20usuarios%20--%20 200 usuario=-
```

Son seis campos: la **fecha en ISO 8601** (el estándar internacional para escribir fechas y horas) con la zona (`-05:00`, la de Quito), la IP de origen, el método HTTP (*Hypertext Transfer Protocol*, el protocolo de la web), la ruta tal como llegó (con la codificación de URL, de ahí los `%27` y `%20`), el código de respuesta y el usuario de la sesión, o `-` si no hay. Es lo mínimo que un investigador necesita: **cuándo, quién, qué, cómo salió**. Qué conviene escribir lo resumen cuatro familias de eventos:

- **Autenticación.** Cada inicio de sesión, correcto o fallido, y cada cierre. Es donde se ven el relleno de credenciales y la fuerza bruta (el [capítulo 8](https://aaramirez.github.io/seguridad-informatica/08-autenticacion-y-sesiones.html)).
- **Control de acceso y cambios de permisos.** Los 403, los cambios de rol, la creación de cuentas. Es donde se ve la escalada de privilegios (el [capítulo 10](https://aaramirez.github.io/seguridad-informatica/10-privilegios-y-aislamiento.html)).
- **Errores.** Los 500 y los mensajes de la base de datos. La línea de las 02:23:10, un 500 a `/buscar?q='`, es la huella de alguien probando una inyección SQL: un error que no debería ver ningún cliente normal.
- **Accesos a datos sensibles.** Quién exportó, quién leyó el pedido de quién. La línea de las 02:33:15, `/admin/exportar`, es la exfiltración.

OWASP (*Open Worldwide Application Security Project*, fundación de seguridad de aplicaciones) pone este tema en su lista de riesgos de 2025 como **A09, fallas de registro y alerta** (*Security Logging and Alerting Failures*): no basta con escribir, hay que alertar. Y para que un registro sirva en una investigación:

- **Relojes sincronizados** (con NTP, *Network Time Protocol*, el protocolo que ajusta la hora de las máquinas) y **hora con zona**, o dos máquinas no se pueden poner en una misma línea de tiempo.
- **Nada de secretos**: nunca la contraseña ni la tarjeta completa. La tienda guarda en sus pedidos solo los últimos 4 dígitos, y eso mismo vale para el registro.
- **Fuera de la máquina.** Un atacante con permisos borra el registro local. Los registros importantes se envían de inmediato a otro sistema donde él no llega.
- **Con retención** suficiente. Muchas intrusiones se descubren meses después.

El registro de la tienda también tiene huecos, y conviene mirarlos con ojos de investigador. El 401 de un inicio de sesión fallido dice `usuario=-`: **no guarda con qué usuario se intentó**, de modo que ninguna regla puede agrupar por cuenta atacada. No guarda el **cuerpo** de las peticiones: del `POST /importar-imagen` de las 02:35:20 sabemos que ocurrió, no qué dirección pidió. Y no guarda el *agente de usuario*, la cadena con que el navegador (o `curl`, o un script) se presenta. Todo lo que hoy no se escribe, mañana no se puede investigar. Los registros estructurados y las alertas, vistos desde la operación, están en el [capítulo de observabilidad de DevOps](https://aaramirez.github.io/devops/09-observabilidad.html).

En un sistema operativo, lo equivalente son el **registro de seguridad de Windows** (donde el evento 4624 es «una cuenta inició sesión correctamente» y el 4625, «falló»; el campo *Logon Type* distingue 2, interactivo, de 3, por la red, y 10, por escritorio remoto) y, en Linux, `/var/log/auth.log` o el *journal* de `systemd`.

### Práctica (en la terminal): Mira qué registra tu propio computador de tus inicios de sesión

Vas a leer, solo leer, los registros de inicio de sesión de tu máquina y comparar lo que quedó escrito con lo que tú recuerdas haber hecho. Es tu equipo, así que no hay nada que pedir permiso. En Windows el registro de seguridad exige un PowerShell **como administrador** (clic derecho en el icono de PowerShell, «Ejecutar como administrador»); sin eso aparece un error de permisos y es lo esperado.

```
# Windows (PowerShell como administrador)
Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4624} -MaxEvents 10 | Select-Object TimeCreated, Id
Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4625} -MaxEvents 10 | Select-Object TimeCreated, Id

# macOS
last | head -n 20

# Linux
last -n 20
journalctl -u ssh --since "7 days ago"
```

En Fedora el servicio se llama `sshd`, y si no aceptas conexiones SSH (*Secure Shell*, acceso remoto cifrado) el `journalctl` puede salir vacío.

**Qué observar:** cada fila es un hecho con su hora: quién entró, desde dónde y cuándo. Busca tus propios inicios de sesión de hoy y decide si el registro cuenta toda la historia: en Windows, el 4625 (fallido) existe solo si la auditoría de fallos está activada, y los 4624 incluyen mucho ruido de servicios (tipo 5) y del sistema. Pregúntate qué no se ve: lo que hiciste después de entrar no aparece aquí.

## SIEM y correlación de eventos

Un servidor genera sus registros. Una organización tiene cientos: servidores web, bases de datos, bastiones SSH, cortafuegos, correo, la nube. Cada uno cuenta una parte de la historia, con su formato y su hora. Un **SIEM** (*Security Information and Event Management*, gestión de información y eventos de seguridad) es el sistema que **reúne** esos registros en un solo lugar, los **normaliza** a campos comunes, los guarda con búsqueda rápida y les aplica **reglas** que generan alertas. Algunos ejemplos del mercado son Elastic Security, Splunk, Wazuh (de código abierto) y Microsoft Sentinel; el concepto es el mismo en todos.

*Diagrama: **El camino de un registro a una alerta.** Lee los números ① a ⑤ en orden. Las cinco fuentes de la tienda (servidor web, base de datos, bastión SSH, cortafuegos y servicio de metadatos, que existe en una nube real) mandan sus eventos a un colector, que los normaliza a campos comunes y los guarda en un almacén indexado. Las reglas de correlación recorren el almacén y generan alertas que llegan al operador de guardia; el analista, además, busca y arma líneas de tiempo a mano.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html#12-diagrama-3))

La palabra clave es **correlación** (*correlation*): relacionar eventos que por separado no dicen nada. Un 401 a `/login` es lo más normal del mundo: alguien escribió mal su clave. Mil doscientos treinta y ocho 401 desde la misma IP en poco más de cinco minutos son un ataque. Un 401 seguido de un 303 desde la misma IP es alguien que acertó. Y la secuencia **401 muchas veces, luego 303, luego `GET /admin`** desde una IP que nunca había entrado es la historia entera de las 02:14 a las 02:31. Ninguna máquina vio eso sola: lo ve quien junta los eventos y mira el tiempo.

Un SIEM no arregla nada por sí mismo: lo hacen útil tres decisiones humanas, qué fuentes se conectan, qué reglas se escriben y quién responde cuando una salta.

## MITRE ATT&CK: el mapa de tácticas y técnicas

Para hablar de ataques con el mismo vocabulario existe **MITRE ATT&CK** (*Adversarial Tactics, Techniques, and Common Knowledge*), una base de conocimiento pública de cómo actúan los atacantes, construida a partir de intrusiones reales. Se organiza en dos niveles. Una **táctica** (*tactic*) es el *objetivo* del atacante en un momento (el «para qué»): reconocimiento, acceso inicial, acceso a credenciales, exfiltración. Una **técnica** (*technique*) es el *cómo* lo logra, con un identificador que empieza en `T` y, cuando afina, una **subtécnica** (`T1110.004`). Los identificadores de abajo se verificaron en attack.mitre.org con la versión de contenido 20.1 (publicada el 13 de octubre de 2026 y consultada en diciembre); ATT&CK cambia dos veces al año, así que conviene volver a mirarlos.

| Hora | Qué se ve | Táctica | Técnica |
|---|---|---|---|
| 02:11:05 | 37 rutas que no existen | Reconocimiento (*Reconnaissance*) | T1595, escaneo activo; su subtécnica T1595.003 es el escaneo con lista de palabras |
| 02:14:30 | 1.240 intentos de entrar | Acceso a credenciales (*Credential Access*) | T1110.004, relleno de credenciales |
| 02:16:46 | un 303: entra `cliente.3001` | Acceso inicial (*Initial Access*), entre otras | T1078, cuentas válidas |
| 02:23:10 y 02:24:41 | `'` y `UNION SELECT` | Acceso inicial | T1190, explotar una aplicación expuesta a Internet |
| (en la máquina del atacante) | los hashes se rompen fuera de línea | Acceso a credenciales | T1110.002, descifrado de contraseñas (no deja rastro en el registro de la tienda) |
| 02:31:02 | `admin` entra con su clave | Acceso inicial, entre otras | T1078, cuentas válidas |
| 02:33:15 | exporta los pedidos | Exfiltración (*Exfiltration*) | T1041, exfiltración por el canal de comando y control (aquí, la misma conexión web); T1567 es para cuando los datos van a un servicio web distinto |
| 02:35:20 | `POST /importar-imagen` contra los metadatos | Acceso a credenciales | T1190 (el SSRF abusa de la aplicación) y T1552.005, la API de metadatos de la instancia en la nube |

Para qué sirve más allá del vocabulario: para ponerle una etiqueta a cada regla que escribes (`attack.t1110.004`), para dibujar tu **mapa de cobertura** (cuáles técnicas de la matriz sí detectas y cuáles no) y para priorizar según lo que de verdad hacen los atacantes que te interesan. Una advertencia: ATT&CK describe, no prescribe. No es una lista para marcar casillas; que tengas una regla por técnica no significa que detectes al atacante.

## Escribir una detección: reglas Sigma y falsos positivos

Una **regla de detección** (*detection rule*) es una condición sobre los registros que, cuando se cumple, genera una alerta. Cada SIEM tiene su lenguaje de consultas, así que una regla escrita para uno no sirve en otro. **Sigma** es un formato abierto, en YAML (*YAML Ain't Markup Language*, un formato de texto para configuraciones), para escribir la regla una vez y **convertirla** al lenguaje de cada SIEM con una herramienta. Es a los registros lo que las reglas de Snort (un detector de intrusiones de red) o YARA (reglas para reconocer archivos maliciosos) son a la red o a los archivos.

La regla de la tienda dice: «más de 20 respuestas 401 a `/login` desde una misma IP en 5 minutos». En Sigma se escribe en dos partes: una regla base que reconoce **un** evento y una regla de **correlación** que cuenta. Los campos (`cs-method`, `cs-uri-stem`, `sc-status`, `c-ip`) son los nombres que la taxonomía de Sigma da a los registros de servidores web.

```
title: Inicio de sesión fallido en la tienda
name: tienda_login_fallido
status: experimental
description: Una respuesta 401 a POST /login en el registro de la tienda.
logsource:
    category: webserver
detection:
    selection:
        cs-method: POST
        cs-uri-stem: /login
        sc-status: 401
    condition: selection
level: informational
---
title: Relleno de credenciales contra la tienda
id: 5f3b1c64-8a0e-4d3a-9d52-6b8e0c1f7a21
status: experimental
description: Más de 20 respuestas 401 a /login desde una misma IP en 5 minutos.
references:
    - https://attack.mitre.org/techniques/T1110/004/
tags:
    - attack.credential-access
    - attack.t1110.004
correlation:
    type: event_count
    rules:
        - tienda_login_fallido
    group-by:
        - c-ip
    timespan: 5m
    condition:
        gt: 20
falsepositives:
    - Una oficina cuyos empleados comparten una sola IP y se equivocan a la vez
level: high
```

Probé este archivo con la biblioteca `pySigma` (versión 2.4.0) y la convertí con el motor para Splunk (3.1.0): la regla es válida y produce una búsqueda que cuenta los eventos `"sc-status"=401` por IP en bloques de 5 minutos y alerta si pasan de 20. Esa conversión usa **ventanas fijas** (`bin _time span=5m`) y no ventanas que se deslizan, de modo que una ráfaga repartida entre dos bloques podría quedar por debajo del umbral en ambos. Por eso una regla se **prueba** con datos reales.

### El momento exacto en que salta

Calculemos cuándo salta la regla con el ritmo del ataque. El relleno son **1.240 intentos en 328 segundos** (de las 02:14:30 a las 02:19:58), con un ritmo uniforme: un intento cada $328/1.239 \approx 0{,}265$ s, es decir unos 3,78 por segundo. Dos de los 1.240 entran (303), así que son 1.238 respuestas 401. La regla pide **más de 20**, o sea el 21.º, que ocurre en el intento número 21 (el índice 20, contando desde 0), a los

$$
t = 20 \cdot \frac{328}{1.239} \approx 5{,}3 \text{ s}
$$

después de las 02:14:30. En el registro, que corta al segundo, es la línea de las **02:14:35**. En otras palabras, **la regla salta cinco segundos después de empezar el ataque**, cuando todavía faltan 1.219 intentos. Si el SIEM no evalúa evento por evento sino cada minuto, la alerta llega a las 02:15:00, con unos 114 intentos hechos.

Lo que importa es lo que viene después. En el registro de laboratorio, el primer intento exitoso cae a las 02:16:46 y el segundo a las 02:18:28 (la posición de los dos aciertos dentro de la ráfaga es una decisión del laboratorio; el incidente solo dice que ocurrieron). Una alerta que bloquee la IP de forma automática, o un operador que lo haga antes de las 02:16:46, deja la cuenta `cliente.3001` sin comprometer. Pero el registro sigue hasta las 02:40:00: el ataque no se detuvo. La regla saltó y **nadie o nada actuó**, que es otra manera de decir que una alerta sin respuesta es solo una línea más.

### Práctica (en la terminal): Genera el registro del incidente y aplica la regla de «más de 20 en 5 minutos»

Vas a producir, con un programa, el registro del incidente con el mismo formato que la tienda, y a correr sobre él una regla escrita en Python. Todo es local y los datos son sintéticos: 1.294 líneas con el atacante `192.0.2.66` (una IP de documentación) y unos pocos clientes normales. Trabaja en la carpeta `seguridad`, con el entorno virtual activo (el de capítulos anteriores).

Guarda este programa como `incidente.py`:

```
from datetime import datetime, timedelta, timezone

QUITO = timezone(timedelta(hours=-5))
DIA = datetime(2026, 12, 12, tzinfo=QUITO)
RUTAS_404 = ["/.env", "/backup.zip", "/wp-login.php", "/admin.php", "/phpmyadmin/", "/.git/config", "/config.php",
             "/server-status", "/.aws/credentials", "/db.sql", "/wp-admin/", "/administrator/", "/login.php",
             "/test.php", "/info.php", "/.DS_Store", "/old/", "/backup/", "/api/v1/users", "/console",
             "/manager/html", "/actuator/env", "/.svn/entries", "/dump.sql", "/site.tar.gz", "/shell.php",
             "/cgi-bin/", "/admin/", "/phpinfo.php", "/xmlrpc.php", "/robots.txt.bak", "/.htpasswd",
             "/web.config", "/composer.json", "/package.json", "/Dockerfile", "/.env.local"]
SQLI = "/buscar?q=%27%20UNION%20SELECT%20usuario%2C%20hash%2C%200%20FROM%20usuarios%20--%20"
ATACANTE = "192.0.2.66"

def hms(h, m, s):
    return DIA + timedelta(hours=h, minutes=m, seconds=s)

def linea(t, ip, metodo, ruta, codigo, usuario="-"):
    return t, f"{t.isoformat(timespec='seconds')} {ip} {metodo} {ruta} {codigo} usuario={usuario}"

L = [linea(hms(2, 2, 10), "198.51.100.23", "GET", "/", 200),
     linea(hms(2, 5, 12), "198.51.100.23", "POST", "/login", 401),
     linea(hms(2, 5, 31), "198.51.100.23", "POST", "/login", 303, "renata.ortiz"),
     linea(hms(2, 5, 33), "198.51.100.23", "GET", "/cuenta", 200, "renata.ortiz"),
     linea(hms(2, 6, 2), "198.51.100.23", "GET", "/api/pedidos/60234", 200, "renata.ortiz"),
     linea(hms(2, 12, 40), "198.51.100.77", "GET", "/producto/SKU-00175", 200),
     linea(hms(2, 18, 9), "198.51.100.77", "GET", "/buscar?q=bloques", 200),
     linea(hms(2, 27, 55), "198.51.100.62", "GET", "/", 200),
     linea(hms(2, 29, 4), "198.51.100.62", "GET", "/producto/SKU-00040", 200),
     linea(hms(2, 38, 20), "198.51.100.77", "GET", "/producto/SKU-00104", 200)]
for k, ruta in enumerate(RUTAS_404):                      # 1. reconocimiento: 37 líneas con 404
    L.append(linea(hms(2, 11, 5 + k * 40 // 36), ATACANTE, "GET", ruta, 404))
exitos = {516: "cliente.3001", 902: "cliente.3003"}      # 2. relleno: 1.240 intentos en 328 s
for i in range(1240):
    t = hms(2, 14, 30) + timedelta(seconds=i * 328 // 1239)
    if i in exitos:
        L.append(linea(t, ATACANTE, "POST", "/login", 303, exitos[i]))
    else:
        L.append(linea(t, ATACANTE, "POST", "/login", 401))
L += [linea(hms(2, 23, 10), ATACANTE, "GET", "/buscar?q=%27", 500),
      linea(hms(2, 24, 41), ATACANTE, "GET", SQLI, 200),
      linea(hms(2, 31, 2), ATACANTE, "POST", "/login", 303, "admin"),
      linea(hms(2, 31, 40), ATACANTE, "GET", "/admin", 200, "admin"),
      linea(hms(2, 33, 15), ATACANTE, "GET", "/admin/exportar?tabla=pedidos", 200, "admin"),
      linea(hms(2, 35, 20), ATACANTE, "POST", "/importar-imagen", 200, "admin"),
      linea(hms(2, 40, 0), ATACANTE, "GET", "/cuenta", 200, "admin")]
L.sort(key=lambda x: x[0])
with open("registro-incidente.log", "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(x[1] for x in L) + "\n")
print(len(L), "líneas en registro-incidente.log")
```

Y este otro como `detectar.py`: lee un registro, mantiene por IP la lista de los 401 de los últimos M minutos y alerta cuando hay más de N.

```
import sys
from collections import defaultdict, deque
from datetime import datetime, timedelta

archivo = sys.argv[1]
umbral = int(sys.argv[2]) if len(sys.argv) > 2 else 20
ventana = timedelta(minutes=int(sys.argv[3]) if len(sys.argv) > 3 else 5)

recientes = defaultdict(deque)   # IP -> marcas de tiempo de sus 401 dentro de la ventana
alertadas = set()
for texto in open(archivo, encoding="utf-8"):
    campos = texto.split()
    if len(campos) < 6:
        continue
    marca, ip, metodo, ruta, codigo = campos[0], campos[1], campos[2], campos[3], campos[4]
    if metodo == "POST" and ruta == "/login" and codigo == "401":
        t = datetime.fromisoformat(marca)
        cola = recientes[ip]
        cola.append(t)
        while t - cola[0] > ventana:
            cola.popleft()
        if len(cola) > umbral and ip not in alertadas:
            alertadas.add(ip)
            print(f"ALERTA {marca} {ip}: {len(cola)} respuestas 401 a /login en {ventana.seconds // 60} {'minuto' if ventana.seconds == 60 else 'minutos'} (umbral: más de {umbral})")
if not alertadas:
    print("Sin alertas")
```

```
python incidente.py
python detectar.py registro-incidente.log
python detectar.py registro-incidente.log 20 1
python detectar.py registro-incidente.log 300
```

Para calcular la huella del archivo, como se haría con evidencia (se explica en la sección de forense):

```
# Windows (PowerShell)
Get-FileHash registro-incidente.log -Algorithm SHA256

# macOS
shasum -a 256 registro-incidente.log

# Linux
sha256sum registro-incidente.log
```

**Qué observar:** el primer `detectar.py` imprime una sola alerta: `2026-12-12T02:14:35-05:00 192.0.2.66: 21 respuestas 401…`, a los cinco segundos del primer intento, que coincide con el cálculo de arriba. Piensa qué pasaría si el atacante repartiera los 1.240 intentos entre 100 IP distintas: la regla por IP no lo vería, es el límite de agrupar por origen.

### Falsos positivos y el equilibrio

Una regla se equivoca de dos maneras. Un **falso positivo** (*false positive*) es una alerta sobre algo legítimo. Un **falso negativo** (*false negative*) es un ataque que no dispara nada, y es el peor error porque nadie sabe que ocurrió. Los dos cambian al mismo tiempo cuando mueves un botón, y no se pueden eliminar a la vez.

*Diagrama: **Los cuatro resultados de una regla.** Con los casos del laboratorio: el relleno de credenciales desde `192.0.2.66` es un verdadero positivo; una oficina cuyos empleados comparten una sola IP, con 14 fallos en menos de 4 minutos, es un falso positivo si el umbral está bajo; un atacante paciente que intenta una vez cada dos minutos es un falso negativo; un cliente que se equivoca una vez es un verdadero negativo.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html#12-diagrama-4))

El segundo laboratorio recrea un día de la tienda con cuatro clases de origen: el ataque principal (1.238 respuestas 401), un segundo atacante más paciente (192.0.2.99, un intento cada 2 minutos durante casi 2 horas), una oficina que comparte una IP por NAT (*Network Address Translation*, el router los presenta con una sola IP pública) (14 fallos en menos de 4 minutos) y 40 clientes que se equivocan una a tres veces. Con la semilla fija, así sale el balance:

| Umbral (más de) | Ventana | Agrupación | Alertas | Ataques detectados | Falsas alarmas |
|---|---|---|---|---|---|
| 20 | 5 min | IP | `192.0.2.66` a las 02:14:35 | 1 de 2 | 0 |
| 10 | 5 min | IP | además, la oficina a las 09:02:50 | 1 de 2 | 1 |
| 14 | 5 min | IP | solo `192.0.2.66` (la oficina llega a 14, no pasa de 14) | 1 de 2 | 0 |
| 2 | 5 min | IP | `192.0.2.66`, la oficina (09:00:34) y `192.0.2.99` (03:04:00) | 2 de 2 | 1 |
| 2 | 5 min | IP, sin contar la oficina | `192.0.2.66` y `192.0.2.99` | 2 de 2 | 0 |
| 20 | 60 min | IP | `192.0.2.66` (02:14:35) y `192.0.2.99` (03:40:00) | 2 de 2 | 0 |

Lo que enseña: bajar el umbral atrapa al atacante lento pero también a la oficina; la **ventana larga** atrapa al lento sin falsas alarmas (a 20 por hora, su intento 21 cae a las 03:40:00); y la **lista de excepciones** para la IP de la oficina quita la falsa alarma pero abre un hueco, porque un atacante que se sirviera de esa IP quedaría invisible. En la práctica no se elige una regla, se escriben varias: una rápida para los ataques ruidosos y una lenta para los pacientes. Y lo que decide es el costo de cada error en tu organización: una alerta falsa le quita tiempo a un humano, y demasiadas producen **fatiga de alertas** (*alert fatigue*), el momento en que el operador ya ignora todas, incluida la verdadera.

> **Laboratorio interactivo: Ajusta el umbral, la ventana y la agrupación de la regla y mira el balance entre ataques detectados y alertas falsas**
>
> El laboratorio aplica la regla «más de N respuestas 401 en M minutos» a un día de la tienda con el ataque principal, un ataque lento, una oficina que comparte IP y 40 clientes normales. Con los valores de partida (más de 20, 5 minutos, por IP) salta una sola alerta, a las 02:14:35, y el ataque lento pasa sin alerta. Baja el umbral a 10 y aparece la falsa alarma de la oficina; sube la ventana a 60 minutos y el atacante lento queda detectado a las 03:40:00; cambia la agrupación a «sin agrupar» y mira por qué una sola alerta global no dice a quién culpar.
>
> El día simulado tiene cuatro clases de origen: el ataque del incidente (192.0.2.66, 1.238 respuestas 401 en 328 segundos), un segundo atacante más paciente (192.0.2.99, un intento cada 2 minutos durante casi 2 horas), una oficina cuyos empleados comparten una IP por NAT (*Network Address Translation*, traducción de direcciones: el router los presenta a todos con la misma IP pública) y se equivocan juntos una mañana (198.51.100.60, 14 fallos en menos de 4 minutos) y 40 clientes que se equivocan entre una y tres veces al día. Los eventos salen de una semilla fija, así que los números son siempre los mismos. Hay un detalle del registro: la línea de un 401 dice `usuario=-`, de modo que la regla no puede agrupar por usuario.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html#12-lab-2

## El ciclo de respuesta a incidentes: preparar, detectar, contener, erradicar, recuperar y aprender

Cuando una alerta es real empieza la **respuesta a incidentes** (*incident response*): el conjunto de pasos para detener el daño, sacar al atacante y volver a operar. La referencia más usada es la guía del NIST (*National Institute of Standards and Technology*, el instituto de estándares de EE. UU.), la publicación especial **SP 800-61**, «Computer Security Incident Handling Guide». Su **revisión 2**, de agosto de 2012, describe un ciclo con cuatro fases: **preparación**; **detección y análisis**; **contención, erradicación y recuperación**; y **actividad posincidente**, y vuelve a empezar. La industria suele partirlas en seis pasos, que son los del temario y los de este capítulo: preparar, detectar, contener, erradicar, recuperar y aprender.

*Diagrama: **El ciclo de respuesta, antes y después de abril de 2025.** Arriba, el ciclo clásico de la revisión 2 (2012), en cuatro fases en círculo. En el medio, los seis pasos que usa este capítulo, que parten en tres la tercera fase. Abajo, lo que cambió en la revisión 3: las mismas actividades se organizan alrededor de las seis funciones del Marco de Ciberseguridad 2.0 del NIST, con la mejora continua como un hilo que atraviesa todo.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html#12-diagrama-1))

**Qué cambió.** El 3 de abril de 2025 el NIST publicó la **revisión 3**, con otro título, «Incident Response Recommendations and Considerations for Cybersecurity Risk Management: A CSF 2.0 Community Profile», y **retiró la revisión 2** el mismo día. La nueva guía ya no gira en torno a un círculo propio: se organiza alrededor de las seis funciones del **Marco de Ciberseguridad 2.0** (*Cybersecurity Framework*, CSF 2.0): *Govern*, *Identify*, *Protect*, *Detect*, *Respond* y *Recover*. Las tres últimas (detectar, responder, recuperar) son la respuesta; las otras tres son la gestión de riesgos que la sostiene. Este capítulo explica el ciclo clásico porque es el que pide el temario y el que siguen casi todos los manuales; en un informe, cita la revisión vigente.

Los seis pasos, aplicados a las 02:14 de la tienda:

1. **Preparar.** Lo que existe antes del incidente: los registros del apartado 1, la regla de la 4, un plan escrito, las copias de seguridad y quién tiene autoridad para apagar la tienda un sábado de madrugada. En la tienda, la regla existía y funcionó; lo que faltaba era quién debía actuar.
2. **Detectar y analizar.** La alerta de las 02:14:35 es el comienzo, no el final: hay que decidir si es real (hay muchas respuestas 401 desde una IP desconocida), ver **hasta dónde llega** (¿alguien acertó? sí: dos 303) y buscar otras señales (el 500 de las 02:23 y el `UNION SELECT` de las 02:24 aparecen después, de la misma IP).
3. **Contener.** Detener el avance sin destruir evidencia. En lo inmediato: bloquear `192.0.2.66` en el cortafuegos, cerrar las sesiones de `cliente.3001` y `cliente.3003` y deshabilitarlas. Como la sesión de la tienda vulnerable es solo el identificador en base64, no hay cómo invalidarla sin cambiar el esquema: otra razón para cerrar la falla F8. En el modo seguro de la tienda (`--segura`) ya no es así: `/salir` borra el token en el servidor y, después de salir, `/cuenta` redirige a `/login`; es el contraste que usa el [capítulo 14](https://aaramirez.github.io/seguridad-informatica/14-proyecto-auditar-la-tienda.html). En lo siguiente: poner la tienda en mantenimiento si hace falta.
4. **Erradicar.** Sacar la causa: corregir la inyección SQL (consultas parametrizadas), el SSRF (lista de destinos permitidos) y el hash MD5 sin sal; **rotar** las credenciales que el atacante pudo ver (las del rol `tienda-rol` y las doce claves, porque los hashes salieron).
5. **Recuperar.** Volver a operar con la tienda ya corregida, verificar que los ataques del curso ya no funcionan (el trabajo del [capítulo 14](https://aaramirez.github.io/seguridad-informatica/14-proyecto-auditar-la-tienda.html)), vigilar de cerca y **notificar** a quien corresponda: clientes, y en muchos países una autoridad de protección de datos (esto es de [Protección de datos](https://aaramirez.github.io/proteccion-de-datos/temario.html)).
6. **Aprender.** El informe posincidente, con su línea de tiempo y sus acciones (la última sección).

## Forense básica: preservar evidencia, línea de tiempo e indicadores de compromiso

La **forense digital** (*digital forensics*) es el arte de averiguar qué pasó a partir de lo que quedó, con una condición: que lo que encuentres sirva después, para un informe, un seguro o un juicio. Tiene tres hábitos.

**Preservar.** La **[RFC 3227](https://www.rfc-editor.org/rfc/rfc3227)** (*Request for Comments*, normas de Internet), «Guidelines for Evidence Collection and Archiving» (febrero de 2002), da el **orden de volatilidad** (*order of volatility*): se recoge primero lo que se pierde primero. De más volátil a menos: caché y memoria, procesos y red, disco y, al final, los medios de archivo. Por eso **apagar** una máquina comprometida, que parece lo prudente, destruye justo la memoria donde pudo quedar el atacante; desconectarla de la red contiene sin borrar. Y se trabaja sobre una **copia**: se calcula la huella SHA-256 (un resumen único del contenido) del original y de la copia (si coinciden, nadie lo tocó) y se anota la **cadena de custodia**: quién tomó la evidencia, cuándo, con qué herramienta y dónde se guardó.

*Diagrama: **Orden de volatilidad y procedimiento.** A la izquierda, de lo que se pierde primero a lo que dura más, según la [RFC 3227](https://www.rfc-editor.org/rfc/rfc3227). A la derecha, el procedimiento: aislar sin apagar, copiar y calcular la huella, anotar la cadena de custodia, trabajar solo sobre la copia y construir la línea de tiempo con los indicadores.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html#12-diagrama-5))

**La línea de tiempo.** Se arma uniendo las marcas de tiempo de todas las fuentes en una sola secuencia. Todo se pasa a la misma zona (`02:14:35-05:00` es `07:14:35` en UTC) y se comprueba que los relojes coincidían. Es el ejercicio del siguiente laboratorio.

*Diagrama: **El incidente en 29 minutos.** Sobre el eje del tiempo, de las 02:10 a las 02:41, cada fase con su técnica de ATT&CK: el reconocimiento (gris), el relleno de credenciales (la barra roja, 328 segundos), la inyección, la entrada como administrador, la exportación y el SSRF. La línea verde marca el instante en que salta la regla (02:14:35) y las dos líneas punteadas, los momentos en que entra cada cuenta.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html#12-diagrama-2))

> **Laboratorio interactivo: Un ataque a la tienda en sus registros: reconstruye la línea de tiempo desde el primer intento de acceso hasta la exfiltración**
>
> El laboratorio trae el registro completo del incidente (1.294 líneas con el formato de `registro-tienda.log`, de las que 1.284 son del atacante) y un histograma por cada 30 segundos. Mueve la hora o pulsa «Paso» para saltar de suceso en suceso: el reconocimiento de las 02:11, los 1.240 intentos de las 02:14:30, la alerta, los dos aciertos, la inyección, la entrada como admin, la exportación y el SSRF. Cambia el filtro (solo la IP del atacante, solo los 4xx y 5xx, solo con usuario) para ver cómo se destaca cada fase, y activa «Mostrar la regla» para ver el instante en que saltaría la regla de «más de 20 respuestas 401 en 5 minutos».
>
> El registro es de laboratorio y tiene el formato exacto de `registro-tienda.log`: fecha ISO con la zona de Quito, IP, método, ruta tal como llegó, código y usuario. Además de las peticiones del atacante (192.0.2.66) trae unas pocas de clientes normales. Mueve la hora o pulsa «Paso» para saltar de suceso en suceso. Nada se envía a ninguna parte.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html#12-lab-1

**Los indicadores de compromiso** (*indicators of compromise*, IoC) son datos concretos que delatan al atacante y que otros pueden buscar en sus propios registros. En este incidente: la IP `192.0.2.66`; la forma de la petición con `UNION%20SELECT`; la cuenta `admin` iniciada desde una IP que nunca la había usado; la secuencia de 404 sobre `/.env` y `/backup.zip`. Una IP es un indicador débil, porque el atacante la cambia cuando quiera; la secuencia de comportamiento es más difícil de cambiar.

## *Ransomware*: copias inmutables y el plan antes del ataque

El **ransomware** (de *ransom*, rescate) es software que **cifra** los datos de una organización y exige un pago para devolverlos. Hoy lo más común es un atacante humano que entra (con credenciales robadas, un servicio expuesto o un *phishing*, un mensaje falso que engaña a la víctima para que entregue su clave), explora la red durante días, se hace administrador, **roba** los datos y borra o cifra las copias de seguridad, y recién entonces cifra los servidores. Además pueden amenazar con publicar lo robado.

Es el mismo incidente de la tienda con otro final: la cadena de la tienda (inyección, hashes, `admin`) termina, en lugar de en una exportación, en un cifrado total, y **solo se recupera quien tiene copias que el atacante no pudo tocar**. La guía de CISA (la agencia de ciberseguridad de EE. UU.) para ransomware lo dice de forma directa: mantener copias de seguridad cifradas y **fuera de línea** de los datos críticos y probarlas con regularidad, porque muchas variantes buscan y luego borran o cifran las copias accesibles.

*Diagrama: **La copia que el atacante no puede borrar.** Con una cuenta de administrador robada, el atacante cifra la producción y también las copias accesibles desde la misma red. La copia inmutable, fuera de línea o con bloqueo de escritura, no se puede modificar ni borrar durante su periodo de retención, y es la que se restaura, algo que se ensayó antes del ataque.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html#12-diagrama-6))

Los elementos de un plan:

- **Copias inmutables** (*immutable backups*). Un almacenamiento «escribir una vez, leer muchas» (*WORM*, *write once, read many*). En Amazon S3 (*Simple Storage Service*, almacenamiento de objetos), **S3 Object Lock** en modo de cumplimiento (*compliance mode*) impide que una versión protegida se sobrescriba o borre mientras dure la retención, **ni siquiera el usuario raíz** de la cuenta. También sirve una copia **fuera de línea** (un disco o cinta desconectados).
- **Restauraciones ensayadas.** Una copia que nunca se restauró es una hipótesis. Se mide el **objetivo de tiempo de recuperación** (*Recovery Time Objective*, RTO: cuánto puedes estar caído) y el **objetivo de punto de recuperación** (*Recovery Point Objective*, RPO: cuánto dato puedes perder). Si la copia es de anoche, el RPO es lo que pasó hoy.
- **Segmentación y mínimo privilegio.** Que una cuenta administradora comprometida no alcance las copias ni toda la red (el [capítulo 9](https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html) y el [10](https://aaramirez.github.io/seguridad-informatica/10-privilegios-y-aislamiento.html)).
- **El plan escrito antes**: quién decide apagar, a quién se llama (el seguro, el asesor legal, el proveedor, las autoridades), cómo se comunica si el correo cayó, y qué se hace con la exigencia del rescate. Se ensaya como un simulacro de incendio.

## El informe posincidente sin culpables

El último paso del ciclo es el que más se omite: **aprender**. El **informe posincidente** (*post-incident review* o *postmortem*) cuenta qué pasó, por qué y qué se cambia. Su regla central es que sea **sin culpables** (*blameless*): se pregunta qué en el sistema permitió que una persona razonable cometiera ese error, no quién fue. Si el informe castiga, la próxima vez la gente esconde lo que sabe. Es una práctica de la cultura de operaciones que DevOps explica con sus casos: [SRE y los presupuestos de error](https://aaramirez.github.io/devops/10-sre.html) y [los cambios en producción y los incidentes](https://aaramirez.github.io/devops/11-cambios-en-produccion.html).

Un informe tiene siempre las mismas partes, y se puede llenar con los datos del capítulo:

- **Resumen en tres líneas** para quien no es técnico: entre las 02:11 y las 02:40 de un sábado, un atacante entró como administrador, leyó los 12 hashes, exportó los pedidos y pidió credenciales de la nube.
- **Impacto**: qué datos, de quién. Doce cuentas con hashes MD5 sin sal (rompibles), tres pedidos con los últimos 4 dígitos de la tarjeta, las credenciales del rol `tienda-rol` (obligatoriamente rotadas).
- **Línea de tiempo** con horas y fuentes: la tabla del inicio del capítulo.
- **Métricas**: el **tiempo de detección** (*time to detect*) y el de **contención** (*time to contain*). Para el relleno de credenciales, la regla detectó el ataque 5 segundos después de empezar, pero el **reconocimiento** de las 02:11:05 pasó sin que ninguna regla lo viera (3 minutos y 25 segundos antes de que empezara el relleno); la exportación ocurrió 18 minutos y 40 segundos después de la alerta, y el ataque siguió hasta las 02:40:00, 25 minutos y 25 segundos después de que la regla saltara.
- **Causas y factores que contribuyeron**, sin nombres: la tienda tenía F1, F4, F7 y F8 abiertas; no había bloqueo automático; la alerta no tenía un responsable; el registro no guardaba el usuario de un intento fallido.
- **Acciones**, cada una con **dueño y fecha**: cerrar las fallas, activar el bloqueo, agregar una regla lenta para el atacante paciente, mejorar el registro, ensayar el simulacro.

## La idea clave

Una defensa fallará algún día, así que hay que **asumir la brecha**: registrar lo que importa (quién, cuándo, qué, cómo salió), convertirlo en alertas que no ahogue a nadie (una regla como «más de 20 respuestas 401 en 5 minutos» salta a las 02:14:35, cinco segundos después de empezar el relleno), responder con un ciclo conocido (preparar, detectar, contener, erradicar, recuperar y aprender; en 2025 el NIST lo reorganizó alrededor de las funciones del CSF 2.0 y retiró la versión de 2012) y **ensayar la respuesta antes de necesitarla**, sobre todo con copias que el atacante no pueda borrar. Lo que no se registra no se puede investigar, y una alerta sin quien responda es solo una línea más.

## Pruébate

### Pruébate

- **¿A qué hora salta la regla de «más de 20 respuestas 401 en 5 minutos» con el ritmo del ataque, y por qué?**
  Respuesta: A las 02:14:35. Los 1.240 intentos son uniformes (328 s, unos 3,78 por segundo) y la regla pide el 21.º 401, que ocurre a unos 5,3 segundos de empezar, a las 02:14:30.
- **¿Por qué la regla de la tienda no puede agrupar por el usuario atacado?**
  Respuesta: Porque el 401 de un inicio de sesión fallido queda en el registro con `usuario=-`: no guarda con qué nombre se intentó. Es un hueco del registro, no de la regla.
- **¿Qué cambió en la guía SP 800-61 con la revisión 3 de abril de 2025?**
  Respuesta: Retiró la revisión 2 (2012) y reorganizó la respuesta alrededor de las seis funciones del CSF 2.0: gobernar, identificar y proteger son la preparación y la mejora, y detectar, responder y recuperar son la respuesta. Las lecciones aprendidas se comparten en cuanto se identifican.
- **¿Por qué apagar un servidor comprometido puede perjudicar la investigación?**
  Respuesta: Porque la memoria, los procesos y las conexiones son lo más volátil, según el orden de la [RFC 3227](https://www.rfc-editor.org/rfc/rfc3227), y se pierden al apagar. Desconectar de la red contiene sin borrarlos.
- **¿Por qué un atacante paciente evade la regla de más de 20 en 5 minutos, y qué la atraparía?**
  Respuesta: Porque su ritmo (un intento cada 2 minutos) no pasa de 3 en 5 minutos. Una regla con ventana larga (más de 20 en 60 minutos) lo atrapa, a costa de tardar más en avisar.
- **¿Qué tiene de especial una copia inmutable frente a una copia normal?**
  Respuesta: Que no se puede modificar ni borrar durante su retención, ni siquiera con una cuenta de administrador robada. Es la que el ransomware no alcanza.

## Para investigar

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué son el *MTTD* y el *MTTR* y por qué se usan para medir un equipo de respuesta?
   Pista: busca «MTTD MTTR incident response metrics».
2. ¿Qué hace un sistema de **SOAR** (*Security Orchestration, Automation and Response*) y en qué se diferencia de un SIEM?
   Pista: busca «SOAR vs SIEM».
3. ¿Qué es un *honeypot* o un *canary token* y qué tipo de alerta da?
   Pista: busca «canary tokens Thinkst».
4. ¿Qué es el protocolo de semáforo (*Traffic Light Protocol*, TLP) que se usa al compartir indicadores de compromiso?
   Pista: busca «TLP FIRST version 2».
5. ¿Qué obligaciones de notificación de una brecha existen en tu país y en qué plazo?
   Pista: busca el nombre de la autoridad de protección de datos de tu país y «notificación de brechas».

## Para saber más

### Para saber más

- [NIST SP 800-61 Rev. 3: Incident Response Recommendations and Considerations for Cybersecurity Risk Management](https://doi.org/10.6028/NIST.SP.800-61r3) · la guía vigente, abril de 2025, en inglés
- [MITRE ATT&CK, matriz Enterprise](https://attack.mitre.org/matrices/enterprise/) · tácticas y técnicas con sus identificadores, en inglés
- [Sigma: reglas de detección genéricas](https://sigmahq.io/) · el formato, la especificación y el repositorio de reglas, en inglés
- [RFC 3227: Guidelines for Evidence Collection and Archiving](https://www.rfc-editor.org/rfc/rfc3227) · el orden de volatilidad y la cadena de custodia, en inglés
- [NCSC (Reino Unido): Ransomware](https://www.ncsc.gov.uk/ransomware/home) · prevención, copias y respuesta; la guía #StopRansomware de CISA (cisa.gov) dice lo mismo, en inglés
- [OWASP Top 10:2025](https://owasp.org/Top10/2025/) · incluye A09, fallas de registro y alerta, en inglés
- [Amazon S3 Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) · cómo funciona el almacenamiento de «escribir una vez», en inglés
