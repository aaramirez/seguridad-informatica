---
titulo: "Tabla de contenido"
curso: "Seguridad informática"
url: https://aaramirez.github.io/seguridad-informatica/temario.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Tabla de contenido

*Los 14 capítulos con sus secciones y sus laboratorios.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/seguridad-informatica/temario.html.

El material de Computación está en proceso de curado: puede tener errores.

## Parte 1 · Pensar como atacante

Las reglas del juego, el vocabulario y el método para decidir qué proteger antes de tocar una línea de código.

### 01. Qué es la seguridad informática y las reglas del juego

Confidencialidad, integridad y disponibilidad, la diferencia entre falla, amenaza y riesgo, y por qué solo se ataca lo que es tuyo.

- Confidencialidad, integridad y disponibilidad (la tríada CIA), y autenticidad y no repudio
- Vulnerabilidad, amenaza, explotación y riesgo: cuatro palabras que no son sinónimos
- Historia en cinco ataques: el gusano de Morris (1988), Code Red, Stuxnet, Heartbleed y WannaCry
- El atacante y su economía: curiosos, criminales, insiders y Estados
- Las reglas del juego: autorización escrita, alcance, laboratorio propio y las leyes de delitos informáticos (la ética a fondo está en Ética y sociedad de la computación)
- CVE, CWE y CVSS: cómo se nombra y se puntúa una vulnerabilidad
- La tienda del curso: qué tiene, dónde corre y cómo levantarla

**Laboratorios**

- Calculadora de CVSS: mueve el vector de ataque, la complejidad y el impacto y mira cómo cambia la severidad de tres fallas reales
- Recorre la tienda del curso con el panel de seguridad abierto: cada petición, cada cookie y cada consulta a la base, a la vista

**Prácticas**

- Descarga `tienda_lab.py`, levántala con `python tienda_lab.py` y recórrela en `http://127.0.0.1:8080` mirando `registro-tienda.log`. Qué observar: que todo corre en tu máquina y que cada clic queda registrado
- Descarga la versión empaquetada de OWASP Juice Shop para tu sistema desde su página de versiones en GitHub, iníciala con Node.js (`npm start`) y abre su tablero de retos en `localhost:3000`. Qué observar: que todo corre en tu máquina y que la aplicación misma lleva la cuenta de lo que encuentras

**La idea clave:** Seguridad es gestionar riesgo, no eliminarlo, y solo se ataca con permiso y sobre lo propio.

### 02. Modelo de amenazas: qué proteger y de quién

Diagramas de flujo de datos, fronteras de confianza, STRIDE y árboles de ataque aplicados a la tienda.

- Las cuatro preguntas: qué construimos, qué puede salir mal, qué haremos, lo hicimos bien
- Diagrama de flujo de datos y fronteras de confianza
- STRIDE: suplantación, alteración, repudio, divulgación, denegación y elevación de privilegios
- Árboles de ataque y el costo para el atacante
- Superficie de ataque y cómo reducirla
- Los principios de Saltzer y Schroeder (1975): mínimo privilegio, mecanismo económico, falla segura, mediación completa y los demás
- Priorizar: probabilidad, impacto y lo que cuesta corregir

**Laboratorios**

- Dibuja el diagrama de flujo de datos de la tienda: cada flecha que cruza una frontera de confianza propone sus amenazas STRIDE
- Un árbol de ataque para «robar la tarjeta de un cliente»: pon costo a cada hoja y mira cuál camino elige el atacante

**La idea clave:** Se protege lo que se modeló: cada frontera de confianza es una lista de amenazas por revisar.

## Parte 2 · El software por dentro

Cómo un error de memoria se convierte en control del programa, las defensas que lo frenan y las herramientas que encuentran las fallas antes que el atacante.

### 03. Errores de memoria: desbordamientos, uso tras liberar y compañía

Por qué C y C++ dejan escribir donde no se debe y las clases de error que eso produce.

- El marco de pila: variables locales, puntero de marco y dirección de retorno (la pila y el montículo a fondo están en Arquitectura del computador)
- Desbordamiento de búfer en la pila: `gets`, `strcpy` y la dirección de retorno pisada
- Desbordamiento en el montículo y metadatos del asignador
- Uso tras liberar y doble liberación
- Desbordamiento y truncamiento de enteros
- Cadenas de formato: `printf` con datos del usuario
- El caso Heartbleed (2014): una lectura fuera de los límites

**Laboratorios**

- La pila en vivo: escribe una entrada cada vez más larga en el binario de la tienda y mira, byte a byte, cómo pisa la dirección de retorno
- Un asignador de memoria de juguete: libera un bloque, vuelve a usarlo y mira cómo dos punteros terminan apuntando al mismo lugar

**Prácticas**

- Resuelve los primeros niveles de *Narnia* o *Behemoth* en OverTheWire, o los retos de desbordamiento de picoCTF. Qué observar: cuántos bytes separan el búfer de la dirección de retorno y cómo lo mide el depurador

**La idea clave:** Todo error de memoria es un dato que termina donde el programa esperaba otra cosa.

### 04. De la falla al control: explotación

Shellcode, *return-to-libc* y programación orientada al retorno (ROP), paso a paso sobre la pila.

- El objetivo del atacante: desviar el flujo de control
- Inyectar código: *shellcode* y el trineo de NOP
- *Return-to-libc*: usar el código que ya está
- Programación orientada al retorno (ROP): *gadgets* encadenados, Turing completo
- Filtrar direcciones para vencer la aleatorización
- Explotación del montículo a grandes rasgos
- De la prueba de concepto al exploit fiable

**Laboratorios**

- Arma una cadena ROP: arrastra *gadgets* del binario a la pila y mira cómo el procesador salta de uno a otro hasta llamar a `system`
- Con y sin trineo de NOP: mueve la dirección de salto y mira cuántas veces acierta el exploit

**Prácticas**

- Resuelve los retos de ROP de pwn.college o de ROP Emporium en tu computador, con `checksec` y `gdb`. Qué observar: qué protecciones tiene el binario y cuáles obliga a esquivar cada reto

**La idea clave:** Si el atacante no puede inyectar código, reutiliza el que ya está: la defensa tiene que proteger el flujo, no solo la memoria.

### 05. Defensas del sistema: canarios, ASLR, NX y lenguajes seguros

Las mitigaciones que el compilador, el sistema operativo y el procesador ponen entre la falla y el exploit.

- Canarios de pila
- Memoria no ejecutable (NX, DEP y W^X)
- Aleatorización del espacio de direcciones (ASLR) y PIE
- Integridad del flujo de control (CFI), pilas sombra y su versión en hardware
- Etiquetas de memoria y punteros autenticados en ARM
- Lenguajes seguros en memoria: Rust, Go y los lenguajes con recolector (el modelo de propiedad está en Rust)
- Defensa en profundidad: ninguna mitigación basta sola

**Laboratorios**

- Activa y desactiva canario, NX y ASLR sobre el binario de la tienda y mira qué exploits del capítulo anterior siguen funcionando
- ASLR en números: mueve los bits de entropía y mira cuántos intentos necesita el atacante en promedio

**Prácticas**

- Compila el mismo programa en C con y sin `-fstack-protector`, `-z execstack` y `-no-pie`, y compara con `checksec` (Linux) o con las propiedades del ejecutable (Windows). Qué observar: qué cambia en el binario con cada bandera

**La idea clave:** Defensa en profundidad: cada mitigación sube el costo del exploit, y juntas lo vuelven poco rentable.

### 06. Encontrar fallas: análisis de código, sanitizadores y *fuzzing*

Cómo se encuentran las vulnerabilidades antes que el atacante, de la revisión manual al *fuzzing* guiado por cobertura.

- Revisión de código con ojo de atacante: fuentes, sumideros y fronteras
- Análisis estático (SAST) y análisis de contaminación (*taint*)
- Sanitizadores: AddressSanitizer, UndefinedBehaviorSanitizer y compañía
- *Fuzzing* a ciegas y guiado por cobertura: AFL++ y libFuzzer
- *Fuzzing* con gramáticas y de protocolos
- Ejecución simbólica y solucionadores SMT (los solucionadores a fondo están en Lógica simbólica)
- Análisis dinámico de aplicaciones (DAST) y sus límites

**Laboratorios**

- Un *fuzzer* guiado por cobertura en la página: mira cómo muta las entradas, qué ramas nuevas descubre y cuándo hace caer el analizador de la tienda
- Fuentes y sumideros: marca un dato del usuario y sigue su contaminación por el código hasta una consulta SQL

**Prácticas**

- Compila un analizador pequeño con `-fsanitize=fuzzer,address` y córrelo con libFuzzer unos minutos. Qué observar: la entrada mínima que reproduce el fallo y el informe de AddressSanitizer

**La idea clave:** Las fallas se buscan con método: herramientas que generan entradas y detectores que avisan apenas la memoria se corrompe.

## Parte 3 · La web y la identidad

Cuando el dato se convierte en código del intérprete y cuando el atacante se hace pasar por otro.

### 07. Ataques web: inyección, XSS, CSRF y SSRF desde el lado del atacante

La raíz común de los ataques web, explotada en la tienda: mezclar datos con código.

- La raíz común: un dato que el intérprete lee como instrucción
- Inyección SQL: clásica, ciega y por tiempo
- Inyección de comandos y de plantillas en el servidor
- XSS almacenado, reflejado y en el DOM, y lo que un atacante hace con él
- CSRF y *clickjacking*
- SSRF: el servidor que pide lo que el atacante quiere, hasta los metadatos de la nube
- Deserialización insegura y recorrido de rutas
- Las defensas de punta a punta: el OWASP Top 10, CSP, CORS y cookies seguras (las propias de las APIs están en Backend y APIs)

**Laboratorios**

- Inyección SQL en el buscador de la tienda: escribe la entrada y mira la consulta armada, su árbol y las filas que devuelve; después cámbiala por una consulta parametrizada
- SSRF: la función «importar imagen desde una URL» de la tienda, y las direcciones internas que alcanza
- XSS en las reseñas de la tienda: mira el DOM, la cookie que se lleva el atacante y cómo la detiene una política de seguridad de contenido

**Prácticas**

- Resuelve los retos de inyección de OWASP Juice Shop en tu computador o, si quieres más, los laboratorios de SQL y SSRF de PortSwigger. Qué observar: en qué punto exacto la entrada deja de ser dato

**La idea clave:** Separar datos de código: consultas parametrizadas, codificación por contexto y listas de lo permitido.

### 08. Atacar la autenticación y las sesiones

Contraseñas robadas, sesiones secuestradas, *phishing* y lo que de verdad los frena.

- Cómo se roban credenciales: *phishing*, filtraciones y relleno de credenciales
- Romper contraseñas: diccionario, reglas, tablas arcoíris y por qué la sal y el hash lento importan (la matemática del hash está en Criptografía)
- Fuerza bruta en línea, bloqueo y limitación
- Sesiones: fijación, robo y expiración
- Segundo factor y sus ataques: SIM *swapping*, fatiga de notificaciones y *phishing* en tiempo real
- Llaves de acceso (*passkeys*) y WebAuthn: autenticación resistente al *phishing*
- Implementar sesiones, JWT y OAuth está en Backend y APIs; las contraseñas para todos, en Protección de datos

**Laboratorios**

- Rompe contraseñas filtradas de la tienda: compara MD5, SHA-256, bcrypt y PBKDF2 y mira cuántas caen por segundo con cada una
- Un *phishing* en tiempo real contra la tienda: mira por qué el código de un solo uso no lo detiene y la llave de acceso sí

**Prácticas**

- Con `hashcat` rompe en tu computador tres hashes MD5 de ejemplo, primero con diccionario y después con reglas. Qué observar: cuánto cambia el tiempo entre un hash rápido y uno lento

**La idea clave:** La autenticación fuerte está atada al origen: lo que el usuario puede escribir en un sitio falso, el atacante lo puede reenviar.

## Parte 4 · Redes y sistemas

El atacante en la red, el atacante dentro de la máquina y el atacante en las dependencias.

### 09. Seguridad de redes: escuchar, suplantar y filtrar

Ataques en la red local y en Internet, y las defensas por capas: segmentación, cortafuegos, detección y túneles cifrados.

- Reconocimiento: escaneo de puertos y huellas de servicios, solo en tu red de laboratorio
- Suplantación en la red local: ARP, DHCP y el atacante en el medio
- DNS: envenenamiento de caché y DNSSEC (DNS a fondo está en Redes de computadoras)
- Secuestro de rutas BGP y RPKI
- Denegación de servicio: inundaciones, amplificación y mitigación
- Cortafuegos con estado, segmentación y DMZ
- Detección de intrusos: firmas y anomalías (Snort, Suricata, Zeek)
- VPN y TLS como defensa (TLS por dentro está en Criptografía)

**Laboratorios**

- Envenenamiento ARP en una red simulada: mira cómo cambia la tabla ARP de la víctima y por dónde pasan sus paquetes
- Escribe reglas de cortafuegos para la red de la tienda y lanza tráfico de prueba: cada paquete muestra qué regla lo dejó pasar o lo bloqueó
- Amplificación DNS: mueve el tamaño de la consulta y de la respuesta y mira el factor de amplificación

**Prácticas**

- Escanea tu propio computador con `nmap localhost` y compara con lo que muestran `ss -tlnp` (Linux), `lsof -i -P` (macOS) o `Get-NetTCPConnection -State Listen` (Windows). Qué observar: qué servicios escuchan y cuáles no sabías que estaban
- Abre una captura de muestra de la wiki de Wireshark con un ataque ARP o un escaneo. Qué observar: los paquetes que delatan al atacante

**La idea clave:** Defensa por capas en la red: segmentar, filtrar, cifrar y vigilar, porque la red local no es de confianza.

### 10. Privilegios y aislamiento: control de acceso, escalada y *sandbox*

Quién puede hacer qué en un sistema, cómo el atacante consigue más y cómo se encierra lo que puede fallar.

- Control de acceso discrecional, obligatorio y por capacidades
- Usuarios, grupos, permisos y `setuid` en Unix; tokens y ACL en Windows
- Escalada de privilegios: binarios mal configurados, servicios y núcleo vulnerable
- El problema del diputado confundido
- Aislar: procesos, contenedores, máquinas virtuales y *sandbox* del navegador (los espacios de nombres y la virtualización por dentro están en Sistemas operativos)
- SELinux, AppArmor y seccomp
- Confianza cero: nunca confiar por estar adentro

**Laboratorios**

- Escalada de privilegios en un Linux simulado: explora permisos y binarios `setuid` hasta llegar a *root*, y después corrige la configuración
- Capas de aislamiento: lanza el mismo exploit dentro de un proceso, un contenedor y una máquina virtual simulados y mira hasta dónde llega

**Prácticas**

- Resuelve los niveles de *Bandit* en OverTheWire hasta donde llegues. Qué observar: cómo cada nivel se resuelve leyendo permisos, procesos y archivos que alguien dejó abiertos
- Lista tus propios permisos y privilegios con `id` y `sudo -l` (Linux y macOS) o `whoami /priv` (Windows). Qué observar: qué podría hacer un programa que corriera con tu cuenta

**La idea clave:** Mínimo privilegio y aislamiento: que una falla cueste un proceso, no la máquina.

### 11. Ataques a la cadena de suministro

Cuando el atacante no entra por tu código sino por el de alguien en quien confías.

- Confiar en la confianza: la lección de Ken Thompson (1984)
- Paquetes maliciosos: *typosquatting* y confusión de dependencias
- Mantenedores comprometidos: event-stream (2018) y la puerta trasera de xz (2024)
- El sistema de compilación como objetivo: SolarWinds (2020)
- Extensiones, imágenes de contenedor y modelos descargados
- Las defensas operativas (SBOM, firmas con Sigstore, SLSA y secretos) están en DevOps
- Compilaciones reproducibles y el valor de poder verificar

**Laboratorios**

- Confusión de dependencias: publica un paquete con el nombre de uno interno en un registro simulado y mira cuál instala el gestor de la tienda
- El árbol de dependencias de la tienda: elige un paquete comprometido y mira a cuántos llega

**Prácticas**

- Corre `npm audit` o `pip-audit` sobre un proyecto propio y busca un paquete con nombre parecido a uno popular en el registro público. Qué observar: cuántas dependencias indirectas traes sin haberlas elegido

**La idea clave:** Cada dependencia es código de un tercero con tus permisos: se elige, se fija la versión y se verifica.

## Parte 5 · Operar y construir seguro

Detectar y responder cuando algo pasa, pedirle código seguro a un asistente y auditar la tienda completa.

### 12. Detección y respuesta a incidentes

Registros que sirven, detecciones que no ahogan en alertas y el ciclo de respuesta cuando el ataque ya ocurrió.

- Qué registrar y dónde: autenticación, cambios de permisos, errores y accesos a datos
- SIEM y correlación de eventos
- MITRE ATT&CK: el mapa de tácticas y técnicas
- Escribir una detección: reglas Sigma y falsos positivos
- El ciclo de respuesta del NIST: preparar, detectar, contener, erradicar, recuperar y aprender
- Forense básica: preservar evidencia, línea de tiempo e indicadores de compromiso
- *Ransomware*: copias inmutables y el plan antes del ataque
- El informe posincidente sin culpables

**Laboratorios**

- Un ataque a la tienda en sus registros: reconstruye la línea de tiempo desde el primer intento de acceso hasta la exfiltración
- Ajusta el umbral de una regla de detección y mira el balance entre ataques detectados y alertas falsas

**Prácticas**

- Revisa los registros de inicio de sesión de tu propio computador con `last` (Linux y macOS), `journalctl -u ssh` (Linux) o el Visor de eventos con el ID 4624 (Windows). Qué observar: qué quedó registrado de tu propia actividad y qué no

**La idea clave:** Asumir la brecha: registrar lo que importa y ensayar la respuesta antes de necesitarla.

### 13. Prompts para generar código seguro en producción

Qué pedirle a un asistente de IA para que el código que genera valide, autorice, registre y aguante un ataque, y no sea una demo.

- Lo que el asistente omite si no se pide: validación en el borde, autorización por objeto, consultas parametrizadas, secretos fuera del código y registros de seguridad
- El archivo de instrucciones con las reglas de seguridad del proyecto: modelo de amenazas, prohibiciones y comandos de verificación (el método general está en Ingeniería de software)
- Prompt para el modelo de amenazas: que el asistente proponga las amenazas STRIDE del diagrama antes de escribir código
- Prompt para un endpoint seguro: entrada validada, autorización por recurso, errores sin filtrar detalles y pruebas de abuso
- Prompt para el manejo de secretos, dependencias y configuración segura por defecto
- Prompt para los registros de seguridad y las alertas
- Revisar lo generado: SAST, *fuzzing*, pruebas de abuso y la lista de criterios del curso
- Riesgos propios del asistente: paquetes inventados, código copiado vulnerable e inyección de *prompts* (esta última a fondo en Aplicaciones con IA)

**Laboratorios**

- Demo o producción: la función «ver pedido» de la tienda generada con un prompt corto y con uno completo, atacada con los exploits del curso
- Arma el prompt por piezas: activa cada criterio (validación, autorización, parametrización, registros) y mira qué ataques dejan de funcionar

**Prácticas**

- Pide a un asistente la función «actualizar dirección de envío» de la tienda con el prompt del capítulo y córrele el análisis estático y las pruebas de abuso. Qué observar: qué controles puso solo y cuáles tuviste que volver a pedir

**La idea clave:** Los requisitos de seguridad se piden por escrito y se comprueban con ataques; el asistente no los supone.

### 14. Proyecto final: auditar y blindar la tienda

Una prueba de penetración completa sobre la tienda, con su informe y las correcciones.

- Alcance y reglas de compromiso por escrito, aunque la tienda sea tuya
- Reconocimiento y modelo de amenazas actualizado
- Explotar: encadenar fallas pequeñas hasta un impacto grande
- Priorizar con CVSS y con el negocio
- Escribir el informe: resumen ejecutivo, hallazgos, evidencia y recomendaciones
- Corregir, volver a probar y cerrar

**Laboratorios**

- La tienda con todas sus fallas activas: encuentra, encadena y documenta; el tablero marca cada hallazgo y su severidad
- Aplica las correcciones y vuelve a lanzar todos los exploits del curso: mira cuáles quedan abiertos

**Prácticas**

- Completa en Juice Shop, en tu computador, todos los retos de una o dos estrellas y escribe el informe de cada uno con el formato del capítulo. Qué observar: cuántas fallas comparten la misma raíz

**La idea clave:** Una auditoría vale por su informe: hallazgo, evidencia, impacto y corrección verificable.
