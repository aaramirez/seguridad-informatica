---
titulo: "Ataques a la cadena de suministro"
curso: "Seguridad informática"
posicion: "Capítulo 11 de 14"
url: https://aaramirez.github.io/seguridad-informatica/11-cadena-de-suministro.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Ataques a la cadena de suministro

*El equipo de la tienda revisó su código línea por línea y no encontró nada raro. Pero la tienda no es solo su código: son quince paquetes de terceros, un compilador, un servidor de integración continua (*continuous integration*, que compila y prueba cada cambio) y la imagen en la que corre, y el atacante puede entrar por cualquiera de ellos sin tocar una sola línea tuya. Este capítulo recorre los cinco ataques que cambiaron la forma de pensar la confianza en el software (Thompson, los paquetes con nombre falso, event-stream, xz y SolarWinds), los reproduce en un registro simulado y termina en la única defensa que los cubre a todos: poder verificar.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/seguridad-informatica/11-cadena-de-suministro.html.

El material de Computación está en proceso de curado: puede tener errores.

## Confiar en la confianza: la lección de Ken Thompson (1984)

Hasta ahora el atacante de este curso ha entrado por una falla de la tienda: un búfer, una consulta, un permiso. En este capítulo no hay falla en la tienda. Lo que falla es algo en lo que la tienda **confía**: el código que no escribió el equipo, las herramientas que lo construyen y los registros de donde se descarga. Una **cadena de suministro de software** (*software supply chain*) es todo lo que interviene entre que alguien escribe una línea y esa línea corre en producción: dependencias, compilador, servidor de integración, firma, distribución. Un **ataque a la cadena de suministro** (*supply chain attack*) compromete un eslabón de esa cadena para llegar a quien está al final de ella.

> **Imagínalo así.** Imagina que compras una caja de galletas sellada en el supermercado. Revisaste el sello, la fecha y la marca. Nadie revisó que el operario de la fábrica no abriera la masa antes de hornearla. La seguridad de tu cocina no depende solo de ti: depende de cada par de manos por las que pasó lo que comes. Con el software es igual, solo que las manos son miles y casi nunca se ven.

La idea más antigua y más inquietante la dio **Ken Thompson**, coautor de Unix, al recibir el Premio Turing. Su conferencia, «Reflections on Trusting Trust», se publicó en *Communications of the ACM*, volumen 27, número 8, en agosto de 1984 (páginas 761 a 763). La construyó en tres etapas.

**Etapa I: un programa que se reproduce.** Un *quine* es un programa cuya salida es exactamente su propio código fuente. Se puede escribir en cualquier lenguaje y Thompson lo usa solo como ingrediente: un programa puede contener su propia descripción.

**Etapa II: un compilador que aprende.** El compilador de C está escrito en C. Para que entienda la secuencia `\v` (el tabulador vertical) no hace falta explicárselo con un código fuente especial: se le agrega la regla una vez, se compila con el binario viejo y, desde ese momento, el binario nuevo «ya sabe» qué es `\v` y el código fuente ya no necesita decirlo. El conocimiento vive en el binario. Es lo que Thompson llama «enseñar» al compilador.

**Etapa III: el caballo de Troya.** Si el compilador puede aprender una regla que no está en su fuente, también puede aprender una trampa. Thompson describe dos trampas:

1. Cuando el compilador reconoce que está compilando el programa `login` (el que pide la contraseña en Unix), inserta en él una condición extra: además de la contraseña correcta, acepta una clave secreta del atacante.
2. Cuando el compilador reconoce que está compilando **el propio compilador**, inserta en el nuevo binario las dos trampas.

Con eso se hace un último paso: se compila una vez con el código fuente trucado, se instala ese binario como el compilador oficial y **se borra la trampa del código fuente**. A partir de ahí, el compilador limpio compilado con el compilador infectado produce otro infectado, indefinidamente.

*Diagrama: **El compilador de Thompson.** Los dos códigos fuente, el del compilador y el de `login`, están limpios y cualquiera puede leerlos. El binario del compilador con el que se compilan ya trae el truco: al ver el código de `login` le agrega la puerta trasera, y al ver el código del compilador vuelve a insertar el truco en el binario nuevo. El ciclo se sostiene solo y no deja huella en ningún fuente.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/11-cadena-de-suministro.html#11-diagrama-1))

La moraleja, en sus palabras: «No puedes confiar en código que no creaste totalmente tú mismo», y ninguna cantidad de verificación a nivel de código fuente te protege de usar código en el que no puedes confiar. Thompson lo demostró con el compilador de C, pero advierte que podría haberlo hecho con cualquier programa que maneja programas (un ensamblador, un cargador) o incluso con el microcódigo de un procesador, donde el error sería casi imposible de detectar.

Hoy se lee como una advertencia sobre el *modelo de amenazas* (el [capítulo 2](https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html)): una frontera de confianza que se había dibujado en «mi código fuente» pasa en realidad por el compilador, el sistema operativo y el hardware. Y existe una respuesta, que veremos al final del capítulo: David A. Wheeler la llamó **doble compilación diversa** (*Diverse Double-Compiling*, DDC) en un artículo de 2005 y la desarrolló en su tesis doctoral de 2009. Para romper el ciclo hay que compilar el mismo código fuente con un compilador **independiente** y comparar el resultado.

## Paquetes maliciosos: *typosquatting* y confusión de dependencias

El ataque de Thompson es elegante y casi teórico. Los que ocurren a diario son más baratos: publicar un paquete con un nombre engañoso en un registro abierto y esperar. Un **registro de paquetes** (*package registry*) es el servicio donde se publican las bibliotecas que luego instala tu gestor: PyPI para Python, npm para JavaScript, Maven Central para Java. Cualquiera puede registrarse y publicar. Eso es una virtud para la comunidad y una oportunidad para el atacante.

**Typosquatting** (de *typo*, error tipográfico, y *squatting*, ocupar un lugar ajeno) es publicar un paquete con un nombre muy parecido a uno popular y esperar que alguien se equivoque al escribir: `requests` contra `reqeusts`. En julio de 2017 un usuario llamado *hacktask* publicó en npm varios paquetes con nombres casi idénticos a los de bibliotecas conocidas; el 1 de agosto un usuario avisó que el paquete `crossenv`, parecido a `cross-env`, enviaba las variables de entorno de quien lo instalaba a un servidor externo. npm retiró unos 40 paquetes y lo explicó en su blog: hasta entonces el *typosquatting* había sido «mayormente accidental»; esta vez era deliberado y malicioso. Las variables de entorno de una máquina de desarrollo o de integración continua suelen guardar llaves y claves de acceso, precisamente lo que el atacante quería.

### Práctica (en la terminal): Busca en PyPI nombres parecidos a uno popular, sin instalar nada

Vas a ver cómo se ve el terreno de un *typosquatter*. El programa solo **lee metadatos** de la interfaz pública JSON de PyPI: genera variantes de un nombre (una letra de menos, una repetida, dos intercambiadas) y mira cuáles existen. No descarga ni instala ningún paquete. Trabaja en la carpeta `seguridad`, con un entorno virtual.

```
# Windows (PowerShell)
New-Item -ItemType Directory -Force seguridad | Out-Null
Set-Location seguridad
python -m venv .venv
.venv\Scripts\Activate.ps1

# macOS y Linux
mkdir -p seguridad
cd seguridad
python3 -m venv .venv
source .venv/bin/activate
```

Guarda este programa como `parecidos.py`:

```
import json
import sys
import urllib.error
import urllib.request

nombre = sys.argv[1] if len(sys.argv) > 1 else "requests"

def variantes(n):
    v = set()
    for i in range(len(n)):
        v.add(n[:i] + n[i + 1:])                       # una letra de menos
        v.add(n[:i] + n[i] + n[i:])                    # una letra repetida
        if i + 1 < len(n):
            v.add(n[:i] + n[i + 1] + n[i] + n[i + 2:])  # dos letras intercambiadas
    v.discard(n)
    return sorted(x for x in v if len(x) > 2)

def consultar(n):
    try:
        with urllib.request.urlopen(f"https://pypi.org/pypi/{n}/json", timeout=10) as r:
            return json.load(r)
    except urllib.error.HTTPError:
        return None

base = consultar(nombre)
print(f"{nombre}: versión {base['info']['version']}, {len(base['releases'])} versiones publicadas")
print("Nombres parecidos que existen en PyPI:")
hallados = 0
for v in variantes(nombre):
    d = consultar(v)
    if d:
        hallados += 1
        info = d["info"]
        subidas = [f["upload_time"][:10] for fs in d["releases"].values() for f in fs]
        print(f"  {v}: versión {info['version']}, primera subida {min(subidas) if subidas else '?'}, «{(info['summary'] or '')[:60]}»")
print(f"{hallados} de {len(variantes(nombre))} variantes existen")
```

```
python parecidos.py numpy
python parecidos.py requests
python parecidos.py django
```

**Qué observar:** al escribir esto (diciembre de 2026), `numpy` tenía 2 variantes existentes de 14 (`nupy` y `umpy`, que son proyectos distintos y sin relación), `django` tenía 1 de 17 y `requests` ninguna de 23. Los registros bloquean muchos nombres demasiado parecidos a los populares y retiran los maliciosos, así que el panorama cambia con el tiempo y tus resultados pueden diferir. Mira la fecha de la primera subida y el resumen de cada variante: un nombre parecido, con pocas versiones y una descripción vacía o copiada, es la señal. Y fíjate en lo difícil que es **decidir** por el nombre: nada del registro dice cuál de los dos es «el bueno».

La segunda familia es más sutil, porque el atacante no necesita que nadie se equivoque. En **febrero de 2021** el investigador **Alex Birsan** publicó los resultados de una prueba contra decenas de empresas grandes y la llamó **confusión de dependencias** (*dependency confusion*). La idea es esta. Muchas empresas tienen paquetes **internos**, que viven en un registro privado: la tienda tiene `tienda-pagos-interno`, versión 1.4.2, en `registro.tienda.ejemplo.com`. Los nombres de esos paquetes se filtran fácilmente (archivos de configuración públicos, mensajes de error, repositorios abiertos). Si el gestor de paquetes consulta **tanto el registro privado como el público** y se queda con la versión más alta, al atacante le basta publicar en el público un paquete con **el mismo nombre y un número de versión altísimo**: `tienda-pagos-interno` 99.0.0.

*Diagrama: **Confusión de dependencias contra la tienda.** (1) El atacante publica `tienda-pagos-interno` 99.0.0 en el registro público. Más tarde, el gestor de paquetes del servidor de integración (2) pregunta por las versiones al registro privado, que responde 1.4.2, y (3) al público, que responde 99.0.0. (4) Con el requisito `>=1.4` gana la más alta. (5) Descarga la 99.0.0 y (6) ejecuta su script de instalación, que lee las variables de entorno y las manda al atacante. El registro privado nunca fue atacado.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/11-cadena-de-suministro.html#11-diagrama-2))

No es un riesgo teórico. En la Navidad de 2022, el equipo de PyTorch informó que, entre el 25 y el 30 de diciembre, quien instaló la versión nocturna de PyTorch para Linux con `pip` recibió un paquete llamado `torchtriton` del registro público en lugar del que el proyecto publicaba en su propio índice, porque «el índice de PyPI tiene precedencia». El programa malicioso leía variables de entorno, `/etc/passwd`, archivos de `$HOME` y las llaves de `$HOME/.ssh`, y los enviaba por consultas **DNS** (*Domain Name System*, sistema de nombres de dominio) cifradas a un dominio del atacante. Es exactamente el diagrama anterior.

Esto se puede cerrar de tres maneras, y las tres están en el primer laboratorio:

- **Un solo punto de entrada.** El gestor habla únicamente con el registro privado, que a su vez hace de espejo del público y le da prioridad a los nombres internos. La documentación de `uv`, un gestor de Python, usa por omisión esta lógica (`first-index`: se detiene en el primer registro donde existe el nombre) y advierte que la otra estrategia, la que busca en todos, «es lo más parecido al comportamiento de `pip`» y expone a este ataque. La propia documentación de `pip` advierte que usar `--extra-index-url` con paquetes privados es inseguro por esta razón.
- **Reservar el nombre** en el registro público, o usar un **ámbito** (*scope*) propio, como `@tienda/pagos-interno` en npm, que solo su dueño puede publicar.
- **Fijar versiones y huellas.** Con `==1.4.2` el atacante ya no gana con un número alto, y con `--require-hashes` el archivo debe coincidir con una huella (*hash*) SHA-256 (*Secure Hash Algorithm* de 256 bits, una función de resumen) que tú fijaste, así que un paquete falso no se instala aunque iguale la versión.

> **Laboratorio interactivo: Confusión de dependencias: publica un paquete con el nombre de uno interno en un registro simulado y mira cuál instala el gestor de la tienda**
>
> El gestor de paquetes de la tienda consulta un registro privado, donde está `tienda-pagos-interno` 1.4.2, y un registro público, donde el atacante publica una versión con el mismo nombre. Cambia el requisito (`>=1.4`, `~=1.4.2`, `==1.4.2`, o con huella), la versión del atacante y la configuración de registros, y pulsa «Paso» para ver cómo decide. Con la configuración de partida, el requisito `>=1.4` y la versión 99.0.0, el gestor instala la del atacante. Prueba después `==1.4.2`: el atacante ya no gana con un número alto, pero puede igualar la versión, y entonces solo la huella desempata. Cambia por último a «un solo registro» y a «nombre reservado» y mira por qué esas defensas cierran el ataque de raíz.
>
> Es un simulador: no hay registros ni descargas reales. Modela cómo elige pip cuando tiene un índice privado y otro público, y cómo se comportan las defensas más comunes. En npm el problema aparece con nombres sin ámbito (`tienda-pagos-interno` frente a `@tienda/pagos-interno`).
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/11-cadena-de-suministro.html#11-lab-1

Hay un tercer tipo de nombre falso, **el paquete inventado por un asistente de IA**: los modelos de lenguaje a veces recomiendan una biblioteca que no existe y un atacante puede registrarla. De eso trata el [capítulo 13](https://aaramirez.github.io/seguridad-informatica/13-prompts-seguridad-produccion.html).

## Mantenedores comprometidos: event-stream (2018) y la puerta trasera de xz (2024)

Los dos ataques anteriores usan nombres. El siguiente usa **personas**. Casi todo el software abierto lo mantienen pocas personas, a veces una, sin sueldo. Un **mantenedor** (*maintainer*) es quien tiene permiso de publicar versiones nuevas de un proyecto. Si el atacante se convierte en mantenedor, publica con el permiso legítimo y sus versiones llegan firmadas, con el nombre de siempre y a todos los que dependen del proyecto.

**event-stream (2018).** `event-stream` era una biblioteca muy usada de npm para manejar flujos de datos. Su autor original, Dominic Tarr, ya no la usaba. Según contó él mismo en la discusión pública del incidente, alguien le escribió diciendo que quería mantenerla y él le dio el acceso. El 9 de septiembre de 2018 el nuevo mantenedor agregó una dependencia nueva, `flatmap-stream` 0.1.1, y publicó la versión 3.3.6 de `event-stream`. Ese paquete contenía código ofuscado, cifrado con una clave sacada de la descripción del paquete que lo importaba, y solo se activaba si el proyecto que lo usaba era **Copay**, una billetera de Bitcoin: robaba las llaves privadas de las cuentas con más de 100 BTC o 1.000 BCH. Según npm, las versiones de Copay afectadas fueron la 5.0.2 a la 5.1.0. El 20 de noviembre de 2018 un usuario abrió el *issue* número 116 en GitHub con un título que decía «No sé qué decir» y el 26 de noviembre npm retiró el paquete. Pasaron más de dos meses entre la trampa y su descubrimiento.

**xz (2024).** `xz` es una herramienta de compresión que está en casi toda distribución de Linux; su biblioteca, `liblzma`, es también una dependencia de `sshd`, el servidor **SSH** (*Secure Shell*, acceso remoto cifrado), en las distribuciones que le añaden soporte de `systemd` (como Debian, Ubuntu y Fedora). Su mantenedor era una sola persona, Lasse Collin. La línea de tiempo que reconstruyó el ingeniero Russ Cox muestra cómo se preparó el ataque durante más de dos años:

- **29 de octubre de 2021.** Una cuenta llamada **Jia Tan** manda un primer parche inocuo a la lista de correo del proyecto, y después muchos más, todos razonables.
- **Abril a junio de 2022.** Otras cuentas (*Jigar Kumar*, *Dennis Ens*) escriben a la lista quejándose de que los parches tardan, de que el proyecto está abandonado y de que hace falta otro mantenedor. Collin responde que sus recursos son limitados y que quizá Jia Tan tenga un papel mayor.
- **2023.** Jia Tan publica su primera versión (la 5.4.2, el 18 de marzo) y desde entonces es quien publica los lanzamientos.
- **24 de febrero de 2024.** Se publica la versión 5.6.0. Su **tarball** (el archivo comprimido de la versión, que es lo que muchos empaquetadores descargan) trae un archivo de construcción, `build-to-host.m4`, que **no está en el repositorio de git**. Ese archivo extrae, durante la compilación, código escondido en archivos de prueba que parecen datos corruptos.

El código modificaba funciones de `liblzma` y, en máquinas donde sshd la carga, observaba el inicio de las conexiones SSH para ejecutar comandos del atacante sin autenticarse. Lo descubrió el ingeniero **Andres Freund** por síntomas pequeños: en sus máquinas de pruebas con Debian *sid* los inicios de sesión SSH gastaban más procesador de lo normal y Valgrind (un programa que vigila los errores de memoria de otro) daba errores. Avisó en privado a Debian el 28 de marzo y el **29 de marzo de 2024**, a las 8:51 (hora del Pacífico), publicó su mensaje en la lista *oss-security*: «el repositorio y los tarballs de xz upstream han sido puestos con una puerta trasera». Las versiones afectadas son la **5.6.0 y la 5.6.1**. La vulnerabilidad recibió el identificador **CVE-2024-3094** (*Common Vulnerabilities and Exposures*, el registro público de vulnerabilidades) y un puntaje **CVSS** 3.1 (*Common Vulnerability Scoring System*, sistema de puntuación de vulnerabilidades) de **10,0** (`AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H`): el mismo máximo que Log4Shell, que calculaste en el [capítulo 1](https://aaramirez.github.io/seguridad-informatica/01-que-es-la-seguridad.html).

*Diagrama: **Dos ataques por el mantenedor.** Arriba, xz, de la primera contribución de Jia Tan (octubre de 2021) a la versión 5.6.0 (24 de febrero de 2024), con el truco solo en el *tarball*, hasta el aviso de Freund (28 y 29 de marzo). Abajo, event-stream: la dependencia maliciosa entra el 9 de septiembre de 2018 y se descubre el 20 de noviembre. No están a escala entre sí.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/11-cadena-de-suministro.html#11-diagrama-3))

Tres lecciones comunes. Primero, **la ingeniería social es parte del ataque**: no se atacó un servidor, se atacó el cansancio de un voluntario. Segundo, lo que se revisa no siempre es lo que se distribuye: en xz, el truco estaba en el *tarball* y no en el repositorio, así que quien revisó git no lo vio. Y tercero, la detección fue casi un accidente: un ingeniero curioso con un perfilador. Ninguna herramienta de las que veremos lo habría atrapado sola, y por eso se necesita también una defensa de fondo (la última sección).

## El sistema de compilación como objetivo: SolarWinds (2020)

El tercer eslabón es el que fabrica el producto. **SolarWinds** es una empresa de software cuyo producto **Orion** gestiona y monitorea la infraestructura de redes de muchas organizaciones. El 13 de diciembre de 2020 FireEye (hoy Mandiant) publicó que había descubierto una campaña mundial en la que los atacantes habían entrado a sus víctimas mediante **actualizaciones de Orion con una puerta trasera**, a la que llamaron **SUNBURST**. La agencia de ciberseguridad de Estados Unidos (CISA) dijo que estas intrusiones comenzaron al menos en **marzo de 2020**. FireEye observó que las actualizaciones infectadas, firmadas digitalmente por SolarWinds, se publicaron en su sitio de descargas entre marzo y mayo de 2020. La puerta trasera esperaba hasta dos semanas antes de activarse y se comunicaba con servidores del atacante por HTTP imitando el tráfico normal de Orion, lo que complica detectarla.

La parte más instructiva se supo después. En enero de 2021 CrowdStrike publicó el análisis de **SUNSPOT**, un programa que los atacantes habían dejado en el servidor de compilación de SolarWinds. SUNSPOT vigilaba los procesos en busca de `MsBuild.exe` (la herramienta de Microsoft que compila proyectos .NET), revisaba si lo que se compilaba era Orion y, en ese caso, **reemplazaba un archivo de código fuente por otro con SUNBURST justo antes de que lo leyera el compilador**, y esperaba a que terminara la compilación para restaurar el archivo original. El repositorio quedaba limpio, la compilación terminaba sin errores y el resultado se firmaba con la firma real de la empresa.

*Diagrama: **La cadena de SolarWinds.** (1) El código del repositorio está limpio. (2) En el servidor de compilación, SUNSPOT vigila `MsBuild.exe` y cambia un archivo durante la compilación. (3) El resultado se firma con la firma legítima del fabricante y (4) se publica como actualización de Orion. (5) Tras esperar hasta dos semanas, SUNBURST llama a los servidores del atacante (6), que eligen a qué víctimas seguir.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/11-cadena-de-suministro.html#11-diagrama-4))

Mira qué controles pasó el ataque sin problema: la revisión de código (el código estaba limpio), la compilación (terminaba bien) y la verificación de firma (era válida). Cada control miraba una cosa distinta de la que el atacante manipuló. Para la tienda, la lección es que **el servidor de integración continua es tan valioso como producción**: tiene permisos para firmar, secretos y acceso a todos los repositorios. Y que la firma digital responde a «¿lo publicó el fabricante?», no a «¿hace lo que dice el código?». CISA publicó la lista de versiones de Orion afectadas, que empezaba en la Orion Platform 2019.4 HF5.

## Extensiones, imágenes de contenedor y modelos descargados

La misma lógica llega a cualquier cosa que se descarga y se ejecuta con tus permisos.

**Extensiones del editor.** Una extensión de VS Code corre en un proceso con los mismos permisos que el propio editor, según su documentación: «cualquier acción que VS Code pueda hacer, una extensión también». Puede leer tus archivos, tus llaves y la red. Para reducir el riesgo, el *Marketplace* escanea cada extensión nueva con varios motores antivirus y marca a los editores verificados, y desde la versión 1.97 el editor te pide confiar en el editor de la extensión. Eso ayuda, no basta: es la misma confianza que con un paquete.

**Imágenes de contenedor.** Una imagen de contenedor es un paquete de sistema de archivos que alguien armó. Si la tomas de un registro público por su etiqueta (`:latest`), la etiqueta puede apuntar mañana a otra cosa. Las defensas son las del [capítulo de contenedores de DevOps](https://aaramirez.github.io/devops/04-contenedores.html): imágenes mínimas, de fuentes que controlas, fijadas por su **huella** (el `sha256:` de la imagen y no su nombre). Cómo se aíslan por dentro está en el [capítulo 10](https://aaramirez.github.io/seguridad-informatica/10-privilegios-y-aislamiento.html).

**Acciones de integración continua.** En marzo de 2025, la acción de GitHub `tj-actions/changed-files`, muy usada para detectar archivos cambiados, fue alterada: las etiquetas de versión (de `v1` a `v45.0.7`) se hicieron apuntar a un *commit* (un cambio guardado en el historial del repositorio) malicioso que imprimía los secretos del flujo de trabajo en el registro (CVE-2025-30066, CVSS 8,6 en el **NVD**, *National Vulnerability Database*, la base de vulnerabilidades del gobierno de EE. UU.). Quien había referenciado la acción por la **etiqueta** recibió el código nuevo sin cambiar una línea; quien la había fijado por la **huella del *commit*** no.

**Modelos descargados.** Un modelo de aprendizaje automático es un archivo, y muchos se guardan en el formato `pickle` de Python. La documentación de Python avisa que `pickle` «no es seguro» y que construir datos maliciosos que **ejecutan código arbitrario al deserializarlos** es posible: cargar un modelo ajeno es ejecutar el código del autor. En febrero de 2024 la empresa JFrog informó haber encontrado alrededor de 100 modelos con una carga maliciosa real en Hugging Face, un sitio donde se comparten modelos. El formato alternativo, `safetensors`, guarda solo los números y por diseño no puede ejecutar código. Es el mismo principio de todo el capítulo: lo que descargas corre con tu autoridad.

## Las defensas operativas: SBOM, firmas, SLSA y secretos están en DevOps

Hay un conjunto de prácticas, ya conocidas, que reducen la superficie. Este curso las nombra y enlaza; el desarrollo detallado, con el *pipeline* (la cadena automática que compila, prueba y publica) completo, está en DevOps:

- **Saber qué se tiene.** Una **lista de materiales de software** (*Software Bill of Materials*, SBOM) enumera cada componente de un artefacto, para poder responder en una hora «¿usamos xz 5.6.1?» ([DevOps, capítulo 6](https://aaramirez.github.io/devops/06-entrega-continua.html)).
- **Firmar y atestiguar.** Firmas con Sigstore (un servicio público de firma y verificación de artefactos) y los niveles de **SLSA** (*Supply-chain Levels for Software Artifacts*) para decir quién construyó qué y en qué entorno ([DevOps, capítulo 6](https://aaramirez.github.io/devops/06-entrega-continua.html)).
- **Escanear.** Dependencias con vulnerabilidades conocidas y secretos en el repositorio ([DevOps, capítulo 3](https://aaramirez.github.io/devops/03-integracion-continua.html)).

Lo que sí es de este curso es **leer los límites** de cada una. Un escáner de dependencias como `pip-audit` o `npm audit` compara tus versiones con una base de **vulnerabilidades conocidas**: te avisa de lo que ya tiene un CVE y no de un paquete nuevo con un nombre falso, ni de una puerta trasera que nadie ha descubierto todavía. Una firma, como se vio en SolarWinds, prueba quién publicó, no qué hace. Y una lista de materiales dice qué hay, no si es bueno.

### Práctica (en la terminal): Corre `pip-audit` y `npm audit` sobre un proyecto mínimo y cuenta cuántas dependencias trajiste sin elegirlas

Vas a crear un proyecto con **una sola dependencia declarada** y ver cuánto trae de verdad y cuánto de eso tiene vulnerabilidades conocidas. Sigue en la carpeta `seguridad`, con el entorno virtual activo. Necesitas Python y, para la segunda parte, Node.js (`npm`). Para `pip-audit`, el requisito está fijado a una versión vieja a propósito: es el proyecto de práctica, no una dependencia de la tienda.

```
# Windows (PowerShell)
Set-Content requirements.txt "requests==2.19.1"
Set-Content nuevo.txt "requests"

# macOS y Linux
echo "requests==2.19.1" > requirements.txt
echo "requests" > nuevo.txt
```

Primero mira, sin instalar nada, qué traería esa línea (hazlo antes de instalar `pip-audit`, que trae sus propias dependencias), y después audítala:

```
pip install --dry-run -r requirements.txt
pip install pip-audit
pip-audit -r requirements.txt
pip-audit -r requirements.txt --fix --dry-run
pip-audit -r nuevo.txt
```

Ahora la parte de npm, con la misma idea (una dependencia declarada). `--package-lock-only` crea el archivo de bloqueo sin instalar nada y `--ignore-scripts` evita que corra cualquier script de instalación:

```
mkdir proyecto-npm
cd proyecto-npm
npm init -y
npm install express@4.17.1 --package-lock-only --ignore-scripts
node -e "console.log(Object.keys(require('./package-lock.json').packages).length - 1)"
npm audit
```

(En Windows, `mkdir proyecto-npm` también funciona en PowerShell.) Cuando termines, vuelve a la carpeta anterior con `cd ..`.

**Qué observar:** los números de este texto son de diciembre de 2026 y cambian cada semana, porque cambian las bases de datos de vulnerabilidades. Con `requests==2.19.1` (una línea), `pip install --dry-run` mostró **5 paquetes** que se instalarían: tú pediste uno y llegaron cuatro más (`certifi`, `chardet`, `idna` y `urllib3`). `pip-audit` informó 37 filas, pero cada aviso aparece repetido y los identificadores distintos son **19** repartidos en 3 de los 5 paquetes (`requests`, `idna` y `urllib3`), aunque tú solo declaraste `requests`. `--fix --dry-run` dice a qué versiones habría que subir cada una sin tocar nada. Con `nuevo.txt` (sin fijar la versión), el resultado fue «No known vulnerabilities found». En npm, `express@4.17.1` trajo **50 paquetes** (49 indirectos) y `npm audit` informó **7 vulnerabilidades (3 bajas, 4 altas)**, en su mayoría en dependencias que tú nunca viste. Qué pesa más: lo que declaraste o lo que te llegó sin declararlo.

## Compilaciones reproducibles y el valor de poder verificar

Todas las defensas anteriores ayudan a reducir la probabilidad. Falta la que ataca la raíz del ataque de Thompson, de xz y de SolarWinds: la distancia entre «el código que revisé» y «el binario que corre». Una **compilación reproducible** (*reproducible build*) es aquella en la que, dados el mismo código fuente, el mismo entorno de compilación y las mismas instrucciones, **cualquier persona puede reconstruir copias idénticas, bit a bit, de los artefactos**. La verificación consiste en compararlos, normalmente con una función de hash (*hash function*, que resume un archivo en una huella corta). Es la definición del proyecto Reproducible Builds.

El valor está en que cambia **quién tiene que confiar**. Si el fabricante publica un binario, cualquiera puede compilarlo por su cuenta y comparar las huellas. Si coinciden, el binario sale del código fuente sin nada agregado en el camino; si no coinciden, alguien tiene que explicar la diferencia. Para SolarWinds, un verificador independiente habría visto que la compilación oficial no coincidía con la de otra máquina. Para el compilador de Thompson, la solución de Wheeler es la misma idea llevada al límite: compilar el código del compilador con **otro** compilador, independiente y diverso (no el infectado), y con ese resultado compilar de nuevo el código fuente. Si el compilador original es limpio, las dos salidas son idénticas; si tenía la trampa, no.

*Diagrama: **Dos compilaciones, una huella.** El mismo código fuente, con las versiones de sus dependencias fijas, se compila en el servidor del fabricante y en la máquina de un verificador independiente. Cada una produce un binario, se compara su huella SHA-256 y, si coinciden, el binario publicado corresponde exactamente al fuente. Si no coinciden, algo entró en el camino o la compilación todavía depende de algo que cambia (la hora, la ruta, el orden de los archivos).* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/11-cadena-de-suministro.html#11-diagrama-6))

No es un lujo teórico. El equipo del lenguaje Go anunció que **Go 1.21.0 fue la primera versión de su cadena de herramientas con compilaciones perfectamente reproducibles**, y lo demostraron verificando el paquete de Go para Ubuntu. Su razonamiento es el de este capítulo: sin reproducibilidad, los usuarios «simplemente confiaban» en que el binario publicado era el correcto; con ella, «confía, pero verifica» es fácil. Lograrlo exige quitar lo que varía entre compilaciones (marcas de tiempo, rutas absolutas, orden de los archivos, versiones sin fijar).

Pero hay un límite: la reproducibilidad **detecta** una compilación manipulada solo si alguien la verifica. Es una defensa de la comunidad, no del individuo: sirve si varias personas independientes compilan y comparan. La carga de la prueba pasa del lector, que ya no puede revisar un millón de líneas, a la máquina, que compara dos huellas.

*Diagrama: **El árbol de dependencias de la tienda.** La tienda declara cuatro paquetes y arrastra otros once; `tambo-log` aparece en tres ramas distintas, de modo que comprometerlo llega a casi todo.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/11-cadena-de-suministro.html#11-diagrama-5))

> **Laboratorio interactivo: El árbol de dependencias de la tienda: elige un paquete comprometido y mira a cuántos llega**
>
> La tienda declara cuatro dependencias y arrastra otras once sin haberlas elegido. Elige un paquete (o haz clic en el diagrama) y mira cuáles de los otros cargan su código y por tanto lo ejecutan con los permisos de la tienda. Compara el «radio de explosión» de un paquete de arriba con el de uno muy abajo y muy compartido: con la configuración de partida, un compromiso de `kuka-colores`, un paquete de colores para la consola que ninguna persona declaró nunca, ejecuta código dentro de cinco paquetes y de la tienda. Después cambia cómo la tienda instala sus dependencias: con versiones y huellas fijadas, la versión maliciosa no entra, salvo el día en que alguien acepta la actualización sin revisarla.
>
> Los nombres de los paquetes son inventados. Un paquete comprometido corre dentro de todos los que lo cargan, con sus permisos; por eso importa más lo que está muy abajo y lo comparten muchos. El simulador no instala nada: solo recorre el grafo.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/11-cadena-de-suministro.html#11-lab-2

> **En la práctica.** Un equipo con la tienda como la de este curso, con quince paquetes entre directos e indirectos, suele fijar tres reglas. Los nombres internos se reservan en el registro público el día en que se crean. Las dependencias se instalan siempre desde un archivo de bloqueo con huellas (`npm ci`, `pip install --require-hashes`) y no con un rango. Y toda actualización de ese archivo llega como una propuesta de cambio con su diferencia a la vista, en vez de aceptarse sola.

## La idea clave

Cada dependencia, cada herramienta de compilación y cada extensión es **código de un tercero que corre con tus permisos**: la seguridad de tu producto es la del eslabón más débil de lo que usas. Los ataques de este capítulo no rompen tu código: abusan de la confianza. Thompson (1984) mostró que revisar el fuente no basta; el *typosquatting* y la confusión de dependencias (Birsan, 2021; PyTorch, 2022) aprovechan nombres; event-stream (2018) y xz (2024) aprovechan a las personas; SolarWinds (2020) aprovecha el servidor de compilación. La defensa es la de la frase del curso: **se elige, se fija la versión y se verifica**, y la verificación más fuerte es poder reconstruir el binario por otro camino y comparar.

## Pruébate

### Pruébate

- **¿Por qué revisar el código fuente del compilador no protege contra el ataque de Thompson?**
  Respuesta: Porque la trampa vive en el binario del compilador, que se reinserta a sí misma al compilar el código limpio. El fuente no contiene nada que encontrar.
- **Tu requisito dice `tienda-pagos-interno>=1.4` y el gestor consulta un registro privado (1.4.2) y el público (99.0.0). ¿Qué instala y por qué?**
  Respuesta: La 99.0.0 del público, porque entre las versiones que cumplen el requisito el gestor elige la más alta. Se cierra con un solo registro, con el nombre reservado o con versión y huella fijadas.
- **¿Qué tienen en común event-stream y xz, y qué los diferencia?**
  Respuesta: En ambos el atacante obtuvo acceso de mantenedor aprovechando la confianza o el cansancio de un voluntario. En xz hubo una campaña de más de dos años con cuentas de apoyo, y el truco estaba en el *tarball* y no en el repositorio; event-stream fue una dependencia nueva que solo atacaba a una aplicación concreta.
- **¿Por qué una firma digital válida no habría detectado SolarWinds?**
  Respuesta: Porque el atacante inyectó el código antes de la firma, en el servidor de compilación, y el resultado se firmó con la firma legítima del fabricante. La firma prueba quién publicó, no qué hace el código.
- **¿Qué significa que una compilación sea reproducible, y qué ataque deja al descubierto?**
  Respuesta: Que dado el mismo fuente y el mismo entorno cualquiera obtiene un binario idéntico bit a bit. Deja al descubierto cualquier diferencia entre el código revisado y el binario publicado, como la de SolarWinds.

## Para investigar

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es un archivo de bloqueo (`package-lock.json`, `poetry.lock`, `uv.lock`) y qué campo de él contiene las huellas?
   Pista: busca «npm package-lock.json integrity field» y «pip hash-checking mode».
2. ¿Qué es el *Software Bill of Materials* en los formatos SPDX y CycloneDX y qué diferencia hay entre ellos?
   Pista: busca «SPDX vs CycloneDX».
3. ¿Cómo funciona la **procedencia** (*provenance*) de un paquete en npm y qué verifica `npm audit signatures`?
   Pista: busca «npm provenance Sigstore».
4. ¿Qué es la propuesta PEP 708 de Python y por qué se rechazó después de aceptarse de forma provisional?
   Pista: busca «PEP 708 dependency confusion rejected».
5. ¿En qué se diferencian los scripts `preinstall`, `install` y `postinstall` de npm, y por qué `npm ci` no evita que corran?
   Pista: busca «npm lifecycle scripts» y «npm ci ignore-scripts».

## Para saber más

### Para saber más

- [Reflections on Trusting Trust (Thompson, 1984)](https://www.ece.cmu.edu/~ganger/712.fall02/papers/p761-thompson.pdf) · la conferencia del Premio Turing, tres páginas, en inglés
- [Fully Countering Trusting Trust through Diverse Double-Compiling (Wheeler)](https://dwheeler.com/trusting-trust/) · la defensa contra el ataque de Thompson, en inglés
- [oss-security: backdoor in upstream xz/liblzma (Freund, 29-03-2024)](https://www.openwall.com/lists/oss-security/2024/03/29/4) · el aviso original, en inglés
- [Línea de tiempo del ataque a xz (Russ Cox)](https://research.swtch.com/xz-timeline) · la parte social del ataque, en inglés
- [SUNSPOT: An Implant in the Build Process (CrowdStrike)](https://www.crowdstrike.com/en-us/blog/sunspot-malware-technical-analysis/) · el implante en el servidor de compilación de SolarWinds, en inglés
- [Details about the event-stream incident (npm)](https://blog.npmjs.org/post/180565383195/details-about-the-event-stream-incident) · el análisis de npm, en inglés
- [Reproducible Builds](https://reproducible-builds.org/docs/definition/) · definición y herramientas, en inglés
- [Go 1.21: compilaciones reproducibles (Russ Cox)](https://go.dev/blog/rebuild) · cómo se logró en una cadena de herramientas real, en inglés
