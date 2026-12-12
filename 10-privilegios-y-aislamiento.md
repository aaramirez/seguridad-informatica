---
titulo: "Privilegios y aislamiento: control de acceso, escalada y *sandbox*"
curso: "Seguridad informática"
posicion: "Capítulo 10 de 14"
url: https://aaramirez.github.io/seguridad-informatica/10-privilegios-y-aislamiento.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Privilegios y aislamiento: control de acceso, escalada y *sandbox*

*El capítulo anterior terminó con el atacante dentro de la red. Este empieza con él dentro de una máquina, con la cuenta más pobre que encontró: la que usa el servicio de la tienda. Lo que sigue depende de los permisos. Aquí se mira cómo un sistema decide quién puede hacer qué, cómo el atacante consigue más (un programa con un permiso de sobra, una tarea programada descuidada, un núcleo sin parchar), por qué un programa honrado puede ser engañado para usar su autoridad por otro, y cómo se encierra lo que puede fallar para que una falla cueste un proceso y no la máquina.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/seguridad-informatica/10-privilegios-y-aislamiento.html.

El material de Computación está en proceso de curado: puede tener errores.

## Control de acceso discrecional, obligatorio y por capacidades

> **Imagínalo así.** Piensa en un edificio de oficinas. En una versión, **cada inquilino** decide quién entra a su oficina y puede darle copia de la llave a quien quiera. En otra, **la administración del edificio** fija una política que ningún inquilino puede cambiar: el sótano de archivo solo se abre con credencial roja, aunque el inquilino quiera regalar su llave. En una tercera, no hay lista en la puerta: quien lleva **la llave** entra, sin importar quién sea. Son los tres modelos clásicos de control de acceso.

El **control de acceso** es la parte del sistema que, ante cada petición, responde sí o no: este sujeto (un usuario, un proceso) quiere esta operación (leer, escribir, ejecutar) sobre este objeto (un archivo, un puerto). Cómo se decide cambia mucho lo que el atacante puede lograr. El mecanismo de cada modelo está en [Sistemas operativos](https://aaramirez.github.io/sistemas-operativos/14-seguridad-del-sistema.html); aquí importa qué le permite hacer al atacante.

- **Control de acceso discrecional** (*DAC*, *discretionary access control*): el **dueño** del objeto decide quién lo toca. Es el de los permisos de Unix (`chmod`) y de las listas de control de acceso (*ACL*, *access control list*) de Windows. Su debilidad es de fondo: un programa que corre con tu cuenta **hereda toda tu autoridad**, y si ese programa es malicioso, o es honrado pero está comprometido, puede hacer con tus archivos lo que tú harías. Un atacante que entra al proceso de la tienda tiene la autoridad del usuario de la tienda y de nadie más, pero toda.
- **Control de acceso obligatorio** (*MAC*, *mandatory access control*): una **política central** que ni el dueño puede cambiar dice qué puede hacer cada sujeto. Los primeros modelos, de los años setenta, vienen del mundo militar: en el de Bell y LaPadula (1973), cada sujeto y objeto tiene un nivel de confianza y la regla es «no leer hacia arriba, no escribir hacia abajo», para que un secreto no pueda filtrarse a un nivel inferior. En Linux lo implementan **SELinux** (*Security-Enhanced Linux*, que etiqueta procesos y archivos) y **AppArmor** (*Application Armor*, que limita cada programa con un perfil de rutas), y con él **ni siquiera `root` puede salirse de la política** de su programa.
- **Capacidades** (*capabilities*): el permiso **es** una referencia que se posee, como un descriptor de archivo ya abierto, y Linux además reparte el poder de `root` en piezas sueltas ([`capabilities(7)`](https://man7.org/linux/man-pages/man7/capabilities.7.html)). Para el atacante, lo que importa es lo que se entregó de más.

*Diagrama: **Tres maneras de decidir un permiso.** En el control discrecional, la decisión la toma el dueño y se guarda en el objeto (la lista de quién puede); el riesgo es que cualquier programa de un usuario actúa con toda su autoridad. En el obligatorio, la política es del sistema y se aplica incluso a `root`; el costo es escribirla. En las capacidades, el permiso viaja con la referencia: se puede entregar solo lo necesario a cada programa, y se pierde por descuido si se entrega de más. Abajo, cómo se vería la misma pregunta («¿puede el servicio de la tienda leer `/etc/shadow`?») en cada uno.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/10-privilegios-y-aislamiento.html#10-diagrama-1))

Los tres modelos se combinan en un sistema real: una petición a un archivo pasa por los permisos de Unix (DAC), por la política de SELinux (MAC) y, si el programa recibió un descriptor ya abierto, por una capacidad. Basta con que una diga que no. También en las aplicaciones: el **control de acceso basado en roles** (*RBAC*, *role-based access control*) de [Backend](https://aaramirez.github.io/backend/11-autenticacion.html) es un DAC con una capa de indirección, el rol, entre el usuario y el permiso.

## Usuarios, grupos, permisos y `setuid` en Unix; tokens y ACL en Windows

En Unix cada proceso tiene un **identificador de usuario** (*uid*) y cada archivo, un propietario, un grupo y nueve bits de permiso (`rwxr-x---`). El uid `0` es `root`, que se salta casi toda comprobación. Los servicios de la tienda no deberían correr como `root`: el del curso corre como `tienda`, el usuario con uid `1001` que aparece en el `passwd` falso de la falla F5 del [capítulo 7](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html), con un directorio propio y sin intérprete de comandos de inicio (`/usr/sbin/nologin`). Si un atacante controla el proceso, lo único que tiene es eso: la cuenta `tienda`.

El problema es que a veces un usuario sin privilegios necesita hacer algo privilegiado, como cambiar su propia contraseña, que vive en un archivo que solo `root` puede escribir. Unix lo resuelve con el bit **`setuid`** (*set user ID*): un programa marcado con él se ejecuta con el uid de **su dueño**, no el de quien lo lanza (el mecanismo, con su uid real y su uid efectivo, está en [Sistemas operativos](https://aaramirez.github.io/sistemas-operativos/14-seguridad-del-sistema.html)). `/usr/bin/passwd` es de `root` con `setuid`, y `ls -l` lo muestra como `-rwsr-xr-x`. Es un permiso prestado, y un **préstamo es una superficie de ataque**: cada programa `setuid` de `root` es código que el atacante puede intentar llevar a hacer algo que su autor no previó.

En Windows el modelo es de otra familia con la misma idea. Cada proceso lleva un **token de acceso** (*access token*) con el **identificador de seguridad** (*SID*, *security identifier*) del usuario, los de sus grupos y sus **privilegios**, y los objetos tienen una **lista de control de acceso discrecional** (*DACL*, *discretionary access control list*); los detalles están en el mismo capítulo de [Sistemas operativos](https://aaramirez.github.io/sistemas-operativos/14-seguridad-del-sistema.html). Dos ideas importan para el atacante. Primera, el **control de cuentas de usuario** (*UAC*, *User Account Control*) hace que un administrador corra con un token «partido», con los privilegios recortados hasta que aprueba la ventana de elevación. Segunda, ciertos privilegios son casi equivalentes a ser administrador: quien puede suplantar a otro usuario (`SeImpersonatePrivilege`, que tienen por omisión las cuentas de servicio) ha sido, durante años, el camino típico para pasar de una cuenta de servicio a `SYSTEM`. Se ve con `whoami /priv`.

### Práctica (en la terminal): Mira tus propios permisos y qué podría hacer un programa que corriera con tu cuenta

Vas a mirar, de solo lectura, quién eres para el sistema, a qué grupos perteneces y qué privilegios tienes. Esto es lo que heredaría cualquier programa que corras, incluido uno malicioso. En Linux y macOS, `sudo -l` te puede pedir tu contraseña: si no quieres escribirla, omite esa línea.

```
# Windows (PowerShell)
whoami /user
whoami /groups
whoami /priv

# macOS y Linux
id
sudo -l
find /usr/bin /usr/sbin /bin /sbin -perm -4000 -type f
```

**Qué observar:** en Linux y macOS, `id` muestra tu uid, tu grupo principal y los adicionales: los permisos de todo lo que corras. `sudo -l` lista lo que puedes ejecutar como otro usuario; una entrada con `NOPASSWD` o con un programa capaz de abrir una terminal (un editor, un paginador) es un camino de escalada. El `find` lista los programas con `setuid` de dueño `root` en esos directorios: cuéntalos y busca `passwd` y `sudo` entre ellos; cada uno es código que se ejecuta como `root` a petición de cualquiera. En Windows, `whoami /groups` muestra el nivel de integridad y `whoami /priv` los privilegios del token; los que figuran como «Disabled» están en tu token pero apagados, y un programa puede encenderlos.

## Escalada de privilegios: binarios mal configurados, servicios y núcleo vulnerable

Entrar a una máquina casi nunca da el control. Es lo que ocurre en la tienda del curso: el atacante, que llegó por la falla F5 al `passwd` falso, tiene la cuenta `tienda` (uid 1001). Lo siguiente es la **escalada de privilegios** (*privilege escalation*): pasar de esa cuenta a una con más poder. Si pasa a otro usuario del mismo nivel es **horizontal**; si pasa a `root` o a `SYSTEM`, **vertical**. En ATT&CK (*Adversarial Tactics, Techniques, and Common Knowledge*, el catálogo público de tácticas y técnicas de atacantes de MITRE) es la táctica *Privilege Escalation*.

El atacante empieza por **enumerar**: quién es (`id`), qué puede ejecutar con `sudo -l`, qué programas tienen `setuid`, qué archivos y directorios puede escribir, qué tareas programadas corren como `root`, qué versión de núcleo hay (`uname -r`). Existen guiones que lo automatizan (LinPEAS es el más conocido) y una base de consulta pública, **GTFOBins**, que lista programas comunes y la manera de abusar de cada uno cuando están en `sudo` o con `setuid`. Las familias de caminos son cuatro.

**1. Un binario con `setuid` mal escrito.** Es el camino que recorre el laboratorio. En el Linux simulado hay un programa, `/usr/local/bin/respaldo`, de `root` con `setuid`, que el equipo de la tienda dejó para hacer copias. Su código, simplificado (no lo compilamos en este curso: se lee):

```
#include <stdlib.h>
#include <unistd.h>

int main(void) {
    setuid(0);   /* pasar a ser root de verdad (uid real, efectivo y guardado) */
    return system("tar czf /var/respaldos/tienda.tgz /srv/tienda");
}
```

`system` lanza un intérprete de comandos que busca `tar` **en la variable `PATH`**, la lista de directorios donde se buscan los programas, y esa variable la **controla quien invoca el programa**: el entorno se hereda. Si el atacante pone un directorio suyo (como `/tmp`) al principio del `PATH` y deja ahí un archivo ejecutable llamado `tar`, el programa de `root` ejecuta el del atacante, con `root`. El programa llama a `setuid(0)` antes porque los intérpretes como bash suelen devolver el uid efectivo al real al arrancar, y es un patrón típico en estos programas. Linux sanea el entorno de los programas con `setuid` (el cargador de bibliotecas quita variables como `LD_PRELOAD`, en lo que su manual llama modo de ejecución segura), pero **no toca `PATH`**: asegurarlo es trabajo del programa. Hay corrección doble, y las dos están en el laboratorio: no necesitar el `setuid` (el respaldo se programa con `cron` o con un servicio con un usuario de respaldo, sin salirse de su carpeta), o, si hace falta, invocar `/usr/bin/tar` con ruta absoluta, con `execv` en lugar de `system`, y con el entorno limpio.

*Diagrama: **La escalada por `PATH`, paso a paso.** (1) El atacante, como `tienda` (uid 1001), crea `/tmp/tar`, un script que abre una terminal, y pone `/tmp` primero en su `PATH`. (2) Ejecuta `/usr/local/bin/respaldo`: el núcleo, por el `setuid`, le da uid efectivo 0. (3) El programa llama `setuid(0)` y luego `system("tar …")`. (4) El intérprete busca `tar` recorriendo el `PATH` heredado y encuentra primero `/tmp/tar`. (5) Se ejecuta el `tar` del atacante, con uid 0. (6) El atacante tiene una terminal de `root`. Abajo, las dos correcciones: quitar el `setuid`, o ruta absoluta y entorno limpio.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/10-privilegios-y-aislamiento.html#10-diagrama-2))

**2. Un servicio o una tarea programada descuidada.** Una tarea de `cron` que corre como `root` un script que cualquiera puede escribir es una puerta: el atacante añade una línea y espera al próximo minuto. Lo mismo con una unidad de `systemd` que apunta a un ejecutable escribible, o, en Windows, un servicio cuya ruta con espacios no está entre comillas y el atacante crea un programa con el nombre justo en la carpeta correcta. La corrección es de permisos: lo que corre con más privilegio solo lo puede modificar quien ya lo tiene. El laboratorio incluye una tarea de este tipo, `/etc/cron.d/limpieza`.

**3. Credenciales expuestas.** Claves de SSH sin contraseña en un directorio personal, archivos de configuración con contraseñas, el historial de la terminal, un `sudo` con `NOPASSWD` sobre un programa que abre una terminal. No es una falla de código: es lo que alguien dejó a la vista, como el `secretos.env` de la falla F5.

**4. Un núcleo o un programa del sistema con una falla conocida.** El atacante busca el número de versión y lo compara con las vulnerabilidades publicadas. Hay casos famosos. **Dirty COW** (CVE-2016-5195, 2016; **CVE**, *Common Vulnerabilities and Exposures*, es el identificador público de cada vulnerabilidad) permitía a un usuario local escribir en memorias de solo lectura por una condición de carrera en el núcleo de Linux. **Dirty Pipe** (CVE-2022-0847, marzo de 2022) permitía a un usuario sin privilegios sobrescribir datos de archivos de solo lectura. **PwnKit** (CVE-2021-4034), en `pkexec`, un programa `setuid` de `root` de polkit que, según Qualys, tenía la falla desde su creación en mayo de 2009 y estaba instalado por omisión en las distribuciones principales. **Baron Samedit** (CVE-2021-3156) fue un desbordamiento de memoria en `sudo` mismo. Las cuatro tienen un puntaje **CVSS** 3.1 (*Common Vulnerability Scoring System*, sistema de puntuación de vulnerabilidades) de 7,0 u 7,8 en el **NVD** (*National Vulnerability Database*, la base de vulnerabilidades del gobierno de EE. UU.), con vector de ataque *local* (`AV:L`): no se explotan desde fuera, sino **después** de entrar. La defensa es la de siempre y no tiene truco: parchear, y tener el menor número de programas `setuid` posible.

> **Laboratorio interactivo: Escalada de privilegios en un Linux simulado: explora permisos y binarios `setuid` hasta llegar a *root*, y después corrige la configuración**
>
> Entras como `tienda` (uid 1001). Escribe comandos o pulsa los botones de ejemplo: `id`, `find / -perm -4000`, `ls -l /usr/local/bin`, `strings /usr/local/bin/respaldo`. Cuando encuentres el programa `respaldo`, arma tu propio `tar` en `/tmp`, ponlo primero en el `PATH` y ejecútalo: la terminal pasa a uid 0. También hay un segundo camino por una tarea de `cron`. Después elige una corrección en el menú (quitar el `setuid`, o usar ruta absoluta y entorno limpio), reinicia la máquina y repite el ataque: verás qué cambia en cada caso.
>
> Es un Linux simulado: solo entiende estos comandos (`help` los lista) y nada de lo que escribes se ejecuta de verdad. Entras como `tienda` (uid 1001), la cuenta del servicio. La máquina está parcheada: no hay camino por el núcleo.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/10-privilegios-y-aislamiento.html#10-lab-1

### Práctica (en la terminal): Resuelve los primeros niveles de Bandit en OverTheWire

*Bandit* es un juego público, hecho para practicar, con un servidor de OverTheWire al que te conectas por SSH con una cuenta por nivel. Cada nivel te enseña a mirar permisos, procesos y archivos que alguien dejó abiertos, con comandos como los de este capítulo. Lee las reglas de la página antes de empezar, juega solo en los niveles y no busques atajos fuera del juego. El primer nivel dice, con todas sus letras, cómo conectarse: usuario `bandit0`, contraseña `bandit0`, servidor `bandit.labs.overthewire.org`, puerto 2220. Windows 10 y 11 traen el cliente de SSH; en macOS y Linux ya viene.

```
ssh bandit0@bandit.labs.overthewire.org -p 2220
```

La contraseña de cada nivel está en el archivo o la pista que dice el nivel anterior; cada página (`https://overthewire.org/wargames/bandit/bandit1.html`, `bandit2.html`, y así) explica qué buscar y qué comandos pueden servir. Llega hasta donde llegues. Los primeros niveles son de lectura y permisos; el binario con `setuid` aparece hacia el nivel 19, y los programas que corren con permisos de otro usuario por una tarea programada, más adelante.

**Qué observar:** en los primeros niveles, cómo cada uno se resuelve leyendo lo que alguien dejó a la vista: un archivo con un nombre raro, un directorio escondido, una contraseña en un archivo que cualquiera puede leer. Si llegas al nivel 19, verás un binario con `setuid` que te presta los permisos de otro usuario, la idea del laboratorio anterior; y más adelante, programas que corren con permisos de otro usuario por una tarea programada, como la de `cron` de esta sección. Anota en cada nivel qué comando de este capítulo usaste (`id`, `ls -l`, `find -perm`) y qué principio habría evitado la falla: menor privilegio, valores por defecto seguros o no dejar secretos a la vista.

> **Un caso real.** Cuando se publicó PwnKit (CVE-2021-4034, enero de 2022), lo notable no era una técnica nueva: era un programa viejo, `pkexec`, que corría como `root` por `setuid` desde 2009 y que casi nadie recordaba tener. Servidores sin incidentes de red en años quedaban a un comando público de entregar `root` a cualquier cuenta local. Lo que habría reducido el daño era trabajo de antemano, no de ese día: imágenes mínimas sin `pkexec`, servicios con `NoNewPrivileges`, y una lista de los programas `setuid` que cada servidor debe tener, comparada con los que de verdad tiene.

## El problema del diputado confundido

Hay una clase de falla que no es de memoria ni de permisos mal puestos: es **un programa con autoridad al que se le pide, con palabras engañosas, que la use**. El caso original lo contó Norm Hardy en 1988 en «The Confused Deputy», y es de una empresa de tiempo compartido de los años setenta, Tymshare. Su compilador de Fortran tenía permiso para escribir en el directorio del sistema, donde guardaba sus estadísticas de uso en un archivo, `(SYSX)STAT`. Un usuario podía pedir al compilador un archivo de información de depuración y darle el nombre que quisiera. Algún usuario descubrió el nombre del archivo de **facturación**, `(SYSX)BILL`, que estaba en el mismo directorio, y se lo dio. El compilador pidió al sistema operativo abrir ese archivo para escribir, y el sistema, que veía una petición del compilador (que sí tenía permiso en ese directorio), la concedió. La facturación se perdió. El compilador no fue malicioso: fue un **diputado** (*deputy*) que actuó con **su** autoridad en favor de otro, **sin saber con cuál** de las dos autoridades hablaba.

> **Imagínalo así.** Una mensajera tiene la llave del archivo de la empresa. Un cliente le pide: «lleva este sobre a la carpeta del contrato 14». La carpeta resulta ser la de nóminas, a la que el cliente no puede entrar, pero ella sí. Ella no mintió ni quiso hacer daño: usó su permiso al servicio de alguien que no tenía el suyo. El problema no es la mensajera, sino que el sistema le permitió confundir **a quién** servía con **a qué** tenía acceso.

El patrón es universal y el curso ya lo encontró dos veces. En el **SSRF** (*server-side request forgery*, falsificación de petición del lado del servidor; la falla F4 del [capítulo 7](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html)), el servidor de la tienda es el diputado: está dentro de la red y puede hablar con el servicio de metadatos, el atacante no, y le pide «importa esta imagen» con una dirección que apunta al servicio interno. El servidor, con su autoridad de red, la pide y devuelve las credenciales. En el **CSRF** (*cross-site request forgery*, falsificación de petición entre sitios; F3), el diputado es el navegador, que adjunta por su cuenta la cookie de sesión a cualquier petición dirigida a la tienda, incluso a la que armó otra página. Y en un programa `setuid`, el diputado es el propio programa: lleva la autoridad de `root` y la presta a quien lo invoca, con el `PATH` y los argumentos que este quiera.

*Diagrama: **El diputado confundido, en 1988 y en la tienda.** A la izquierda, el caso de Hardy: el usuario le da al compilador el nombre `(SYSX)BILL`, el compilador (que tiene permiso de escribir en ese directorio) lo abre y sobrescribe la facturación. A la derecha, el SSRF de la tienda: el atacante pide importar una imagen desde `http://127.0.0.1:8081/latest/meta-data/…`; el servidor de la tienda, que sí puede hablar con el servicio de metadatos, lo hace y devuelve las credenciales. En ambos, el diputado tiene una autoridad que el solicitante no tiene, y el sistema no distingue para quién la usa.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/10-privilegios-y-aislamiento.html#10-diagrama-3))

Hardy sacó la lección que lo hizo defensor de las capacidades: el fallo viene de separar **designar** un objeto (el nombre de un archivo, una URL) de **tener autoridad** sobre él. Si el usuario hubiera entregado al compilador un descriptor del archivo de depuración (una capacidad), el compilador solo habría podido escribir **en eso**, y nada de lo suyo habría quedado en juego. Las defensas prácticas siguen la misma idea: **pasar el objeto y no el nombre**; que el diputado ejecute con la autoridad **de quien pide** y no con la suya (un servidor que usa el token del usuario, no el suyo, para hablar con otro servicio); restringir lo que el diputado puede alcanzar (en la red del [capítulo 9](https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html), el cortafuegos que no deja al servidor web llegar a un servicio de metadatos que está en otro equipo; y, si el servicio escucha en la propia máquina, la lista de destinos permitidos de la aplicación); y exigir que la petición lleve prueba de quién la inicia (el token CSRF). Las nubes públicas tienen este problema con nombre propio, *confused deputy*, cuando un servicio con acceso a las cuentas de muchos clientes es engañado por uno para tocar la de otro, y lo resuelven con identificadores que el cliente debe aportar.

## Aislar: procesos, contenedores, máquinas virtuales y *sandbox* del navegador

Hasta aquí las defensas evitan que el atacante consiga más. Pero la pregunta realista es qué pasa **cuando lo consigue**, y la respuesta es **aislar** (*isolation*, *sandboxing*): partir el sistema en compartimentos para que lo que cae en uno no arrastre a los demás. Es el principio del casco de un barco, dividido en secciones estancas. Hay cinco niveles, de más débil a más fuerte, y cada uno pone la frontera en un sitio distinto:

- **Proceso.** Todo sistema operativo aísla procesos entre sí: cada uno tiene su espacio de direcciones y su uid. Es la frontera más antigua y barata, pero todos los procesos comparten el núcleo y el sistema de archivos, y el atacante que tiene un proceso ve lo que ese uid pueda ver.
- **Proceso encerrado** (*sandbox*). Al proceso se le quitan permisos que no necesita, con las herramientas de la sección siguiente (seccomp, AppArmor, SELinux). El navegador es el ejemplo más conocido: Chrome corre cada pestaña y cada sitio en un proceso aparte, con un nivel de privilegios mínimo, y comunica los resultados al proceso principal por canales controlados. Desde 2018, tras el descubrimiento de Spectre, el aislamiento por sitio es la regla ([descripción de Chromium](https://www.chromium.org/Home/chromium-security/site-isolation/)).
- **Contenedor.** Un contenedor es un proceso (o varios) al que el núcleo le da una vista propia del sistema: **espacios de nombres** (*namespaces*) para que vea sus propios procesos, su red y su sistema de archivos, y **grupos de control** (*cgroups*) para limitar cuánta memoria y procesador usa. Lo que el lector necesita saber aquí es que un contenedor **comparte el núcleo con el anfitrión**: una falla del núcleo lo cruza, y un error en el motor de contenedores también (el CVE-2019-5736 de `runc`, de febrero de 2019, permitía a quien ya era `root` dentro de un contenedor sobrescribir el `runc` del anfitrión; el CVE-2024-21626, de enero de 2024, fue una fuga de descriptor en `runc`). Los espacios de nombres y los grupos de control por dentro están en [Sistemas operativos](https://aaramirez.github.io/sistemas-operativos/13-virtualizacion-y-contenedores.html), y la construcción de imágenes mínimas, en [DevOps](https://aaramirez.github.io/devops/04-contenedores.html); este curso no te pide instalar nada.
- **Máquina virtual.** Un hipervisor da a cada máquina su propio **núcleo** sobre hardware simulado. Para escapar, el atacante necesita una falla en el hipervisor o en un dispositivo virtual, una superficie mucho más pequeña que todo un núcleo, y por eso los proveedores de nube separan a los clientes con máquinas virtuales. Intermedios modernos: **Firecracker**, una máquina virtual mínima de arranque en milisegundos pensada para funciones y contenedores de terceros, y **gVisor**, un núcleo escrito en espacio de usuario que atiende las llamadas al sistema del contenedor sin pasarlas al núcleo del anfitrión.
- **Máquina separada.** Cuando nada debe compartir ni hardware (los ataques de ejecución especulativa de 2018, Spectre y Meltdown, mostraron que hasta ahí hay filtraciones), hay que usar máquinas físicas distintas.

*Diagrama: **Capas de aislamiento, de afuera hacia adentro.** El hardware contiene al hipervisor; este, a las máquinas virtuales, cada una con su núcleo; dentro del núcleo, los contenedores comparten el núcleo y se separan por espacios de nombres; dentro de cada uno, el proceso de la tienda con su filtro de llamadas al sistema. Las flechas muestran hasta dónde llega una falla según dónde esté: una de la aplicación se queda en el proceso; una del núcleo cruza los contenedores pero no la máquina virtual; una del hipervisor cruza las máquinas.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/10-privilegios-y-aislamiento.html#10-diagrama-4))

La regla de oro del aislamiento es que **ninguna capa debe ser la única**. Un contenedor se endurece corriendo como usuario sin privilegios, sin `--privileged`, sin el socket del motor montado dentro, con el sistema de archivos de solo lectura y con las capacidades que no use recortadas; y se pone, si lo que contiene es de dudosa confianza, dentro de una máquina virtual. Y aislar no segmenta la red: un proceso encerrado sigue pudiendo llamar al servicio de metadatos si la red se lo permite. Si el servicio está en otro equipo, lo cierra el cortafuegos del [capítulo 9](https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html); si escucha en la propia máquina no hay frontera de red que filtrar, y mandan la lista de destinos permitidos de la aplicación y, en una nube real, IMDSv2 (*Instance Metadata Service* versión 2) con su límite de saltos, que explica el [capítulo 7](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html).

> **Laboratorio interactivo: Capas de aislamiento: lanza el mismo exploit dentro de un proceso, un contenedor y una máquina virtual simulados y mira hasta dónde llega**
>
> Elige una capa de aislamiento (de un proceso sin más hasta un contenedor endurecido dentro de una máquina virtual) y un exploit (una falla de la aplicación sola, o encadenada con un `setuid` mal configurado, una falla del núcleo, una del motor de contenedores o una del hipervisor). La lista muestra qué alcanza el atacante: los datos de la tienda, archivos o procesos de otros servicios, la red interna, `root` en el entorno, `root` en el anfitrión y las demás máquinas. Activa la segmentación de red o el filtro seccomp para ver qué cierra cada defensa, y abre la matriz completa para comparar las 30 combinaciones.
>
> Es un modelo didáctico, no una medición. Los casos reales: Dirty Pipe (CVE-2022-0847, marzo de 2022) es una falla del núcleo que un contenedor comparte con el anfitrión; el CVE-2019-5736 de `runc` (febrero de 2019) necesitaba ser root dentro del contenedor; un escape de máquina virtual exige una falla del hipervisor o de un dispositivo virtual, rara y valiosa. La segmentación de red y el filtro seccomp se aplican donde la capa los tiene.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/10-privilegios-y-aislamiento.html#10-lab-2

## SELinux, AppArmor y seccomp

Las tres herramientas de Linux que encierran a un proceso por dentro están explicadas en [Sistemas operativos](https://aaramirez.github.io/sistemas-operativos/14-seguridad-del-sistema.html). Aquí se miran como contención: qué le quitan al atacante que ya controla el proceso.

**seccomp** (*secure computing*) deja al proceso instalar un filtro sobre sus propias **llamadas al sistema**: la lista de las pocas que puede hacer. Un servidor web no necesita `mount`, ni `ptrace`, ni cargar módulos del núcleo, y un filtro que las niega vuelve inalcanzable gran parte del núcleo para el atacante, incluidas muchas fallas del núcleo que se disparan con una llamada poco común. El perfil por omisión de Docker, según su documentación, deshabilita unas 44 llamadas de más de 300. Un filtro, sin embargo, solo cierra lo que anticipa: una falla que se alcance con una llamada permitida, como las de `pipe` y `splice`, sigue ahí.

Con **AppArmor** (perfiles por ruta) y **SELinux** (etiquetas, como `httpd_t`), un servicio web comprometido, aunque sea `root`, sigue encerrado en su perfil o en su etiqueta. El interés para este capítulo es que **MAC contiene a `root`**: el programa `respaldo` del laboratorio, con un perfil de AppArmor que solo le permitiera ejecutar `/usr/bin/tar` y leer `/srv/tienda`, no habría podido ejecutar el `tar` falso del atacante aun siendo `root`. Un perfil simplificado (con `/bin` enlazado a `/usr/bin`, como en las distribuciones modernas, AppArmor evalúa la ruta resuelta, y por eso se escribe `/{usr/,}bin/dash`):

```
/usr/local/bin/respaldo {
  #include <abstractions/base>
  capability setuid,
  /usr/bin/tar rix,
  /{usr/,}bin/dash rix,
  /srv/tienda/** r,
  /var/respaldos/** rw,
}
```

Y para los servicios del día a día, **systemd** trae el mismo menú en forma de directivas, la manera más barata de endurecer un servicio sin escribir un perfil. La unidad de la tienda, con las opciones de sandbox más útiles:

```
[Service]
User=tienda
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/var/lib/tienda
CapabilityBoundingSet=
RestrictAddressFamilies=AF_INET AF_UNIX
SystemCallFilter=@system-service
```

`NoNewPrivileges=yes` hace que ni un `setuid` ni las capacidades de archivo den más permisos al proceso y a sus hijos: **cierra de raíz la escalada del laboratorio**, y también las de cualquier programa `setuid` que el proceso comprometido intente ejecutar. Solo cubre al servicio y a sus descendientes: quien entra por una sesión ajena a la unidad (otra cuenta, una sesión SSH) no queda cubierto. `ProtectSystem=strict` deja todo el sistema de archivos de solo lectura salvo lo que se declare. `systemd-analyze security tienda.service` puntúa la exposición de una unidad de 0 (segura) a 10 (expuesta) y dice qué directiva falta.

## Confianza cero: nunca confiar por estar adentro

El modelo clásico de seguridad de red es el **castillo con foso**: un perímetro duro (el cortafuegos, la VPN) y, adentro, confianza. Es el modelo que el atacante del incidente usó: entra por una falla de la web, y desde ahí todo lo que ve la red interna le parece de fiar, porque está adentro. El **modelo de confianza cero** (*zero trust*) parte de lo contrario: **estar en la red no da ningún permiso**. Cada petición, venga de donde venga, se autentica y se autoriza por separado, con la identidad de quien pide y el estado de su equipo, y con el menor privilegio posible.

Sus ideas vienen de la propuesta de Google llamada **BeyondCorp**, publicada en 2014, que quitó el privilegio por estar en la red corporativa y llevó el acceso a las aplicaciones a identidades y dispositivos, y se formalizaron en la publicación especial NIST SP 800-207, de agosto de 2020. Sus principios, en palabras de ese documento y sin ser un producto que se compre: ninguna confianza implícita por la ubicación de red; todo recurso se pide y se autoriza de forma individual y por sesión; la política considera identidad, dispositivo y contexto; y se asume que la red **ya está comprometida**.

*Diagrama: **Castillo con foso y confianza cero.** A la izquierda, un perímetro: el cortafuegos decide quién entra y, una vez adentro, el servidor web habla con la base de datos y con todo lo demás sin más preguntas; el atacante que cae en un servidor recorre la red entera. A la derecha, confianza cero: cada flujo pasa por un punto de decisión que comprueba quién pide (usuario o servicio), desde qué equipo y para qué recurso; el servidor web comprometido solo puede hacer lo que su identidad permite, que es consultar la base de datos de la tienda.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/10-privilegios-y-aislamiento.html#10-diagrama-5))

Aplicado a la tienda, lo que cambia es concreto. El administrador no «entra a la red» con una VPN que le da alcance a todo: pasa por el bastión con segundo factor y con permisos de corta duración. La base de datos no confía en que quien le habla desde `10.0.1.10` es la tienda por su dirección: exige una identidad de servicio (un certificado de cliente, TLS mutuo o *mutual TLS*, donde los dos extremos presentan certificado) y le da solo los permisos de esa identidad. Las credenciales de la nube son de corta duración y se piden con un token de sesión que el servicio de metadatos exige, de modo que la SSRF ya no basta. Y todo queda registrado, para el [capítulo 12](https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html). Es **mínimo privilegio aplicado a la red**, que cierra el círculo: el [capítulo 9](https://aaramirez.github.io/seguridad-informatica/09-seguridad-de-redes.html) segmenta, y este exige que, aun dentro de cada segmento, nadie se crea sin pedirlo.

## La idea clave

Un sistema seguro asume que algo caerá y hace que la caída sea barata. **Control de acceso** para que cada sujeto tenga solo lo que necesita (y la política que no depende del dueño cuando importa); **escalada** como la pregunta del atacante a cada permiso de sobra: un `setuid`, una tarea de `cron` escribible, un núcleo sin parchar; **diputados** vigilados, porque un programa con autoridad usada por otro es una puerta; **aislamiento** en capas (proceso encerrado, contenedor endurecido, máquina virtual) para que una falla cueste un proceso y no la máquina; y **confianza cero**: estar adentro de la red no da permiso para nada.

## Pruébate

### Pruébate

- **¿Por qué un proceso de la tienda comprometido tiene toda la autoridad de su usuario, y qué modelo de control de acceso evita que un programa honrado preste esa autoridad a quien no debe?**
  Respuesta: Porque en el control discrecional un proceso hereda todos los permisos de su usuario, y no distingue a quién sirve. Las capacidades lo evitan al pasar solo la referencia necesaria, y el control obligatorio al aplicar una política del sistema, que ni el dueño ni `root` pueden cambiar.
- **En el programa `respaldo`, ¿por qué el atacante controla qué `tar` se ejecuta si el programa es de `root`?**
  Respuesta: Porque `system("tar …")` busca `tar` en `PATH`, y el `PATH` se hereda del entorno del que invoca. Linux sanea variables como `LD_PRELOAD` en un `setuid`, pero no `PATH`. Se corrige con ruta absoluta y entorno limpio, o quitando el `setuid`.
- **¿Qué tienen en común el compilador de Tymshare, el SSRF de la tienda y un programa `setuid` con un `PATH` hostil?**
  Respuesta: Los tres son diputados confundidos: un programa con una autoridad que el solicitante no tiene la usa por pedido suyo, sin distinguir si la autoridad es la suya o la de quien pide. La defensa es pasar el objeto (capacidad) y no el nombre, o ejecutar con la autoridad de quien pide.
- **¿Por qué un contenedor no es una frontera tan fuerte como una máquina virtual?**
  Respuesta: Porque el contenedor comparte el núcleo con el anfitrión: una falla del núcleo, o del motor que lo crea, lo cruza. La máquina virtual lleva su propio núcleo, y para escapar hace falta una falla del hipervisor o de un dispositivo virtual, una superficie mucho menor.
- **¿Qué cambia con `NoNewPrivileges=yes` respecto de la escalada por `setuid`?**
  Respuesta: El proceso y sus hijos ya no pueden ganar privilegios al ejecutar un programa con `setuid` o con capacidades de archivo, así que el atacante puede ejecutar `respaldo`, pero no como `root`.

## Para investigar

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué son los modelos de Biba y de Clark y Wilson, y qué problema de integridad resuelven que Bell y LaPadula no?
   Pista: busca «Biba integrity model no write up» y «Clark-Wilson integrity model».
2. ¿Qué es una condición de carrera de tipo TOCTOU (*time of check to time of use*) y cómo hace que un programa `setuid` pueda ser engañado?
   Pista: busca «TOCTOU setuid access() symlink race».
3. ¿Qué son los espacios de nombres de usuario (*user namespaces*) y qué riesgos y beneficios tienen para los contenedores sin `root`?
   Pista: busca `user_namespaces(7)` y «rootless containers».
4. ¿Qué es Landlock y en qué se diferencia de seccomp y de AppArmor para encerrar un proceso sin necesitar ser `root`?
   Pista: busca «Landlock LSM unprivileged sandboxing».

## Para saber más

### Para saber más

- [GTFOBins](https://gtfobins.github.io/) · programas comunes de Unix y la manera de abusar de cada uno cuando están en sudo o con setuid, en inglés
- [The Confused Deputy (Hardy, 1988)](http://cap-lore.com/CapTheory/ConfusedDeputy.html) · el artículo original, corto y legible, en inglés
- [NIST SP 800-207: arquitectura de confianza cero](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207.pdf) · los principios y el modelo lógico, en inglés
- [Perfil seccomp por omisión de Docker](https://docs.docker.com/engine/security/seccomp/) · qué llamadas bloquea y cómo cambiarlo, en inglés
- [Bandit, de OverTheWire](https://overthewire.org/wargames/bandit/) · el juego de la práctica, para aprender permisos y archivos, en inglés
- [Advisory de Qualys sobre PwnKit](https://www.qualys.com/2022/01/25/cve-2021-4034/pwnkit.txt) · cómo se encontró y por qué estuvo más de doce años, en inglés
