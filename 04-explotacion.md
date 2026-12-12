---
titulo: "De la falla al control: explotación"
curso: "Seguridad informática"
posicion: "Capítulo 04 de 14"
url: https://aaramirez.github.io/seguridad-informatica/04-explotacion.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# De la falla al control: explotación

*El capítulo anterior terminó con un hallazgo incómodo: basta con 40 bytes de relleno y una dirección para que `etiqueta.c` salte a donde el atacante decida. Ahí apareció `abrir_bodega`, una función que ya existía en el binario, lista para ser llamada. Pero no siempre hay una función así de conveniente esperando. Este capítulo recorre lo que hace un atacante cuando tiene que construirse su propio destino: inyectar su propio código, reutilizar el que ya está en el programa o en sus bibliotecas, y encadenar fragmentos diminutos de instrucciones hasta que, juntos, hacen cualquier cosa que quiera.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/seguridad-informatica/04-explotacion.html.

El material de Computación está en proceso de curado: puede tener errores.

## El objetivo del atacante: desviar el flujo de control

El [capítulo anterior](https://aaramirez.github.io/seguridad-informatica/03-errores-de-memoria.html) mostró que un desbordamiento de búfer en la pila puede sobrescribir la dirección de retorno de una función. Ahora toca preguntar qué gana de verdad un atacante con eso, y la respuesta tiene un nombre preciso.

**Definición 4.1** (secuestro del flujo de control). El **flujo de control** (*control flow*) de un programa es la secuencia de instrucciones que en verdad se ejecutan, que no siempre coincide con el orden en que están escritas en el archivo: los saltos, las llamadas y los retornos la desvían todo el tiempo, de forma legítima. **Secuestrar el flujo de control** (*control-flow hijacking*) es lograr que el procesador salte a una dirección que el programador nunca puso ahí, eligiendo esa dirección el atacante.

Un programa normal salta solo a direcciones que su propio código, compilado, ya decidió: el cuerpo de una función, el destino de un `if`, la siguiente iteración de un bucle. Cada uno de esos saltos sale de un valor que el compilador fijó de antemano o que calculó con datos que el programa valida. El desbordamiento de pila ataca justo el único salto que depende, al cien por ciento, de un dato que vive en memoria donde el programa escribe: la dirección de retorno, que el procesador toma de la pila sin volver a comprobar nada. Si el atacante controla qué hay ahí, controla a qué dirección salta el procesador cuando la función actual termina.

*Diagrama: **Flujo normal frente a flujo secuestrado.** A la izquierda, el flujo que el programador escribió: `main` llama a `imprimir_etiqueta`, que al terminar vuelve exactamente a la instrucción siguiente al `call`, en `main`. A la derecha, el mismo binario con la dirección de retorno pisada: `imprimir_etiqueta` termina igual, con la misma instrucción `ret`, pero esta vez salta a una dirección que el atacante escribió en la pila con el desbordamiento. El procesador no distingue un caso del otro: en los dos ejecuta un `ret` y salta a lo que está en la pila.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/04-explotacion.html#04-diagrama-1))

El capítulo anterior ya usó la forma más simple de este ataque, llamada **ret2win**: el binario tiene, en alguna parte, una función que hace algo que el atacante quiere (`abrir_bodega`, que en la tienda real nunca se llama desde ningún camino legítimo) y basta con apuntar la dirección de retorno ahí. Es el caso de laboratorio, pensado para enseñar el mecanismo con el mínimo de piezas. Casi ningún programa real tiene una función «ábreme la bodega» esperando. Lo que sí tiene casi cualquier programa es procesador, memoria y una biblioteca estándar cargada en ella: con eso alcanza, y el resto del capítulo muestra cómo.

## Inyectar código: *shellcode* y el trineo de NOP

La idea más directa, históricamente la primera que se usó en los años noventa, es no limitarse a saltar dentro del programa que ya existe: **escribir instrucciones propias** en la memoria del proceso y saltar ahí.

**Definición 4.2** (shellcode). Un **shellcode** es un fragmento pequeño de código máquina, escrito a mano o generado con una herramienta, que un exploit inyecta en la memoria del proceso atacado para que el procesador lo ejecute. El nombre viene de su objetivo clásico: abrir un intérprete de comandos (*shell*) con los privilegios del proceso atacado, aunque un shellcode puede hacer cualquier otra cosa (abrir un archivo, conectarse a una red, modificar un permiso).

Si el búfer que se desborda es lo bastante grande, el atacante puede meter el shellcode **dentro del propio búfer**, junto con el relleno y la dirección de retorno: el truco es que esa dirección de retorno, en vez de apuntar a una función existente, apunta a un lugar **dentro de la pila**, donde está el shellcode recién escrito. El problema práctico es que el atacante casi nunca sabe la dirección exacta donde va a caer su búfer, porque depende de detalles del entorno (el tamaño de las variables de entorno, la versión exacta del binario). Para no fallar por un byte, se usa un **trineo de NOP** (*NOP sled*): una fila larga de instrucciones `NOP` («no operación», que no hacen nada salvo avanzar al byte siguiente) colocada justo antes del shellcode. Si la dirección de retorno cae en cualquier punto dentro del trineo, el procesador se desliza por los `NOP` hasta llegar al shellcode real: el trineo convierte un salto que tiene que acertar un byte exacto en un salto que acierta con acertar **cualquier punto** de un rango de cientos de bytes.

*Diagrama: **Un búfer con trineo de NOP.** El búfer extendido del laboratorio, de 200 bytes, dibujado como una fila: primero el relleno hasta la dirección de retorno (`--line`), luego un tramo largo de instrucciones `NOP` (gris claro), luego el shellcode (`--warm`) al final del búfer, y la dirección de retorno (borde `--warm`) apuntando a un punto *dentro* del trineo, no al principio exacto del shellcode. Una flecha muestra cómo el procesador, al saltar a cualquier `NOP` del trineo, avanza instrucción por instrucción hasta entrar al shellcode.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/04-explotacion.html#04-diagrama-2))

> **Laboratorio interactivo: Con y sin trineo de NOP: mueve la dirección de salto dentro del búfer de 200 bytes y mira cuántas veces acierta el exploit**
>
> El búfer extendido del modelo tiene 200 bytes: 40 de relleno hasta la dirección de retorno, un shellcode de 24 bytes al final y, entre los dos, espacio para un trineo de NOP de hasta 130 bytes (los 8 bytes de la dirección de retorno van aparte y no se cuentan en los 200). Con «Sin trineo» (trineo de 0 bytes) y el deslizador «error de puntería» (cuántos bytes se equivoca la dirección de retorno respecto al inicio exacto del shellcode) en 0, el exploit funciona; con cualquier valor mayor que 0 falla, porque el procesador salta a mitad de una instrucción o a memoria sin sentido. Sube el trineo a 100 bytes y repite: ahora el exploit sigue funcionando con un error de puntería de hasta 100 bytes, porque cualquier punto del trineo conduce igual al shellcode. El panel de la derecha repite el experimento 200 veces con el error de puntería al azar, uniforme entre 0 y un rango que tú eliges (80 bytes por omisión), y muestra cuántas veces acierta: sin trineo, solo los intentos con error exactamente 0 aciertan (con un rango de 80, 1 de cada 81, así que unos 2 ó 3 de los 200); con 100 bytes de trineo, todo error de hasta 80 queda dentro del trineo y acierta siempre, 200 de 200. Sube el rango por encima de 100 y el trineo también empieza a fallar algunas veces.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/04-explotacion.html#04-lab-2

Inyectar código tiene un enemigo directo, que el [capítulo 5](https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html) explica a fondo: la **memoria no ejecutable** (*NX*, de *No-eXecute*, también llamada *DEP*, *data execution prevention*, en Windows o *W^X* en OpenBSD: una página de memoria es escribible o ejecutable, pero nunca las dos cosas). `etiqueta.c` se compila con `-z execstack` justamente para desactivar esa defensa y que el laboratorio de shellcode funcione: sin esa bandera, la pila es escribible pero no ejecutable, el procesador se niega a ejecutar lo que el atacante escribió ahí, y el programa recibe una señal de error en vez de correr el shellcode. En un binario moderno, sin `-z execstack`, inyectar código propio ya no alcanza, y ahí es donde entran las dos técnicas siguientes.

## *Return-to-libc*: usar el código que ya está

Si la pila no es ejecutable, la salida más simple es no escribir código nuevo: **usar el que ya está cargado en memoria**. Todo programa en C enlazado dinámicamente carga, al arrancar, la biblioteca estándar de C (**libc**, o en Linux casi siempre **glibc**), y esa biblioteca ya tiene, entre cientos de funciones, una muy conveniente para un atacante: `system(cadena)`, que ejecuta `cadena` como si se hubiera escrito en una terminal.

**Definición 4.3** (return-to-libc). **Return-to-libc** (o *ret2libc*) es una técnica de explotación que, en vez de inyectar código propio, hace que la dirección de retorno apunte a una función que **ya existe** en una biblioteca cargada por el programa, como `system`, pasándole los argumentos que el atacante quiere.

En x86-64 esto exige un paso adicional frente a lo que bastaba en arquitecturas de 32 bits: la convención de llamada de System V pasa el primer argumento entero de una función en el registro `rdi`, no en la pila. Para que saltar a `system` haga lo que el atacante quiere, hace falta que `rdi` contenga, al momento del salto, la dirección de una cadena como `"/bin/sh"` (que ya existe dentro de la propia libc, porque la biblioteca la usa para sus propios fines internos). Poner un valor en un registro específico antes de saltar a una función ya no es «sobrescribir una dirección y listo»: hace falta una instrucción intermedia que mueva el dato de la pila al registro. Esa necesidad —ejecutar una instrucción pequeña y reutilizable antes del salto final— es exactamente lo que lleva a la técnica de la próxima sección; *ret2libc* puro, sin ese paso, solo alcanza en una arquitectura donde los argumentos van por la pila (como x86 de 32 bits), y por eso en x86-64 casi siempre aparece ya combinado con uno o dos fragmentos de instrucciones ajenos, en la frontera con la técnica de la próxima sección.

La ventaja de fondo frente al shellcode es clara: `system` es código legítimo del programa, en una página marcada como ejecutable desde siempre, así que la memoria no ejecutable no estorba en absoluto. La desventaja es que el atacante necesita conocer **la dirección exacta** donde libc quedó cargada en esa ejecución del programa, y esa dirección cambia con cada arranque en un sistema con aleatorización (el tema de la próxima sección y del capítulo siguiente). El modelo de este curso, sin esa aleatorización activada, tiene esa dirección fija: libc carga siempre en `0x7ffff7c00000`, con `system` en `0x7ffff7c58740` y la cadena `"/bin/sh"` en `0x7ffff7dcb42f`.

## Programación orientada al retorno (ROP): *gadgets* encadenados, Turing completo

El paso que faltaba en *ret2libc* —ejecutar una instrucción corta, como «pon este valor en `rdi`», antes de saltar a la función final— tiene una solución elegante: **el binario y sus bibliotecas ya están llenos de instrucciones cortas seguidas de un `ret`**, sembradas ahí por el compilador sin que nadie las haya puesto a propósito con ese fin, y un atacante puede encadenarlas.

**Definición 4.4** (programación orientada al retorno). Un ***gadget*** es una secuencia corta de instrucciones de máquina, ya presente en el binario o en una biblioteca cargada, que termina en una instrucción `ret` (o equivalente). La **programación orientada al retorno** (*return-oriented programming*, ROP) construye un exploit encadenando las direcciones de varios *gadgets* en la pila, uno detrás de otro, de modo que cada `ret` no vuelve al programa original sino que **salta al siguiente *gadget*** de la cadena.

> **Imagínalo así.** Imagina una biblioteca enorme donde no puedes escribir un libro nuevo, pero sí puedes dejar, en el mostrador, una lista de páginas sueltas de libros que ya existen, en el orden que quieras: «página 340 del libro A, después la página 12 del libro B, después la página 900 del libro C». Un lector que solo sabe seguir instrucciones del tipo «lee esta página y, al final, ve a la página que te diga la lista» termina leyendo exactamente la historia que armaste, aunque cada página individual ya existiera para otro propósito. Eso es ROP: cada *gadget* es una «página» (unas pocas instrucciones) que ya está en el binario, y la dirección de retorno de cada una se saca de la pila, donde el atacante dejó la lista completa de antemano.

El mecanismo funciona porque cada *gadget* termina en `ret`, y `ret` siempre hace lo mismo: saca 8 bytes del tope de la pila y salta ahí. Si el atacante llenó la pila, de antemano, con una lista de direcciones de *gadgets* uno detrás de otro, cada `ret` consume la dirección que le toca y salta al siguiente *gadget*, que a su vez termina en otro `ret`, que salta al siguiente, y así sucesivamente. La pila deja de ser solo el lugar donde vive la dirección de retorno pisada: se convierte en el **programa entero** del atacante, escrito como una secuencia de saltos.

El modelo de este curso usa dos *gadgets* del propio binario `etiqueta`, encontrados (en un binario real) con una herramienta como `objdump -d`, `ROPgadget` o `ropper` sobre el ejecutable y sus bibliotecas:

- `pop rdi ; ret`, en `0x40115a`: saca el siguiente valor de la pila, lo pone en `rdi` (el registro del primer argumento) y sigue con un `ret`, que a su vez saca el valor de después y salta ahí.
- `ret`, solo, en `0x40101a`: no hace nada más que saltar a lo que sigue en la pila. Sirve para **alinear la pila a 16 bytes** antes de llamar a `system`: la convención de llamada de x86-64 exige que `rsp` sea múltiplo de 16 en el momento de un `call`, y como la dirección de retorno pisada ocupa un múltiplo de 8 pero no necesariamente de 16, intercalar un `ret` extra que no hace nada corrige el desfase de 8 bytes.

La cadena completa del modelo, después de los 40 bytes de relleno habituales, tiene cuatro direcciones de 8 bytes cada una, 72 bytes en total:

*Diagrama: **La cadena ROP del modelo, 72 bytes en la pila.** Primero 40 bytes de relleno (`--line`), igual que en el capítulo anterior. Después, cuatro celdas de 8 bytes con borde `--warm`, cada una con su dirección: `0x40101a` (el `ret` de alineación), `0x40115a` (`pop rdi ; ret`), `0x7ffff7dcb42f` (la dirección de `"/bin/sh"` en libc) y `0x7ffff7c58740` (la dirección de `system` en libc). Flechas curvas debajo conectan cada `ret` con la celda siguiente, mostrando que el procesador nunca vuelve al código del programa: salta de dirección en dirección dentro de la propia pila.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/04-explotacion.html#04-diagrama-3))

> **Laboratorio interactivo: Arma una cadena ROP: arrastra *gadgets* del binario a la pila y mira cómo el procesador salta de uno a otro hasta llamar a `system`**
>
> Un panel de la izquierda lista los *gadgets* y direcciones disponibles (el `ret` de alineación en `0x40101a`, `pop rdi ; ret` en `0x40115a`, la dirección de `"/bin/sh"` y la de `system`, más algunos de relleno que no sirven, para que elijas). Arrástralos, en el orden que quieras, a las cuatro celdas vacías de la pila, después de los 40 bytes de relleno que ya están puestos. Pulsa «Ejecutar»: una animación mueve un cursor por la pila, mostrando en cada celda qué instrucción se ejecuta y a qué registro o salto afecta, paso a paso. Con el orden correcto del modelo (`0x40101a`, `0x40115a`, dirección de `"/bin/sh"`, dirección de `system`), el panel termina mostrando `rdi = 0x7ffff7dcb42f` justo antes de saltar a `system`, y el mensaje final: «`system("/bin/sh")` se ejecutó». Si inviertes el orden de las dos primeras direcciones, el `pop rdi` termina sacando la dirección de alineación en vez de la de `"/bin/sh"`, y el `pop rdi` deja la dirección de alineación en `rdi` y el panel avanza a la celda siguiente, donde avisa de que el procesador intentaría ejecutar los bytes de `"/bin/sh"` como si fueran código. Prueba también a dejar una celda vacía o repetir un *gadget*: el panel explica por qué la cadena se rompe ahí.
>
> Elige una celda de la pila (clic o Intro/Espacio) y después un *gadget* del panel para colocarlo ahí; o elige primero el *gadget* y después la celda. Hay 4 celdas, después de los 40 bytes de relleno.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/04-explotacion.html#04-lab-1

Que la pila pueda convertirse en un «programa» con tan solo direcciones y ningún código propio nuevo no es una curiosidad menor: en 2007, Hovav Shacham publicó «The Geometry of Innocent Flesh on the Bone», donde demostró que los *gadgets* que ya existen en una libc típica de x86 bastan para construir **cualquier cálculo posible** (el resultado se llama ser **Turing completo**: con suficientes *gadgets* bien elegidos, un atacante puede expresar bucles, condicionales y aritmética arbitraria, sin ejecutar jamás una sola instrucción que no estuviera ya en el binario). En la práctica, la mayoría de los exploits de ROP no necesitan tanta generalidad: les basta una cadena corta, como la del modelo, para llamar a una función del sistema con los argumentos que quieren, y dejar que esa función haga el resto.

### Práctica (en la terminal): Resuelve un reto de ROP en tu computador y mira qué protecciones te obliga a esquivar

Vas a resolver uno o más retos de ROP de **pwn.college** o de **ROP Emporium**, dos conjuntos de retos públicos hechos para practicar exactamente esto, en tu propio computador (solo Linux, o **WSL** —*Windows Subsystem for Linux*, el subsistema de Linux para Windows— en Windows; en macOS, con `clang`/`lldb` y sin `checksec`). ROP Emporium, en particular, publica sus binarios para descargar y resolver sin conexión.

```
# Linux y WSL
curl -L -o ret2win.zip https://ropemporium.com/binary/ret2win.zip
mkdir ret2win
unzip -q ret2win.zip -d ret2win
cd ret2win
chmod +x ret2win
checksec --file=ret2win
```

1. Corre `checksec` (lista las protecciones con que se compiló un binario) sobre el del reto y anota cuáles tiene activas (canario o *stack canary*, el valor secreto que detecta una pila pisada; NX, PIE, **RELRO** —*RELocation Read-Only*, que vuelve de solo lectura ciertas tablas internas del programa tras cargarlo—: el [capítulo 5](https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html) explica cada una).
2. Ábrelo con `gdb ./ret2win` y usa `disassemble main` para ubicar dónde está la llamada a la función vulnerable y cuántos bytes separan su búfer de la dirección de retorno (el mismo método que usaste con `etiqueta.c` en el capítulo anterior).
3. Busca con `objdump -d ret2win | grep -A2 '<ret2win>'` (o el nombre de la función objetivo que indique el reto) la dirección a la que tienes que saltar, y arma tu entrada con Python (`pwn.college` y ROP Emporium dan ejemplos en su propia documentación de cómo enviarla al binario).

**Qué observar:** qué protecciones tiene activas el binario del reto (en `ret2win`, normalmente NX activo pero sin canario, sin PIE y sin ASLR relevante dentro del propio ejecutable, para que el reto se concentre en una sola idea a la vez) y cómo cada una, si estuviera activa, te habría obligado a una técnica distinta: sin NX harías *shellcode* directo; con PIE tendrías que filtrar una dirección antes de construir la cadena, como se explica en la sección siguiente.

## Filtrar direcciones para vencer la aleatorización

Todo lo anterior —*ret2libc* y ROP— depende de una condición que el modelo de este curso da por sentada para poder enseñar el mecanismo con calma: que las direcciones de los *gadgets*, de `system` y de `"/bin/sh"` sean **siempre las mismas**. Un sistema real activa, por omisión, **ASLR** (*Address Space Layout Randomization*, aleatorización del espacio de direcciones): cada vez que el programa arranca, la pila, el montículo y las bibliotecas cargadas (incluida libc) se ubican en direcciones base distintas, elegidas al azar. El [capítulo 5](https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html) explica ASLR a fondo, con su entropía y sus límites; aquí interesa solo una consecuencia directa: si las direcciones cambian en cada arranque, la cadena del laboratorio, escrita con las direcciones fijas del modelo, falla contra un binario con ASLR activo, porque esas direcciones ya no apuntan a lo que el atacante cree.

La respuesta del atacante no es adivinar: es **filtrar** (*leak*) una dirección real. Cualquier error que deje leer memoria sirve: una cadena de formato que imprime valores de la pila (el [capítulo anterior](https://aaramirez.github.io/seguridad-informatica/03-errores-de-memoria.html) la mostró), un mensaje de error que deja ver un puntero interno o una lectura fuera de los límites como Heartbleed. Pero un puntero filtrado solo revela la **región a la que apunta**, porque ASLR mueve cada región por separado. La dirección de retorno guardada en la pila apunta dentro de `main`: revela dónde quedó el **binario** (eso importa si se compiló con **PIE**, *position-independent executable*, ejecutable independiente de la posición, la opción que deja recolocar también al programa; sin PIE el binario no se mueve y no hace falta filtrarlo). Para saber dónde quedó **libc**, el atacante necesita un puntero que apunte dentro de libc, como los que guarda la tabla de direcciones de las funciones importadas. Conocida la base de una región, las demás direcciones de esa región salen de sumar desplazamientos que no cambian entre ejecuciones.

Hay una condición más: la dirección filtrada solo vale mientras el proceso siga vivo, porque la siguiente ejecución elige bases nuevas. Por eso estos ataques necesitan un programa que filtre y después siga recibiendo datos, como un servidor que atiende varias peticiones en la misma conexión. `etiqueta`, el binario del modelo, lee una sola vez y termina: con ASLR activo, lo que filtre ya no sirve para la ejecución siguiente. Los retos públicos de la práctica (pwn.college y ROP Emporium) traen programas pensados para practicar esta técnica.

*Diagrama: **ASLR mueve cada región por separado.** En dos ejecuciones del mismo programa, la pila, libc y el binario (con PIE) arrancan en bases distintas, cada una con su propio corrimiento. Un puntero filtrado revela solo la base de la región a la que apunta: el retorno guardado, la del binario; un puntero hacia libc, la de libc; un puntero de la pila, la de la pila.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/04-explotacion.html#04-diagrama-4))

Esta necesidad de dos pasos (primero filtrar, después construir) es la razón por la que ASLR, sin ser una defensa perfecta, sube mucho el costo de un exploit: convierte «escribir una cadena fija» en «encontrar primero una falla de lectura, usarla para calcular direcciones, y recién después construir la cadena verdadera», y cada paso de más es una oportunidad para que la defensa del capítulo siguiente lo frene.

## Explotación del montículo a grandes rasgos

El [capítulo anterior](https://aaramirez.github.io/seguridad-informatica/03-errores-de-memoria.html) mostró que un desbordamiento de montículo corrompe los metadatos del bloque siguiente, y que un uso tras liberar deja dos punteros apuntando al mismo bloque. Llevar cualquiera de los dos hasta el control del flujo de ejecución exige, en un asignador moderno, bastantes pasos técnicos propios de un curso de posgrado; aquí alcanza con el esquema general, porque la idea de fondo es la misma de toda la pila: **lo que el atacante controla termina donde el programa confía en que hay otra cosa**.

Dos caminos típicos, ambos muy simplificados:

- **Corromper un puntero a función.** Si una estructura de C++ asignada en el montículo contiene un puntero a función (o, más común, una tabla de funciones virtuales, el mecanismo detrás del polimorfismo de C++), y un desbordamiento o un uso tras liberar permite sobrescribir ese puntero, la próxima vez que el programa llame a esa función a través del objeto corrupto, salta a donde el atacante puso.
- **Convertir una liberación en una escritura.** Los asignadores enlazan los bloques libres entre sí con punteros guardados dentro de la propia memoria liberada (es la manera más barata de llevar la cuenta, sin tablas aparte). Si un atacante corrompe esos punteros internos antes de que el asignador los use, puede lograr que una llamada a `malloc` posterior devuelva un puntero que el atacante eligió, en vez de uno que el asignador escogió por su cuenta: desde ahí, cualquier escritura del programa a través de ese puntero escribe donde el atacante quiere.

Las versiones modernas de glibc agregaron comprobaciones específicas contra varios de estos patrones (por ejemplo, que un puntero de bloque libre no apunte a un lugar absurdo antes de usarlo), así que un exploit de montículo real suele tener que esquivar también esas comprobaciones, no solo el error original. El detalle completo de esas protecciones y de cómo se las rodea queda fuera del alcance de este curso; lo que importa retener es que el montículo es un objetivo de explotación tan válido como la pila, con la misma lección de fondo y con su propio vocabulario (*tcache*, *unlink*, *house of* seguido de un nombre propio en la literatura especializada) que vale la pena reconocer si aparece en un reto.

## De la prueba de concepto al exploit fiable

Todo lo anterior describe cómo se **construye** un exploit; falta decir qué distingue uno que funciona una vez, en el escritorio de quien lo escribió, de uno que un equipo de seguridad clasifica como explotable de verdad.

**Definición 4.5** (prueba de concepto y exploit fiable). Una **prueba de concepto** (*proof of concept*, PoC) demuestra que una falla existe y se puede disparar, sin que el resultado tenga que ser útil ni repetible: basta con hacer caer el programa de forma controlada o imprimir un valor que no debería verse. Un **exploit fiable** (*reliable exploit*) logra el resultado buscado (ejecutar una orden, leer un archivo, escalar un privilegio) **de forma consistente**, en el entorno real donde se va a usar, no solo en una máquina de pruebas preparada a mano.

La distancia entre las dos es, casi siempre, más grande que la distancia entre «no hay falla» y «hay una PoC». Una PoC escrita contra un binario compilado sin ASLR, sin canario y sin PIE —como el modelo de este curso, a propósito— puede fallar por completo contra el mismo código fuente compilado con las banderas de serie de una distribución de Linux moderna, porque las direcciones ya no son fijas, hay un canario que detectar o evitar, y el ejecutable mismo puede estar recolocado. Hacerla fiable exige, entre otras cosas: tolerar que el exploit falle alguna vez y que el programa simplemente se reinicie (en vez de dejarlo en un estado a medias que delate el intento), filtrar las direcciones que hagan falta en cada ejecución en vez de asumirlas fijas, y probarla muchas veces en un entorno lo más parecido posible al real. Esa distancia es, también, la razón de fondo de la regla ética del curso: una prueba de concepto contra el binario propio o un reto público enseña el mecanismo sin cruzar la línea de construir algo listo para usar contra software de producción ajeno, que es, precisamente, lo que un exploit fiable necesita y lo que este curso nunca entrega.

## La idea clave

Cuando un atacante controla la dirección de retorno, tiene tres caminos, de más simple a más robusto frente a las defensas modernas: **inyectar su propio código** (shellcode, con un trineo de NOP si no puede acertar la dirección exacta, bloqueado por la memoria no ejecutable), **reutilizar una función que ya existe** (*return-to-libc*, bloqueado si no conoce la dirección real de la biblioteca) o **encadenar fragmentos diminutos de instrucciones que ya están en el binario** (programación orientada al retorno, capaz en principio de expresar cualquier cálculo, y la técnica que mejor resiste cuando la pila no es ejecutable). Contra la aleatorización del espacio de direcciones, la respuesta es filtrar una dirección real antes de construir la cadena, no adivinarla. **Si el atacante no puede inyectar código, reutiliza el que ya está: la defensa tiene que proteger el flujo, no solo la memoria.** Eso es exactamente lo que hace el capítulo siguiente: canarios, memoria no ejecutable, ASLR y las defensas que, juntas, suben el costo de cada uno de estos pasos hasta volverlo poco rentable.

## Pruébate

### Pruébate

- **¿Por qué un desbordamiento de búfer en la pila no sirve de nada si el atacante no puede, además, controlar a dónde salta el programa?**
  Respuesta: Porque sobrescribir memoria por sí solo, sin tocar la dirección de retorno (o algún otro puntero que el programa use para saltar o llamar), como mucho corrompe datos: no cambia qué instrucciones ejecuta el procesador. El objetivo de la explotación es el flujo de control, no el dato en sí.
- **¿Para qué sirve el trineo de NOP, y qué defensa del capítulo 5 lo vuelve inútil incluso si la puntería es perfecta?**
  Respuesta: Sirve para que el exploit funcione aunque la dirección de retorno no acierte el byte exacto del shellcode, porque cualquier punto del trineo conduce igual a él. La memoria no ejecutable (NX) lo vuelve inútil: si la pila no se puede ejecutar, no importa cuán bien apunte el salto, el procesador se niega a correr lo que hay ahí.
- **En la cadena ROP del modelo, ¿para qué sirve el `ret` en `0x40101a`, si no hace nada por sí mismo?**
  Respuesta: Para alinear la pila a 16 bytes antes de llamar a `system`, un requisito de la convención de llamada de x86-64; sin él, `system` podría fallar aunque el resto de la cadena esté bien construida.
- **Un atacante filtra, con una cadena de formato, una dirección que sabe que está dentro de libc. ¿Qué hace con ese dato antes de poder llamar a `system`?**
  Respuesta: Le resta el desplazamiento conocido de esa dirección dentro de libc para obtener la base real de libc en esa ejecución, y después le suma los desplazamientos, también conocidos, de `system`, de `"/bin/sh"` y de los *gadgets* que necesite.
- **¿Qué distingue una prueba de concepto de un exploit fiable?**
  Respuesta: La PoC solo demuestra que la falla existe y se puede disparar, aunque sea una sola vez en un entorno preparado a mano; el exploit fiable logra el resultado buscado de forma consistente en el entorno real, tolerando fallos ocasionales y sin depender de condiciones que no estarán ahí fuera del laboratorio.

## Para investigar

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es *return-oriented programming* con «gadgets JOP» (*jump-oriented programming*) y en qué se diferencia de usar solo `ret`?
   Pista: busca «jump-oriented programming JOP gadgets».
2. ¿Cómo encuentra una herramienta como ROPgadget o ropper los *gadgets* útiles dentro de un binario grande, y qué heurísticas usa para no ahogarse en falsos positivos?
   Pista: busca «ROPgadget tool algorithm gadget search».
3. ¿Qué es el *stack pivoting* y por qué un atacante lo necesita cuando el espacio de la pila que controla es demasiado chico para toda su cadena ROP?
   Pista: busca «ROP stack pivoting technique».
4. El estudio de Shacham de 2007 mostró que la libc de una distribución de Linux de la época bastaba para ser Turing completo. ¿Sigue siendo cierto con las libc modernas y sus defensas?
   Pista: busca «Shacham geometry innocent flesh Turing complete libc».

## Para saber más

### Para saber más

- [Shacham, «The Geometry of Innocent Flesh on the Bone» (2007)](https://hovav.net/ucsd/dist/geometry.pdf) · el artículo que define ROP y demuestra su completitud Turing, en inglés
- [ROP Emporium](https://ropemporium.com/) · retos de ROP públicos y gratuitos, con binarios descargables, en inglés
- [pwn.college](https://pwn.college/) · el curso público de explotación de binarios de la Universidad Estatal de Arizona, en inglés
- [Shacham y otros, «On the Effectiveness of Address-Space Randomization» (2004)](https://hovav.net/ucsd/dist/asrandom.pdf) · el ataque contra PaX de 32 bits citado en el capítulo 5, en inglés
