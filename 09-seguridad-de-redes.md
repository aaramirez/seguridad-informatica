---
titulo: "Seguridad de redes: escuchar, suplantar y filtrar"
curso: "Seguridad informática"
posicion: "Capítulo 09 de 14"
url: https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Seguridad de redes: escuchar, suplantar y filtrar

*Hasta aquí el atacante llegaba a la tienda por la puerta de la aplicación. Ahora la mira desde el cable: cuenta qué puertos escuchan, se hace pasar por el router de una casa, inunda el enlace con respuestas que nadie pidió y se mueve de un servidor a otro porque la red interna confiaba en todos. Este capítulo recorre esos ataques sobre la red de la tienda y construye las defensas por capas que los cierran: segmentación, cortafuegos con estado, detección y túneles cifrados. Lo que ya explican Redes de computadoras (ARP, BGP, DNS), aquí se resume desde el lado del defensor.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html.

El material de Computación está en proceso de curado: puede tener errores.

## Reconocimiento: escaneo de puertos y huellas de servicios

> **Imagínalo así.** Un ladrón que quiere entrar a un edificio no empieza rompiendo una puerta: da la vuelta a la manzana y anota qué puertas existen, cuáles tienen llave y qué cartel cuelga de cada una. Después elige. El **reconocimiento** es esa vuelta a la manzana, y en una red se hace probando puertos.

Todo servicio de red escucha en un **puerto**, un número de 1 a 65.535 del protocolo de transporte ([TCP](https://aaramirez.github.io/redes-de-computadoras/08-tcp.html), *Transmission Control Protocol*, protocolo de control de transmisión; o **UDP**, *User Datagram Protocol*, protocolo de datagramas de usuario). El **escaneo de puertos** (*port scanning*) pregunta puerto por puerto si alguien contesta. La herramienta de referencia es Nmap (Gordon Lyon, 1997), que usan por igual atacantes y administradores. En el modelo de amenazas del [capítulo 2](https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html), el escaneo es la primera táctica del atacante, y en el incidente del [capítulo 12](https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html) lo vemos como las 37 peticiones a rutas que no existen.

El escaneo más común, el **escaneo SYN** (*SYN scan*), aprovecha el saludo de tres vías de TCP. El escáner manda un `SYN`, el primer mensaje de una conexión, y mira cómo responde el puerto:

- Si contesta `SYN/ACK`, alguien escucha: el puerto está **abierto**. El escáner no completa el saludo: manda un `RST` y se va, por eso se le llama «a medio abrir» (*half-open*).
- Si contesta `RST`, el equipo existe pero ningún programa escucha: **cerrado**.
- Si no contesta nada, algo (casi siempre un cortafuegos) descarta el paquete: **filtrado**.

*Diagrama: **Tres puertos, tres respuestas.** El atacante `192.0.2.66` sondea la IP pública de la tienda, `203.0.113.80`. (1) Al 443 llega un `SYN` y vuelve `SYN/ACK`: abierto, y el escáner corta con `RST`. (2) Al 25 vuelve `RST`: el equipo está, pero nadie escucha. (3) Al 5432 (la base de datos) no vuelve nada, ni siquiera después de reintentar: el cortafuegos lo descarta, y el atacante aprende que hay algo ahí y que está protegido. A la derecha, qué aprende el atacante de cada estado.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html#09-diagrama-1))

Por omisión, el comando `nmap <objetivo>` prueba los 1.000 puertos TCP más populares. Con UDP no hay saludo: un puerto cerrado devuelve un error **ICMP** (*Internet Control Message Protocol*, protocolo de mensajes de control de Internet) de «puerto inalcanzable», y el silencio significa «abierto o filtrado». El escaneo SYN necesita privilegios de administrador (envía paquetes crudos); sin ellos Nmap cae al **escaneo de conexión** (*connect scan*), que completa la conexión y deja más huella en el registro del servicio ([la documentación](https://nmap.org/book/man-port-scanning-techniques.html)).

Saber qué puerto está abierto es la mitad. La otra mitad es la **huella del servicio** (*service fingerprinting*): qué programa y qué versión contestan. Nmap lo averigua leyendo el **estandarte** (*banner*) que muchos servicios anuncian al conectarse, y comparando el comportamiento con una base de huellas conocidas (la opción `-sV` para servicios, `-O` para el sistema operativo). La versión importa porque cada versión tiene sus vulnerabilidades publicadas ([capítulo 1](https://aaramirez.github.io/seguridad-informatica/01-que-es-la-seguridad.html)): saber que un puerto responde con `Server: BaseHTTP/0.6 Python/3.12.2` (lo que contesta el servicio de metadatos de la tienda del curso en el 8081) le dice al atacante qué buscar. Esconder el estandarte no arregla nada (es seguridad por oscuridad), pero sí quita información gratis.

La lección defensiva del escaneo es la **superficie de ataque**: cada puerto abierto es código que alguien tiene que mantener al día. La primera defensa no es un producto, es una dirección. La tienda del curso escucha en `127.0.0.1`, la dirección de «solo desde esta misma máquina», y por eso ningún otro equipo de tu red la ve; un servidor que escucha en `0.0.0.0` se ofrece a todas las interfaces. Un escaneo propio y periódico, solo contra tu red, encuentra el servicio que alguien dejó encendido.

### Práctica (en la terminal): Escanea tu propio computador y compara con lo que dice el sistema

Vas a ver qué puertos escuchan en tu máquina con dos herramientas distintas: el escáner (que mira desde afuera) y el sistema operativo (que lo sabe desde adentro). Solo escaneas `localhost`, tu propio equipo. Nmap se instala desde `nmap.org` (en Windows trae Npcap), con `brew install nmap` en macOS o `sudo apt install nmap` en Debian y Ubuntu. Si quieres un puerto extra para encontrar, abre otra terminal en la carpeta `seguridad` y levanta la tienda con `python tienda_lab.py` (se detiene con Ctrl+C), que escucha en los puertos 8080 y 8081.

```
# Windows (PowerShell)
nmap localhost
Get-NetTCPConnection -State Listen | Sort-Object LocalPort | Select-Object LocalAddress, LocalPort, OwningProcess
Get-Process -Id (Get-NetTCPConnection -State Listen -LocalPort 8080).OwningProcess

# macOS
nmap localhost
sudo lsof -i -P -n -sTCP:LISTEN

# Linux
nmap localhost
ss -tlnp
```

Para ver la huella de la tienda, y solo si la dejaste corriendo (el último comando de Windows también lo necesita):

```
nmap -sV -p 8080,8081 localhost
```

**Qué observar:** la salida de Nmap es una tabla `PORT STATE SERVICE` con los puertos abiertos y una línea «Not shown» que resume los demás. Compárala con la lista del sistema: ¿hay algún puerto que no sabías que escuchaba? Mira también la dirección: `127.0.0.1` (o `::1`) significa «solo desde aquí», `0.0.0.0` o `*` significa «desde cualquier equipo que llegue». Con `-sV`, compara lo que dice Nmap con la cabecera `Server` de `curl -i http://127.0.0.1:8081/` (en la tienda, `BaseHTTP/0.6` y la versión de tu Python). No escanees otra cosa; fuera de tu máquina, el único objetivo autorizado públicamente es `scanme.nmap.org`.

## Suplantación en la red local: ARP, DHCP y el atacante en el medio

Una red local nació para que los equipos que se conocen hablen rápido, y por eso confía. El [capítulo de enlace de Redes de computadoras](https://aaramirez.github.io/redes-de-computadoras/03-enlace-y-ethernet.html) explica el protocolo **ARP** (*Address Resolution Protocol*, [RFC 826](https://www.rfc-editor.org/rfc/rfc826)), que traduce una dirección IP en una dirección **MAC** (*Media Access Control*, de control de acceso al medio, la de la tarjeta de red), y termina con una frase que este capítulo convierte en ataque: ARP no tiene ninguna autenticación, quien responda primero gana. Peor: los equipos actualizan su caché ARP con respuestas que nadie les preguntó.

Sigamos la casa del extremo A de Redes. El router es `192.168.1.1` (MAC `02:00:00:00:00:01`), el portátil de la víctima es `192.168.1.23` (`02:00:00:00:00:23`), y alguien conectó a esa red un tercer equipo, `192.168.1.66` (`02:00:00:00:00:66`). El atacante hace tres cosas:

1. Le manda a la víctima una respuesta ARP que ella no pidió: «`192.168.1.1` está en `02:00:00:00:00:66`». La víctima actualiza su caché. Desde ahora, cada trama que dirige a su puerta de enlace llega al atacante.
2. Le manda al router lo mismo al revés: «`192.168.1.23` está en `02:00:00:00:00:66`». Ahora también las respuestas pasan por él.
3. Activa el reenvío de paquetes en su propio sistema para que todo siga llegando a su destino. Si no reenvía, la víctima se queda sin Internet y el ataque se delata.

Es un **ataque del hombre en el medio** (*man-in-the-middle*, MITM): el atacante no rompe ningún cifrado ni contraseña, solo se sienta en el camino. Repite las respuestas falsas cada pocos segundos, porque la caché caduca.

*Diagrama: **Envenenamiento ARP, mensaje por mensaje.** (1) La víctima pregunta por difusión quién es `192.168.1.1` y (2) el router responde con su MAC verdadera: todo normal. (3) El atacante envía a la víctima una respuesta ARP no solicitada con la IP del router y su propia MAC, y (4) la víctima sobrescribe su caché. (5) Con una segunda respuesta falsa, el router aprende que `192.168.1.23` está en la MAC del atacante. (6) El tráfico de la víctima hacia Internet viaja ahora a la MAC `…:66`; el atacante lo lee y (7) lo reenvía al router, y lo mismo pasa a la inversa.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html#09-diagrama-2))

> **Laboratorio interactivo: Envenenamiento ARP en una red simulada: mira cómo cambia la tabla ARP de la víctima y por dónde pasan sus paquetes**
>
> Pulsa «Paso» para avanzar: la caché de la víctima empieza con la MAC verdadera del router y, tras la respuesta falsa, apunta a la del atacante. Desmarca «El atacante envenena también al router» y verás que solo captura el sentido de ida; desmarca «El atacante reenvía los paquetes» para ver la diferencia entre un ataque que se nota (la víctima pierde la conexión) y uno que no. Cambia el tráfico de HTTP a HTTPS y mira qué lee el atacante. Después elige una defensa (una entrada estática, o la inspección dinámica de ARP en el conmutador) y repite el ataque.
>
> Direcciones de la casa del extremo A de Redes de computadoras: router `192.168.1.1` (`02:00:00:00:00:01`), víctima `192.168.1.23` (`02:00:00:00:00:23`) y atacante `192.168.1.66` (`02:00:00:00:00:66`). Es una simulación: no se envía ningún paquete de verdad.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html#09-lab-1

¿Qué ve el atacante? Todo lo que viaje sin cifrar: una página **HTTP** (*Hypertext Transfer Protocol*, protocolo de transferencia de hipertexto), una consulta **DNS** (*Domain Name System*, sistema de nombres de dominio), el nombre de usuario y la clave de un formulario. Con **HTTPS** (HTTP sobre TLS, *HTTP Secure*; se explica en la sección final, «VPN y TLS como defensa») lo que ve son bytes ininteligibles, y si intentara cambiarlos el navegador avisaría de un certificado inválido. Por eso el ataque se completa con un *downgrade*: forzar al navegador a usar HTTP, como automatizó `sslstrip` (2009). Lo cierra **HSTS** (*HTTP Strict Transport Security*, [RFC 6797](https://www.rfc-editor.org/rfc/rfc6797)), una cabecera con la que el sitio le dice al navegador «a este dominio, solo por HTTPS»: protege desde la segunda visita, o desde la primera si el dominio está en la lista de precarga del navegador; en una primera visita sin precarga, `sslstrip` todavía puede funcionar.

Las defensas de capa 2 son del switch, no del servidor:

- **Inspección dinámica de ARP** (*DAI*, *dynamic ARP inspection*). El conmutador compara cada respuesta ARP con una tabla de asociaciones IP-MAC-puerto que construyó escuchando las conversaciones **DHCP** (*DHCP snooping*, ver abajo) y descarta las que no coinciden.
- **Seguridad de puerto** (*port security*): limitar cuántas MAC puede usar cada puerto y cuáles. Y **802.1X** (norma IEEE de control de acceso a la red por puerto, *port-based network access control*): que un equipo se autentique antes de que el puerto le deje pasar tráfico.
- **Aislamiento de clientes** (*client isolation*) en el Wi-Fi de invitados: que dos equipos conectados al mismo punto de acceso no puedan hablarse, solo con el router.
- Una **entrada ARP estática** para el router funciona, pero no escala.
- **Detección**: una herramienta como `arpwatch` avisa cuando una dirección IP cambia de MAC. La señal clásica del envenenamiento es dos IP distintas (`192.168.1.1` y `192.168.1.66`) respondiendo con la misma MAC.
- Y la defensa de fondo: **cifrar de extremo a extremo** para que, aunque el atacante esté en el medio, no tenga qué leer.

**DHCP** (*Dynamic Host Configuration Protocol*, [RFC 2131](https://www.rfc-editor.org/rfc/rfc2131)) tiene el mismo defecto. El equipo que llega grita por difusión «necesito una dirección» y un servidor se la da, con la puerta de enlace y el DNS (los cuatro mensajes, en la figura). Nadie autentica al servidor. Un **servidor DHCP falso** (*rogue DHCP server*) que conteste más rápido le entrega a la víctima su propio equipo como puerta de enlace y como DNS: un hombre en el medio sin necesidad de ARP. Y el **agotamiento del *pool*** (*DHCP starvation*) pide direcciones con MAC inventadas hasta vaciar el conjunto de direcciones libres, para que el servidor legítimo ya no pueda atender y solo conteste el falso. La defensa es **DHCP snooping**: el conmutador marca qué puertos son de confianza (el del servidor verdadero) y descarta las ofertas que llegan por los demás. En IPv6 existe el equivalente, los anuncios de router falsos (*router advertisement*), y su defensa se llama *RA Guard* (*Router Advertisement Guard*, protección contra anuncios de router; [RFC 6105](https://www.rfc-editor.org/rfc/rfc6105)).

*Diagrama: **El intercambio DHCP con un servidor falso.** (1) El equipo nuevo pide una dirección por difusión (`DISCOVER`). (2) El servidor falso contesta primero con un `OFFER` que se anuncia como puerta de enlace y DNS. (3) El `OFFER` legítimo llega tarde. (4) El equipo acepta la primera con un `REQUEST` y (5) el falso confirma con el `ACK`. Abajo, el agotamiento del *pool*.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html#09-diagrama-7))

## DNS: envenenamiento de caché y DNSSEC

[DNS a fondo](https://aaramirez.github.io/redes-de-computadoras/11-dns-a-fondo.html) explica el ataque completo, y aquí van solo los puntos que le importan al defensor. El DNS clásico acepta una respuesta si coincide con la pregunta (nombre, tipo y un identificador de 16 bits). Quien cuele una respuesta falsa antes que la verdadera **envenena la caché**: los clientes del resolvedor reciben la dirección del atacante hasta que venza el **TTL** (*time to live*, tiempo de vida que el dueño del nombre fija para la respuesta). En 2008 Dan Kaminsky mostró cómo hacerlo en segundos preguntando por nombres que no existen, y la corrección fue aleatorizar también el puerto de origen: eleva el costo, no lo elimina.

La defensa de fondo es **DNSSEC** ([RFC 4033](https://www.rfc-editor.org/rfc/rfc4033) a [4035](https://www.rfc-editor.org/rfc/rfc4035)), que firma las respuestas: el resolvedor las valida con una cadena de confianza que parte de la raíz, y si una firma no valida responde `SERVFAIL` en lugar de entregar la dirección falsa. Para quien opera la tienda: firmar la zona, usar resolvedores que validen y proteger la cuenta del registrador con segundo factor. Cifrar la consulta (DNS sobre TLS o HTTPS) oculta el nombre consultado a quien mira la red, pero no al resolvedor (que ve quién pregunta y qué), y no garantiza quién responde.

## Secuestro de rutas BGP y RPKI

Internet entero también confía. [BGP](https://aaramirez.github.io/redes-de-computadoras/06-bgp.html) es el protocolo (*Border Gateway Protocol*, protocolo de pasarela de frontera) con el que los operadores se cuentan qué direcciones alcanzan, y no verifica que quien anuncia un prefijo sea su dueño. Un **secuestro de prefijo** (*prefix hijack*) es un anuncio de un bloque ajeno, casi siempre más específico (un `/25` dentro de un `/24`), porque los routers prefieren el prefijo más largo; el 24 de febrero de 2008, un operador de Pakistán que quería bloquear YouTube dentro de su país lo anunció hacia afuera y dejó el servicio inaccesible para buena parte del mundo durante cerca de dos horas.

La defensa se llama **RPKI** (*Resource Public Key Infrastructure*): el dueño del bloque firma un **ROA** (*Route Origin Authorization*, autorización de origen de ruta) que dice qué sistema autónomo puede originarlo y hasta qué largo, y los routers que hacen **validación del origen de ruta** (ROV) descartan lo que no coincide. A la tienda, en Nube Ejemplo con la IP pública `203.0.113.80`, le toca poco: preguntar si el bloque de su proveedor tiene ROA, elegir un proveedor que valide y vigilar los anuncios inesperados.

## Denegación de servicio: inundaciones, amplificación y mitigación

Cuando el objetivo no es robar sino que el servicio **no funcione**, el ataque es contra la **disponibilidad**, la tercera letra de la tríada del [capítulo 1](https://aaramirez.github.io/seguridad-informatica/01-que-es-la-seguridad.html). Una **denegación de servicio** (*DoS*, *denial of service*) agota algún recurso del objetivo, y si el tráfico viene de muchos equipos a la vez es **distribuida** (*DDoS*). Hay tres familias, según el recurso que se agota:

- **Volumétrica**: llenar el enlace. Mientras el atacante gaste más ancho de banda del que tiene la víctima, nada más importa.
- **De protocolo**: agotar una tabla del servidor o del cortafuegos. La **inundación SYN** (*SYN flood*) manda miles de `SYN` con direcciones de origen falsas y no completa nunca el saludo: el servidor reserva memoria para cada conexión a medio abrir hasta que se llena la cola y rechaza a los clientes verdaderos. ([RFC 4987](https://datatracker.ietf.org/doc/html/rfc4987)).
- **De aplicación**: pocas peticiones, pero caras. Mil peticiones por segundo a `/buscar?q=a`, que recorre toda la base, hacen más daño que un millón de paquetes vacíos.

El atacante casi nunca usa sus propias máquinas: usa una **botnet**, una red de equipos ajenos infectados. La botnet Mirai, formada en 2016 por cámaras y routers con contraseñas de fábrica, inundó en octubre a Dyn, un proveedor de DNS del que dependían muchos sitios famosos.

El truco que más multiplica el daño es la **amplificación por reflexión** (*reflection and amplification*). Funciona con protocolos sobre UDP que no verifican quién pregunta. El atacante envía una consulta pequeña a un servidor público **con la dirección de origen falsificada**: la de la víctima. El servidor manda su respuesta, mucho más grande, a la víctima. El atacante gasta un byte y la víctima recibe docenas, desde servidores legítimos difíciles de bloquear. Se mide con el **factor de amplificación de ancho de banda** (BAF, *bandwidth amplification factor*): bytes que recibe la víctima por cada byte que envía el atacante.

*Diagrama: **Reflexión y amplificación.** El atacante (`192.0.2.66`) envía consultas UDP de 64 bytes a tres servidores abiertos, todas con la dirección de origen `203.0.113.80`, la de la víctima. Cada servidor contesta a esa dirección con 3.000 bytes: la víctima recibe cerca de 47 veces lo que gastó el atacante, desde direcciones legítimas que no son las suyas. A la derecha, los factores medidos de varios protocolos (DNS, *Domain Name System*; NTP, *Network Time Protocol*, protocolo de hora de red; SNMPv2, *Simple Network Management Protocol* versión 2, protocolo de gestión de red), según la alerta de la agencia estadounidense de ciberseguridad CISA (*Cybersecurity and Infrastructure Security Agency*).* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html#09-diagrama-3))

La alerta TA14-017A de CISA, basada en el trabajo de Christian Rossow, publica los factores de decenas de protocolos: DNS entre 28 y 54, NTP 556,9, SNMPv2 6,3 y **memcached** (*memory cache daemon*, un servicio de caché en memoria) entre 10.000 y 51.000. El 28 de febrero de 2018 un ataque de memcached contra GitHub alcanzó un máximo de 1,35 terabits por segundo, 126,9 millones de paquetes por segundo, según el informe del propio GitHub: el sitio estuvo caído de 17:21 a 17:26 UTC e intermitente hasta las 17:30, cuando lo desviaron a un servicio de mitigación. Con el factor máximo de 51.000, a 1,35 Tbps le habrían bastado unos 26 Mbps del atacante: por eso la amplificación cambió el juego.

> **Laboratorio interactivo: Amplificación DNS: mueve el tamaño de la consulta y de la respuesta y mira el factor de amplificación**
>
> Con los valores por defecto (una consulta de 64 bytes, una respuesta de 3.000 bytes y 100 Mbps del atacante) la víctima recibe unos 4,7 Gbps y un enlace de 1 Gbps se satura casi cinco veces. Cambia los tamaños y mira cómo se mueve el factor; carga los factores de NTP o de memcached de la tabla de CISA y mira cuánto cambia el ancho de banda que necesita el atacante. Después activa las defensas una por una: la que corta el ataque de raíz es la que impide falsificar el origen.
>
> Factor de amplificación = bytes de la respuesta ÷ bytes de la consulta. Los factores de NTP y memcached son los de la alerta TA14-017A de CISA; los tamaños que se muestran salen de multiplicarlos por una consulta de 64 bytes, y la respuesta es el total de los paquetes que genera una sola consulta. El servicio de limpieza absorbe el ataque si cabe en su capacidad; lo que excede pasa. Es un modelo: no mide ni envía tráfico de verdad.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html#09-lab-3

La **mitigación** está en capas, y ninguna capa la hace sola quien es atacado:

1. **Que no se pueda falsificar el origen.** Es el [RFC 2827](https://datatracker.ietf.org/doc/html/rfc2827) (BCP 38, del año 2000): cada red de acceso descarta los paquetes que salen con una IP de origen que no le corresponde. Sin origen falso no hay reflexión. Lo aplica el operador del atacante, no la tienda.
2. **Que no haya reflectores.** No dejar servidores UDP abiertos a todo Internet: un resolvedor DNS que solo atienda a sus clientes, memcached nunca expuesto, NTP sin `monlist`. Y **limitar la tasa de respuestas** (*response rate limiting*) en los servidores autoritativos.
3. **Absorber.** Un volumen que no cabe en tu enlace solo se detiene aguas arriba: repartir la carga con **anycast**, una red de distribución de contenido o un servicio de limpieza de tráfico (*scrubbing*). Como último recurso, un **agujero negro** (*blackholing*) pedido al operador: se sacrifica la IP atacada para salvar el resto.
4. **Endurecer el protocolo.** Contra la inundación SYN existen las **cookies SYN** (*SYN cookies*, Daniel Bernstein, 1996): el servidor no reserva nada al recibir el `SYN`, y codifica en el número de secuencia de su respuesta lo que necesita recordar; solo cuando el cliente devuelve el `ACK` correcto crea la conexión. En Linux es la opción `net.ipv4.tcp_syncookies`.
5. **Hacer barata la aplicación.** Una caché delante de `/buscar` y el [límite de tasa](https://aaramirez.github.io/backend/18-seguridad-de-apis.html) por IP y por usuario.

## Cortafuegos con estado, segmentación y DMZ

Un **cortafuegos** (*firewall*) es un guardia en una frontera de la red que decide, paquete por paquete, qué pasa. Hay tres generaciones:

- **Filtro de paquetes sin estado** (*stateless*): mira cada paquete por separado, con una lista de reglas sobre origen, destino, protocolo y puerto. No sabe si un paquete inicia una conexión o responde a otra: para que la tienda conteste hay que abrir los puertos efímeros de regreso, y esa regla permite más de lo querido.
- **Cortafuegos con estado** (*stateful firewall*): además de las reglas, guarda una **tabla de conexiones** con los cuatro datos de cada una (IP y puerto de origen y de destino) y su estado. La primera regla que deja pasar un `SYN` de un cliente a `10.0.1.10:443` crea la entrada; las respuestas se aceptan solo porque pertenecen a una conexión que ya existe (`established`), sin ninguna regla de regreso. La política de abajo usa el estado de tres maneras: descarta lo que no encaja en ninguna conexión (`ct state invalid`), acepta las respuestas de conexiones ya anotadas y exige que cada regla de entrada valga solo para conexiones **nuevas** (`ct state new`). Así, un paquete que finge ser una respuesta que nadie pidió no pertenece a ninguna entrada, no es un `SYN` hacia un puerto abierto y se descarta. En Linux lo hace `conntrack`, el seguimiento de conexiones del núcleo.
- **De aplicación** (*application firewall*, *WAF*): entiende el protocolo, por ejemplo HTTP, y puede mirar la ruta y los parámetros. Bloquea, por ejemplo, `UNION SELECT` en una dirección web. Ayuda, pero es un parche: la corrección verdadera es la consulta parametrizada del [capítulo 7](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html).

*Diagrama: **Qué hace un cortafuegos con estado con una conexión.** (1) El cliente `198.51.100.7` manda un `SYN` al puerto 443 de la tienda: la regla lo permite y el cortafuegos anota la conexión en su tabla como `NEW`. (2) El `SYN/ACK` de la tienda vuelve: ya hay una entrada y la conexión pasa a `ESTABLISHED`, sin regla de regreso. (3) El atacante `192.0.2.66` manda un paquete que finge ser una respuesta, con origen en el puerto 443, hacia un puerto efímero de la tienda: no corresponde a ninguna entrada ni a ninguna regla de conexión nueva, y se descarta. (4) Cuando termina la conexión (o vence su tiempo de inactividad) la entrada se borra.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html#09-diagrama-4))

Una regla se lee de arriba abajo y gana la primera que coincide; si ninguna coincide, manda la **política por omisión**. La regla de oro es que esa política sea **negar** (*default deny*): se enumera lo permitido y todo lo demás cae. Es el valor por defecto seguro de Saltzer y Schroeder. En Linux, con `nftables`, la política de la tienda se escribe así (sintaxis de la [referencia rápida](https://wiki.nftables.org/wiki-nftables/index.php/Quick_reference-nftables_in_10_minutes) de nftables; una vez aplicada, el tráfico se examina después de la traducción de la dirección pública `203.0.113.80` a la del servidor `10.0.1.10`; el conjunto `pasarela` guarda la dirección de la Pasarela Ejemplo, aquí `203.0.113.200`, un valor de ejemplo):

```
table inet filtro {
  set pasarela { type ipv4_addr; elements = { 203.0.113.200 } }
  chain forward {
    type filter hook forward priority 0; policy drop;
    ct state invalid drop
    ct state established,related accept
    ct state new iifname "wan" ip daddr 10.0.1.10 tcp dport { 80, 443 } accept
    ct state new iifname "dmz" ip saddr 10.0.1.10 ip daddr 10.0.2.20 tcp dport 5432 accept
    ct state new iifname "adm" ip saddr 10.0.3.5 ip daddr { 10.0.1.10, 10.0.2.20 } tcp dport 22 accept
    ct state new iifname "dmz" oifname "wan" ip saddr 10.0.1.10 ip daddr @pasarela tcp dport 443 accept
  }
}
```

La **segmentación** es dividir la red en zonas con un cortafuegos entre cada par, y la **DMZ** (*demilitarized zone*, zona desmilitarizada) es la zona intermedia donde viven los servidores que hablan con Internet. La razón es el **movimiento lateral**: quien compromete el servidor web, que está expuesto, no debería llegar de ahí a todo lo demás. Las zonas de la tienda:

*Diagrama: **La red de la tienda, por zonas.** Internet entra por el cortafuegos. En la DMZ `10.0.1.0/24` está el servidor web `10.0.1.10`, con los puertos 80 y 443 abiertos al mundo. En la red interna `10.0.2.0/24` están la base de datos `10.0.2.20:5432` y el servicio de metadatos `10.0.2.30:80`; en la de administración `10.0.3.0/24`, el bastión SSH `10.0.3.5:22`. Las flechas verdes son los únicos flujos permitidos; las rojas tachadas, los que el atacante intentaría y la política cierra.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html#09-diagrama-5))

Tres detalles que se aprenden de las pruebas de penetración:

- **El tráfico de salida también se filtra.** Casi nadie filtra lo que sale, y eso deja que una máquina comprometida llame a casa: una **shell inversa** (*reverse shell*) abre la conexión desde la víctima hacia el atacante y atraviesa cualquier cortafuegos que solo mire lo entrante. Y hay que acotar el **destino**, no solo el puerto: «el web sale por el 443 a cualquier sitio» es el hueco típico, porque una shell inversa por el 443 se confunde con tráfico web normal. La política de arriba deja salir al servidor web solo hacia la dirección de la pasarela de pagos; hacia cualquier otro destino, por el 4444 o por el 443, la shell no encuentra salida, ni la exfiltración.
- **El servicio de metadatos solo para quien lo necesita.** Es el objetivo de la falla F4 del [capítulo 7](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html): una aplicación a la que se le pide que baje una imagen termina pidiendo credenciales al servicio de metadatos. En la red de este capítulo es un equipo interno, `10.0.2.30:80`, y el cortafuegos solo deja pasar de la DMZ a la base de datos (5432): el servidor web no lo alcanza. Pero un servicio que escucha en la propia máquina (`127.0.0.1`, como el 8081 de la copia local `tienda_lab.py`) o en una dirección de enlace local (`169.254.169.254`, la de las nubes públicas) no cruza ningún cortafuegos de red. Ahí la defensa es la lista de destinos permitidos de `/importar-imagen` (el modo seguro de la tienda) y, en una nube real, IMDSv2 (*Instance Metadata Service* versión 2, servicio de metadatos de la instancia) con su token de sesión y su límite de saltos, que explica el [capítulo 7](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html).
- **El cortafuegos no cierra lo que dejaste abierto a propósito.** `/buscar` está en el puerto 443, que está permitido para todos: la inyección SQL pasa de largo sin que el cortafuegos de capa 4 se entere. Las capas se complementan; ninguna sustituye a la anterior.

> **Laboratorio interactivo: Escribe reglas de cortafuegos para la red de la tienda y lanza tráfico de prueba: cada paquete muestra qué regla lo dejó pasar o lo bloqueó**
>
> Empieza con la red plana (una regla que permite todo) y mira cuántos de los 17 paquetes de prueba reciben el veredicto correcto. Agrega, quita y reordena reglas para que solo pasen los flujos de la figura de zonas. Cada paquete indica qué regla lo decidió. Fíjate en dos paquetes trampa: la shell inversa por el puerto 443 solo la corta una regla de salida con destino acotado a la pasarela, y la respuesta falsa del atacante solo la corta el estado. Después apaga el seguimiento de conexiones y verás qué paquete deja entrar o qué respuesta bloquea un cortafuegos sin estado. Si te atascas, «Cargar la política recomendada» muestra una solución.
>
> Zonas: Internet (el cliente `198.51.100.7`, la pasarela de pagos y el atacante `192.0.2.66`), DMZ `10.0.1.0/24` (web `10.0.1.10`), red interna `10.0.2.0/24` (base `10.0.2.20`, metadatos `10.0.2.30`) y administración `10.0.3.0/24` (bastión `10.0.3.5`). Las reglas se leen de arriba abajo y gana la primera que coincide. El puerto «efímero» es cualquiera desde el 1024. Con el seguimiento de conexiones activo el laboratorio aplica `ct state invalid drop`, acepta las respuestas de conexiones permitidas y aplica tus reglas solo a conexiones nuevas. La «pasarela de pagos» es un destino en Internet, distinto del atacante.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html#09-lab-2

## Detección de intrusos: firmas y anomalías

Filtrar no basta, porque lo permitido también puede ser un ataque. Un **sistema de detección de intrusos** (*IDS*, *intrusion detection system*) mira el tráfico o los registros y avisa; si además puede cortar la conexión se llama **de prevención** (*IPS*, *intrusion prevention system*). Un sensor de red recibe una copia del tráfico a través de un puerto espejo del conmutador (*SPAN*, *Switched Port Analyzer*) o de un dispositivo de captura pasivo (*TAP*, *test access point*, punto de acceso de prueba), y no está en el camino de los paquetes: si falla, el tráfico sigue pasando; un IPS en línea, en cambio, sí está en el camino y su falla corta la red.

*Diagrama: **Dónde se pone el sensor y qué ve en cada sitio.** Un sensor delante del cortafuegos ve todo el ruido de Internet, imposible de atender a mano. Detrás del cortafuegos, en la DMZ, solo ve lo que pasó la política: menos volumen, más significado. En la red interna, cualquier alerta importa: ahí no debería haber tráfico de Internet, así que un escaneo desde el servidor web es una señal de movimiento lateral. En cada sitio el sensor recibe una copia por un puerto espejo y envía sus alertas al sistema central de eventos (**SIEM**, *security information and event management*, gestión de información y eventos de seguridad).* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html#09-diagrama-6))

Hay dos maneras de saber que algo es malo:

- **Por firmas** (*signature-based*): se escribe el patrón conocido del ataque y se busca. Es preciso, pero solo encuentra lo ya descrito. **Snort**, creado en 1998 por Martin Roesch, y **Suricata**, de la fundación OISF, trabajan así. Una regla de Suricata contra la inyección SQL de la tienda, con el tráfico ya descifrado por el balanceador:

```
alert http any any -> any any (msg:"TIENDA posible inyeccion SQL en /buscar"; flow:established,to_server; http.uri; content:"/buscar"; content:"union"; nocase; content:"select"; nocase; classtype:web-application-attack; sid:1000001; rev:1;)
```

- **Por anomalías** (*anomaly-based*): se aprende cómo es lo normal y se avisa de lo raro. Encuentra lo que nadie describió, pero produce más alertas que no son ataques. **Zeek** (de Vern Paxson, llamado Bro hasta 2018) no decide qué es un ataque: escribe un registro detallado de cada conexión, consulta DNS y petición HTTP, sobre el que se construyen reglas.

El problema de fondo de la detección es de aritmética. Imagina un detector que reconoce el 99 % de los ataques y se equivoca solo en el 1 % de las conexiones normales: parece excelente. Si solo 1 conexión de cada 100.000 es un ataque, la probabilidad de que una alerta sea un ataque de verdad es

$$
P(\text{ataque}\mid\text{alerta}) = \frac{0{,}99 \cdot 10^{-5}}{0{,}99 \cdot 10^{-5} + 0{,}01 \cdot (1 - 10^{-5})} \approx 0{,}001
$$

es decir, cerca de **una alerta cierta de cada mil**. Es la **falacia de la tasa base** (*base-rate fallacy*), que Stefan Axelsson aplicó a la detección de intrusos en 1999: cuando lo malo es raro, aun un detector muy preciso se ahoga en **falsos positivos** (*false positives*, alertas que no son ataques). Por eso el [capítulo 12](https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html) cuida cuántas alertas produce cada regla.

El tráfico cifrado limita a los IDS de red: solo ven metadatos, y por eso se suman los registros de los propios servidores.

### Práctica (en la terminal): Abre una captura de muestra de la wiki de Wireshark con un escaneo y busca lo que delata al atacante

Vas a descargar `NMap-Captures.zip` de la [wiki de Wireshark](https://wiki.wireshark.org/SampleCaptures), capturas inofensivas de escaneos de Nmap, y a usar la primera, `nmap_standard_scan` (el escaneo por omisión de 1.000 puertos, visto desde el equipo escaneado). El programa de abajo solo usa Python; para ver la captura con interfaz necesitas Wireshark. Trabaja en la carpeta `seguridad`.

```
# Windows (PowerShell)
curl.exe -L -O https://wiki.wireshark.org/uploads/__moin_import__/attachments/SampleCaptures/NMap-Captures.zip
Expand-Archive NMap-Captures.zip -DestinationPath nmap-capturas

# macOS y Linux
curl -L -O https://wiki.wireshark.org/uploads/__moin_import__/attachments/SampleCaptures/NMap-Captures.zip
unzip -q NMap-Captures.zip -d nmap-capturas
```

Guarda este programa como `contar_syn.py`. Lee el formato clásico de captura (libpcap) sin dependencias y cuenta los paquetes `SYN` sin `ACK`, que son los que abren una conexión, y a cuántos puertos distintos van.

```
import struct
import sys
from collections import Counter

datos = open(sys.argv[1], 'rb').read()
pos, total, syn, puertos = 24, 0, 0, Counter()
primero = ultimo = None
while pos + 16 <= len(datos):
    seg, mic, largo, _ = struct.unpack('<IIII', datos[pos:pos + 16])
    pos += 16
    trama = datos[pos:pos + largo]
    pos += largo
    total += 1
    primero = primero or seg + mic / 1e6
    ultimo = seg + mic / 1e6
    # Ethernet(14) + IPv4 + TCP: tipo 0x0800, protocolo 6
    if len(trama) > 34 and trama[12:14] == b'\x08\x00' and trama[23] == 6:
        ihl = (trama[14] & 15) * 4
        puerto = struct.unpack('!H', trama[14 + ihl + 2:14 + ihl + 4])[0]
        banderas = trama[14 + ihl + 13]
        if banderas == 0x02:          # solo SYN
            syn += 1
            puertos[puerto] += 1
print(f'{total} paquetes en {ultimo - primero:.0f} s; {syn} SYN a {len(puertos)} puertos distintos')
print('veces que se probó cada puerto:', dict(Counter(puertos.values())))
```

```
python contar_syn.py nmap-capturas/nmap_standard_scan
```

Para verlo en Wireshark, ábrelo y escribe el filtro `tcp.flags.syn == 1 && tcp.flags.ack == 0`, luego mira `Estadísticas > Conversaciones > TCP`.

**Qué observar:** con el archivo de la wiki, el programa debe mostrar 2.004 paquetes en unos 34 segundos y 2.000 `SYN` a 1.000 puertos distintos, cada puerto probado dos veces (4 de esos paquetes son ARP, no TCP). No hay ni un `SYN/ACK` ni un `RST` de vuelta: el equipo escaneado filtraba todo. Esa es la firma de un escaneo: un único origen, un `SYN` tras otro a puertos distintos, sin completar ninguna conexión, a un ritmo que nadie teclea. Contar `SYN` sin respuesta de un mismo origen en una ventana de tiempo es la idea del [capítulo 12](https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html).

## VPN y TLS como defensa

La red local es hostil y la de Internet también: todo lo que viaja en claro puede leerse y alterarse en el camino. La defensa de fondo no es una caja que vigile, es **cifrar y autenticar de punta a punta** para que el camino no importe. Hay dos formas:

- **TLS** (*Transport Layer Security*, versión 1.3 en el [RFC 8446](https://www.rfc-editor.org/rfc/rfc8446), de 2018) protege una conexión entre dos programas: el navegador y la tienda, o la tienda y la base de datos. Autentica al servidor con un certificado de una autoridad en la que el navegador confía, así que el hombre en el medio no puede presentarse como la tienda sin que salte una advertencia; con HSTS el navegador ni siquiera ofrece la opción de ignorarla. Su funcionamiento por dentro está en [Criptografía](https://aaramirez.github.io/criptografia/temario.html).
- Una **red privada virtual** (*VPN*, *virtual private network*) crea un túnel cifrado entre un equipo y una red y envuelve **todo** el tráfico, sin importar la aplicación. Las más usadas son **IPsec** (*Internet Protocol Security*, seguridad del protocolo de Internet), **OpenVPN** (una VPN de código abierto) y **WireGuard** (una VPN moderna y compacta; en el núcleo de Linux desde la versión 5.6, de marzo de 2020). Con ella el equipo de la tienda llega al bastión `10.0.3.5` desde su casa.

Ninguna es magia. TLS protege el canal, no al servidor al otro lado: una tienda con inyección SQL tiene un canal cifrado hacia una base que se vacía. Y quien atraviesa una VPN llega **adentro** de la red. Esa es la pregunta del [capítulo 10](https://aaramirez.github.io/seguridad-informatica/10-privilegios-y-aislamiento.html): una red interna no puede ser un lugar donde se confía a ciegas.

> **En la práctica.** En casi toda auditoría de redes aparece una regla que alguien puso «temporalmente»: `permitir cualquiera a cualquiera`, para que un servicio funcionara el viernes, y quedó para siempre. Por eso la primera revisión es de inventario: qué reglas hay, quién las pidió, para qué y desde cuándo.

## La idea clave

La red local no es de confianza: ARP, DHCP, DNS y BGP aceptan lo que les dicen, y por eso hay que defender por capas. **Segmentar** en zonas (Internet, DMZ, interna, administración) para que lo comprometido no llegue lejos; **filtrar** con política por omisión de negar y cortafuegos con estado, en las dos direcciones; **cifrar** de punta a punta con TLS y VPN para que el camino no importe; y **vigilar** con sensores y registros, sabiendo que la tasa base hace de cada alerta un recurso escaso. Cada capa cubre lo que la anterior deja pasar.

## Pruébate

### Pruébate

- **¿Qué respuesta de un puerto TCP al `SYN` de un escáner indica que está abierto, cerrado y filtrado?**
  Respuesta: Abierto: `SYN/ACK`. Cerrado: `RST`. Filtrado: ninguna respuesta (el cortafuegos descarta el paquete).
- **¿Por qué el envenenamiento ARP solo funciona dentro de la misma red local, y por qué el cifrado de extremo a extremo le quita su valor?**
  Respuesta: ARP resuelve direcciones de la red local y sus mensajes no se enrutan, así que el atacante debe estar en el mismo segmento. Con TLS, lo que el atacante ve en medio son bytes cifrados y, si intenta cambiarlos, el navegador rechaza el certificado.
- **Un servidor de resolución DNS abierto responde con 3.000 bytes a una consulta de 64 bytes. ¿Qué factor de amplificación da, y qué medida de la red del operador del atacante lo evitaría?**
  Respuesta: $3000 / 64 \approx 46{,}9$, dentro del rango 28 a 54 que publica CISA. El filtro de origen del [RFC 2827](https://www.rfc-editor.org/rfc/rfc2827) (BCP 38), que descarta los paquetes cuya dirección de origen no es del cliente que los envía e impide falsificar la IP de la víctima.
- **¿Qué ventaja tiene un cortafuegos con estado sobre uno sin estado cuando una tienda responde a clientes de Internet?**
  Respuesta: No necesita reglas de regreso: acepta las respuestas porque pertenecen a una conexión que él anotó al ver el `SYN`. Sin estado hay que abrir los puertos efímeros, y esa regla también deja salir conexiones nuevas, como una shell inversa.
- **Un detector acierta el 99 % de los ataques y falla en el 1 % del tráfico normal. ¿Por qué aun así casi todas sus alertas pueden ser falsas?**
  Respuesta: Porque el ataque es raro: con una conexión maliciosa de cada 100.000, los falsos positivos del tráfico normal superan por mucho a los aciertos, y solo cerca de una alerta de cada mil es real (la falacia de la tasa base).

## Para investigar

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es el escaneo inactivo (*idle scan*, la opción `-sI` de Nmap) y por qué permite escanear sin enviar un solo paquete desde la IP del atacante?
   Pista: busca «nmap idle scan IP ID zombie»; hay una captura de muestra en el mismo archivo de la wiki de Wireshark.
2. ¿Qué es la inundación de capa de aplicación llamada *Slowloris* y por qué una cola de conexiones basta para tumbar un servidor sin gran ancho de banda?
   Pista: busca «Slowloris HTTP slow headers attack».
3. ¿Qué diferencia hay entre una VPN de acceso remoto y una VPN de sitio a sitio, y qué es el *split tunneling*?
   Pista: busca «split tunneling VPN riesgos».

## Para saber más

### Para saber más

- [Nmap Network Scanning, la guía oficial](https://nmap.org/book/man-port-scanning-techniques.html) · las técnicas de escaneo y los estados de un puerto, en inglés
- [CISA TA14-017A: UDP-Based Amplification Attacks](https://www.cisa.gov/news-events/alerts/2014/01/17/udp-based-amplification-attacks) · la tabla de factores de amplificación, en inglés
- [GitHub: informe del incidente de DDoS del 28 de febrero de 2018](https://github.blog/news-insights/company-news/ddos-incident-report/) · el ataque de memcached de 1,35 Tbps, contado por quien lo recibió, en inglés
- [RFC 2827: filtrado de ingreso de red](https://datatracker.ietf.org/doc/html/rfc2827) · la defensa contra el origen falsificado, en inglés
- [Capturas de muestra de la wiki de Wireshark](https://wiki.wireshark.org/SampleCaptures) · decenas de archivos para practicar, entre ellos varios escaneos de Nmap, en inglés
