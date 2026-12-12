---
titulo: "Encontrar fallas: análisis de código, sanitizadores y *fuzzing*"
curso: "Seguridad informática"
posicion: "Capítulo 06 de 14"
url: https://aaramirez.github.io/seguridad-informatica/06-analisis-y-fuzzing.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Encontrar fallas: análisis de código, sanitizadores y *fuzzing*

*Los capítulos anteriores empezaban con la falla ya puesta: «aquí hay un desbordamiento, explótalo». En la vida real nadie te avisa dónde está. Este capítulo trata del oficio de encontrarla antes que el atacante, con cinco herramientas que se complementan: leer el código con ojo de atacante, análisis estático y de contaminación, sanitizadores que gritan en el instante en que la memoria se corrompe, fuzzers que prueban millones de entradas, y ejecución simbólica, que en vez de probar entradas las despeja con un solucionador. Todo se practica sobre un analizador de cupones de la tienda del curso que falla con una entrada concreta, y sobre la propia tienda, para ver con cifras qué encuentra cada técnica y qué deja pasar.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/seguridad-informatica/06-analisis-y-fuzzing.html.

El material de Computación está en proceso de curado: puede tener errores.

## Revisión de código con ojo de atacante: fuentes, sumideros y fronteras

El capítulo [3](https://aaramirez.github.io/seguridad-informatica/03-errores-de-memoria.html) mostró qué es un desbordamiento, y el [5](https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html) cómo se encarece explotarlo. Falta la pregunta del equipo de la tienda: ¿**dónde están** las fallas de las que ni sabemos? La respuesta más barata es la más antigua: que una persona lea el código. Pero leer todo, línea por línea, no escala, y por eso la revisión con ojo de atacante parte de tres ideas.

> **Imagínalo así.** Un inspector de edificios no revisa cada ladrillo: mira **por dónde entra la gente** (puertas, ventanas, la ventilación), **qué hay detrás** de cada entrada (la caja fuerte, el cuarto eléctrico) y si en el camino hay un control. Una revisión de código con ojo de atacante hace lo mismo con tres nombres: **fuentes** (*sources*), por donde entra un dato que el atacante controla; **sumideros** (*sinks*), operaciones peligrosas que no deberían recibir datos sin revisar; y **fronteras de confianza** (*trust boundaries*), las líneas del modelo de amenazas del [capítulo 2](https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html) que el dato cruza.

Una **fuente** es cualquier dato que no escribió el programador: parámetros de la URL, cuerpo de una petición, cabeceras (la cookie, el `User-Agent`), archivos subidos, variables de entorno, la entrada estándar, una fila de la base de datos que otro usuario escribió, el nombre de un archivo en disco. Un **sumidero** es el lugar donde el dato produce efecto: una consulta SQL (*Structured Query Language*), una llamada al intérprete de comandos (`system`, `subprocess` con `shell=True`), `eval`, la salida HTML (la página que se manda al navegador), la ruta de un archivo que se abre, la URL que el servidor va a pedir, la deserialización (`pickle.loads`), y en C todo lo que copia o formatea: `memcpy` con un largo que viene de la entrada, `strcpy`, `sprintf`, `printf(dato)`. El método:

1. **Haz la lista de entradas**: cada ruta, cada función que lee de afuera. Es la superficie de ataque del capítulo 2, ahora en forma de archivos y líneas.
2. **Busca los sumideros** con búsqueda de texto: `grep -n "execute(\|system(\|memcpy(\|urlopen(\|open("` es un comienzo que rinde más de lo que parece.
3. **Sigue el dato hacia atrás**: desde cada sumidero, ¿de dónde sale lo que recibe? ¿Pasa por una validación que el atacante no puede saltar? ¿La validación es del tipo correcto (una lista de lo permitido, o una lista de lo prohibido que siempre se queda corta)?
4. **Pregunta por los bordes**: largo cero, largo máximo, un número negativo, un número enorme, un campo repetido, la codificación rara. Un largo que se verifica contra la *entrada* pero no contra el *destino* es el error del analizador que usarás en este capítulo.
5. **Pregunta por la autorización**, que ninguna herramienta puede responder: la función que entrega un pedido, ¿comprueba que el pedido es de quien lo pide? Es la falla F6 de la tienda, y está escrita en una sola condición de `api_pedido`, en `tienda_lab.py`.

Con esa lista, el binario de la tienda se lee en un minuto: la entrada llega por `read(0, entrada, ...)` en `main` (fuente); el sumidero es `memcpy(nombre, entrada, largo)` sobre un `nombre` de 32 bytes (puesto en ceros, pero sin ningún control del largo), y `printf(nombre)` es otro. Y `tienda_lab.py` se lee con la misma receta: las ocho fallas del curso son ocho pares fuente-sumidero (o, en F6 y F8, una verificación que falta o está mal pensada). Hay más detalles sobre cómo organizar una revisión en [Ingeniería de software](https://aaramirez.github.io/desarrollo-de-aplicaciones/10-revision-de-codigo.html); aquí interesa lo propio de seguridad: una revisión cuyo mapa son las fronteras de confianza.

## Análisis estático (SAST) y análisis de contaminación (*taint*)

Leer es caro y se cansa. Las herramientas de **análisis estático de seguridad** (*static application security testing*, SAST) leen el código **sin ejecutarlo** y buscan patrones peligrosos. Hay tres generaciones, cada una más cara y más precisa:

- **Búsqueda de patrones**: «aparece `hashlib.md5`», «hay una llamada a `strcpy`». Es lo que hacen `bandit` (para Python) y las reglas simples de Semgrep.
- **Análisis sobre el árbol sintáctico** (*abstract syntax tree*, AST): entiende la estructura (que una cadena `f"..."` contiene variables), no solo el texto.
- **Análisis de flujo de datos y de contaminación** (*taint analysis*): marca los datos que vienen de una fuente como «contaminados» (*tainted*), sigue cómo se propagan por asignaciones, llamadas y retornos, y avisa si llegan a un sumidero **sin pasar por un sanitizador** (una función que limpia el dato para ese sumidero). CodeQL y Semgrep (en sus modos avanzados) lo hacen. La contaminación también se puede seguir **en ejecución**: Perl trae desde hace décadas un modo de contaminación (`-T`) donde usar un dato externo en un comando es un error.

*Diagrama: **El parámetro `q` de `/buscar`, de la fuente a los sumideros.** La fuente es `parse_qsl` sobre la URL, en `do_GET` de `tienda_lab.py`. El dato viaja sin validar por `q.get("q", "")` hasta `buscar(texto)`. De ahí salen tres ramas: la consulta SQL armada con texto (alcanzada: es la falla F1), la salida HTML por `esc(texto)`, que en el modo vulnerable no codifica (alcanzada: *cross-site scripting* (XSS) reflejado, el texto vuelve a la página como código), y el atributo `value` con `html.escape`, que sí codifica (el recorrido se corta ahí). La defensa de cada sumidero es distinta.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/06-analisis-y-fuzzing.html#06-diagrama-2))

El análisis de contaminación enseña tres cosas que el laboratorio hace ver. **Una**: un mismo dato llega a varios sumideros y cada uno exige su propia defensa; `html.escape` es un sanitizador para HTML y no hace nada contra una inyección SQL. **Dos**: el dato puede **guardarse y volver** (una reseña entra por un `INSERT` parametrizado, perfectamente seguro, y sale en la página del producto de otro usuario: XSS almacenado (el mismo ataque, pero guardado en la base), [capítulo 7](https://aaramirez.github.io/seguridad-informatica/07-inyeccion-y-web.html)); un buen analizador sigue la contaminación a través de la base de datos. **Tres**: la regla «sanitizador» depende del contexto; un dato codificado para HTML sigue siendo peligroso dentro de un atributo sin comillas, un `<script>` o una URL.

> **Laboratorio interactivo: Fuentes y sumideros: marca un dato del usuario y sigue su contaminación por el código hasta una consulta SQL**
>
> Elige una fuente (empieza con `q` en GET /buscar) y pulsa «Paso» para seguir la contaminación, función por función, por `tienda_lab.py`: la fuente, los pasos intermedios y los sumideros. La consulta SQL de `buscar` queda alcanzada (es la falla F1) y también el HTML de la misma función; el atributo `value` ya estaba codificado. Activa «D1: consulta parametrizada» y la rama SQL pasa a bloqueada; activa «D2: codificar la salida» y se cierra la de HTML, pero el SQL sigue ahí si no pusiste D1. Prueba las demás fuentes: la reseña y la dirección entran por consultas ya parametrizadas pero reaparecen en el HTML (XSS almacenado); la URL de importar-imagen llega a `urlopen`; el nombre de archivo, al recorrido de rutas; y la cookie decide quién eres.
>
> Cada fila es una línea de `tienda_lab.py` en modo vulnerable y, a la izquierda, el nombre de la función donde está (los números de línea cambian con cada versión del archivo, por eso no se usan). Marcado en cálido: dato del atacante. En verde: el recorrido se corta, sea porque la defensa está puesta o porque el código ya la trae. Observa que cada defensa protege un sumidero y no al dato: `html.escape` no ayuda con SQL.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/06-analisis-y-fuzzing.html#06-lab-2

Los analizadores tienen un límite que conviene saber con números. Al escribir este capítulo se corrieron `bandit` y Semgrep sobre `tienda_lab.py`, que tiene ocho fallas conocidas, y la práctica te deja repetirlo:

### Práctica (en la terminal): Corre `bandit` y Semgrep sobre `tienda_lab.py` y cuenta cuántas de las ocho fallas encuentran

Vas a analizar la tienda sin ejecutarla. Hace falta Python 3.9 o más nuevo. `bandit` es un analizador de seguridad para Python; Semgrep es un motor de reglas que baja los conjuntos de reglas públicos del registro de Semgrep (necesita conexión; `--metrics=off` evita enviar estadísticas de uso). Todo es de solo lectura y sobre un archivo tuyo. En Windows, el `PYTHONUTF8` evita errores de codificación al imprimir.

```
# Windows (PowerShell)
New-Item -ItemType Directory -Force seguridad | Out-Null
Set-Location seguridad
python -m venv .venv
.venv\Scripts\Activate.ps1
$env:PYTHONUTF8 = "1"
curl.exe -O https://aaramirez.github.io/seguridad-informatica/codigo/tienda_lab.py
pip install bandit semgrep
bandit tienda_lab.py
semgrep scan --config p/python --metrics=off tienda_lab.py
semgrep scan --config p/security-audit --metrics=off tienda_lab.py

# macOS y Linux
mkdir -p seguridad
cd seguridad
python3 -m venv .venv
source .venv/bin/activate
curl -O https://aaramirez.github.io/seguridad-informatica/codigo/tienda_lab.py
pip install bandit semgrep
bandit tienda_lab.py
semgrep scan --config p/python --metrics=off tienda_lab.py
semgrep scan --config p/security-audit --metrics=off tienda_lab.py
```

**Qué observar:** en la versión del curso al escribir esto, `bandit` entrega cuatro avisos: el hash MD5 (*Message Digest 5*, rápido y antiguo) de las contraseñas (B324, severidad alta: es la falla F7), la consulta armada con texto (B608, severidad media y confianza baja: es la F1), el `urlopen` con una URL variable (B310: es la F4) y una «contraseña» escrita en el código que en realidad es el token falso de ejemplo (un falso positivo). Semgrep con `p/python` avisa solo del MD5; con `p/security-audit`, solo del `urlopen`. Es decir: entre las dos herramientas se asoman **tres de las ocho fallas** (F1, F4 y F7), y ninguna ve la XSS (F2), el CSRF (F3), el recorrido de rutas (F5), la autorización rota (F6) ni la sesión falsificable (F8). Las reglas cambian con el tiempo, así que tus números pueden diferir (y los números de línea que imprimen las herramientas cambian con cada versión del archivo), pero el patrón no: las herramientas conocen las **funciones de las bibliotecas** (`hashlib.md5`, `urlopen`), no la función `consultar` de la tienda, y no entienden de lógica de negocio ni de permisos.

Eso no vuelve inútil al análisis estático: encuentra de forma barata, y en cada cambio de código, muchas fallas de patrón (contraseñas escritas en el código, funciones peligrosas, cifrados débiles). Se integra en la entrega continua ([DevOps](https://aaramirez.github.io/devops/03-integracion-continua.html) explica cómo) y se complementa con lo que sigue. Sus límites se llaman **falsos positivos** (avisa de algo que no es una falla: el token de ejemplo) y **falsos negativos** (calla ante una falla real: seis de las ocho). Un equipo que mide ambos sabe cuánto confiar.

## Sanitizadores: AddressSanitizer, UndefinedBehaviorSanitizer y compañía

Un error de memoria muchas veces **no se nota**: escribir un byte de más en la pila puede no romper nada visible, hasta el día que sí. El capítulo 3 lo vio: el desbordamiento pisa algo, el programa sigue. Los **sanitizadores** (*sanitizers*) son detectores que el compilador instala dentro del programa para que grite **en el instante** en que ocurre. Se activan al compilar con `-fsanitize=…`, y los trae GCC (*GNU Compiler Collection*) y Clang:

- **AddressSanitizer** (*ASan*, `-fsanitize=address`): desbordamientos en la pila, el montículo y las variables globales, uso tras liberar, doble liberación y (en Linux) fugas de memoria.
- **UndefinedBehaviorSanitizer** (*UBSan*, `-fsanitize=undefined`): lo que el lenguaje deja «indefinido»: desbordamiento de enteros con signo, desplazamientos inválidos, desreferenciar un puntero nulo, accesos desalineados, índices fuera de un arreglo de tamaño conocido.
- **MemorySanitizer** (*MSan*, `-fsanitize=memory`, solo en Clang): lectura de memoria que nunca se inicializó.
- **ThreadSanitizer** (*TSan*, `-fsanitize=thread`): carreras de datos entre hilos.

Ninguno viene solo: ASan y TSan no se pueden combinar entre sí. En la práctica, el dúo habitual es `-fsanitize=address,undefined -g -fno-omit-frame-pointer`, para que el informe traiga archivo y línea.

*Diagrama: **Cómo ve ASan un desbordamiento.** La memoria se divide en bloques de 8 bytes, y cada uno tiene un byte de **sombra** que dice cuántos de sus bytes se pueden usar (00 = todos; 01 a 07 = solo los primeros; `fa` = zona prohibida; `fd` = ya liberado). El compilador deja **zonas prohibidas** (*redzones*) a cada lado de cada variable de la pila. Antes de cada acceso inserta una lectura de la sombra y una comparación. Una copia de 10 bytes en `lote[8]` toca la zona prohibida y ASan informa `stack-buffer-overflow` con la línea exacta, sin esperar a que la función vuelva.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/06-analisis-y-fuzzing.html#06-diagrama-3))

La diferencia con el canario del capítulo 5 es de fondo: el **canario** es una defensa de producción que detecta una escritura *después*, al volver de la función, y solo si cruzó un valor; **ASan** es una herramienta de prueba que detecta la lectura o escritura mala *en el acceso*, aunque no pise nada importante. Y su costo es otro: Serebryany, Bruening, Potapenko y Vyukov, en el artículo original de ASan (USENIX ATC, 2012), miden una lentitud promedio del 73 %, y la memoria también sube. Por eso se usan en pruebas, integración continua y *fuzzing*, no en producción, salvo variantes pensadas para eso (como HWASan en ARM, *Advanced RISC Machines*, la arquitectura de la mayoría de los teléfonos: pone etiquetas por software en los bits altos del puntero, que el procesador de 64 bits ignora al direccionar, el *Top Byte Ignore*). Y detectan solo lo que **se ejecuta**: un error en un camino que ninguna prueba recorre pasa en silencio. De ahí la siguiente sección: los sanitizadores son los ojos; el *fuzzer*, las manos que recorren los caminos.

## *Fuzzing* a ciegas y guiado por cobertura: AFL++ y libFuzzer

El **fuzzing** (*fuzz testing*) consiste en alimentar a un programa con entradas generadas automáticamente, miles por segundo, hasta que algo se rompe. El origen es de Barton Miller y sus estudiantes de la Universidad de Wisconsin, que probaron a darles bytes al azar a las utilidades de UNIX («An Empirical Study of the Reliability of UNIX Utilities», *Communications of the ACM*, diciembre de 1990): una fracción importante de los programas se cayó o se colgó. El nombre es suyo, y la técnica a ciegas todavía sirve de punto de partida.

El problema de la entrada totalmente al azar lo muestra el analizador de cupones de la tienda del curso, que tiene una falla a propósito. El código (el mismo de la práctica de abajo) acepta el formato `CUP-<tipo>-<descuento>-<largo>-<lote>`, por ejemplo `CUP-P-15-04-AB12`, un cupón de tipo porcentaje del 15 % con un lote de 4 bytes:

```
int analizar_cupon(const uint8_t *d, size_t n) {
    char lote[8];
    if (n < 12) return -1;
    if (memcmp(d, "CUP-", 4) != 0) return -1;
    /* ... tipo P o F, guiones y dígitos ... */
    size_t largo = (d[9] - '0') * 10 + (d[10] - '0');
    if (n - 12 < largo) return -1;      /* el lote cabe en la entrada... */
    memcpy(lote, d + 12, largo);        /* ...pero no se verifica que quepa en lote[8] */
    /* ... */
}
```

Un largo de 9 o más con suficientes bytes detrás desborda `lote`. Para llegar ahí, una entrada tiene que abrir **diez compuertas** seguidas, y un fuzzer a ciegas no sabe que existen: probar el prefijo `CUP-` de cuatro bytes, a ciegas, es acertar una de $256^4 = 4.294.967.296$ posibilidades por intento. La mejora decisiva se llama **cobertura** (*coverage*).

El **fuzzing guiado por cobertura** (*coverage-guided fuzzing*) compila el programa con **instrumentación**: cada rama del código anota en una tabla compartida que fue recorrida. El fuzzer mantiene un **corpus** (el conjunto de entradas interesantes), elige una, la **muta** (cambia bits y bytes, inserta, borra, empalma con otra, usa palabras de un diccionario), ejecuta el programa y mira la tabla. Si la entrada recorrió una **rama nueva**, la guarda en el corpus: es una entrada que llegó un poco más lejos. Si no, la descarta. Así el prefijo `CUP-` se adivina un byte por vez: acertar la `C` abre una rama nueva y se guarda; sobre esa entrada se busca la `U`; y así. En lugar de $256^4$, unos $4 \times 256$ intentos. AFL (*American Fuzzy Lop*, «conejo difuso americano»), de Michał Zalewski (2013-2014), fue el que popularizó la idea (con una tabla compartida de 64 KB para las ramas); su continuación comunitaria **AFL++** (artículo de Fioraldi y colaboradores, WOOT 2020) y **libFuzzer**, de LLVM (el proyecto de compiladores detrás de Clang), que corre **dentro del mismo proceso** y llama a una función tuya miles de veces por segundo, son las herramientas de hoy. Google ejecuta *fuzzing* continuo de proyectos de código abierto con OSS-Fuzz (*Open Source Software Fuzzing*) desde 2016.

*Diagrama: **El ciclo de un fuzzer guiado por cobertura.** Del corpus inicial se elige una entrada (①), se muta (②) y se ejecuta el programa instrumentado (③). Si el programa se cae o un sanitizador avisa (④), la entrada se guarda como `crash-<sha1>`. Si no, y recorrió una rama nueva (⑤), se guarda en el corpus y alimenta futuras mutaciones; si no, se descarta. Después de una caída: minimizar y reproducir.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/06-analisis-y-fuzzing.html#06-diagrama-1))

*Diagrama: **La cobertura convierte una apuesta en una escalera.** A ciegas, el prefijo `CUP-` exige acertar cuatro bytes de una vez (1 de $256^4$). Guiado, cada byte acertado abre una rama nueva que se guarda, y el siguiente se busca sin perder el anterior. Abajo, lo que da el laboratorio con la semilla `AAAA` y la semilla de azar por omisión (2026): guiado, el analizador cae en la ejecución 35.413; a ciegas, no cae en 300.000.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/06-analisis-y-fuzzing.html#06-diagrama-4))

> **Laboratorio interactivo: Un *fuzzer* guiado por cobertura en la página: mira cómo muta las entradas, qué ramas nuevas descubre y cuándo hace caer el analizador de la tienda**
>
> El analizador es el de `cupon.c`, con sus diez compuertas dibujadas; cada vez que el fuzzer atraviesa una, se ilumina. Con los valores por omisión (guiada, semilla `AAAA`, azar 2026), pulsa «Correr hasta que caiga»: el analizador cae en la ejecución 35.413 con una entrada de 41 bytes que empieza con `CUP-F-00-10-`. Pulsa «Minimizar»: el fuzzer quita bytes mientras la entrada siga cayendo y deja una de 22. Después cambia a «A ciegas» y mira cómo, con la misma semilla, no pasa de la primera compuerta. Cambia el número de azar, la semilla (prueba el cupón válido) o activa el diccionario y compara.
>
> El analizador es el de `cupon.c` de la práctica: `CUP-`, un tipo (`P` o `F`), un descuento de dos dígitos, el largo del lote en dos dígitos y el lote. Verifica que el lote cabe en la *entrada*, pero no que cabe en `lote[8]`: un largo de 9 o más con bytes de sobra desborda la pila. El simulador es un fuzzer de juguete (mutaciones de bits, bytes, inserciones, borrados y empalmes con el corpus, de a 1 a 3 por prueba, con un generador de números al azar de semilla fija): con los valores por omisión da siempre el mismo resultado. Nada de esto se ejecuta de verdad: el «informe» del final está escrito a mano.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/06-analisis-y-fuzzing.html#06-lab-1

Los números del laboratorio, con el azar 2026 y un tope de 300.000 ejecuciones, para tener a mano:

| Estrategia | Semilla | Ejecuciones hasta la caída | Ramas vistas (de 22) |
|---|---|---|---|
| Guiada | `AAAA` | 35.413 | 21 |
| A ciegas | `AAAA` | no cae en 300.000 | 3 |
| Guiada con diccionario | `AAAA` | 11.483 | 22 |
| A ciegas | `CUP-P-15-04-AB12` | 15.940 | 22 |
| Guiada | `CUP-P-15-04-AB12` | 67.698 | 22 |

La tabla trae una sorpresa honesta: con una semilla que ya es un cupón válido, las compuertas ya están abiertas, y el fuzzer a ciegas, que siempre muta esa semilla buena, llega antes que el guiado, que va repartiendo sus mutaciones entre un corpus que se llena de entradas rotas. Con otras semillas de azar el orden se mueve (con `AAAA`, el guiado cae entre unas 18.000 y 53.000 ejecuciones en 9 de 10 azares, y una vez no cae en 300.000; a ciegas, en ninguno). La lección es doble: **la semilla (el corpus inicial) importa**, y la cobertura rinde más cuanto **menos** sabes del formato. Los fuzzers de verdad añaden lo que a este de juguete le falta: elegir con prioridad las entradas más prometedoras, minimizar el corpus, y aprender las cadenas que el programa compara (libFuzzer intercepta `memcmp` y aprende `CUP-` solo).

Para que la herramienta sirva, el programa debe poder llamarse así: se escribe un **arnés** (*harness*), una función que recibe bytes y llama al código bajo prueba. En libFuzzer:

```
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    analizar_cupon(data, size);
    return 0;
}
```

### Práctica (en la terminal): Compila `cupon.c` con libFuzzer y AddressSanitizer, déjalo correr un minuto y minimiza la entrada que lo hace caer

Vas a compilar el analizador de cupones con `clang -fsanitize=fuzzer,address`, correr libFuzzer sobre una semilla y mirar el informe de ASan. Solo en tu computador. En Windows, hazlo dentro de WSL (*Windows Subsystem for Linux*, Linux dentro de Windows; `wsl --install` instala Ubuntu; ahí usa los comandos de Linux). En Debian y Ubuntu, `sudo apt install clang` instala el compilador; si el enlace falla por no encontrar el *runtime* de libFuzzer, instala el paquete de tu versión de clang (`libclang-rt-NN-dev` o `libfuzzer-NN-dev`, con NN el número de versión). En macOS, el `clang` de Apple no trae libFuzzer: instala LLVM con `brew install llvm` y usa su `clang`; pueden hacer falta ajustes de rutas. Guarda este código como `cupon.c`:

```
#include <stddef.h>
#include <stdint.h>
#include <string.h>

static int es_digito(uint8_t b) { return b >= '0' && b <= '9'; }

/* Formato: CUP-<P|F>-<dd>-<ll>-<lote de ll bytes>, por ejemplo CUP-P-15-04-AB12 */
int analizar_cupon(const uint8_t *d, size_t n) {
    char lote[8];
    if (n < 12) return -1;
    if (memcmp(d, "CUP-", 4) != 0) return -1;
    if (d[4] != 'P' && d[4] != 'F') return -1;
    if (d[5] != '-') return -1;
    if (!es_digito(d[6]) || !es_digito(d[7])) return -1;
    if (d[8] != '-') return -1;
    if (!es_digito(d[9]) || !es_digito(d[10])) return -1;
    if (d[11] != '-') return -1;
    int descuento = (d[6] - '0') * 10 + (d[7] - '0');
    size_t largo = (size_t)((d[9] - '0') * 10 + (d[10] - '0'));
    if (n - 12 < largo) return -1;      /* el lote cabe en la entrada... */
    memcpy(lote, d + 12, largo);        /* ...pero no se mira si cabe en lote[8] */
    return largo ? descuento + lote[0] : -1;
}

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    analizar_cupon(data, size);
    return 0;
}
```

```
# macOS (con LLVM de Homebrew)
mkdir -p seguridad
cd seguridad
$(brew --prefix llvm)/bin/clang -g -O1 -fsanitize=fuzzer,address cupon.c -o fuzz-cupon
mkdir -p corpus
printf 'CUP-P-15-04-AB12' > corpus/semilla
./fuzz-cupon corpus -max_total_time=60
ls crash-*
od -c crash-*
./fuzz-cupon -minimize_crash=1 -runs=10000 crash-*
ls minimized-from-*

# Linux (y WSL)
mkdir -p seguridad
cd seguridad
clang -g -O1 -fsanitize=fuzzer,address cupon.c -o fuzz-cupon
mkdir -p corpus
printf 'CUP-P-15-04-AB12' > corpus/semilla
./fuzz-cupon corpus -max_total_time=60
ls crash-*
od -c crash-*
./fuzz-cupon -minimize_crash=1 -runs=10000 crash-*
ls minimized-from-*
```

**Qué observar:** en la pantalla, líneas `NEW cov: …` cada vez que una entrada recorre una rama nueva (el mismo evento que el laboratorio ilumina), y en pocos segundos un bloque `ERROR: AddressSanitizer: stack-buffer-overflow` con `WRITE of size N` (N es el largo declarado, de 9 en adelante), el nombre de la función `analizar_cupon`, la línea del `memcpy` y la variable `lote` marcada como «overflows this variable». libFuzzer escribe la entrada culpable en `crash-<sha1>`: míralo con `od -c` y verás que empieza con `CUP-`, un tipo, guiones y dos dígitos de largo mayores o iguales a 9. El archivo `minimized-from-…` es la entrada más corta que sigue cayendo, de unos 21 a 30 bytes (12 de encabezado y al menos 9 del lote). Esa entrada es la que se guarda como prueba de regresión después de arreglar el código: `if (largo > sizeof lote) return -1;`.

> **En la práctica.** Un *fuzzer* que se corre una vez no protege nada: las fallas vuelven con el código nuevo. Los proyectos que se toman en serio el *fuzzing* lo dejan en la integración continua: cada cambio corre el arnés unos minutos con el corpus acumulado (OSS-Fuzz lo llama CIFuzz, *continuous integration fuzzing*), y cualquier caída bloquea el cambio; y una máquina aparte lo corre horas o días sin parar y guarda el corpus entre corridas. Las caídas se agrupan por pila de llamadas para que mil entradas distintas que rompen el mismo `memcpy` sean un solo aviso. El arnés y el corpus son parte del código del proyecto: el arnés es una prueba más, y el corpus, el pasado acumulado de lo que ya probó.

## *Fuzzing* con gramáticas y de protocolos

El *fuzzing* por mutación tiene un punto débil: cuando la entrada tiene **estructura estricta**, casi todas las mutaciones la rompen. Un archivo comprimido con una suma de verificación, un mensaje con un campo de longitud que debe coincidir con el tamaño real, un documento JSON (*JavaScript Object Notation*, texto con claves y valores) o una consulta SQL: mutar un byte al azar produce basura rechazada en la primera compuerta, como las nueve primeras del analizador de cupones. Hay dos remedios:

- **Con gramática** (*grammar-based fuzzing*): se describe el formato como una gramática (qué es un cupón, qué partes tiene) y se **generan** entradas válidas, que después se mutan solo en el nivel de la gramática: cambiar el largo declarado a 99, repetir un campo, poner un valor límite. Para los cupones basta una receta de tres líneas: `cupón := "CUP-" tipo "-" dd "-" ll "-" lote`, con `tipo := "P" | "F"`, `dd` y `ll` de dos dígitos, y `lote` de cualquier cantidad de bytes; con ella casi todas las entradas pasan las compuertas, y el fuzzer se dedica a los valores de `ll`. Herramientas del estilo: Nautilus, Grammarinator, y `libprotobuf-mutator` para entradas descritas con Protocol Buffers. Un diccionario de fragmentos (`CUP-`, `P`, `F`) es la versión más barata, y AFL++ y libFuzzer lo aceptan por una opción (`-dict=` en libFuzzer).
- **De protocolos** (*protocol fuzzing*): el objetivo es un servicio de red con **estado** (una conversación de varios mensajes, como FTP, *File Transfer Protocol*, o TLS, *Transport Layer Security*, el cifrado de la web): el fuzzer debe seguir el protocolo y mutar un mensaje a la vez, o nunca pasa del saludo. Herramientas: Boofuzz y AFLNet. El mismo razonamiento vale para el núcleo del sistema operativo: syzkaller genera programas de llamadas al sistema siguiendo una descripción de las llamadas, y es una de las herramientas que más fallas del núcleo de Linux ha encontrado.

La regla general es la misma de todo el capítulo: el fuzzer es tan bueno como su conocimiento del formato (gramática, diccionario, semillas) y su detector (el sanitizador). Un arnés que no ejercita el código importante no encuentra nada en él.

## Ejecución simbólica y solucionadores SMT (los solucionadores a fondo están en Lógica simbólica)

Un fuzzer **adivina** entradas y mira qué pasa. La **ejecución simbólica** (*symbolic execution*) las **despeja**. En vez de correr el programa con una entrada concreta, lo corre con una entrada **simbólica**: bytes que son incógnitas ($d_0, d_1, \dots$), y cada `if` que depende de ellas **bifurca** la ejecución en dos caminos, cada uno con una condición agregada. Al llegar a una instrucción de interés (la copia a `lote[8]`) se tiene la **condición de ruta** (*path condition*): la conjunción de todo lo que tuvo que ser verdad para llegar. Para cada camino se le pide a un **solucionador SMT** (*satisfiability modulo theories*) como Z3 que la satisfaga, y devuelve una entrada concreta, o dice que el camino es imposible. La idea se remonta a James King (1976); KLEE (Cadar, Dunbar y Engler, 2008) la hizo práctica sobre programas en C, y SAGE (de Microsoft) la usó para encontrar fallas en analizadores de archivos.

*Diagrama: **Ejecución simbólica del analizador de cupones.** Cada compuerta del programa abre un camino que sigue y otro que rechaza, y suma una condición. El camino que llega a la copia en `lote[8]` acumula: los cuatro primeros bytes son `CUP-`, el tipo es `P` o `F`, hay guiones y dígitos donde corresponde, el lote cabe en la entrada, y el largo declarado es mayor que 8. Un solucionador SMT entrega, sin probar millones de entradas, una que lo cumple: por ejemplo `CUP-F-00-10-` seguido de doce caracteres.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/06-analisis-y-fuzzing.html#06-diagrama-5))

Donde el fuzzer necesitó 35.413 ejecuciones, el solucionador responde en milisegundos, porque no tiene que adivinar `CUP-`: lo lee de la condición. Pero hay un precio, el de la **explosión de caminos** (*path explosion*): un bucle con $n$ vueltas produce $n$ caminos, dos bucles anidados producen muchos más, y las llamadas al sistema, la memoria dinámica y la matemática de coma flotante complican las condiciones. Por eso se combinan (la **ejecución concólica**, *concolic*, corre una entrada concreta y usa el solucionador solo para abrir la rama que el fuzzer no logra, por ejemplo una comparación con una suma de verificación). Cómo funciona por dentro un solucionador SMT está en [Lógica simbólica](https://aaramirez.github.io/logica-simbolica/10-smt.html); aquí se usa como una caja negra.

### Práctica (en la terminal): Pídele a Z3 una entrada que haga caer el analizador de cupones, sin correr el programa

Vas a escribir, como restricciones de Z3, lo que el analizador exige para llegar a la copia, y a pedirle una entrada de 24 bytes que lo cumpla. Z3 es el solucionador SMT de Microsoft Research, y se instala con `pip` en un entorno virtual. Todo corre en tu máquina.

```
# Windows (PowerShell)
New-Item -ItemType Directory -Force seguridad | Out-Null
Set-Location seguridad
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install z3-solver
python cupon_z3.py

# macOS y Linux
mkdir -p seguridad
cd seguridad
python3 -m venv .venv
source .venv/bin/activate
pip install z3-solver
python cupon_z3.py
```

Guarda este programa como `cupon_z3.py`:

```
from z3 import BitVec, Solver, And, Or, sat

N = 24                      # tamaño de la entrada que se busca
d = [BitVec(f'd{i}', 8) for i in range(N)]
dig = lambda b: And(b >= ord('0'), b <= ord('9'))

s = Solver()
# lo que el analizador exige para llegar a la copia (las compuertas del laboratorio)
for i, c in enumerate('CUP-'):
    s.add(d[i] == ord(c))
s.add(Or(d[4] == ord('P'), d[4] == ord('F')))
s.add(d[5] == ord('-'), d[8] == ord('-'), d[11] == ord('-'))
for i in (6, 7, 9, 10):
    s.add(dig(d[i]))
largo = (d[9] - ord('0')) * 10 + (d[10] - ord('0'))
s.add(N - 12 >= largo)     # el lote cabe en la entrada
s.add(largo > 8)           # ... pero no cabe en lote[8]
for i in range(12, N):     # bytes imprimibles para leerlos en pantalla
    s.add(d[i] >= 33, d[i] < 127)

if s.check() == sat:
    m = s.model()
    texto = ''.join(chr(m[b].as_long()) for b in d)
    print(texto, len(texto))
else:
    print('sin solución')
```

**Qué observar:** el programa imprime en un instante una entrada de 24 caracteres que empieza con `CUP-`, un tipo `P` o `F`, descuento de dos dígitos y un largo de dos dígitos mayor o igual a 9 (en la prueba salió `CUP-F-00-10-` seguido de doce caracteres imprimibles; tu versión de Z3 puede elegir otros valores). Cada línea `s.add(...)` es una compuerta del analizador. Cambia `s.add(largo > 8)` por `s.add(largo <= 8)` y el solucionador devuelve otra entrada (una que **no** desborda); cambia `N` a 20 y responde «sin solución»: con 20 bytes el lote cabe solo si el largo es 8 o menos. Si guardas la entrada que dio Z3 en un archivo y se la pasas a `./fuzz-cupon` (la práctica anterior), la caída se reproduce a la primera.

## Análisis dinámico de aplicaciones (DAST) y sus límites

Todas las técnicas anteriores trabajan con el código. Pero un atacante real no lo tiene: tiene una **aplicación en marcha**. El **análisis dinámico de aplicaciones** (*dynamic application security testing*, DAST) hace lo mismo desde afuera: un programa (ZAP, *Zed Attack Proxy*, hoy «ZAP by Checkmarx», un proyecto de código abierto independiente que nació en OWASP, el *Open Worldwide Application Security Project*; o Burp Suite, de PortSwigger) recorre la aplicación como un navegador, descubre sus páginas y formularios, manda entradas de ataque a cada parámetro (comillas, `<script>`, `../`) y observa las respuestas: un mensaje de error de SQL, un script que vuelve reflejado, un encabezado de seguridad ausente. No necesita el código, funciona con cualquier lenguaje y no da casi falsos positivos en lo que sí detecta, porque ve el síntoma real.

Tiene límites claros:

- **Cobertura**: solo prueba lo que su recorrido alcanza. Una ruta oculta o un formulario detrás de una secuencia de pasos queda sin probar.
- **Estado y sesión**: debe iniciar sesión y mantenerla, y distinguir qué cambios son dañinos.
- **Lógica de negocio y autorización**: no sabe que el pedido 59530 es de Martina García y que Renata Ortiz no debería verlo: la falla F6 no tiene un síntoma universal que un escáner reconozca. Lo mismo vale para el descuento que se acumula dos veces o una sesión falsificable como la de F8.
- **Daño**: probar sobre una aplicación con datos reales puede borrar o cambiar algo. Por eso **solo se prueba en un entorno propio**, como la tienda del curso o Juice Shop en tu computador.

*Diagrama: **Cinco formas de buscar fallas y lo que deja pasar cada una.** La revisión y el análisis estático leen el código y dan falsos positivos; los sanitizadores detectan la corrupción de memoria en el acceso, pero solo en los caminos que se ejecutan; el *fuzzing* genera entradas y ejecuta, con una entrada que reproduce cada caída, pero necesita un punto de entrada y un detector; la ejecución simbólica razona sobre los caminos y se limita por su explosión; el DAST ataca desde afuera y no ve lógica de negocio ni autorización.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/06-analisis-y-fuzzing.html#06-diagrama-6))

Ninguna técnica encuentra todo, y las que encuentran cosas distintas se **combinan**: SAST en cada cambio, un arnés de *fuzzing* con sanitizadores para lo que lee entradas de afuera, DAST contra un entorno de prueba antes de publicar, y la revisión humana para lo que ninguna herramienta ve (la autorización, la lógica, el diseño). El [capítulo 13](https://aaramirez.github.io/seguridad-informatica/13-prompts-seguridad-produccion.html) usa esa misma combinación para revisar lo que genera un asistente.

## La idea clave

Las fallas se buscan con método. **Leer con ojo de atacante** parte de las fuentes (por donde entra el dato), los sumideros (donde hace daño) y las fronteras de confianza. El **análisis estático** y el de **contaminación** siguen el dato por el código a bajo costo, pero conocen las funciones de las bibliotecas y no la lógica de tu negocio: sobre la tienda, entre `bandit` y Semgrep se asoman tres de las ocho fallas. Los **sanitizadores** (ASan, UBSan) hacen que la memoria corrupta **grite en el acceso**, no al volver de la función; el **fuzzing guiado por cobertura** produce las entradas que los activan, abriendo las compuertas del programa una por una; las **gramáticas** y los diccionarios le dan al fuzzer el conocimiento del formato; la **ejecución simbólica** despeja las entradas con un solucionador en vez de adivinarlas; y el **DAST** prueba desde afuera lo que ve un atacante. Cada técnica deja pasar algo, y por eso se suman.

## Pruébate

### Pruébate

- **¿Por qué `html.escape` no protege la consulta SQL de `/buscar`, si el dato `q` ya pasó por él para el atributo `value`?**
  Respuesta: Porque un sanitizador es de un contexto: `html.escape` codifica para HTML, y el mismo dato llega por otra rama a la consulta SQL, donde sigue contaminado. La defensa del SQL es la consulta parametrizada.
- **Una herramienta SAST da cero avisos sobre `tienda_lab.py` en la función `api_pedido`. ¿Significa que no tiene fallas?**
  Respuesta: No. La falla F6 (autorización rota por objeto) es la ausencia de una comprobación de dueño, no un patrón peligroso: las herramientas no conocen la regla de negocio. Es un falso negativo típico.
- **¿Qué detecta AddressSanitizer que el canario de pila no?**
  Respuesta: El acceso fuera de límites en el instante en que ocurre, esté o no cerca de la dirección de retorno, en la pila, el montículo y las globales, y el uso tras liberar. El canario solo detecta, al volver de la función, que se pisó su propio valor.
- **¿Por qué un fuzzer guiado por cobertura acierta `CUP-` en unos cientos de intentos y uno a ciegas no lo logra en cientos de miles?**
  Respuesta: A ciegas hay que acertar cuatro bytes de una vez (1 de $256^4$). Guiado, cada byte acertado abre una rama nueva que se guarda, y el siguiente se busca sobre esa entrada: unos 256 intentos por byte.
- **Un analizador de archivos comprimidos tiene una suma de verificación al principio. ¿Qué técnica combinas con el fuzzer para pasarla y por qué?**
  Respuesta: Un arnés que calcule la suma antes de llamar al analizador (o un mutador personalizado), una gramática que la genere, o ejecución concólica: el solucionador puede resolver la igualdad que el fuzzer no adivina.

## Para investigar

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es el modo persistente (*persistent mode*) de AFL++ y por qué multiplica las ejecuciones por segundo?
   Pista: busca «AFL++ persistent mode».
2. ¿Qué es el *fuzzing* diferencial y qué fallas halla que un detector de caídas no ve?
   Pista: busca «differential fuzzing cryptographic libraries Wycheproof».
3. ¿Cómo funciona CodeQL, que trata el código como una base de datos que se consulta?
   Pista: busca «CodeQL taint tracking queries».
4. ¿Qué es el modo QEMU (un emulador de procesadores) de AFL++ y para qué sirve fuzzear un binario sin código fuente?
   Pista: busca «AFL++ QEMU mode binary-only fuzzing».
5. ¿Qué es una prueba basada en propiedades (*property-based testing*, como Hypothesis) y en qué se parece y se diferencia del *fuzzing*?
   Pista: busca «Hypothesis property-based testing vs fuzzing».

## Para saber más

### Para saber más

- [Documentación de libFuzzer (LLVM)](https://llvm.org/docs/LibFuzzer.html) · el arnés, las banderas y los artefactos de caída, en inglés
- [AddressSanitizer: A Fast Address Sanity Checker (Serebryany y otros, 2012)](https://research.google/pubs/addresssanitizer-a-fast-address-sanity-checker/) · el artículo original de ASan, en inglés
- [Documentación de GCC: opciones de instrumentación](https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html) · los -fsanitize, en inglés
- [AFL++](https://aflplus.plus/) · el fuzzer comunitario sucesor de AFL, en inglés
- [Fuzz Testing of Application Reliability (Universidad de Wisconsin)](https://pages.cs.wisc.edu/~bart/fuzz/) · el origen del fuzzing y los estudios de Miller, en inglés
- [KLEE](https://klee-se.org/) · ejecución simbólica sobre programas en C, en inglés
- [OSS-Fuzz](https://google.github.io/oss-fuzz/) · fuzzing continuo de proyectos de código abierto, en inglés
- [bandit](https://bandit.readthedocs.io/) · el analizador de seguridad para Python, en inglés
- [Semgrep](https://semgrep.dev/docs/) · motor de reglas de análisis estático, en inglés
- [ZAP](https://www.zaproxy.org/) · el escáner dinámico de código abierto que nació en OWASP, en inglés
