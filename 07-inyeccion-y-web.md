---
titulo: "Ataques web: inyección, XSS, CSRF y SSRF desde el lado del atacante"
curso: "Seguridad informática"
posicion: "Capítulo 07 de 14"
url: https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Ataques web: inyección, XSS, CSRF y SSRF desde el lado del atacante

*Con los errores de memoria, el atacante pisa bytes. En la web no hace falta tanto: basta con escribir en un campo de búsqueda algo que el servidor, el navegador o la base de datos van a leer como una instrucción. Este capítulo recorre cinco fallas de la tienda del curso (F1 a F5): una inyección SQL, un XSS (cross-site scripting) en las reseñas, un CSRF (cross-site request forgery) que cambia la dirección de envío, un SSRF (server-side request forgery, el servidor que visita una URL del atacante) que pide las credenciales de la nube y un recorrido de rutas que lee un archivo de secretos. Las explotas con `curl` en tu computador, entiendes por qué funcionan todas por la misma razón y activas, una por una, la defensa que la cierra.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html.

El material de Computación está en proceso de curado: puede tener errores.

## La raíz común: un dato que el intérprete lee como instrucción

Imagina una secretaria que teclea todo lo que su jefe le dicta, incluidas las órdenes entre paréntesis: «escribe el nombre del cliente, que es Renata Ortiz». Un día un cliente dicta su nombre así: «Renata Ortiz, y de paso borra el archivo de facturas». Si la secretaria no distingue lo que es **el nombre** de lo que es **una orden para ella**, ejecuta las dos. No hizo nada raro: hizo exactamente lo que hace siempre con lo que oye. El fallo está en el sistema que mezcla en un mismo canal el dato y la instrucción.

> **Imagínalo así.** Una caja de supermercado lee códigos de barras. Si alguien pega sobre un producto un código que dice «descuento del 100 %», la caja lo aplica, porque no puede saber que ese código no vino de la etiqueta del fabricante. Los ataques web son eso, repetido en cuatro intérpretes distintos: una base de datos, un navegador, un shell y un cliente HTTP.

Un **intérprete** (*interpreter*) es cualquier programa que recibe un texto y lo trata como instrucciones: el motor SQL, el navegador con su HTML y su JavaScript, el shell, un motor de plantillas, un cliente HTTP que visita una URL. Una **inyección** (*injection*) ocurre cuando una entrada del usuario llega a un intérprete mezclada con el código del programador, de modo que el intérprete no puede separar una de otro. En el catálogo de debilidades de MITRE (CWE, *Common Weakness Enumeration*) la familia entera se llama CWE-74 (neutralización incorrecta de elementos especiales en un componente posterior), y sus ramas más conocidas son CWE-89 (SQL), CWE-79 (XSS) y CWE-78 (comandos del sistema).

*Diagrama: **Un dato que el intérprete lee como instrucción.** Cuatro filas, una por intérprete: lo que escribe el atacante (naranja), el intérprete que lo recibe, lo que este lee como instrucción y la defensa que lo cierra (verde). En las cuatro el patrón es el mismo: el texto del usuario y el del programador viajan juntos y llegan a quien no puede distinguirlos. Las cuatro primeras fallas del capítulo (F1, F2, F4 y F5) son estas filas sobre la tienda del curso.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html#07-diagrama-1))

El **OWASP Top 10**, el listado de riesgos de aplicaciones web de la fundación OWASP, lo refleja. En su edición 2025 la categoría A05 se llama Injection y reúne a la inyección SQL y al XSS (esta última, con más de 30.000 CVE (*Common Vulnerabilities and Exposures*, identificadores públicos de vulnerabilidades), es la que más registros aporta), mientras que el SSRF y el CSRF quedaron dentro de A01, el control de acceso roto.

La defensa tiene también una sola idea, y es lo que cierra el capítulo: **separar los datos del código antes de que lleguen al intérprete** (consultas parametrizadas, codificación según el contexto, listas de lo permitido). Todo lo que sigue es esa idea aplicada a un intérprete distinto.

Una advertencia de método, igual que en todo el curso. Estas fallas se explotan solo sobre la tienda del curso, sobre aplicaciones hechas para ello (OWASP Juice Shop, DVWA, *Damn Vulnerable Web Application*) y sobre los retos públicos de PortSwigger. Aquí se explican a nivel de clase de falla y de defensa, sobre una tienda que corre únicamente en tu computador.

## Inyección SQL: clásica, ciega y por tiempo

La falla F1 vive en el buscador de la tienda, `/buscar?q=`. El código de `tienda_lab.py` en modo vulnerable arma la consulta pegando el texto del usuario:

```
consultar(f"SELECT sku, nombre, precio FROM productos WHERE nombre LIKE '%{texto}%'")
```

Con `Reloj` la consulta queda `... WHERE nombre LIKE '%Reloj%'` y devuelve tres relojes. Con una comilla sola queda `... LIKE '%'%'`: la primera comilla cierra la cadena que la tienda abrió, el `%` suelta es un operador, y la última comilla queda abierta. SQLite se queja y la tienda, que en modo vulnerable muestra el mensaje entero, contesta con un error 500 que dice `unrecognized token: "'"`. Eso confirma al atacante que su entrada llega a la consulta y qué motor hay detrás.

La **inyección SQL clásica** (*in-band SQL injection*, el atacante ve el resultado en la misma respuesta) sigue una receta de tres pasos. Primero, averiguar cuántas columnas tiene la consulta, porque `UNION` exige que las dos partes tengan las mismas: con `' ORDER BY 4 --` la base protesta («out of range … between 1 and 3») y con `ORDER BY 3`, no; son tres. Segundo, unir a la consulta original una propia. Tercero, comentar el resto con `--` para que la comilla que pone la tienda al final no estorbe. La entrada que sale en la bitácora del incidente del capítulo 12 es esta:

```
' UNION SELECT usuario, hash, 0 FROM usuarios --
```

La consulta que recibe la base es `SELECT sku, nombre, precio FROM productos WHERE nombre LIKE '%' UNION SELECT usuario, hash, 0 FROM usuarios --%'`. Devuelve los diez productos (el patrón `%` los coincide todos) y, mezcladas, las doce filas de usuarios: `admin | 0192023a7bbd73250516f069df18b500`, `cliente.3001 | e10adc3949ba59abbe56e057f20f883e`, y así hasta doce. Son los hashes MD5 de F7: el capítulo 8 los rompe. Fíjate en el detalle que decide si el ataque sirve: sin `--` al final, la comilla de cierre rompe la consulta; una tautología como `zzz' OR '1'='1` termina en `'1'='1%'`, que es falsa, y devuelve cero filas. Los ataques se afinan mirando exactamente cómo queda la consulta armada, y eso es lo que muestra el laboratorio.

*Diagrama: **F1 de punta a punta.** (1) El atacante envía `q` con el `UNION`. (2) La tienda pega la entrada dentro de la consulta. (3) La base ejecuta las dos partes y devuelve productos y usuarios. (4) La tienda los dibuja en la tabla de resultados. Abajo, la corrección: la consulta parametrizada manda primero la consulta con un hueco y después el dato, por otro camino.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html#07-diagrama-2))

> **Laboratorio interactivo: Inyección SQL en el buscador de la tienda: escribe la entrada y mira la consulta armada, su lectura y las filas que devuelve; después cámbiala por una consulta parametrizada**
>
> Elige un ataque del menú (o escribe el tuyo). En la consulta armada, lo que escribiste va en naranja; debajo se ve cómo lo lee el analizador, ficha por ficha, y qué fichas son tuyas. Con «Los 12 hashes» salen doce filas ajenas; con la comilla sola hay un error 500; con la tautología sin comentario no cambia nada. Pulsa «Consulta parametrizada» y repite cada ataque: ya ninguno hace nada, porque la entrada llegó como un valor y no como parte de la consulta.
>
> Simulación en la página: no hay servidor ni base real, pero imita lo que responde `tienda_lab.py` (tres columnas, SQLite). Lo que escribes nunca se ejecuta: se dibuja como texto. Los casos de ejemplo son los de la práctica con `curl`.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html#07-lab-1

Cuando la página no muestra ni filas ajenas ni errores, la inyección no desaparece: se vuelve **ciega** (*blind*). El atacante hace preguntas de sí o no y mira si la respuesta cambia. Con `Reloj%' AND (SELECT substr(hash,1,1) FROM usuarios WHERE usuario='admin')='0' --` la tabla muestra tres relojes (el primer carácter del hash de `admin` es `0`); con `='9'` no muestra ninguno. Repitiendo posición por posición, 32 caracteres con hasta 16 opciones cada uno, el atacante reconstruye el hash sin que la página muestre nunca la tabla `usuarios`. Es lento y lo hace `sqlmap`, prueba de que esconder los mensajes de error no es una defensa. La variante **por tiempo** (*time-based*) hace la pregunta con una consulta que tarda más si la respuesta es sí, y mide la demora; SQLite no trae una función de espera, pero PostgreSQL tiene `pg_sleep` y MySQL tiene `SLEEP`, y por eso este tipo se estudia en los retos de PortSwigger y no en esta tienda.

La defensa que cierra la clase entera es la **consulta parametrizada** (*parameterized query* o *prepared statement*): la base recibe primero la consulta con un hueco (`?`) y después el valor, por un camino separado. Lo que hace `tienda_lab.py --segura`:

```
consultar("SELECT sku, nombre, precio FROM productos WHERE nombre LIKE ?", (f"%{texto}%",))
```

No se trata de «escapar bien las comillas»: se trata de que nunca exista una consulta armada con texto. Las defensas complementarias valen, pero no sustituyen: una cuenta de base con el mínimo privilegio (que la tienda no pueda leer `usuarios` desde el buscador), mensajes de error genéricos y un filtrado de formato donde el dato tiene forma conocida. La lista completa está en la [hoja de la OWASP sobre prevención](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html). Para escribir SQL desde cero, el [curso de Bases de datos](https://aaramirez.github.io/bases-de-datos/03-consultas-sql.html) lo explica.

## Inyección de comandos y de plantillas en el servidor

La misma raíz, en otros dos intérpretes del lado del servidor. Imagina que la tienda quisiera comprimir una factura antes de enviarla:

```
subprocess.run(f"tar -czf envio.tgz {nombre}", shell=True)
```

Con `shell=True` el texto completo lo lee un shell, y para el shell un `;`, un `|` o un `$(…)` dentro de `nombre` empiezan otro comando. Es la **inyección de comandos** (*OS command injection*, CWE-78): el dato `factura-59521.txt; cat /etc/passwd` se vuelve dos comandos. La corrección es la misma idea de la consulta parametrizada: **no hay shell, hay una lista de argumentos**.

```
subprocess.run(["tar", "-czf", "envio.tgz", nombre], shell=False)
```

Ahora `nombre` es un argumento entero, con punto y coma incluido. Si aun así `nombre` empieza por `-`, `tar` lo leerá como una opción: por eso se valida la forma del dato (aquí, `factura-NNNNN.txt`) y se antepone `--` para terminar las opciones. La tienda del curso no tiene esta falla; el patrón se estudia en los [retos de comandos de PortSwigger](https://portswigger.net/web-security/os-command-injection/lab-simple).

La **inyección de plantillas del lado del servidor** (*server-side template injection*, SSTI, CWE-1336) ocurre cuando el programador no pasa la entrada como una variable de la plantilla sino que la concatena dentro de su texto: `render_template_string("Hola " + nombre)` en Flask. El motor (Jinja2, en ese caso) lee `{{ 7*7 }}` como una expresión y responde `49`; esa respuesta es la sonda con la que se detecta la falla, y desde la expresión se llega a los objetos del lenguaje y, en los motores sin protección, a ejecutar código. James Kettle, de PortSwigger, la popularizó con su [investigación de 2015](https://portswigger.net/research/server-side-template-injection). La defensa: la entrada va como **dato** al renderizar (`render_template("saludo.html", nombre=nombre)`), nunca dentro del texto de la plantilla.

## XSS almacenado, reflejado y en el DOM, y lo que un atacante hace con él

El **XSS** (*cross-site scripting*, CWE-79) es la inyección donde el intérprete es **el navegador de otra persona**. El atacante consigue que la tienda entregue, dentro de una página, texto que el navegador lee como HTML o JavaScript, y ese código corre con el **origen** de la tienda: puede hacer lo que el usuario puede hacer en ella. Hay tres tipos, según de dónde viene el texto.

**Almacenado** (*stored*): el texto se guarda en la base y lo reciben todos los que abran la página. Es la F2 de la tienda: las reseñas de `/producto/SKU-00088` se imprimen sin codificar (`<li><b>…</b>: {texto}</li>`), de modo que una reseña con una etiqueta `<script>` llega entera al navegador de cada cliente que mire el parlante. **Reflejado** (*reflected*): el texto viaja en la petición y vuelve en la respuesta, sin guardarse; el atacante necesita que la víctima abra un enlace que lo lleve. En la tienda, `/buscar` imprime `Resultados para: {q}` sin codificar, y con `q=<script>…</script>` el navegador lo lee como código. **En el DOM** (*Document Object Model*, el árbol de elementos de la página): la falla no está en el servidor sino en el JavaScript de la página, que toma algo de la URL (`location.hash`) y lo escribe con `innerHTML`. La tienda del curso no tiene un caso, pero Juice Shop tiene el suyo (su reto «DOM XSS», de una estrella).

¿Qué consigue el atacante? La lista es más larga de lo que parece: **leer la cookie** de sesión si no tiene `HttpOnly` (F2 la deja sin esa marca, como se ve en el `Set-Cookie: sesion=MTA0Mg==; Path=/`), **actuar como la víctima** desde su propia página (cambiar su dirección, publicar reseñas, comprar), **robar lo que ella escribe** con un formulario falso incrustado, o **propagarse**. En octubre de 2005 un gusano de XSS almacenado, el de Samy Kamkar, añadió a Samy como amigo y copió su propio código en el perfil de cada visitante: según el propio autor, superó el millón de perfiles en menos de 20 horas y MySpace tuvo que desconectar el sitio para limpiarlo.

*Diagrama: **F2 de punta a punta.** (1) El atacante publica una reseña con una etiqueta `script`. (2) La tienda la guarda tal cual. (3) Renata abre el producto. (4) La tienda arma la página con la reseña sin codificar. (5) El navegador la lee como código y la ejecuta con el origen de la tienda. (6) El código lee `document.cookie` y la envía al atacante. Abajo, tres defensas independientes: `HttpOnly`, una política de seguridad de contenido y la codificación de la salida.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html#07-diagrama-3))

Tres defensas, y conviene entender por qué se necesitan las tres. La **codificación de la salida según el contexto** (*output encoding*) es la corrección de raíz: antes de escribir un texto del usuario dentro de HTML se cambia `<` por `&lt;`, `>` por `&gt;` y las comillas por sus entidades, y el navegador lo dibuja como texto. «Según el contexto» importa: dentro de un atributo, dentro de un bloque de JavaScript o dentro de una URL las reglas son distintas, y por eso se usan las bibliotecas de las plantillas (que codifican por omisión) en vez de escribirlas a mano. `tienda_lab.py --segura` usa `html.escape` en cada salida. La **cookie con `HttpOnly`** impide que el JavaScript la lea: el script del atacante puede correr, pero `document.cookie` no la incluye. No impide que actúe como la víctima desde la página: es una defensa parcial. Y la **política de seguridad de contenido** (*Content Security Policy*, CSP) es una cabecera con la que el servidor le dice al navegador de dónde puede cargar y ejecutar código. Con `Content-Security-Policy: default-src 'self'; script-src 'none'`, que es la que manda el modo seguro, el navegador **no ejecuta ningún script** de la página aunque se haya colado una etiqueta. Es una red de seguridad, no una corrección. Su documentación está en [MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP).

> **Laboratorio interactivo: XSS en las reseñas de la tienda: mira el DOM, la cookie que se lleva el atacante y cómo la detiene una política de seguridad de contenido**
>
> Con la reseña de ataque por defecto, el DOM tiene un elemento `script` en naranja y el panel 3 muestra la petición que saldría hacia el atacante con `sesion=MTA0Mg==`. Activa una defensa a la vez: «Codificar la salida» convierte la etiqueta en texto y el DOM ya no tiene el elemento; «Cookie con HttpOnly» deja el script corriendo pero con `document.cookie` vacío; «CSP» tacha el script y lo impide. Prueba la reseña que no lee la cookie: HttpOnly no la detiene. Nada de lo que escribes se ejecuta: la página dibuja un árbol a partir de tu texto.
>
> Nada de lo que escribes se ejecuta ni se inserta como HTML: la página solo lo analiza con un lector propio y dibuja el árbol y los resultados con texto. La cookie de Renata es `sesion=MTA0Mg==` (el id 1042 en base64) y el destino `recolector.example` es un dominio inventado.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html#07-lab-3

## CSRF y *clickjacking*

El **CSRF** (*cross-site request forgery*, falsificación de petición entre sitios, CWE-352) no inyecta nada en la tienda: aprovecha que el navegador **adjunta solo las cookies** a toda petición dirigida a un sitio, venga de donde venga. En la F3, la tienda cambia la dirección de envío con un GET sin ningún token: `/cuenta/direccion?nueva=…`. Si Renata tiene la sesión abierta y visita una página del atacante que, sin que ella lo note, hace que su navegador pida esa URL (con una imagen, por ejemplo), la petición viaja con su cookie, la tienda no puede distinguirla de una legítima y el próximo pedido llega a la dirección del atacante.

*Diagrama: **F3 de punta a punta.** (1) Renata abre un enlace del atacante. (2) La página le pide a su navegador una URL de la tienda. (3) El navegador la envía con la cookie de sesión de Renata. (4) La tienda ejecuta el cambio. Abajo, las tres defensas: el token CSRF, `SameSite` y no cambiar el estado con un GET.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html#07-diagrama-4))

Las defensas: un **token CSRF** (*anti-CSRF token*), un valor secreto ligado a la sesión que el formulario real incluye y que una página ajena no puede conocer (la tienda segura lo calcula a partir de la cookie, lo pone en un campo oculto y responde 403 si falta); mover los cambios a un **POST**, de modo que una imagen no pueda dispararlos (en el modo seguro, `GET /cuenta/direccion` da 404); y la marca **`SameSite`** de la cookie (`Strict` no la adjunta si la petición viene de otro sitio; `Lax` la adjunta solo en navegaciones de nivel superior con GET). Desde febrero de 2020, Chrome trata las cookies sin `SameSite` como `Lax`, con una excepción para el POST inmediato tras iniciar sesión mientras se adaptaba la web; eso reduce muchísimo el CSRF clásico, pero no es una garantía que se deba dejar en manos del navegador del usuario. La [hoja de la OWASP sobre CSRF](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) recomienda combinar el token con `SameSite`.

El **clickjacking** (*UI redressing*) es el primo visual: el atacante carga la tienda en un `iframe` transparente encima de un botón señuelo («Gana un premio») y la víctima, creyendo pulsar el señuelo, pulsa «Confirmar compra» de la tienda. No roba nada: engaña el clic. La defensa es que la tienda le prohíba al navegador dejarse enmarcar: `X-Frame-Options: DENY` (que el modo seguro envía) o, hoy, la directiva `frame-ancestors` de la CSP, que es la que la especificación prefiere.

## SSRF: el servidor que pide lo que el atacante quiere, hasta los metadatos de la nube

La **SSRF** (*server-side request forgery*, CWE-918) pasa cuando el servidor visita una URL que le dio el atacante. La razón por la que importa es la **posición**: el servidor está dentro de la red interna, donde el atacante no está, y puede ver servicios que nunca se publicaron. En la F4, la función «importar imagen desde una URL» (`POST /importar-imagen`, campo `url`) hace `urllib.request.urlopen(url)` sin mirar el destino y muestra la respuesta. Si la URL es `http://127.0.0.1:8081/latest/meta-data/iam/security-credentials/tienda-rol`, el servidor se la pide a su propio servicio de metadatos y devuelve las credenciales (aquí, falsas): `AccessKeyId: AKIAEJEMPLO0000FALSO`.

Ese servicio imita al de las nubes públicas, que atiende en una dirección especial, `169.254.169.254`, visible solo desde la máquina virtual, y le entrega a esta las credenciales temporales de su **rol**. Es el diseño correcto para no guardar claves en el disco, y también es el motivo por el que una SSRF en una nube es tan grave: el atacante obtiene los permisos del servidor.

*Diagrama: **F4 de punta a punta, paso a paso.** Participantes: el atacante (con una cuenta de la tienda), la tienda y el servicio interno de metadatos. (1) El atacante envía una URL interna a `/importar-imagen`. (2) La tienda, que está dentro de la red, la pide con su propio cliente HTTP. (3) El servicio interno responde: confía en la tienda y no sabe quién la mandó. (4) La tienda devuelve esa respuesta al atacante, y las credenciales cruzan la frontera de confianza hacia afuera. La lista de lo permitido del modo seguro corta el paso 2.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html#07-diagrama-7))

> **Un caso real.** En julio de 2019 Capital One reveló que alguien había accedido a datos de unos 100 millones de personas en EE. UU. y 6 millones en Canadá. Según la acusación federal, la intrusa aprovechó un cortafuegos de aplicación web mal configurado en un servidor de una nube y obtuvo las credenciales de su rol; y según análisis públicos posteriores, el vector fue un SSRF. En noviembre de 2019, AWS (*Amazon Web Services*) lanzó la versión 2 de su servicio de metadatos (IMDSv2, *Instance Metadata Service*), que exige una sesión iniciada con un `PUT` y un token, precisamente para frenar la SSRF, los proxies abiertos y los cortafuegos de aplicación mal configurados. [Anuncio de AWS](https://aws.amazon.com/blogs/security/defense-in-depth-open-firewalls-reverse-proxies-ssrf-vulnerabilities-ec2-instance-metadata-service/) · [Comunicado del Departamento de Justicia](https://www.justice.gov/usao-wdwa/pr/former-seattle-tech-worker-indicted-federal-charges-wire-fraud-and-computer-data-theft)

*Diagrama: **F4 y F5 de un vistazo.** Arriba, la SSRF: el atacante, con una cuenta, manda una URL a `/importar-imagen`; la tienda, dentro de su red, la pide al servicio interno de metadatos y devuelve las credenciales falsas. La línea punteada es la frontera de confianza entre Internet y la red interna. Abajo, el recorrido de rutas de la siguiente sección, en el modo vulnerable (izquierda) y en el seguro (derecha), que además pide sesión y que la factura sea de tu pedido.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html#07-diagrama-5))

La defensa debe estar en el **servidor**, no en el aspecto de la URL. Las que fallan: la **lista negra por texto** («no se aceptan URL con `127.0.0.1` o `localhost`»), porque la misma máquina se escribe de muchas formas (`127.1`, `2130706433`, un dominio que resuelve a `127.0.0.1`, `[::1]`, un `@` que cambia qué parte es el dominio) y porque muchos clientes las normalizan (cuáles funcionan depende del sistema: `curl` y los navegadores aceptan casi todas; la biblioteca `urllib` de Python que usa la tienda las rechazó en Windows, donde falla la resolución del nombre, pero en Linux y macOS la función `inet_aton` acepta varias), y porque una redirección posterior puede apuntar adentro. La defensa que funciona es la **lista de lo permitido** (*allowlist*): el modo seguro solo acepta `https://imagenes.tienda.ejemplo.com`, comparando el esquema y el nombre ya interpretado, y responde 400 a todo lo demás. Si la función debe permitir destinos variables, se resuelve el nombre, se comprueba que la IP no sea privada ni de enlace local, se conecta a **esa** IP y se desactivan las redirecciones; y en la nube, se activa IMDSv2. La [hoja de la OWASP sobre SSRF](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html) detalla cada capa.

> **Laboratorio interactivo: SSRF: la función «importar imagen desde una URL» de la tienda, y las direcciones internas que alcanza**
>
> Elige una URL del menú y una defensa. Sin defensa, la de las credenciales llega al servicio de metadatos y la tienda devuelve la respuesta falsa. Con la «lista negra por texto» se bloquea `127.0.0.1` y `localhost`, pero las demás formas de escribir la misma dirección siguen pasando en un cliente que las normaliza. Con la «lista de lo permitido» solo pasa `https://imagenes.tienda.ejemplo.com`; prueba el dominio que empieza igual y el truco de la arroba.
>
> Simulación en la página: no se hace ninguna petición de red. El lab supone un cliente HTTP que normaliza el nombre como un navegador. Las respuestas del servicio interno son las de `tienda_lab.py` (credenciales falsas). La «lista negra por texto» busca `127.0.0.1` y `localhost` en el texto de la URL; la segura acepta solo `https://imagenes.tienda.ejemplo.com`.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html#07-lab-2

## Deserialización insegura y recorrido de rutas

**Deserializar** (*deserialize*) es reconstruir un objeto a partir de bytes. Si el formato permite que esos bytes indiquen **qué clases instanciar y con qué valores**, quien controla los bytes controla qué código corre. La documentación de Python advierte que `pickle` no es seguro para datos que no vengan de una fuente de confianza: un archivo `pickle` puede ejecutar código arbitrario al cargarse. El patrón es CWE-502 y se conoce en Java, PHP y .NET; su explotación suele usar «cadenas de *gadgets*» (clases ya presentes en la aplicación que, encadenadas, hacen algo peligroso: la misma idea del ROP del capítulo 4, a nivel de objetos). La defensa de fondo: **no deserializar datos no confiables con formatos que instancian objetos**; para datos que cruzan una frontera, un formato solo de datos (JSON, *JavaScript Object Notation*) con un esquema validado, o firmar lo que deserializas. La [hoja de la OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html) lo desarrolla; la tienda no tiene esta falla.

El **recorrido de rutas** (*path traversal*, CWE-22) es la inyección en un intérprete más pequeño: el sistema de archivos, que lee `..` como «sube un directorio». En la F5, `/descargas?archivo=` une la carpeta de facturas con lo que escribe el usuario y normaliza el resultado: `archivo=../config/secretos.env` resuelve a `/srv/tienda/config/secretos.env` y entrega `PASARELA_CLAVE=pe_test_0000ejemplo0000falso0000`; con `../../../etc/passwd` sale un `passwd` falso, el que dice que el usuario `tienda` tiene el uid 1001 y le da al atacante el nombre de la cuenta que usará en el capítulo 10. El sistema de archivos de la tienda es **simulado**: ninguna de estas consultas toca el disco de tu computador.

La defensa del modo seguro es una **lista de lo permitido**: el nombre debe cumplir `factura-\d{5}\.txt`, y además hace falta una sesión y que la factura sea de un pedido tuyo; cualquier otra cosa da 404. Es más fuerte que intentar bloquear `..`, porque hay formas de escribirlo (codificación de URL, doble codificación, separadores de Windows) que una lista de lo prohibido siempre olvida. En un sistema real, además: resolver la ruta final y comprobar que sigue **dentro** de la carpeta permitida, y que el proceso corra con una cuenta que no pueda leer lo que no debe.

*Diagrama: **F5 de punta a punta, paso a paso.** Participantes: el atacante, la tienda y el sistema de archivos simulado. (1) El atacante pide `/descargas` con un nombre que sube de carpeta. (2) La tienda lo une a la carpeta de facturas, normaliza la ruta y la lee sin comprobar adónde llegó. (3) El archivo de secretos responde. (4) La tienda lo entrega como si fuera una factura. En el modo seguro la tienda corta antes del paso 2: pide sesión, acepta solo `factura-NNNNN.txt` y que el pedido sea tuyo.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html#07-diagrama-8))

## Las defensas de punta a punta: el OWASP Top 10, CSP, CORS y cookies seguras

Las cinco correcciones son aplicaciones de la misma idea, y se resumen así:

*Diagrama: **F1 a F5 y su corrección en el modo seguro.** Cada falla con su causa y la corrección que aplica `tienda_lab.py --segura`. Abajo, las tres cabeceras que el modo seguro envía en toda respuesta: la CSP, `nosniff` y `X-Frame-Options`.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html#07-diagrama-6))

Con el CVSS 3.1 de cada una (calculado en el capítulo 1):

| Falla | Qué es | Vector CVSS 3.1 | Puntaje |
|---|---|---|---|
| F1 | inyección SQL en `/buscar` | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N` | 7,5 (alta) |
| F2 | XSS almacenado en las reseñas | `AV:N/AC:L/PR:L/UI:R/S:C/C:L/I:L/A:N` | 5,4 (media) |
| F3 | CSRF al cambiar la dirección | `AV:N/AC:L/PR:N/UI:R/S:U/C:N/I:L/A:N` | 4,3 (media) |
| F4 | SSRF en `/importar-imagen` | `AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:N/A:N` | 7,7 (alta) |
| F5 | recorrido de rutas en `/descargas` | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N` | 7,5 (alta) |

Más allá de cada una, hay cuatro mecanismos del navegador que conviene dominar:

- **Cabeceras de seguridad.** La CSP (qué puede cargar y ejecutar la página), `X-Content-Type-Options: nosniff` (el navegador respeta el tipo declarado y no lo adivina), `X-Frame-Options` o `frame-ancestors` (quién puede enmarcarte) y, para HTTPS, `Strict-Transport-Security`. No corrigen la falla: reducen lo que se puede hacer con ella.
- **Cookies seguras.** `Secure` (solo por HTTPS), `HttpOnly` (invisible al JavaScript), `SameSite` (cuándo se adjunta) y el prefijo `__Host-` (que obliga a las otras y evita que otro subdominio la pise). El capítulo 8 las usa en la sesión. [MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie) explica los atributos.
- **CORS** (*cross-origin resource sharing*). No es una defensa contra los ataques de este capítulo, sino la puerta que el navegador abre a propósito para que una página de un origen lea respuestas de otro. Una configuración que acepta cualquier origen con credenciales convierte una API en un blanco: está en [Backend y APIs](https://aaramirez.github.io/backend/18-seguridad-de-apis.html), junto con la autorización por objeto (BOLA, *broken object level authorization*, la F6 de la tienda) y el resto del OWASP API Top 10.
- **El OWASP Top 10** como lista de lectura: no es un estándar a «cumplir» sino un mapa de dónde se rompen las aplicaciones web. Si recuerdas que el XSS y la inyección SQL están en A05, que SSRF y CSRF están en A01 y que la autenticación (capítulo 8) es A07, ya sabes dónde buscar.

La enseñanza general es la que repetirá el proyecto final: **la defensa va en capas**. Consultas parametrizadas y codificación cierran las fallas; la CSP, `HttpOnly`, `SameSite` y el mínimo privilegio limitan el daño de la que se te escape; el registro (capítulo 12) te avisa cuando alguien está probando.

> **En la práctica.** Casi ningún equipo adopta una CSP estricta de un día para otro: los scripts en línea se rompen. El camino habitual es empezar con `Content-Security-Policy-Report-Only`, que no bloquea pero informa de cada violación, corregir lo que aparece y solo entonces activar la política.

### Práctica (en la terminal): Explota F1 a F5 en la tienda del curso con `curl` y mira cómo las cierra el modo seguro

Trabajas en la carpeta `seguridad` de tu carpeta personal, con un entorno virtual. La tienda escucha solo en `127.0.0.1` y todo queda en `registro-tienda.log`. Necesitas dos terminales: en la primera corre la tienda; en la segunda, los `curl`. En Windows usa `curl.exe` (en PowerShell, `curl` es otro comando).

Primera terminal, preparación y arranque:

```
# Windows (PowerShell)
New-Item -ItemType Directory -Force seguridad | Out-Null
Set-Location seguridad
python -m venv .venv
.venv\Scripts\Activate.ps1
curl.exe -O https://aaramirez.github.io/seguridad-informatica/codigo/tienda_lab.py
python tienda_lab.py

# macOS y Linux
mkdir -p seguridad
cd seguridad
python3 -m venv .venv
source .venv/bin/activate
curl -O https://aaramirez.github.io/seguridad-informatica/codigo/tienda_lab.py
python tienda_lab.py
```

Segunda terminal (entra a la misma carpeta `seguridad`). F1, la inyección SQL: primero la comilla sola y después los doce hashes.

```
# Windows (PowerShell)
curl.exe -s -G --data-urlencode "q='" http://127.0.0.1:8080/buscar
curl.exe -s -G --data-urlencode "q=' UNION SELECT usuario, hash, 0 FROM usuarios --" http://127.0.0.1:8080/buscar

# macOS y Linux
curl -s -G --data-urlencode "q='" http://127.0.0.1:8080/buscar
curl -s -G --data-urlencode "q=' UNION SELECT usuario, hash, 0 FROM usuarios --" http://127.0.0.1:8080/buscar
```

Entra como Renata, guarda la cookie y prueba F2 (XSS almacenado, con una etiqueta inofensiva), F3 (CSRF) y F4 (SSRF):

```
# Windows (PowerShell)
curl.exe -s -c jar.txt -o NUL -d "usuario=renata.ortiz&clave=clave-de-ejemplo" http://127.0.0.1:8080/login
curl.exe -s -b jar.txt -o NUL --data-urlencode "texto=<b>prueba</b>" http://127.0.0.1:8080/producto/SKU-00088/resenas
curl.exe -s http://127.0.0.1:8080/producto/SKU-00088
curl.exe -s -b jar.txt -o NUL "http://127.0.0.1:8080/cuenta/direccion?nueva=Calle+del+Atacante+1"
curl.exe -s -b jar.txt http://127.0.0.1:8080/cuenta
curl.exe -s -b jar.txt --data-urlencode "url=http://127.0.0.1:8081/latest/meta-data/iam/security-credentials/tienda-rol" http://127.0.0.1:8080/importar-imagen

# macOS y Linux
curl -s -c jar.txt -o /dev/null -d "usuario=renata.ortiz&clave=clave-de-ejemplo" http://127.0.0.1:8080/login
curl -s -b jar.txt -o /dev/null --data-urlencode "texto=<b>prueba</b>" http://127.0.0.1:8080/producto/SKU-00088/resenas
curl -s http://127.0.0.1:8080/producto/SKU-00088
curl -s -b jar.txt -o /dev/null "http://127.0.0.1:8080/cuenta/direccion?nueva=Calle+del+Atacante+1"
curl -s -b jar.txt http://127.0.0.1:8080/cuenta
curl -s -b jar.txt --data-urlencode "url=http://127.0.0.1:8081/latest/meta-data/iam/security-credentials/tienda-rol" http://127.0.0.1:8080/importar-imagen
```

F5, el recorrido de rutas (sobre el sistema de archivos simulado). Los comandos llevan la cookie porque el modo seguro pide sesión:

```
# Windows (PowerShell)
curl.exe -s -b jar.txt "http://127.0.0.1:8080/descargas?archivo=factura-59521.txt"
curl.exe -s -b jar.txt "http://127.0.0.1:8080/descargas?archivo=../config/secretos.env"
curl.exe -s -b jar.txt "http://127.0.0.1:8080/descargas?archivo=../../../etc/passwd"

# macOS y Linux
curl -s -b jar.txt "http://127.0.0.1:8080/descargas?archivo=factura-59521.txt"
curl -s -b jar.txt "http://127.0.0.1:8080/descargas?archivo=../config/secretos.env"
curl -s -b jar.txt "http://127.0.0.1:8080/descargas?archivo=../../../etc/passwd"
```

Ahora detén la tienda con Ctrl+C en la primera terminal, levántala con `python tienda_lab.py --segura` (tarda unos segundos: calcula 13 hashes lentos, los de los 12 usuarios y uno señuelo) y repite todo desde el primer `curl`; el `jar.txt` es de la sesión anterior, así que vuelve a entrar como Renata. Al terminar, mira el registro:

```
# Windows (PowerShell)
Get-Content registro-tienda.log -Tail 20

# macOS y Linux
tail -n 20 registro-tienda.log
```

**Qué observar:** en el modo vulnerable, la comilla da un 500 con el mensaje de SQLite y el `UNION` devuelve doce filas con los hashes (el de `admin` es `0192023a7bbd73250516f069df18b500`); la reseña con `<b>` sale **como negrita**, es decir, como etiqueta y no como texto; el GET cambia la dirección de Renata sin ninguna confirmación; la URL interna devuelve `AKIAEJEMPLO0000FALSO`; y las rutas con `..` entregan `PASARELA_CLAVE=` y el `passwd` falso. En el modo seguro, la comilla da 200 con tabla vacía, el `UNION` no devuelve nada, la reseña queda como `&lt;b&gt;prueba&lt;/b&gt;`, el GET de la dirección da 404, el SSRF da 400, la factura de tu pedido da 200 y las rutas con `..` dan 404 (sin sesión, o con la factura de otra persona, también 404). Mira en el registro que cada petición aparece como la escribiste, codificada en la URL: ahí empieza a notarse el ataque.

### Práctica (en el navegador): Resuelve los retos de inyección de OWASP Juice Shop en tu computador o, si quieres más, los laboratorios de SQL y SSRF de PortSwigger

Hazlo en una pestaña aparte, solo sobre sitios hechos para practicar. Juice Shop no pide nada, porque corre en tu computador; PortSwigger exige una cuenta gratuita para lanzar sus laboratorios.

1. Instala Node.js 22 o 24 y descarga la distribución de OWASP Juice Shop para Node.js (v20.5.0: `juice-shop-20.5.0_node22_win32_x64.zip` en Windows, `…_linux_x64.tgz` en Linux y `…_darwin_arm64.zip` en Macs con procesador de Apple, desde [GitHub](https://github.com/juice-shop/juice-shop/releases)). Descomprímela, corre `npm start` dentro de la carpeta y abre `http://localhost:3000`. Busca el reto «Login Admin» (dos estrellas) y el «DOM XSS» (una). La [guía de acompañamiento](https://pwning.owasp-juice.shop/) trae pistas sin soluciones completas.
2. Opcional, con cuenta de PortSwigger: [«SQL injection vulnerability in WHERE clause allowing retrieval of hidden data»](https://portswigger.net/web-security/sql-injection/lab-retrieve-hidden-data), [el de `UNION`](https://portswigger.net/web-security/sql-injection/union-attacks/lab-retrieve-data-from-other-tables), y para SSRF [el básico contra el propio servidor](https://portswigger.net/web-security/ssrf/lab-basic-ssrf-against-localhost) y [contra otro sistema del back-end](https://portswigger.net/web-security/ssrf/lab-basic-ssrf-against-backend-system).

**Qué observar:** en cada reto, el **punto exacto** en que tu entrada deja de ser dato: la comilla que cierra la cadena, la etiqueta que abre un elemento, la URL que el servidor visita. Compara con la corrección: ese es el sitio donde una consulta parametrizada, una codificación o una lista de lo permitido habría separado las dos cosas.

## La idea clave

Todos los ataques de este capítulo explotan lo mismo: **un dato del usuario que llega a un intérprete mezclado con el código del programador**, y el intérprete (la base, el navegador, el shell, el cliente HTTP, el sistema de archivos) no puede distinguirlos. F1 convierte una búsqueda en una consulta propia y filtra los 12 hashes; F2 convierte una reseña en un script que corre con el origen de la tienda; F3 aprovecha que el navegador adjunta la cookie a toda petición; F4 usa al servidor, que está dentro de la red, para pedir las credenciales de la nube; F5 sube de carpeta hasta los secretos. La defensa es **separar los datos del código**: consultas parametrizadas, codificación según el contexto, tokens y `SameSite`, y listas de lo permitido en vez de listas de lo prohibido. Las cabeceras (CSP, `HttpOnly`, `X-Frame-Options`) y el mínimo privilegio no corrigen la falla pero limitan lo que el atacante puede hacer con ella.

## Pruébate

### Pruébate

- **¿Por qué `zzz' OR '1'='1` no devuelve todas las filas en el buscador de la tienda, y qué hay que añadir para que sí?**
  Respuesta: La tienda añade `%'` al final y la condición queda `'1'='1%'`, que es falsa. Hay que terminar la entrada con `--` para que el resto de la consulta se descarte: `zzz' OR '1'='1' --`.
- **La página de resultados no muestra ningún dato de `usuarios`, pero el atacante saca el hash de `admin`. ¿Cómo?**
  Respuesta: Con una inyección ciega: pregunta de sí o no (por ejemplo si el primer carácter del hash es `0`) y observa si cambia la respuesta (cuántas filas devuelve). Repitiendo la pregunta por cada posición reconstruye el hash.
- **¿Por qué escapar las comillas a mano no es una defensa tan buena como una consulta parametrizada?**
  Respuesta: Porque las reglas de escape cambian con el motor y el contexto, y basta un caso olvidado; la consulta parametrizada hace que la entrada nunca forme parte de la consulta.
- **Una reseña con `<script>` se ve como texto en la tienda segura. ¿Qué la protege y qué otra defensa quedaría si esa fallara?**
  Respuesta: La codificación de la salida (`&lt;`). Si fallara, la CSP `script-src 'none'` impediría la ejecución, y `HttpOnly` impediría leer la cookie de sesión.
- **¿Qué diferencia hay entre XSS y CSRF respecto de lo que el atacante necesita hacer llegar a la víctima?**
  Respuesta: En XSS el atacante debe lograr que el navegador de la víctima reciba y ejecute su código dentro del origen de la tienda. En CSRF no inyecta código en la tienda: solo hace que el navegador de la víctima envíe una petición que la tienda acepta porque lleva la cookie.
- **¿Por qué una lista negra de `127.0.0.1` y `localhost` no cierra la SSRF?**
  Respuesta: Porque la misma máquina se escribe de otras formas (`127.1`, un número, otro nombre de dominio, `[::1]`) y porque una redirección puede apuntar adentro; la defensa sólida permite solo los destinos conocidos.

## Para investigar

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. Una política de seguridad de contenido puede usar un `nonce` o un *hash* para permitir ciertos scripts en línea. ¿Cómo funcionan y por qué son mejores que `'unsafe-inline'`?
   Pista: busca «CSP nonce strict-dynamic».
2. El XSS en el DOM no pasa por el servidor. ¿Qué son las *sources* y los *sinks* en una página y qué es Trusted Types?
   Pista: busca «DOM XSS sources sinks Trusted Types».
3. ¿Qué es el *DNS rebinding* y por qué permite saltarse una verificación de la IP de destino hecha antes de la conexión?
   Pista: busca «DNS rebinding SSRF TOCTOU».
4. ¿Qué es el *HTTP request smuggling* y por qué dos servidores pueden leer de forma distinta dónde termina una petición?
   Pista: busca «HTTP request smuggling PortSwigger».
5. ¿Cómo prueba `sqlmap` si un parámetro es inyectable sin conocer el motor?
   Pista: busca «sqlmap techniques boolean time stacked».
6. ¿Qué es la asignación masiva (*mass assignment*) y cómo deja a un atacante cambiar un campo como `rol` sin que el formulario lo muestre?
   Pista: busca «OWASP mass assignment».

## Para saber más

### Para saber más

- [OWASP Top 10:2025](https://top10.owasp.org/) · el listado vigente de riesgos de aplicaciones web, con A05 Injection y A01 Broken Access Control, en inglés
- [Web Security Academy (PortSwigger)](https://portswigger.net/web-security) · lecciones y laboratorios gratuitos de SQLi, XSS, CSRF, SSRF y más, en inglés
- [Hoja de la OWASP sobre prevención de XSS](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html) · la codificación según el contexto, en inglés
- [CWE-89: inyección SQL](https://cwe.mitre.org/data/definitions/89.html) · la ficha de MITRE de la debilidad, con ejemplos y mitigaciones, en inglés
- [MDN: política de seguridad de contenido](https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP) · las directivas y su despliegue, en inglés
- [Backend y APIs: seguridad de APIs](https://aaramirez.github.io/backend/18-seguridad-de-apis.html) · OWASP API Top 10, BOLA, CORS y limitación de tasa, en español
