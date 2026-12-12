---
titulo: "Errores de memoria: desbordamientos, uso tras liberar y compañía"
curso: "Seguridad informática"
posicion: "Capítulo 03 de 14"
url: https://aaramirez.github.io/seguridad-informatica/03-errores-de-memoria.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Errores de memoria: desbordamientos, uso tras liberar y compañía

*Cada etiqueta de envío de la tienda del curso la imprime un binario pequeño, `etiqueta.c`, escrito a propósito con dos fallas de C. Este capítulo abre la primera: un programa que copia una entrada sin mirar cuánto mide el lugar donde la copia. Vas a ver, byte por byte, qué hay justo después del búfer en la memoria del programa, por qué basta escribir un poco más para pisarlo, y cómo esa misma clase de error, con nombres distintos, reaparece en el montículo, en los números enteros y en una de las fugas más grandes de la historia de Internet.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/seguridad-informatica/03-errores-de-memoria.html.

El material de Computación está en proceso de curado: puede tener errores.

## El marco de pila: variables locales, puntero de marco y dirección de retorno

`etiqueta.c` es el programa en C que imprime la etiqueta de envío del pedido 59521 de la tienda del curso: lee el nombre del destinatario por la entrada estándar (*stdin*, el canal por el que el programa recibe lo que se le escribe o se le canaliza) y lo copia a una variable local antes de imprimir la etiqueta completa. Es deliberadamente pequeño, porque lo que va a fallar en él es lo mismo que falla en programas de millones de líneas: dónde vive una variable local y qué hay justo al lado.

> **Imagínalo así.** Piensa en la pila como un mostrador de atención angosto que solo tiene espacio para una fila de bandejas. Cada vez que un empleado (una función) empieza una tarea, pone su propia bandeja encima de la última: ahí deja sus notas (las variables locales), un papelito con el nombre de quien lo llamó (para avisarle cuándo vuelva) y el número de mostrador al que debe volver cuando termine. Si un cliente le entrega un papel más largo de lo que cabe en la bandeja y el empleado lo copia entero sin medirlo, el papel se derrama sobre la bandeja de arriba, tapa el papelito de «a quién avisar» y escribe encima del número de mostrador de vuelta. Cuando el empleado termina, sigue las instrucciones de ese número, aunque ya no diga lo que decía antes.

Cuando un programa llama a una función, el procesador reserva un tramo de la **pila** (*stack*) para ella: su **marco de pila** (*stack frame*). Ahí viven las variables locales de la función, dos direcciones que sirven para volver a donde estaba el programa, y (si la función recibe más argumentos de los que caben en registros) una copia de esos argumentos. La pila crece hacia las direcciones de memoria más bajas: cada llamada nueva empieza unos bytes *por debajo* de donde terminó la anterior, así que, dibujada con las direcciones altas arriba, la pila crece hacia abajo en el dibujo, lo mismo que las bandejas de la analogía se apilan hacia arriba del escritorio pero la cuenta de memoria baja.

En la arquitectura de este curso, **x86-64** con la convención de llamada de **System V** (la que usan Linux y macOS), dos piezas del marco importan para lo que sigue:

- El **puntero de marco** (*frame pointer*), guardado en el registro `rbp` mientras la función corre, apunta al principio de su propio marco: ahí la función anota, antes de usar `rbp` para lo suyo, el valor que `rbp` tenía en la función que la llamó (el **`rbp` guardado**, para poder restaurarlo al volver).
- La **dirección de retorno** (*return address*): cuando el programa ejecuta una instrucción `call`, el procesador empuja a la pila la dirección de la instrucción siguiente a la del `call`, y la función nueva la deja ahí, justo arriba de lo que guardó de `rbp`. Al terminar, la instrucción `ret` saca esa dirección de la pila y salta ahí: es la manera en que la función sabe, sin que nadie se lo diga aparte de la propia pila, a qué instrucción volver.

El marco de pila completo, el apuntador de pila `rsp`, los registros y las instrucciones `call`/`ret` están explicados con calma, y con la convención de llamada de **RISC-V** (un repertorio de instrucciones abierto y gratuito, sin licencia, distinto de x86-64) en vez de x86-64, en [Arquitectura del computador: funciones y la pila](https://aaramirez.github.io/arquitectura-del-computador/07-funciones-y-pila.html); aquí solo hace falta saber dónde está cada cosa para ver qué pasa cuando se escribe de más.

`imprimir_etiqueta`, la función de `etiqueta.c` que arma la etiqueta, declara una variable local `char nombre[32]`: 32 bytes para el nombre del destinatario. Compilada sin canario (*stack canary*, un valor secreto que el compilador pone antes de la dirección de retorno para detectar que alguien la pisó; bandera `-fno-stack-protector`) y sin aleatorización (ASLR, *address space layout randomization*, cambiar de lugar la memoria en cada ejecución, y PIE, *position-independent executable*, el programa mismo reubicable; sin él, `-no-pie`), su marco de pila sigue siempre el mismo plano, y ese plano es **el modelo que usa todo el curso** desde aquí hasta el capítulo 6: las cifras reales dependen del compilador, su versión y sus banderas, y se miden con `gdb` sobre el binario propio, pero la forma —un búfer, después el `rbp` guardado, después la dirección de retorno— es la misma en cualquier función de C sin protecciones sobre x86-64.

*Diagrama: **El marco de pila de `imprimir_etiqueta`, sin canario.** Direcciones altas arriba, la pila crece hacia abajo. Seis celdas de 8 bytes cada una, con su desplazamiento desde el principio de `nombre`. Arriba, 40–47, con borde `--warm`, la dirección de retorno, `0x401235` dentro de `main`; debajo, 32–39, el `rbp` guardado (en `--line`); y abajo, 0–7, 8–15, 16–23 y 24–31, los 32 bytes de `nombre` (en `--accent-soft`). Una nota a la derecha marca que 40 bytes separan el inicio de `nombre` de la dirección de retorno.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/03-errores-de-memoria.html#03-diagrama-1))

## Desbordamiento de búfer en la pila: `gets`, `strcpy` y la dirección de retorno pisada

**Definición 3.1** (desbordamiento de búfer). Un **desbordamiento de búfer** (*buffer overflow*) ocurre cuando un programa escribe en un búfer más bytes de los que reservó para él, y esos bytes de más terminan escribiendo en la memoria que seguía al búfer: otra variable, metadatos del asignador o, en la pila, el `rbp` guardado y la dirección de retorno.

La causa de fondo es que C no comprueba límites por sí solo: un `char nombre[32]` es, para el compilador, una dirección y un tamaño que **el programador** debe respetar; nada en el lenguaje impide escribir en `nombre[32]`, `nombre[40]` o más allá. Tres funciones clásicas de la biblioteca estándar de C facilitan el error porque no reciben el tamaño del destino:

- `gets(buf)`: lee una línea de la entrada estándar sin límite, hasta el salto de línea. Tan peligrosa que el estándar de C la eliminó en C11 y los compiladores actuales ni la ofrecen.
- `strcpy(dst, src)`: copia `src` a `dst` hasta encontrar un byte cero, sin mirar cuánto mide `dst`.
- `sprintf(buf, formato, ...)` sin el límite de `snprintf`: igual que `strcpy`, sin tope.

`etiqueta.c` no usa ninguna de las tres: usa `memcpy(nombre, entrada, largo)`, y esa elección es parte de la falla, no un descuido. La función recibe el largo exacto que `read()` leyó de la entrada estándar y copia exactamente esa cantidad de bytes, sin mirar que `nombre` solo tiene 32, y sin agregar ningún terminador (el arreglo arranca en ceros, `char nombre[32] = {0}`, solo para que una entrada corta quede terminada). Con `strcpy` la demostración de este capítulo sería imposible: `strcpy` copia hasta el primer byte cero, y la dirección de retorno que el ataque necesita escribir, como cualquier dirección de 64 bits en un programa compilado sin aleatorización ni posición independiente, trae bytes en cero en su mitad alta (`0x401176` son los bytes `76 11 40 00 00 00 00 00`: los últimos cinco son cero). `strcpy` cortaría la copia en el primer `0x00` y la entrada nunca llegaría completa a la dirección de retorno. `memcpy` no mira el contenido, solo el largo, así que una entrada que lleva bytes cero en el medio —como una dirección de memoria— se copia entera. Por eso el binario de la tienda usa `memcpy`: para que el laboratorio pueda escribir una dirección real, no solo texto.

La segunda falla de `etiqueta.c`, `printf(nombre)` en vez de `printf("%s", nombre)`, es una **cadena de formato** y se explica más adelante en este mismo capítulo; aquí interesa solo la primera, la del `memcpy`.

> **Laboratorio interactivo: Escribe un nombre cada vez más largo en el binario de la tienda y mira, byte a byte, cómo pisa el `rbp` guardado y la dirección de retorno**
>
> Con el modelo del curso (marco de `imprimir_etiqueta` sin canario: `nombre` en los bytes 0–31, `rbp` guardado en 32–39, retorno en 40–47) mueve el deslizador de «bytes escritos» de 0 a 48. Con 0 a 31, la entrada cabe en `nombre` y no pasa nada raro. De 32 a 39 empieza a pisar el `rbp` guardado, byte por byte: la etiqueta sale (con basura al final, porque `nombre` ya no termina en cero) y el programa se cae al volver de `main` (error de segmento, *segmentation fault*: accedió a memoria que no le corresponde), porque `main` usa ese `rbp` para cerrar su propio marco. Con exactamente 40 bytes, el relleno llena `nombre` y el `rbp` guardado por completo (los bytes escritos cubren los offsets 0 a 39) pero todavía no toca la dirección de retorno, que empieza en el offset 40: `imprimir_etiqueta` vuelve a `0x401235`, y el programa cae poco después, al salir de `main`, por el `rbp` pisado. Con 41 bytes, el primero de los 8 bytes de la dirección de retorno (su byte más bajo, por el orden little-endian) pasa a valer `0x41`: el programa salta a `0x401241` (dentro de `main`, pero a media instrucción) y cae. Pulsa «Escribir la dirección de `abrir_bodega`» para poner, después de 40 bytes de relleno, los 8 bytes de `0x401176` en little-endian (`76 11 40 00 00 00 00 00`): el `ret` de `imprimir_etiqueta` salta ahí y el panel muestra la salida real del binario, «Acceso a la bodega concedido.», aunque `abrir_bodega` nunca se llama en el código fuente. Estas cifras son del modelo del curso: las de tu propio binario se miden con `gdb` (`disassemble`, `info frame`) y pueden cambiar con el compilador.
>
> Dirección de retorno normal del modelo: `0x401235` (dentro de `main`). `abrir_bodega` está en `0x401176`. Las direcciones de 64 bits se escriben en la pila en orden little-endian: el byte más bajo va primero.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/03-errores-de-memoria.html#03-lab-1

Lo que el laboratorio muestra con un deslizador, un atacante lo hace con una sola entrada construida a mano: 40 bytes de relleno (pueden ser cualquier valor, porque nunca se leen como instrucciones, solo rellenan hasta llegar a la dirección de retorno) seguidos de los 8 bytes de la dirección a la que quiere saltar, en el orden de bytes **little-endian** de x86-64 (el byte menos significativo primero). Esta construcción —medir cuántos bytes separan el búfer de la dirección de retorno y escribir una dirección ahí— es el esqueleto de todos los exploits del capítulo siguiente; lo único que cambia es **a qué dirección** se salta y qué hay en ella.

### Práctica (en la terminal): Mide, con tu propio binario y `gdb`, cuántos bytes separan un búfer de la dirección de retorno

Vas a compilar `etiqueta.c` sin protecciones (solo en Linux, o en **WSL** —*Windows Subsystem for Linux*, el subsistema de Linux para Windows— si usas Windows: `wsl --install` instala Ubuntu; en macOS, con `clang` y `lldb` en vez de `gdb`, y sin `checksec`) y a confirmar con el depurador el desplazamiento que el modelo de este capítulo da por sentado.

```
# Linux y WSL
curl -O https://aaramirez.github.io/seguridad-informatica/codigo/etiqueta.c
gcc -O0 -g -fno-stack-protector -z execstack -no-pie etiqueta.c -o etiqueta
gdb ./etiqueta
```

Prepara dos archivos de entrada y entra a `gdb`:

```
printf 'Renata Ortiz' > normal.txt
python3 -c "print('A'*48)" > entrada.txt
gdb ./etiqueta
```

Dentro de `gdb`:

```
disassemble imprimir_etiqueta
break *0xDIRECCION
run < normal.txt
```

1. En la salida de `disassemble` (que muestra los desplazamientos en decimal, como `<+58>`), busca la instrucción `ret` de `imprimir_etiqueta` y copia su dirección en hexadecimal, a la izquierda. Reemplaza `0xDIRECCION` por ella para poner el punto de ruptura justo en el `ret`.
2. Cuando el programa pare ahí, ejecuta `x/8gx $rsp` para ver los 8 bytes del tope de la pila: ahí está la dirección a la que `ret` va a saltar (con una entrada normal, una dirección dentro de `main`).
3. Sal con `quit`, vuelve a entrar a `gdb`, repite el `break` y ejecuta `run < entrada.txt` (las 48 `A` que guardaste). Usa `x/8gx $rsp` en el mismo punto: la dirección de retorno queda completamente en `0x4141414141414141`. Prueba con menos `A` (41, 40) y compara cuántas hacen falta antes de que el retorno empiece a cambiar.

**Qué observar:** el número exacto de bytes que preceden a la dirección de retorno en tu compilador y tu sistema. Con las banderas del modelo del curso y `gcc`, debería dar 40, como en el capítulo; con otra versión de `gcc`, otra alineación o `-O1` en adelante puede cambiar, porque el compilador decide cuánto espacio extra reserva en la pila.

## Desbordamiento en el montículo y metadatos del asignador

La pila no es el único lugar donde algo puede desbordarse. El **montículo** (*heap*) es la región de memoria que un programa pide en tiempo de ejecución con `malloc` (en C) o `new` (en C++), para datos cuyo tamaño no se conoce de antemano o que deben sobrevivir a la función que los creó. A diferencia de la pila, donde el compilador calcula los desplazamientos, en el montículo es el **asignador de memoria** (*memory allocator*, la parte de la biblioteca estándar que atiende `malloc` y `free`) quien decide dónde queda cada bloque, y para hacerlo guarda sus propios datos junto a cada bloque: sobre todo, el tamaño del bloque y a veces un enlace al bloque libre siguiente. A esos datos se les llama **metadatos del asignador** (*allocator metadata* o *chunk header*, en la terminología de glibc).

> **Imagínalo así.** Un asignador de montículo se parece a un depósito de casilleros donde cada casillero lleva, pegada por fuera, una etiqueta con su propio tamaño: «este mide 64 bytes». Si guardas en el casillero más de lo que su etiqueta dice, lo que sobra no desaparece: se derrama sobre la etiqueta del casillero de al lado, y la próxima vez que alguien lea esa etiqueta para saber cuánto espacio tiene ese casillero, lee el número que tú escribiste encima.

Un **desbordamiento de montículo** (*heap overflow*) escribe más allá de un bloque reservado con `malloc` y corrompe los metadatos del bloque siguiente, casi siempre su campo de tamaño. El asignador confía ciegamente en ese campo la próxima vez que lo usa: al liberar o reutilizar el bloque corrompido, puede terminar tratando un número que el atacante eligió como si fuera un tamaño o un puntero legítimos, y desde ahí escribir en una dirección arbitraria. La explotación completa del montículo (encadenar una corrupción de metadatos hasta una escritura controlada) es un tema de posgrado por sí solo; este curso la deja en lo esencial y la retoma, a grandes rasgos, en el capítulo siguiente. Lo que importa aquí es la idea común con el desbordamiento de pila: **escribir más de lo reservado corrompe lo que viene después**, solo que «lo que viene después» ya no es una dirección de retorno sino la contabilidad interna del asignador.

*Diagrama: **Un desbordamiento de montículo.** Dos bloques consecutivos del montículo, cada uno dibujado como una cabecera de metadatos (`--line`) con el tamaño de su propio bloque, seguida de su celda de datos (`--accent-soft`). Un dato del atacante (`--warm`) escrito más allá del primer bloque sobrescribe la cabecera del segundo: el campo de tamaño pasa de un valor legítimo a uno elegido por el atacante. A la derecha, qué hace el asignador la próxima vez que usa esa cabecera: confía en el número y escribe o libera memoria donde no debería.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/03-errores-de-memoria.html#03-diagrama-2))

## Uso tras liberar y doble liberación

El montículo tiene una segunda familia de errores que no necesita ningún desbordamiento: basta con usar mal el ciclo de vida de un bloque.

**Definición 3.2** (uso tras liberar y doble liberación). Un **uso tras liberar** (*use-after-free*) ocurre cuando un programa sigue usando un puntero después de haber llamado a `free` sobre la memoria a la que apunta. Una **doble liberación** (*double free*) ocurre cuando llama a `free` dos veces sobre el mismo bloque.

`free(p)` le dice al asignador «ya no necesito esta memoria», y el asignador queda libre de dársela a la próxima llamada a `malloc` que pida un tamaño parecido. El puntero `p`, sin embargo, sigue teniendo el mismo valor: nada en C lo borra ni lo pone en `NULL` automáticamente. Si el programa, por un error de lógica, vuelve a leer o escribir a través de `p` después del `free`, está tocando memoria que el asignador puede haber entregado ya a otra parte del programa para otra cosa completamente distinta.

> **Imagínalo así.** Es el casillero de un gimnasio que devuelves en recepción al salir. Si, camino a la puerta, sigues usando la llave que no entregaste para abrirlo «una vez más», puede que el casillero ya tenga las cosas de otra persona adentro: sigues viendo un casillero, pero ya no es tuyo, y lo que guardes o leas ahí interfiere con quien lo recibió.

El peligro concreto es que **dos punteros del programa terminan apuntando al mismo bloque de memoria con significados distintos**: el puntero viejo, que el programador cree inválido pero sigue usando, y el puntero nuevo que el asignador entregó de buena fe tras el `malloc` siguiente. Si el tipo de dato del puntero viejo incluye, por ejemplo, un puntero a función (una tabla de funciones virtuales en C++, o un campo de función en una estructura de C), y el atacante controla qué se escribe en el bloque reutilizado, puede terminar logrando que el programa salte a una dirección de su elección la próxima vez que use el puntero viejo. La doble liberación es un caso particular: llamar a `free` dos veces sobre el mismo puntero dos veces corrompe la lista interna de bloques libres del asignador, porque la segunda llamada vuelve a insertar un bloque que ya estaba insertado, y el asignador puede terminar entregando el mismo bloque de memoria a dos partes del programa a la vez (**fragmentación interna** que un atacante dirige a propósito).

> **Laboratorio interactivo: Un asignador de montículo de juguete: libera un bloque, reutilízalo y mira cómo dos punteros terminan apuntando al mismo lugar**
>
> Un montículo simulado de 8 casillas, cada una con su dueño (A, B o ninguno) y su contenido. Pide un bloque con «A = malloc(1)», libera «A» con el botón «free(A)», y antes de pedir nada más, el programa de prueba sigue leyendo a través de A: el panel muestra qué contenido devuelve (el que quedó, no un error). Pide ahora «B = malloc(1)»: el asignador, por su política de «primer bloque libre», entrega el mismo casillero que tenía A. Escribe un valor en B y mira cómo, al volver a leer a través de A, el valor que aparece es el que B acaba de escribir: A y B son, en ese instante, el mismo casillero con dos nombres. Prueba también «free(A)» dos veces seguidas (doble liberación) y mira cómo la lista de casillas libres del asignador termina con la misma casilla anotada dos veces.
>
> El asignador de juguete entrega siempre la **primera** casilla libre de su lista. Un puntero (A o B) sigue teniendo el número de su casilla aunque se haya liberado: nada lo borra automáticamente.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/03-errores-de-memoria.html#03-lab-2

## Desbordamiento y truncamiento de enteros

No todo error de memoria empieza con un puntero: muchos empiezan con un número que se comporta distinto de lo que el programador esperaba. Los tipos enteros de C tienen un tamaño fijo en bits y se **envuelven** cuando el resultado de una operación no cabe.

**Definición 3.3** (desbordamiento y truncamiento de enteros). Un **desbordamiento de enteros** (*integer overflow*) ocurre cuando el resultado de una operación aritmética no cabe en el tipo que lo guarda y el valor «da la vuelta»: un `unsigned char` (8 bits, de 0 a 255) al que se le suma 1 estando en 255 pasa a 0. Un **truncamiento de enteros** (*integer truncation*) ocurre cuando un valor se convierte a un tipo más chico y pierde los bits altos: un entero de 32 bits con el valor 65.540 (`0x10004`), convertido a 16 bits, queda en 4 (`0x0004`).

El peligro de seguridad aparece casi siempre en un cálculo de tamaño que alimenta a `malloc` o a una copia. Un patrón clásico: `malloc(n * sizeof(elemento))` donde `n` es un valor que llega del usuario. Si `n` es muy grande, `n * sizeof(elemento)` puede desbordar el tipo entero que usa la multiplicación y dar un número pequeño: el programa reserva un bloque chico creyendo que reservó uno grande, y la copia que sigue, hecha con el `n` original (grande), **desborda ese bloque chico**. El desbordamiento de enteros no es, por sí mismo, un error de memoria: se vuelve uno cuando su resultado se usa para decidir cuánta memoria reservar o cuánto copiar.

Un segundo patrón frecuente mezcla con y sin signo. Una función que recibe el largo de un dato como `int` (con signo) y lo compara con `if (largo > tamaño_maximo)` parece segura hasta que `largo` llega en negativo: la comparación pasa (un número negativo nunca es mayor que uno positivo), pero si ese mismo `largo` negativo se pasa después a una función como `memcpy`, cuyo tercer parámetro es `size_t` (sin signo, 64 bits en x86-64), el valor negativo se reinterpreta como un número sin signo enorme —cerca de $2^{64}$— y la copia intenta mover una cantidad de memoria descomunal, lo que en la práctica también termina en un desbordamiento o en una caída del programa.

| Patrón | Qué falla |
|---|---|
| `malloc(n * tam)` con `n` grande | la multiplicación desborda y reserva menos de lo que el programa cree |
| largo con signo comparado y después usado sin signo | un valor negativo pasa la comprobación y se reinterpreta como un entero gigantesco |
| convertir un largo de 32 a 16 bits | se pierden los bits altos y un valor grande parece chico |

## Cadenas de formato: `printf` con datos del usuario

La segunda falla de `etiqueta.c` no toca un búfer: toca cómo `printf` interpreta su primer argumento.

**Definición 3.4** (vulnerabilidad de cadena de formato). Una **vulnerabilidad de cadena de formato** (*format string vulnerability*) ocurre cuando un programa pasa un dato que viene del usuario como el argumento de **formato** de una función de la familia `printf`, en vez de pasarlo como un dato a imprimir.

La forma correcta de imprimir una cadena arbitraria es `printf("%s", nombre)`: el primer argumento, el formato, es un texto fijo que el programador escribió (`"%s"`), y `nombre` es solo el dato que ese `%s` consume. `etiqueta.c` escribe `printf(nombre)`, sin ningún formato propio: si `nombre` contiene a su vez secuencias `%`, `printf` las interpreta como si el programador las hubiera puesto ahí.

`printf` recibe sus argumentos extra (los que llenan los `%d`, `%s`, `%x`…) por la pila y por los registros que la convención de llamada reserva para argumentos, y los va tomando **en orden** a medida que encuentra cada `%` en el formato, confiando en que hay tantos argumentos como marcadores. Si el formato no trae ningún argumento propio (porque es la entrada del usuario, no el texto del programador) pero sí trae marcadores `%`, `printf` sigue leyendo esos lugares de todas formas: lee lo que había ahí antes de la llamada, que es memoria del programa que nadie le pasó a propósito.

*Diagrama: **`printf(nombre)` con `nombre = "%x %x %x %n"`.** El programa llama a `printf` con un solo argumento, el propio `nombre`. `printf` lee el formato, encuentra cuatro marcadores (`%x %x %x %n`) y, para cada uno, toma «el siguiente argumento» de donde la convención de llamada los deja: como no hay más argumentos reales, lee registros y posiciones de la pila que quedaron de la llamada anterior. Los tres `%x` imprimen esos valores en hexadecimal: bytes de memoria del programa que el atacante no debería poder leer. El `%n`, el más peligroso de los especificadores, no imprime nada: **escribe** en la dirección que recibe como argumento la cantidad de caracteres impresos hasta ese punto. Si esa dirección también la controla el atacante (puesta a propósito más adelante en la misma cadena), `%n` se convierte en una escritura arbitraria en una dirección arbitraria.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/03-errores-de-memoria.html#03-diagrama-3))

Con `%x` repetidos, un atacante puede leer la pila del programa, byte a byte, hasta encontrar algo útil: una dirección de retorno, un puntero a una cadena interesante, un valor que debería ser secreto. Con `%s`, puede hacer que `printf` trate un valor numérico cualquiera que esté en esa posición como si fuera un puntero a una cadena de texto, y si ese valor no es una dirección válida, el programa se cae leyendo memoria que no le pertenece. Con `%n`, el programa escribe en memoria arbitraria, y esa escritura puede apuntar, con el mismo espíritu que el desbordamiento de pila, a una dirección de retorno o a un puntero a función. Por eso los compiladores modernos (y herramientas de análisis estático, capítulo 6) marcan `printf(variable)` como una advertencia (`-Wformat-security` en GCC y Clang) y por eso el patrón correcto, `printf("%s", variable)`, cierra la falla por completo: ahí el formato siempre lo escribe el programador, nunca el usuario.

## El caso Heartbleed (2014): una lectura fuera de los límites

No todos los errores de memoria escriben donde no deben; algunos **leen** donde no deben, y esa clase —la **lectura fuera de los límites** (*out-of-bounds read*)— protagonizó uno de los incidentes más citados de la seguridad informática.

> **Un caso real.** En 2014, un error en **OpenSSL**, la biblioteca de cifrado que usan la mayoría de los servidores web para **TLS** (*Transport Layer Security*, el protocolo que cifra la conexión entre un navegador y un servidor), permitió leer hasta 64 KB de la memoria de un servidor en cada petición, sin dejar rastro en los registros habituales: tan solo con conectarse y enviar un mensaje especialmente construido. El error vivió sin que nadie lo notara durante más de dos años.

La causa fue la **extensión de latido** (*heartbeat extension*, definida en el [RFC 6520](https://www.rfc-editor.org/rfc/rfc6520)) de TLS: un mecanismo para que un lado de una conexión le pida al otro «mándame de vuelta estos mismos datos, para confirmar que la conexión sigue viva», con un mensaje que lleva los datos **y el largo que el que pregunta dice que tienen**. El error, registrado como **CVE-2014-0160** y conocido como **Heartbleed**, afectó a OpenSSL 1.0.1 hasta la versión 1.0.1f (las ramas 1.0.0 y 0.9.8 no tenían la extensión y no eran vulnerables): el servidor **confiaba en el largo que el cliente decía** sin comprobar que coincidiera con los datos que de verdad había enviado. Un cliente podía mandar un mensaje de un byte de datos reales diciendo «estos datos miden 65.535 bytes», y el servidor respondía copiando ese byte **más los 65.534 bytes siguientes de su propia memoria**, hasta 64 KB por petición, sin límite en cuántas veces se podía repetir la petición.

*Diagrama: **Heartbleed: una petición de latido que miente sobre su largo.** El cliente manda un mensaje de latido con un byte de datos reales («h») y un campo de largo que dice 65.535. El servidor, sin comprobar que el largo declarado coincida con lo recibido, arma la respuesta copiando «largo declarado» bytes a partir de donde empiezan los datos del cliente: un byte es el dato real, y los otros 65.534 son lo que ya estaba en esa región de memoria del servidor —en la práctica, fragmentos de claves privadas, cookies de sesión o contraseñas que pasaron por ahí momentos antes—. El servidor responde con todo eso, convencido de que solo está devolviendo el latido.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/03-errores-de-memoria.html#03-diagrama-4))

Lo que hacía grave a Heartbleed no era una escritura corrupta sino la lectura misma: cualquier dato que hubiera pasado por la memoria del proceso de OpenSSL —claves privadas del certificado TLS del servidor, contraseñas en texto claro de sesiones recién cerradas, cookies de sesión de otros usuarios— podía terminar en esa respuesta, y el ataque no dejaba ningún registro inusual porque, para el servidor, era un latido de TLS perfectamente válido. El vector **CVSS** (*Common Vulnerability Scoring System*, el sistema estándar que puntúa de 0 a 10 la severidad de una falla) 3.1 de CVE-2014-0160, `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`, da 7,5 (severidad **alta**): red, sin complicación, sin privilegios ni interacción del usuario, y confidencialidad alta con integridad y disponibilidad intactas —exactamente el perfil de «leer todo, no tocar nada»—. El arreglo, en OpenSSL 1.0.1g (7 de abril de 2014, el mismo día en que se hizo público), agregó la comprobación que faltaba: que el largo declarado no pase del tamaño real del mensaje recibido. Las defensas de fondo frente a esta clase de error —comprobar siempre los límites, y los sanitizadores (*sanitizers*, instrumentación que comprueba los límites mientras el programa corre)— se ven en el [capítulo 6](https://aaramirez.github.io/seguridad-informatica/06-analisis-y-fuzzing.html); las mitigaciones generales del sistema y del compilador, en el [capítulo 5](https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html).

## La idea clave

Todo lo que este capítulo mostró —la pila, el montículo, los enteros, el formato, Heartbleed— es la misma idea con un disfraz distinto: C y C++ confían en que el programador respete los límites que declaró, y no hacen nada cuando no los respeta. Un `memcpy` sin comprobar el largo escribe sobre la dirección de retorno; un `malloc` mal calculado reserva menos de lo que el programa cree; un puntero usado después de su `free` apunta a memoria que ya es de otro; un `printf` con el formato equivocado lee y escribe donde el atacante decide; un largo que miente hace que un servidor entero devuelva su memoria privada. **Todo error de memoria es un dato que termina donde el programa esperaba otra cosa.** El próximo capítulo toma exactamente este punto de partida —una dirección de retorno que el atacante controla— y muestra hasta dónde se puede llevar: de pisar un valor a decidir, por completo, qué hace el programa a continuación.

## Pruébate

### Pruébate

- **¿Por qué `etiqueta.c` usa `memcpy` y no `strcpy` para copiar el nombre al búfer?**
  Respuesta: Porque la entrada que el laboratorio necesita escribir incluye una dirección de 64 bits, y las direcciones traen bytes en cero; `strcpy` corta la copia en el primer byte cero y la dirección nunca llegaría completa. `memcpy` copia el largo exacto que se le indica, sin mirar su contenido.
- **En el marco de pila del modelo (sin canario), ¿cuántos bytes hay que escribir para empezar a pisar la dirección de retorno, y por qué ese número?**
  Respuesta: Más de 40: 32 del búfer `nombre` más 8 del `rbp` guardado. Con 40 bytes el retorno sigue intacto; el byte 41 es el primero de la dirección de retorno (el offset 40), y con 41 `A` su byte bajo ya cambia.
- **Un programa valida `if (largo > 1000)` antes de copiar `largo` bytes con `memcpy`, y `largo` es un `int` con signo. ¿Qué pasa si `largo` llega en −1?**
  Respuesta: La comparación con signo pasa (−1 no es mayor que 1000), pero `memcpy` recibe su tercer argumento como `size_t` sin signo, así que −1 se reinterpreta como un número cercano a $2^{64}$: la copia intenta mover una cantidad de memoria enorme.
- **¿Qué hace distinto el especificador `%n` de `printf` frente a `%x` o `%s`, y por qué es el más peligroso de una cadena de formato?**
  Respuesta: `%x` y `%s` solo leen e imprimen memoria que no les corresponde; `%n` escribe en la dirección que recibe como argumento la cantidad de caracteres impresos hasta ese punto. Si el atacante controla esa dirección, logra una escritura arbitraria, no solo una lectura.
- **¿Por qué Heartbleed no dejaba rastro en los registros habituales de un servidor?**
  Respuesta: Porque, para el servidor, cada petición era un latido de TLS perfectamente válido: el error estaba en confiar en un campo de largo que no coincidía con los datos reales, no en una petición con una forma reconociblemente maliciosa.

## Para investigar

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué hace exactamente la bandera `-fstack-protector` de GCC (el canario) y en qué orden coloca las variables locales para reducir el riesgo de un desbordamiento?
   Pista: busca «GCC stack-protector variable reordering».
2. ¿Por qué la convención de llamada de x86-64 de System V usa registros para los primeros seis argumentos enteros en vez de solo la pila, y qué cambia eso para un atacante que construye un exploit?
   Pista: busca «System V AMD64 ABI calling convention registers».
3. AddressSanitizer detecta un uso tras liberar añadiendo una «zona de cuarentena» antes de reciclar un bloque. ¿Cómo funciona esa cuarentena?
   Pista: busca «AddressSanitizer quarantine use-after-free».
4. El informe de Codenomicon y Neel Mehta que dio nombre a Heartbleed usó un logo y un sitio propios para explicarlo al público. ¿Qué otras vulnerabilidades famosas (Shellshock, Spectre) siguieron esa misma estrategia de comunicación, y qué se discutió sobre si conviene?
   Pista: busca «branded vulnerabilities naming logo criticism».

## Para saber más

### Para saber más

- [Aleph One, «Smashing the Stack for Fun and Profit» (Phrack 49, 1996)](http://phrack.org/issues/49/14.html) · el artículo que popularizó el desbordamiento de pila, en inglés
- [heartbleed.com](https://heartbleed.com/) · la explicación oficial de Heartbleed, con el mecanismo y la cronología, en inglés
- [NVD: CVE-2014-0160](https://nvd.nist.gov/vuln/detail/CVE-2014-0160) · la ficha oficial, con el vector CVSS, en inglés
- [Arquitectura del computador: funciones y la pila](https://aaramirez.github.io/arquitectura-del-computador/07-funciones-y-pila.html) · el marco de pila y la convención de llamada, con RISC-V
