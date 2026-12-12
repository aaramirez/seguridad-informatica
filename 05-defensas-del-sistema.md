---
titulo: "Defensas del sistema: canarios, ASLR, NX y lenguajes seguros"
curso: "Seguridad informática"
posicion: "Capítulo 05 de 14"
url: https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Defensas del sistema: canarios, ASLR, NX y lenguajes seguros

*El capítulo 4 terminó con un binario de la tienda que se rendía a tres exploits. Este explica por qué un programa compilado hoy casi nunca se rinde así: el compilador, el sistema operativo y el procesador ponen, cada uno, un obstáculo distinto entre el error y el control. Recorres cada defensa por lo que le quita al atacante (el valor que necesitaba conocer, el permiso que necesitaba tener, el salto que necesitaba dar), mides con números cuánto cuesta vencerla, y terminas con la lección que más se repite en la seguridad: ninguna basta sola, y la más barata de todas es no tener el error.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html.

El material de Computación está en proceso de curado: puede tener errores.

## Canarios de pila

En los capítulos [3](https://aaramirez.github.io/seguridad-informatica/03-errores-de-memoria.html) y [4](https://aaramirez.github.io/seguridad-informatica/04-explotacion.html) el atacante tenía una vía fácil: el búfer `nombre` de `etiqueta.c` está justo debajo de la dirección de retorno, y escribir de más la pisa. Las defensas de este capítulo no arreglan el error (copiar sin mirar el largo sigue estando mal), sino que **suben el costo de aprovecharlo**. Empiezan por la más antigua.

> **Imagínalo así.** En las minas de carbón se llevaba un canario enjaulado: si el aire se volvía venenoso, el pájaro caía antes que los mineros y daba tiempo de salir. El **canario de pila** (*stack canary*, también *stack cookie*) es un valor secreto que el compilador deja entre el búfer y la dirección de retorno. Para llegar a la dirección de retorno, un desbordamiento contiguo tiene que pisar al canario; si al terminar la función el canario cambió, el programa sabe que algo escribió de más y se detiene **antes** de usar la dirección de retorno.

La idea es de Crispin Cowan y sus colegas, con una herramienta llamada StackGuard (USENIX Security, 1998). Hoy la traen todos los compiladores: GCC (*GNU Compiler Collection*) y Clang con `-fstack-protector`, Visual C++ con `/GS`. El mecanismo tiene tres pasos, que el compilador agrega solo:

1. **Prólogo** (*prologue*): al entrar en la función, copia el valor de referencia a la pila, entre las variables locales y el `rbp` guardado. En x86-64 con glibc ese valor vive en el almacenamiento local del hilo, en `fs:0x28`, y el sistema lo sortea al arrancar cada proceso.
2. **Cuerpo**: la función corre. Si el error se dispara, la escritura de más cruza el canario.
3. **Epílogo** (*epilogue*): antes de `ret`, compara el canario de la pila con el de referencia. Si difieren, llama a `__stack_chk_fail`, que imprime `*** stack smashing detected ***` y aborta el proceso.

*Diagrama: **El marco de `imprimir_etiqueta` sin y con canario** (modelo del curso, x86-64, direcciones altas arriba). Sin canario, la dirección de retorno está 40 bytes por encima del inicio de `nombre`. Con canario, el compilador mete 8 bytes entre el búfer y el `rbp` guardado: el canario ocupa los bytes 32 a 39 y la dirección de retorno pasa a los bytes 48 a 55. Todo desbordamiento contiguo que llegue al retorno atraviesa el canario. Las cifras exactas cambian con el compilador y se miden con `gdb`.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html#05-diagrama-1))

*Diagrama: **Qué pasa con el canario, en el tiempo.** El prólogo copia el valor de referencia a la pila. La función copia el nombre, con un largo que desborda el búfer y pisa el canario. En el epílogo la comparación falla y el programa llama a `__stack_chk_fail` en vez de ejecutar `ret`: el control del atacante no llega a ejecutarse. Abajo, el mismo recorrido con una entrada que cabe: el canario intacto y el retorno normal.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html#05-diagrama-2))

En el modelo del curso, con el canario puesto los desplazamientos desde `nombre` son: búfer en los bytes 0 a 31, **canario en el 32 a 39**, `rbp` guardado en el 40 a 47 y dirección de retorno en el **48 a 55**. En la figura 1 se ve por qué las tres clases de ataque del capítulo anterior (volver a una función del programa, inyectar código, encadenar fragmentos) quedan igual de frenadas: las tres empiezan por el mismo desbordamiento, que ahora delata.

El canario trae dos detalles de diseño que merecen explicación:

- **Su byte bajo es `0x00`.** Las funciones de cadenas de C (`strcpy`, `gets`) se detienen en el primer cero. Un canario que empieza en cero hace que un desbordamiento por cadena no pueda *reescribirlo* con su valor verdadero a la vez que sigue copiando. Los otros siete bytes son azar: 56 bits.
- **No protege todas las funciones.** `-fstack-protector` solo pone canario en funciones con arreglos de caracteres de 8 bytes o más (o que llaman a `alloca`); `-fstack-protector-strong` lo extiende a cualquier función con un arreglo local o que toma la dirección de una variable local; `-fstack-protector-all` protege todas; `-fstack-protector-explicit` solo las marcadas. Cuesta unas pocas instrucciones por llamada, por eso las distribuciones usan `strong` como compromiso. El compilador también **reordena** las variables locales para que los arreglos queden justo debajo del canario: un desbordamiento no alcanza a pisar un puntero o una bandera local sin pasar por él.

**Dónde falla un canario.** Detecta una escritura contigua que cruza el valor, y detecta tarde, al volver de la función. No ayuda cuando:

- el atacante **lee** el canario con otra falla (como la cadena de formato `printf(nombre)` del propio binario de la tienda, que permite leer la pila) y lo reescribe con su valor correcto;
- la escritura **no es contigua** y salta el canario (por ejemplo, una escritura a una dirección que el atacante elige);
- el error está en el montículo (*heap*, la memoria que el programa pide mientras corre) y no en la pila, o la función no tenía canario;
- un servidor **bifurca procesos** (`fork`) para atender cada cliente y los hijos heredan el mismo canario: el atacante puede ir probando valores y mirando cuál no mata al hijo, byte por byte, con a lo sumo $7 \times 256 = 1.792$ intentos en vez de $2^{56}$. La defensa es volver a ejecutar el programa (`exec`) en cada hijo, o vigilar las caídas repetidas.

## Memoria no ejecutable (NX, DEP y W^X)

El segundo obstáculo ataca otro supuesto: que lo que el atacante escribe en la pila se pueda **ejecutar**. Los procesadores x86 antiguos no distinguían entre «datos» y «código»; cualquier página legible era ejecutable. Un exploit solo tenía que copiar sus instrucciones en el búfer y saltar allí (el *shellcode* y el trineo de NOP del capítulo 4).

La regla que lo cierra se llama **W^X** («escribir o ejecutar», *write xor execute*): una página de memoria puede ser escribible o ejecutable, nunca ambas. El hardware la hace cumplir con un bit en cada entrada de la tabla de páginas: **NX** (*no-execute*, de AMD, con los Opteron y Athlon 64 de 2003) o **XD** (*execute disable*, el nombre de Intel desde 2004). Los sistemas lo adoptaron entre 2003 y 2004: OpenBSD con W^X, Linux con PaX y Exec Shield, Windows con DEP (*data execution prevention*, en XP SP2). La mecánica en el sistema operativo, el bit en la tabla de páginas y su papel en el arranque, está en [Sistemas operativos](https://aaramirez.github.io/sistemas-operativos/14-seguridad-del-sistema.html); aquí interesa qué le quita al atacante.

*Diagrama: **Permisos del mapa de memoria con NX, y dos ejecuciones con direcciones al azar.** Arriba: el código del programa es de lectura y ejecución (`r-x`); los datos, el montículo y la pila son de lectura y escritura (`rw-`) y **no ejecutables**; las bibliotecas traen su propio código `r-x`. Saltar a la pila provoca una falla de segmentación. Abajo: dos ejecuciones del mismo programa con las direcciones aleatorizadas. Las regiones cambian de sitio entre una y otra (pila, bibliotecas, montículo y, si el programa se compiló como ejecutable independiente de la posición, también el programa), y cada una tiene su propia cantidad de bits de azar.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html#05-diagrama-3))

Con NX activo, saltar a código inyectado en la pila produce una **falla de segmentación** (*segmentation fault*): el procesador se niega a ejecutar. En un binario ELF (*Executable and Linkable Format*, el formato de ejecutables de Linux) el permiso de la pila está escrito en el encabezado `GNU_STACK` (`RW` normal, `RWE` si se compiló con `-z execstack`, que es la bandera con que el curso construyó el binario vulnerable). `checksec` y `readelf -lW` lo muestran.

NX **no** impide el desvío del flujo de control: el atacante puede seguir cambiando la dirección de retorno para volver a una función que ya existe (la `abrir_bodega` de la tienda) o encadenar fragmentos de código legítimo, que es justamente por qué nacieron `return-to-libc` y la programación orientada al retorno (*return-oriented programming*, ROP). La figura del [capítulo 4](https://aaramirez.github.io/seguridad-informatica/04-explotacion.html) lo mostraba: el atacante no necesita código nuevo si el que ya está alcanza. NX cierra una clase, la de inyección, y empuja a las demás hacia ataques más trabajosos.

Hay un costo legítimo: los compiladores **justo a tiempo** (*JIT*, como el de JavaScript de un navegador o el de la máquina virtual de Java) generan código en tiempo de ejecución y necesitan memoria que primero se escribe y luego se ejecuta. Lo resuelven pidiendo al sistema que cambie el permiso entre una fase y otra (`mprotect`) y no dejando ninguna página en las dos a la vez; si se les permite lo contrario, la defensa se pierde. Por eso los entornos más duros (iOS, algunos modos de Windows) restringen quién puede producir código ejecutable.

## Aleatorización del espacio de direcciones (ASLR) y PIE

Hasta aquí el atacante conocía las direcciones: en el modelo del curso, `abrir_bodega` está siempre en `0x401176` y la biblioteca `libc` siempre en la misma base. La **aleatorización del espacio de direcciones** (*address space layout randomization*, ASLR) le quita ese conocimiento: el sistema coloca la pila, el montículo y las bibliotecas en posiciones al azar, distintas en cada ejecución, y el atacante que no conoce el destino no sabe a dónde saltar.

La idea viene de PaX (2001); Linux la incluyó desde la versión 2.6.12 (2005) y Windows desde Vista (2007). En Linux se controla con `/proc/sys/kernel/randomize_va_space` (0 apagada, 1 pila, bibliotecas y *vdso* (una página de código del núcleo que se mapea en cada proceso), 2 además el montículo; es el valor por omisión). Hay una limitación que el nombre esconde: ASLR mueve lo que **el sistema carga**; el código del propio programa solo se mueve si fue compilado como **PIE** (*position-independent executable*, ejecutable independiente de la posición, con `-fPIE -pie`). Sin PIE, el binario siempre se carga en la misma dirección base, así que `abrir_bodega` y los fragmentos de código del programa quedan fijos aunque las bibliotecas se muevan. Con PIE, todo se mueve; cuesta un poco de rendimiento, y por eso casi todas las distribuciones lo activan por omisión.

### Cuánto azar es suficiente

La seguridad de ASLR es el número de **bits de entropía** (*entropy*): si la base de una región puede caer en $N = 2^b$ posiciones equiprobables, un atacante que adivina a ciegas acierta con probabilidad $1/2^b$. Lo que importa es cuántos intentos le cuesta. Hay dos situaciones, y el laboratorio las distingue:

- **La disposición se conserva entre intentos** (un servidor que bifurca procesos y cada hijo hereda el mismo mapa): los intentos fallidos eliminan candidatos, y en promedio hacen falta

$$
E[\text{intentos}] = \frac{2^b + 1}{2}
$$

y como máximo $2^b$. - **La disposición cambia en cada intento** (el programa se reinicia entero): cada intento es una moneda nueva, la probabilidad tras $k$ intentos es $1-(1-2^{-b})^k$ y el promedio es $2^b$.

Los números reales, de la documentación del núcleo de Linux (opción `ARCH_MMAP_RND_BITS` en el código del núcleo, y `vm.mmap_rnd_bits` en `sysctl`): en **x86-64 el valor mínimo y por omisión es de 28 bits** para las asignaciones con `mmap` (el máximo configurable es 32), y en **32 bits** y en los procesos de 32 bits sobre un núcleo de 64 el valor por omisión es de **8 bits** (el máximo, 16). Son bits de la dirección de la página: ASLR mueve en múltiplos de 4 KiB.

La cifra clásica de que **poco azar no sirve** es el artículo de Hovav Shacham y otros (ACM CCS, 2004): sobre PaX ASLR en 32 bits, la base de las bibliotecas tenía 16 bits de entropía, o sea $2^{16} = 65.536$ posiciones y 32.768 intentos en promedio. Su ataque contra un servidor Apache que bifurcaba procesos tardó **216 segundos en promedio** para abrir una sesión remota; con 32.768 intentos, equivale a unos 150 intentos por segundo (32.768 / 216 ≈ 152). Además mostraron que volver a aleatorizar con más frecuencia agrega a lo sumo 1 bit. Concluyeron que en 32 bits ASLR de ese estilo solo frenaba la propagación de los gusanos.

> **Laboratorio interactivo: ASLR en números: mueve los bits de entropía y mira cuántos intentos necesita el atacante en promedio**
>
> Parte de 28 bits (el valor por omisión de x86-64) y 1.000 intentos por segundo: en promedio unos 134 millones de intentos, 37 horas, y una probabilidad de 0,0004 % con 1.000 intentos. Pulsa «16 bits: PaX en 32 bits», elige 150 intentos por segundo y mira el promedio de unos 218 segundos, cerca de los 216 que midieron Shacham y otros. Baja a 8 bits: en menos de un segundo el atacante gana. Cambia a «cada intento arranca con una disposición nueva» y compara las dos curvas. Marca la fuga de información: los bits dejan de importar, porque el atacante ya conoce la dirección.
>
> Con N = 2^b posiciones equiprobables. Disposición **fija** (el proceso hijo hereda la misma, como en el ataque de Shacham y otros de 2004): los intentos no se repiten, la probabilidad tras k intentos es k/N y el promedio es (N+1)/2. Disposición **nueva** en cada intento: la probabilidad tras k intentos es 1 − (1 − 1/N)^k y el promedio es N. La velocidad es un dato que el atacante controla (y que tu registro delata): en cada fallo del atacante cae un proceso. Las firmas de PAC y las etiquetas de MTE (ARM) siguen la misma cuenta: con b bits, quien adivina a ciegas acierta con probabilidad 1/2^b.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html#05-lab-2

Una cuenta con 28 bits parece tranquilizadora: 134 millones de intentos son más de un día a mil por segundo, y cada intento fallido es un proceso caído y una línea en el registro (la detección de [Detección y respuesta](https://aaramirez.github.io/seguridad-informatica/12-deteccion-y-respuesta.html) los vería). Pero ASLR tiene otro talón de Aquiles, más barato que la fuerza bruta: la **fuga de información** (*information leak*). Basta una falla que revele **una sola dirección** (una cadena de formato, una lectura fuera de los límites como la de Heartbleed, un puntero impreso en un mensaje de error) para que el atacante calcule todas las demás, porque ASLR mueve las regiones **en bloque**: las distancias entre dos funciones de la misma biblioteca no cambian. Con una fuga, los 28 bits valen cero. Por eso ASLR solo vale lo que valga la ausencia de fugas, y por eso el [capítulo 4](https://aaramirez.github.io/seguridad-informatica/04-explotacion.html) dedicó una sección a «Filtrar direcciones para vencer la aleatorización».

### Práctica (en la terminal): Compila el binario de la tienda con y sin defensas y mide la diferencia con `checksec`

En una carpeta tuya, `seguridad`, vas a compilar `etiqueta.c` dos veces: sin ninguna defensa (como el binario vulnerable de los capítulos 3 y 4) y con las defensas de este capítulo. Compara el resultado con `checksec` (Linux) o con las propiedades del ejecutable (macOS y Windows). Solo en tu máquina. En Windows, la compilación en C se hace dentro de WSL (*Windows Subsystem for Linux*, Linux dentro de Windows: `wsl --install` instala una distribución de Ubuntu), con los comandos de la pestaña Linux; la pestaña Windows revisa las banderas de seguridad de cualquier `.exe` que tengas. En macOS, `clang` no acepta las opciones `-z` ni trae `checksec`, y el compilador del Mac con Apple Silicon produce ARM de 64 bits, no x86-64: los desplazamientos del modelo no se reproducen allí, pero sí se ve el canario y PIE.

```
# Windows (PowerShell)
New-Item -ItemType Directory -Force seguridad | Out-Null
Set-Location seguridad
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install pefile
python banderas.py C:\Windows\System32\notepad.exe
python banderas.py C:\Windows\System32\cmd.exe

# macOS
mkdir -p seguridad
cd seguridad
curl -O https://aaramirez.github.io/seguridad-informatica/codigo/etiqueta.c
clang -O0 -g -fno-stack-protector etiqueta.c -o etiqueta-sin
clang -O0 -g -fstack-protector-strong etiqueta.c -o etiqueta-con
otool -hv etiqueta-con
otool -tV etiqueta-con | grep -c stack_chk
echo "Renata Ortiz" | ./etiqueta-con
python3 -c "print('A' * 60)" | ./etiqueta-con

# Linux (y WSL)
mkdir -p seguridad
cd seguridad
curl -O https://aaramirez.github.io/seguridad-informatica/codigo/etiqueta.c
gcc -O0 -g -fno-stack-protector -z execstack -no-pie etiqueta.c -o etiqueta-sin
gcc -O0 -g -fstack-protector-strong -z noexecstack -fPIE -pie etiqueta.c -o etiqueta-con
checksec --file=./etiqueta-sin
checksec --file=./etiqueta-con
readelf -lW etiqueta-sin | grep GNU_STACK
readelf -lW etiqueta-con | grep GNU_STACK
objdump -d --no-show-raw-insn etiqueta-con | grep -c -E "fs:0x28|__stack_chk_fail"
echo "Renata Ortiz" | ./etiqueta-con
python3 -c "print('A' * 60)" | ./etiqueta-con
```

En Debian y Ubuntu, `checksec` se instala con `sudo apt install checksec` (versión 2.x del script, que acepta `--file=`); si prefieres Python, `pip install checksec.py` instala una versión con otra sintaxis (`checksec etiqueta-sin`). Guarda este programa como `banderas.py` en la carpeta (solo para Windows): lee del encabezado del ejecutable (formato PE, *Portable Executable*) las banderas de seguridad que activó el compilador.

```
import sys
import pefile

BANDERAS = {
    0x0020: 'HIGH_ENTROPY_VA (ASLR de 64 bits con más azar)',
    0x0040: 'DYNAMIC_BASE (ASLR)',
    0x0100: 'NX_COMPAT (DEP, memoria no ejecutable)',
    0x4000: 'GUARD_CF (Control Flow Guard)',
}
pe = pefile.PE(sys.argv[1], fast_load=True)
car = pe.OPTIONAL_HEADER.DllCharacteristics
print(sys.argv[1])
for valor, nombre in BANDERAS.items():
    print('  ' + ('si ' if car & valor else 'no ') + nombre)
```

**Qué observar:** en Linux, `etiqueta-sin` aparece con «No canary found», «NX disabled» y «No PIE» (y `GNU_STACK` con `RWE`), mientras `etiqueta-con` muestra «Canary found», «NX enabled» y «PIE enabled» (y `GNU_STACK` con `RW`); la redacción y las mayúsculas cambian entre versiones de `checksec`. En el desensamblado de `etiqueta-con` aparecen la lectura de `fs:0x28` y la llamada a `__stack_chk_fail`, las dos mitades del canario; en `etiqueta-sin` no hay ninguna. Con la entrada corta, los dos binarios imprimen la etiqueta; con 60 caracteres, `etiqueta-con` aborta con «stack smashing detected» antes de volver de la función. En Windows, `notepad.exe` y `cmd.exe` activan `DYNAMIC_BASE`, `HIGH_ENTROPY_VA`, `NX_COMPAT` y `GUARD_CF` (se verificó con Windows 10): las defensas de los programas de Microsoft vienen de fábrica, pero comprueba el tuyo, porque un `.exe` compilado sin ellas aparece con «no».

## Integridad del flujo de control (CFI), pilas sombra y su versión en hardware

Con canario, NX y ASLR combinados queda una brecha: si el atacante consigue una fuga y una escritura precisa, puede alterar **a dónde salta el programa** sin tocar la pila de forma contigua y sin ejecutar nada nuevo. Las defensas siguientes dejan de proteger la memoria y empiezan a proteger **el flujo de control**: que cada salto vaya donde el programa, tal como lo compiló el autor, podía ir.

La **integridad del flujo de control** (*control-flow integrity*, CFI) es una idea de Martín Abadi y colegas (*Association for Computing Machinery*, ACM, conferencia CCS, 2005): antes de cada salto o llamada indirecta, comprobar que el destino es uno de los permitidos por el grafo de llamadas del programa. Se divide en dos mitades:

- **Salto hacia adelante** (*forward edge*): llamadas por puntero a función y saltos indirectos. Windows lo ofrece como *Control Flow Guard*, CFG (el `GUARD_CF` de la práctica), y Clang tiene `-fsanitize=cfi`.
- **Salto hacia atrás** (*backward edge*): el `ret`. Es el blanco del ROP: un `ret` que vuelve a un lugar que no fue de donde se llamó.

El canario protege el retorno por inferencia (¿se pisó esto?); la **pila sombra** (*shadow stack*) lo protege por comparación. Es una segunda pila, escondida, que guarda **solo** copias de las direcciones de retorno. En cada `call`, el procesador mete la dirección de retorno en las dos pilas; en cada `ret`, saca las dos y compara. Si el atacante cambió la de la pila normal, la sombra no coincide y el procesador lanza una excepción.

*Diagrama: **La pila sombra de hardware.** `call imprimir_etiqueta` guarda la dirección de retorno en la pila de datos y, a la vez, en la pila sombra, que las páginas del sistema protegen contra escrituras normales. El desbordamiento cambia la copia de la pila de datos, pero no puede tocar la sombra. Al ejecutar `ret`, el procesador compara las dos: son distintas, y levanta la excepción de protección de control (`#CP`) en vez de saltar. Cada salto legítimo (la copia sin alterar) pasa sin que el programa note nada.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html#05-diagrama-4))

La **tecnología de cumplimiento del flujo de control** (*Control-flow Enforcement Technology*, CET) de Intel lleva esa idea al hardware, con dos piezas: la pila sombra, que el procesador mantiene por sí mismo en páginas que solo pueden escribir las instrucciones `call` y unas pocas más, y el **seguimiento de ramas indirectas** (*indirect branch tracking*, IBT): cada destino legítimo de una llamada indirecta empieza con una instrucción `endbr64` y cualquier otro destino lanza una excepción. Hay procesadores con CET desde 2020 (Intel; AMD ofrece la pila sombra desde Zen 3). En Linux, el soporte de pila sombra para programas de espacio de usuario en x86-64 llegó con el núcleo **6.6** (octubre de 2023), y se activa por proceso: el cargador del programa lo pide con `arch_prctl`, y el ejecutable lo anuncia con una nota `SHSTK` (*shadow stack*, pila sombra) que se ve con `readelf -n`. Se compila con `-fcf-protection=full` (varias distribuciones, como Ubuntu, ya lo usan por omisión). Windows lo llama *Hardware-enforced Stack Protection*.

CET frena por completo el desvío por `ret`: tanto el retorno a una función como una cadena ROP deben cambiar una dirección de retorno, y la pila sombra no se puede escribir con un desbordamiento. Lo que no frena es todo lo que no use `ret`: ataques que reutilizan llamadas indirectas (programación orientada a saltos, *jump-oriented programming*, JOP, y a clases, *counterfeit object-oriented programming*, COOP), que solo cambian datos (alterar una bandera `es_admin` no desvía ningún flujo) y los que encuentran la forma de escribir en la pila sombra. La defensa es fuerte, pero tiene su propio perímetro.

## Etiquetas de memoria y punteros autenticados en ARM

Los procesadores ARM (*Advanced RISC Machines*) de 64 bits (los de casi todos los teléfonos, los Mac con Apple Silicon y muchos servidores) ofrecen dos defensas distintas, que **no necesitan una segunda pila** (el curso trabaja sobre x86-64; [Arquitectura del computador](https://aaramirez.github.io/arquitectura-del-computador/07-funciones-y-pila.html) usa RISC-V, una arquitectura abierta de procesadores, y no ARM, pero la pila y la convención de llamada son los mismos conceptos).

**Autenticación de punteros** (*pointer authentication*, PAC, en la extensión ARMv8.3). Un puntero de 64 bits casi nunca usa todos sus bits: con direcciones virtuales de 48 bits quedan libres los de arriba. PAC los aprovecha para guardar una **firma criptográfica** corta, un código de autenticación calculado con una clave secreta del proceso, el propio puntero y un contexto (por ejemplo, el valor de `sp`). Antes de guardar la dirección de retorno, `paciasp` la firma; antes de usarla, `autiasp` verifica la firma y, si no coincide, deja el puntero inservible. Un atacante que cambia la dirección de retorno no sabe calcular la firma de la nueva. El ancho de la firma es $55 - (\text{bits de la dirección virtual})$ según la documentación del núcleo: **7 bits con direcciones de 48 bits** (probabilidad de acertar a ciegas: $1/128$). Es poco, y por eso PAC se complementa con otros controles; Linux lo usa para proteger los retornos del propio núcleo, y los iPhone lo activan desde el procesador A12 (2018).

**Etiquetas de memoria** (*Memory Tagging Extension*, MTE, ARMv8.5). Cada bloque de **16 bytes** de memoria lleva una etiqueta de **4 bits**, guardada fuera del alcance del programa; cada puntero lleva una etiqueta de 4 bits en sus bits más altos (59 a 56 de la dirección, según la documentación de Linux). En cada acceso, el procesador compara las dos: si no coinciden, es un error. El asignador de memoria pone una etiqueta nueva a cada bloque que entrega y la cambia al liberarlo. El resultado es que atrapa **dos clases a la vez**: el desbordamiento (el puntero apunta al bloque de al lado, que tiene otra etiqueta) y el uso tras liberar (el bloque se re-etiquetó al liberarlo). El precio: con 4 bits, una etiqueta al azar coincide con probabilidad $1/16$, así que la detección es probabilística para un atacante persistente; en modo **síncrono** (*synchronous*) el error se reporta en la misma instrucción y el acceso no se hace, en modo **asíncrono** (*asynchronous*) se reporta después, con una ventana de carrera. En septiembre de 2025 Apple anunció *Memory Integrity Enforcement* para los iPhone 17 (chip A19), que combina etiquetado síncrono, un asignador propio y protección de las etiquetas contra fugas.

La lección común de PAC y MTE: **son defensas de hardware probabilísticas**. Dependen de pocos bits, y por eso no sustituyen a las anteriores; las suman.

## Lenguajes seguros en memoria: Rust, Go y los lenguajes con recolector (el modelo de propiedad está en Rust)

Todas las defensas anteriores asumen que el error existe y tratan de contenerlo. La alternativa es un lenguaje donde esa clase de error **no se puede escribir**. Un lenguaje **seguro en memoria** (*memory-safe*) garantiza que un programa sin trampas no lee ni escribe fuera de los objetos que le corresponden, ni usa memoria liberada. Cómo lo logra cada familia:

- **Lenguajes con recolector de basura** (*garbage collector*): Java, C#, Python, JavaScript, Go. No hay aritmética de punteros; el índice de un arreglo se comprueba en cada acceso (si es inválido, hay una excepción y no una escritura), y la memoria solo se libera cuando nadie la apunta, así que no hay «uso tras liberar». El precio es el recolector y la pausa que puede traer.
- **Rust**: logra lo mismo **sin recolector**, con un sistema de propiedad (*ownership*) y préstamos (*borrowing*) que el compilador comprueba: cada valor tiene un dueño, y las referencias no pueden sobrevivir al dueño ni mutar mientras otros leen. El modelo se explica en [Rust](https://aaramirez.github.io/rust/temario.html). Los índices fuera de rango se comprueban en tiempo de ejecución y el programa aborta con un *panic*: una caída (un problema de disponibilidad), no una toma de control.

Ninguno es absoluto. Rust permite bloques `unsafe` para lo que el compilador no puede verificar (hablar con C, escribir un asignador), y un error ahí puede corromper memoria como en C. Go no tiene punteros aritméticos, pero un **dato compartido modificado sin sincronizar entre hilos** (una carrera de datos sobre una referencia de varias palabras, como un segmento o una interfaz) puede romper la seguridad de memoria, según su propio modelo de memoria. Y todo lenguaje con recolector corre sobre un intérprete o una máquina virtual escrita en C o C++, con sus propios errores. Pero el espacio de ataque se reduce a un perímetro pequeño y vigilado (el `unsafe`, el motor de ejecución) en vez de cada línea del programa.

Por qué importa: Microsoft midió que cerca del **70 %** de las vulnerabilidades a las que asignaba un CVE (*Common Vulnerabilities and Exposures*, identificador público de vulnerabilidad) cada año eran problemas de seguridad de memoria (según su centro de respuesta, el *Microsoft Security Response Center*, MSRC, en 2019), y el proyecto Chromium encontró lo mismo, también alrededor del 70 % de sus errores graves (912 casos entre 2015 y la fecha de su análisis). Las defensas de este capítulo existen *porque* gran parte del software del mundo sigue escrito en C y C++. La respuesta de fondo, la que varias agencias de gobierno recomiendan, es escribir lo nuevo en un lenguaje seguro y envolver lo viejo con las defensas del capítulo mientras se reemplaza.

## Defensa en profundidad: ninguna mitigación basta sola

Ninguna de las defensas anteriores es infalible, y cada una tiene un ataque que la esquiva. Lo que importa es que **se multiplican**. Un atacante que quería un desbordamiento y un destino ahora necesita: una falla de lectura para filtrar el canario, otra para filtrar una dirección y vencer ASLR, una forma de usar solo código que ya está (por NX), y un camino que no pase por `ret` (por CET). La figura resume cómo cada capa le agrega una exigencia.

*Diagrama: **Punteros autenticados y etiquetas de memoria en ARM.** Izquierda: PAC. El puntero guarda en sus bits altos una firma calculada con una clave secreta, el propio puntero y un contexto; antes de usarlo, el procesador la recalcula y la compara, y un puntero alterado deja de ser utilizable. Derecha: MTE. Cada bloque de 16 bytes tiene una etiqueta de 4 bits; el puntero lleva una etiqueta en sus bits altos y el procesador compara las dos en cada acceso. Un desbordamiento llega a un bloque con otra etiqueta y falla; un uso tras liberar encuentra la etiqueta cambiada.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html#05-diagrama-5))

*Diagrama: **Defensa en profundidad.** El atacante parte de la izquierda con un error de memoria. Cada defensa es una puerta con su exigencia: el canario pide conocer su valor, ASLR pide conocer las direcciones, NX pide no inyectar código, la pila sombra pide no tocar los retornos, y la etiqueta de memoria atrapa el error en el acceso mismo. Más a la derecha, el lenguaje seguro quita el error del camino. Una cadena de ataque real tiene que cruzar varias puertas, cada una con su falla propia.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html#05-diagrama-6))

> **Laboratorio interactivo: Activa y desactiva canario, NX y ASLR sobre el binario de la tienda y mira qué clase de ataque del capítulo anterior sigue en pie**
>
> Una matriz con tres clases de ataque (volver a una función del programa, inyectar código en la pila, reutilizar código con ROP) y seis defensas. Parte sin defensas: las tres funcionan. Pulsa «Compilación de distribución» (canario, NX, ASLR y PIE): ninguna sigue en pie, y la pila dibujada muestra por dónde pasa el desbordamiento y quién lo frena. Prueba cada defensa sola y fíjate en la tabla de abajo: el canario frena las tres, NX solo la inyección, ASLR sin PIE frena la inyección y el ROP pero no el retorno a una función del programa. Después activa la fuga de información y mira qué defensas deja sin efecto, y la pila sombra, que frena las tres aun con la fuga.
>
> Es un modelo, no un exploit: no hay bytes ni direcciones, solo la lógica de qué necesita cada clase de ataque y qué defensa se lo quita. «Fuga» es una segunda falla que revela el canario y las direcciones (como el `printf(nombre)` del binario). Sin PIE, ASLR mueve la pila y las bibliotecas pero no el código del programa. La tabla de abajo repasa las ocho combinaciones de canario, NX y ASLR con las demás opciones tal como las dejaste; la fila de tu combinación va enmarcada.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/05-defensas-del-sistema.html#05-lab-1

La tabla de ocho combinaciones sale del laboratorio con una pila sin PIE, sin fuga y sin pila sombra, el binario del curso:

| Canario | NX | ASLR | Retorno a una función | Inyectar código | ROP |
|---|---|---|---|---|---|
| no | no | no | funciona | funciona | funciona |
| no | sí | no | funciona | frenado | funciona |
| no | no | sí | funciona (el programa no se mueve) | frenado | frenado |
| no | sí | sí | funciona | frenado | frenado |
| sí | no | no | frenado | frenado | frenado |
| sí | sí | no | frenado | frenado | frenado |
| sí | no | sí | frenado | frenado | frenado |
| sí | sí | sí | frenado | frenado | frenado |

Hay tres lecciones en esa tabla. **Una:** el canario es la defensa que más cubre contra el desbordamiento contiguo, pero es la primera en caer ante una fuga. **Dos:** NX y ASLR sin PIE dejan viva la más simple de las tres clases: es el ejemplo de por qué un binario sin PIE es una puerta abierta aunque el sistema tenga ASLR. **Tres:** en cuanto el atacante tiene una fuga, ASLR y el canario dejan de contar, y lo que queda en pie es lo que está atado al hardware: NX para la inyección y la pila sombra para todo desvío por `ret`.

> **En la práctica.** Un paquete compilado en Debian o Ubuntu ya trae casi todo lo de este capítulo sin que nadie lo pida: `dpkg-buildflags --get CFLAGS` muestra las banderas de compilación que la distribución agrega por omisión (según la versión, `-fstack-protector-strong`, `-D_FORTIFY_SOURCE` para que las funciones como `memcpy` comprueben el tamaño del destino cuando el compilador lo conoce, `-fstack-clash-protection` y `-fcf-protection`), y los ejecutables salen como PIE con `RELRO` (*relocation read-only*: la tabla de funciones importadas, la GOT (*global offset table*), pasa a solo lectura tras el arranque). Por eso un binario del sistema parece «blindado» y el de tu proyecto, compilado a mano con `gcc programa.c`, depende de lo que tu versión de GCC active por omisión: nunca lo des por hecho, mide con `checksec`.

## La idea clave

Las defensas de memoria no arreglan el error, **encarecen el exploit**. El **canario** detecta una escritura contigua que cruza la pila antes de usar la dirección de retorno; **NX** (W^X) impide ejecutar lo que se escribió; **ASLR con PIE** quita el conocimiento de las direcciones, y vale tantos bits como tenga: 28 en x86-64 y 8 o 16 en 32 bits, nada si hay una fuga; **CFI**, la **pila sombra** y **CET** impiden que un `ret` o una llamada vaya donde el programa no iba; **PAC** y **MTE**, en ARM, firman los punteros y etiquetan la memoria. Ninguna basta: cada una cubre una clase de ataque y cada una tiene un rodeo, y por eso se suman. Pero la defensa más barata sigue siendo no tener el error, con un **lenguaje seguro en memoria**: Rust, Go y los lenguajes con recolector quitan de raíz el desbordamiento y el uso tras liberar, y dejan un perímetro pequeño (`unsafe`, el motor de ejecución) que sí se puede vigilar.

## Pruébate

### Pruébate

- **Un programa tiene canario y NX, pero un `printf(nombre)` le permite al atacante leer la pila. ¿Se salva el canario?**
  Respuesta: No. Con una lectura de la pila el atacante conoce el valor del canario y puede reescribirlo igual al pisar la zona; la comprobación del epílogo pasa. NX sigue frenando la inyección de código, pero no el retorno a una función existente ni el ROP.
- **¿Por qué el byte bajo del canario es `0x00`?**
  Respuesta: Porque las funciones de cadenas de C se detienen en el primer cero: un desbordamiento por cadena no puede, a la vez, copiar bytes de más y reescribir el canario con su valor verdadero. Los otros siete bytes (56 bits) son azar.
- **Un servidor con ASLR de 16 bits que se reinicia por completo después de cada intento fallido, con una disposición nueva en cada reinicio, ¿cuántos intentos necesita un atacante en promedio, y cuántos si el proceso hijo hereda la misma disposición?**
  Respuesta: Con disposición nueva en cada intento, en promedio $2^{16} = 65.536$; con la disposición heredada (los intentos fallidos eliminan candidatos), $(2^{16}+1)/2 \approx 32.768$.
- **¿Por qué ASLR no protege un binario compilado sin PIE, aunque el sistema la tenga activada?**
  Respuesta: Porque ASLR mueve las bibliotecas, la pila y el montículo, pero el código del programa se carga siempre en la misma dirección base; el retorno a una función del programa y los fragmentos del propio binario quedan en direcciones conocidas.
- **¿Qué puede hacer un atacante contra una pila sombra y qué no?**
  Respuesta: No puede alterar un retorno con un desbordamiento (la sombra está en páginas protegidas y se compara en cada `ret`). Sí puede atacar lo que no pasa por un `ret` (llamadas indirectas) o solo cambiar datos, como una bandera de permisos.

## Para investigar

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es un «canario por llamada» o cookie de retorno del núcleo, y en qué se parece y se diferencia del canario de usuario?
   Pista: busca «Linux kernel stack protector per-task canary».
2. ¿Cómo logra un atacante, según la literatura, derrotar ASLR sin una fuga de software, usando la caché del procesador (por ejemplo, el ataque «ASLR on the Line» o los ataques de canal lateral)?
   Pista: busca «ASLR on the Line AnC NDSS 2017».
3. ¿Qué es PACMAN y por qué importa que la firma PAC sea tan corta (16 bits en el M1 de Apple, con su configuración de direcciones; 7 con direcciones de 48 bits)?
   Pista: busca «PACMAN attack Apple M1 MIT 2022».
4. ¿Qué es *Branch Target Identification* (BTI) en ARM y qué parte de CET de Intel hace por el lado de ARM?
   Pista: busca «ARM BTI ARMv8.5 indirect branch».
5. ¿Qué es un *stack clash* y por qué las distribuciones compilan con `-fstack-clash-protection`?
   Pista: busca «Qualys stack clash».

## Para saber más

### Para saber más

- [StackGuard: Automatic Adaptive Detection and Prevention of Buffer-Overflow Attacks (Cowan y otros, 1998)](https://www.usenix.org/legacy/publications/library/proceedings/sec98/full_papers/cowan/cowan.pdf) · el origen del canario, en inglés
- [On the Effectiveness of Address-Space Randomization (Shacham y otros, 2004)](https://hovav.net/ucsd/dist/asrandom.pdf) · el ataque contra 16 bits de entropía, en inglés
- [Documentación de GCC: opciones de instrumentación](https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html) · -fstack-protector y sus variantes, en inglés
- [Pila sombra de usuario en x86 (documentación del núcleo de Linux)](https://docs.kernel.org/arch/x86/shstk.html) · cómo se activa CET en Linux, en inglés
- [Autenticación de punteros en arm64 (núcleo de Linux)](https://www.kernel.org/doc/html/latest/arch/arm64/pointer-authentication.html) · claves, firma y ancho de la firma, en inglés
- [Extensión de etiquetado de memoria en arm64 (núcleo de Linux)](https://www.kernel.org/doc/html/latest/arch/arm64/memory-tagging-extension.html) · etiquetas de 4 bits y modos síncrono y asíncrono, en inglés
- [Memory Integrity Enforcement (Apple, 2025)](https://security.apple.com/blog/memory-integrity-enforcement/) · MTE mejorado en el iPhone 17, en inglés
- [Memory safety (proyecto Chromium)](https://www.chromium.org/Home/chromium-security/memory-safety/) · el 70 % de los errores graves de Chromium, en inglés
- [Investigación de seguridad de Microsoft (MSRC)](https://github.com/microsoft/MSRC-Security-Research) · presentaciones, entre ellas la que mide la proporción de CVE de seguridad de memoria, en inglés
