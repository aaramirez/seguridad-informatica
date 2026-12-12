---
titulo: "Modelo de amenazas: qué proteger y de quién"
curso: "Seguridad informática"
posicion: "Capítulo 02 de 14"
url: https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Modelo de amenazas: qué proteger y de quién

*El capítulo anterior presentó las ocho fallas de la tienda del curso. Un auditor que solo va tropezando con fallas encuentra las que tiene suerte de ver; uno que primero dibuja el sistema, marca dónde cambia la confianza y recorre cada cruce con una lista de preguntas encuentra las que importan y sabe en qué orden arreglarlas. Este capítulo enseña ese método: las cuatro preguntas del modelado de amenazas, el diagrama de flujo de datos, STRIDE, los árboles de ataque, la superficie de ataque, los principios de diseño de Saltzer y Schroeder y una forma de priorizar con la cadena del atacante.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html.

El material de Computación está en proceso de curado: puede tener errores.

## Las cuatro preguntas: qué construimos, qué puede salir mal, qué haremos, lo hicimos bien

> **Imagínalo así.** Antes de levantar un edificio, un arquitecto revisa los planos con una lista de preguntas: dónde están las puertas, quién entra por cada una, qué pasa si se rompe una tubería, por dónde se sale en un incendio. Corregir un plano cuesta una goma de borrar; corregir una pared ya construida cuesta una demolición. El **modelo de amenazas** (*threat modeling*) es esa revisión de planos aplicada al software: se hace sobre un dibujo, con lápiz, antes (o a la vez) que el código, y busca los defectos de diseño que ninguna prueba de código encontrará porque el código hace exactamente lo que el diseño pidió.

Adam Shostack, en su libro *Threat Modeling: Designing for Security*, resume todo el oficio en cuatro preguntas, y es el marco que usan casi todas las guías (también el Manifiesto del Modelado de Amenazas, de 2020, y la guía de OWASP):

1. **¿En qué estamos trabajando?** (*What are we working on?*) Un modelo del sistema: qué partes tiene, qué datos se mueven y entre quiénes. Se responde con un diagrama.
2. **¿Qué puede salir mal?** (*What can go wrong?*) Una lista disciplinada de amenazas. Se responde con STRIDE, con árboles de ataque y con la experiencia de ataques anteriores. Las ocho fallas de la tienda son, en el fondo, respuestas a esta pregunta que nadie se hizo a tiempo.
3. **¿Qué vamos a hacer al respecto?** (*What are we going to do about it?*) Por cada amenaza, una de las cuatro respuestas del capítulo 1: **mitigarla** con un control, **eliminarla** quitando la función o el dato, **transferirla** o **aceptarla** por escrito.
4. **¿Lo hicimos bien?** (*Did we do a good job?*) Comprobar el modelo y las defensas: ¿el diagrama refleja lo que se construyó?, ¿cada control hace lo que se dijo? Aquí entran las pruebas, la revisión de código y la auditoría (los capítulos 6 y 14).

*Diagrama: **Las cuatro preguntas, en ciclo.** Cuatro recuadros de izquierda a derecha, con una flecha que vuelve de la cuarta a la primera. Uno, qué estamos construyendo: el diagrama de flujo de datos de la tienda. Dos, qué puede salir mal: STRIDE y árboles de ataque, y las fallas F1 a F8 son respuestas. Tres, qué vamos a hacer: mitigar, eliminar, transferir o aceptar, por ejemplo consultas parametrizadas y no guardar la tarjeta completa. Cuatro, lo hicimos bien: pruebas, revisión y auditoría, que el capítulo 14 hace sobre la tienda.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html#02-diagrama-1))

## Diagrama de flujo de datos y fronteras de confianza

Para la primera pregunta se usa un **diagrama de flujo de datos** (*data flow diagram*, DFD), una notación de los años setenta que cabe en cualquier pizarra. Tiene solo cuatro elementos y una línea especial:

- **Entidad externa** (*external entity*): alguien o algo que está fuera de tu control y habla con el sistema. Se dibuja como un rectángulo (el navegador de un cliente, la pasarela de pagos de un tercero).
- **Proceso** (*process*): código que transforma datos. Se dibuja como un óvalo o un recuadro redondeado (el servidor de la tienda).
- **Almacén de datos** (*data store*): donde los datos descansan. Se dibuja como dos líneas paralelas (la base, el registro).
- **Flujo de datos** (*data flow*): una flecha, con nombre, que dice qué se mueve y en qué dirección.
- **Frontera de confianza** (*trust boundary*): una línea punteada que se dibuja donde cambia quién controla qué.

**Definición 2.1** (frontera de confianza). Una **frontera de confianza** (*trust boundary*) es el lugar donde los datos pasan de una zona a otra con distinto nivel de control o de privilegio: de lo que no controlas a lo que sí, de un usuario común a un administrador, de tu servidor al de un tercero. Todo dato que cruza una frontera debe tratarse como no confiable hasta que se valide, porque quien está del lado menos controlado puede haberlo fabricado a su gusto.

La frontera es la idea más útil de todo el capítulo, y la que más se olvida. Casi toda vulnerabilidad es **un dato que cruzó una frontera sin que nadie lo revisara**: el texto de un buscador que llegó a una consulta, una URL que llegó a un cliente HTTP del servidor, una cookie que llegó a una decisión de permisos. Cada frontera es, entonces, una lista de amenazas por revisar.

La tienda del curso, dibujada así, tiene siete elementos, nueve flujos y cuatro fronteras. Los elementos son el **navegador del cliente** (entidad externa), el **servidor de la tienda** y el **panel de administración** (procesos), el **servicio de metadatos** (otro proceso, interno), la **Pasarela Ejemplo** (una entidad externa, de un tercero), y la **base** y el **registro** (almacenes). Las fronteras son la **1**, entre Internet y la tienda; la **2**, entre el servidor y la red interna; la **3**, entre la tienda y la pasarela; y la **4**, la del privilegio: el panel de administración es de otro nivel que el resto del sitio, aunque corra en el mismo proceso.

*Diagrama: **El diagrama de flujo de datos de la tienda, con cuatro fronteras.** A la izquierda, el navegador del cliente; en el centro, el servidor de la tienda y, debajo, el panel de administración dentro de la frontera 4; a la derecha, la base, el servicio de metadatos y el registro detrás de la frontera 2, y arriba la Pasarela Ejemplo dentro de la frontera 3. La frontera 1 separa el navegador del resto. Nueve flechas: 1 petición, 2 respuesta con la cookie, 3 consulta SQL, 4 filas, 5 URL a pedir (al servicio de metadatos), 6 cobro con la clave de la pasarela, 7 el administrador al panel, 8 una línea al registro y 9 la tarjeta, que el cliente teclea directo en la página de la pasarela.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html#02-diagrama-2))

Dos decisiones de diseño de este dibujo valen más que cualquier código. La flecha **9** muestra que el número de tarjeta **nunca pasa por la tienda**: el cliente lo escribe en una página que sirve la pasarela. Eso saca a la tienda de la ruta de la tarjeta, y por eso el pedido guarda solo los últimos cuatro dígitos. Y la flecha **5** muestra que el servidor de la tienda *puede hablar* con el servicio de metadatos, que no debería recibir órdenes de un cliente de Internet: justo eso es lo que rompe F4.

Con el dibujo delante, las fallas del capítulo 1 se ubican solas. F1 es un dato de la flecha 1 (frontera 1) que llega sin revisar a la flecha 3 (frontera 2). F4 es la flecha 5 usada por quien no debería. F8 está en la frontera 4: la sesión es lo único que separa al público del panel, y se puede falsificar.

Ahora recorre la tienda tú mismo: elige una flecha y mira qué fronteras cruza y qué amenazas propone el modelo.

> **Laboratorio interactivo: Dibuja el diagrama de flujo de datos de la tienda: cada flecha que cruza una frontera de confianza propone sus amenazas STRIDE**
>
> Elige una flecha (en el diagrama o en los botones): se resalta, y debajo aparecen sus amenazas con la letra de STRIDE y, si existe, la falla de la tienda que la hace real. Los nueve flujos suman 36 amenazas, 15 de ellas con una falla del curso detrás. Elige la frontera 1 en la lista: la cruzan los flujos 1, 2, 7 y 9, y suma 17 amenazas. Elige la 2 (flujos 3, 4, 5 y 8, 14 amenazas) y marca las que ya revisaste: el contador sube.
>
> Cada amenaza sale de aplicar STRIDE a lo que toca la flecha: la propia flecha (alteración, divulgación, denegación), el proceso que recibe (las seis) y las entidades externas (suplantación, repudio). Marca las que ya revisaste: el contador sube. Las etiquetas F1 a F8 son las fallas de la tienda; las amenazas sin etiqueta son preguntas que el modelo propone y que la tienda del curso no tiene (todavía).
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html#02-lab-1

Un DFD no tiene que ser fiel al último tornillo; tiene que ser **útil**. Si dibujas cada función aparece una maraña que nadie lee. Empieza con un nivel alto (como este, de siete elementos) y baja a un detalle solo en las zonas donde el análisis muestra preocupación. Y cuando no sepas dónde va una línea, esa duda es en sí misma un hallazgo.

### Práctica (en la terminal): Modela la tienda con pytm y mira qué amenazas propone una herramienta

`pytm` es una biblioteca de OWASP para escribir el modelo de amenazas como código de Python: declaras los elementos, las fronteras y los flujos, y la herramienta aplica una biblioteca de amenazas y te devuelve los hallazgos. Vas a describir tres de los flujos de la tienda y ver el resultado. Necesitas la carpeta `seguridad` con su entorno virtual del capítulo anterior (el entorno se activa de nuevo en cada terminal nueva).

```
# Windows (PowerShell)
Set-Location $HOME\seguridad
.venv\Scripts\Activate.ps1

# macOS y Linux
cd ~/seguridad
source .venv/bin/activate
```

```
python -m pip install pytm
```

Guarda el modelo como `tm.py` (solo nombres sin tildes, para que funcione igual en todos los sistemas):

```
from pytm import TM, Actor, Boundary, Dataflow, Datastore, Server

tm = TM("Tienda del curso")
tm.description = "Copia de laboratorio de Tienda Ejemplo"

internet = Boundary("Internet")
tienda = Boundary("Tienda")
interna = Boundary("Red interna")

cliente = Actor("Navegador del cliente")
cliente.inBoundary = internet

web = Server("Servidor de la tienda")
web.inBoundary = tienda
web.protocol = "HTTP"
web.port = 8080
web.sanitizesInput = False
web.encodesOutput = False
web.hasAccessControl = False

base = Datastore("Base SQLite")
base.inBoundary = interna
base.isSQL = True
base.isEncrypted = False
base.storesPII = True

metadatos = Server("Servicio de metadatos")
metadatos.inBoundary = interna
metadatos.port = 8081

peticion = Dataflow(cliente, web, "peticion HTTP")
peticion.protocol = "HTTP"
peticion.dstPort = 8080
peticion.isEncrypted = False
consulta = Dataflow(web, base, "consulta SQL")
consulta.protocol = "SQLite"
url = Dataflow(web, metadatos, "URL a pedir")
url.protocol = "HTTP"
url.dstPort = 8081

tm.process()
```

Y este resumen como `resumen.py`:

```
import json
from collections import Counter

datos = json.load(open("hallazgos.json", encoding="utf-8"))
hallazgos = datos["findings"]
print(len(hallazgos), "hallazgos")
for destino, n in Counter(h["target"] for h in hallazgos).most_common():
    print(n, destino)
for gravedad, n in Counter(h["severity"] for h in hallazgos).most_common():
    print(n, gravedad)
```

```
python tm.py --json hallazgos.json
python resumen.py
python tm.py --list
```

Para ver el dibujo del modelo hace falta además Graphviz (`winget install graphviz` en Windows, `brew install graphviz` en macOS, `sudo apt install graphviz` en Debian y Ubuntu): con él instalado, `python tm.py --dfd | dot -Tpng -o dfd.png` genera el diagrama de flujo de datos.

**Qué observar:** con pytm 1.4.1 salen **108 hallazgos** (el número puede cambiar con otra versión de la biblioteca): 45 sobre el servidor de la tienda, 44 sobre el servicio de metadatos, 5 por cada uno de los tres flujos y 4 sobre la base. Fíjate en que el servicio de metadatos recibe casi tantos como el servidor **sin que le hayas dicho nada de sus controles**: lo que no modelas, la herramienta lo supone abierto. Entre los hallazgos del servidor aparecen clases que ya conoces, como `Path Traversal`, `XSS` (*cross-site scripting*) y `Session Credential Falsification through Prediction`, y otras que no vienen al caso en una tienda hecha en Python, como `PHP Remote File Inclusion`. Una biblioteca de amenazas es una **lista de comprobación con ruido**: no reemplaza al auditor, que decide cuáles aplican. `python tm.py --list` muestra las amenazas de la biblioteca, cada una con referencias a los catálogos CAPEC y CWE.

## STRIDE: suplantación, alteración, repudio, divulgación, denegación y elevación de privilegios

Con el dibujo hecho, la segunda pregunta («¿qué puede salir mal?») necesita una lista de categorías para no depender de la imaginación del día. La más usada es **STRIDE**, una sigla que Loren Kohnfelder y Praerit Garg, de Microsoft, propusieron a fines de los años noventa. Cada letra es una forma de romper una propiedad de seguridad, y las seis son, casi, la tríada del capítulo 1 con otros nombres:

| Letra | Amenaza | Propiedad que viola | Pregunta para cada flecha o proceso |
|---|---|---|---|
| **S** | Suplantación (*Spoofing*) | Autenticidad | ¿Alguien puede hacerse pasar por otro? |
| **T** | Alteración (*Tampering*) | Integridad | ¿Se pueden cambiar los datos en el camino o en el almacén? |
| **R** | Repudio (*Repudiation*) | No repudio | ¿Alguien puede hacer algo y negarlo? |
| **I** | Divulgación de información (*Information disclosure*) | Confidencialidad | ¿Se puede leer lo que no se debe? |
| **D** | Denegación de servicio (*Denial of service*) | Disponibilidad | ¿Se puede dejar sin servicio a los demás? |
| **E** | Elevación de privilegios (*Elevation of privilege*) | Autorización | ¿Se puede hacer más de lo permitido? |

*Diagrama: **STRIDE con la tienda.** Una tabla de seis filas: la amenaza (con su nombre en inglés), la propiedad que viola, un ejemplo de la tienda y la defensa. Suplantación (autenticidad): fabricar la cookie de sesión, F8, que se cierra con claves fuertes, sesión al azar y segundo factor (un código extra además de la clave). Alteración (integridad): un GET sin token que cambia la dirección, F3, o texto que altera la consulta, F1; token CSRF (contra *cross-site request forgery*, una página ajena que pide algo con tu sesión) y consultas parametrizadas. Repudio (no repudio): el administrador que niega una exportación porque el registro se puede editar; registro aparte y solo de agregar. Divulgación (confidencialidad): F6 y F5; autorizar cada objeto. Denegación (disponibilidad): importaciones lentas que ocupan hilos; tiempos de espera y límites. Elevación (autorización): un cliente que llega al panel de administración; mínimo privilegio y comprobar el rol en cada ruta.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html#02-diagrama-3))

No todas las letras se aplican a todos los elementos. La variante llamada **STRIDE por elemento** (*STRIDE-per-element*) lo ordena así, y evita preguntas absurdas, como la suplantación de un almacén de datos:

| Elemento del diagrama | Amenazas que le aplican |
|---|---|
| Entidad externa | **S**, **R** |
| Proceso | **S**, **T**, **R**, **I**, **D**, **E** (las seis) |
| Almacén de datos | **T**, **I**, **D** (y **R** si es un registro) |
| Flujo de datos | **T**, **I**, **D** |

El procedimiento es mecánico, y esa es su virtud. Tomas una flecha, por ejemplo la **1** (la petición del navegador al servidor). La propia flecha puede sufrir alteración, divulgación y denegación: ¿alguien en el camino la lee? (sin TLS, *Transport Layer Security*, el cifrado de la conexión, sí), ¿la cambia? Quien la recibe es un proceso, así que le aplican las seis: ¿puede alguien suplantar a otro?, ¿puede alterar lo que el proceso entiende? (F1, F3), ¿puede negar lo que hizo?, ¿qué se le revela? Quien la envía es una entidad externa: suplantación y repudio. En unos minutos tienes cinco o seis amenazas por flecha, y cada una es una pregunta concreta que se contesta con «cubierto por tal control», «es F8» o «no lo habíamos pensado».

STRIDE tiene límites que conviene tener presentes. Enumera categorías, no probabilidades: dos amenazas de la misma letra pueden pesar muy distinto. Depende del nivel de detalle del dibujo: un DFD grosero produce amenazas vagas. Y no ve lo que está fuera del diagrama (una persona engañada por correo no aparece en el dibujo de un servidor). Se compensa con lo que sigue: los árboles de ataque, que parten del objetivo del atacante y no del dibujo, y la priorización.

## Árboles de ataque y el costo para el atacante

STRIDE pregunta «¿qué puede romperse en este dibujo?». Un **árbol de ataque** (*attack tree*) pregunta lo opuesto: **«si yo fuera el atacante y quisiera esto, ¿por dónde llegaría?»**. Bruce Schneier lo popularizó en 1999 en el artículo «Attack Trees», de la revista *Dr. Dobb's Journal*. La **raíz** es el objetivo del atacante, y cada nivel inferior descompone cómo se logra. Hay solo dos tipos de nodo:

- **O** (*OR*): basta **una** de las ramas. Si hay tres formas de abrir la puerta, el atacante elige una.
- **Y** (*AND*): hacen falta **todas**. Si para abrir la puerta hay que conseguir la llave y además el código de la alarma, ambas son necesarias.

En las **hojas** (los pasos que ya no se descomponen) se anota un valor: el costo para el atacante, su probabilidad de éxito, la habilidad que exige o qué tan probable es que lo detecten. Se propagan hacia arriba con reglas simples. Para el **costo**, un nodo O toma el **mínimo** de sus hijos (el atacante racional elige el camino más barato) y un nodo Y toma la **suma**. Para la **probabilidad**, un nodo Y multiplica las probabilidades de sus hijos y uno O toma $1 - \prod(1 - p_i)$.

La tienda guarda en sus pedidos solo los últimos cuatro dígitos de la tarjeta, y la tarjeta completa vive en la pasarela. Entonces, **«robar la tarjeta de un cliente»** es una meta interesante porque es difícil elegir por dónde. El árbol tiene cuatro ramas:

1. **Engañar al cliente**: un sitio falso que imita a la tienda (*phishing*, suplantación por correo o página falsa para que el cliente entregue sus datos; el dominio de ejemplo es `www.tienda-ejemplo.example`) o un programa malicioso en su equipo.
2. **Interceptar el viaje** de la tarjeta: ponerse en medio (una red Wi-Fi hostil) **y además** romper el cifrado TLS. Dos pasos que hacen falta juntos: un nodo Y.
3. **Robarla en la tienda**: leerla de la base (solo hay cuatro dígitos, no hay nada que leer) o capturarla al teclearla, inyectando un script en la página de pago (el XSS de F2, un guion ajeno que corre en la página) **y además** que el campo de la tarjeta esté en una página de la tienda. Pero el campo lo aloja la pasarela, así que esa hoja no existe.
4. **Robarla en la pasarela**: vulnerar a un tercero (fuera de alcance para este curso y para cualquier auditor sin permiso) o sobornar o engañar a su personal.

*Diagrama: **Árbol de ataque: robar la tarjeta de un cliente.** La raíz, a la izquierda, tiene cuatro ramas O. Engañar al cliente: phishing con costo 20 y malware con costo 60, el camino más barato, resaltado en rojo. Interceptar el viaje (nodo Y): ponerse en medio, 35, y romper TLS, 95, suma 130. Robarla en la tienda: leerla de la base y capturarla al teclearla (un nodo Y con el XSS, 12, y el campo en la tienda), ambos «no disponibles». Robarla en la pasarela: vulnerarla, 90, o sobornar a su personal, 70. El atacante elige el phishing, con un costo de 20.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html#02-diagrama-4))

Mira lo que pasó: con los valores de partida el atacante **no toca el código de la tienda**. Elige el phishing, cuyo costo (20) es menor que el de cualquier rama que pase por ella. Dos decisiones de diseño hicieron desaparecer ramas enteras: **no guardar la tarjeta completa** eliminó la lectura de la base, y que **el campo lo aloje la pasarela** inutilizó el XSS como camino hacia la tarjeta. Es el mejor tipo de defensa: la que **elimina** la amenaza en lugar de vigilarla. Y, a la vez, el análisis dice una verdad incómoda: arreglar F2 no cierra el camino más barato hacia esa meta, porque el atacante sencillamente irá por otro lado.

> **Laboratorio interactivo: Un árbol de ataque para «robar la tarjeta de un cliente»: pon costo a cada hoja y mira cuál camino elige el atacante**
>
> Con los valores de partida el atacante elige el phishing, costo 20, menor que el botín de 50. Desmarca «el campo lo aloja la pasarela»: el camino más barato pasa a ser el XSS de F2, costo 12. Desmarca «la tienda guarda solo 4 dígitos»: leerla de la base cuesta 8. Vuelve a los valores de partida, sube el costo del phishing a 80 y mira dónde queda el piso: la rama más barata pasa a ser el malware, con 60, que ya supera al botín.
>
> Los costos son unidades de esfuerzo inventadas para razonar (1 es, más o menos, una tarde de trabajo con herramientas públicas); no son mediciones. Con los valores de partida el atacante elige el phishing, con costo 20, y no toca el código de la tienda. Prueba a desmarcar «el campo lo aloja la pasarela»: el camino más barato pasa a ser el XSS de F2. Después sube el costo del phishing a 80 y mira dónde queda el piso.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html#02-lab-2

Los valores de la figura y del laboratorio son **inventados** para razonar (1 unidad es, más o menos, una tarde de trabajo con herramientas públicas): no son mediciones. Lo que importa es la **forma de la conclusión**. Primera: el atacante no necesita el camino más sofisticado, solo el más barato. Segunda: lo que cuesta hay que medirlo contra lo que vale: si la tarjeta le sirve por 50 y el camino cuesta 60, no le conviene, y no hace falta volver la tienda inexpugnable, solo **encarecer el piso**. Tercera: cuando cierras el camino más barato, el piso sube **hasta el siguiente**, que puede estar a un paso o muy lejos; ver cuál es la distancia dice cuánto te compró esa defensa. Y cuarta, que casi siempre se olvida: el costo del atacante incluye **el riesgo de que lo detecten y lo castiguen**, y ahí es donde el registro y la respuesta a incidentes (capítulo 12) suben el precio.

## Superficie de ataque y cómo reducirla

Si los árboles dicen cómo llegaría el atacante, la **superficie de ataque** (*attack surface*) dice cuántas puertas tiene la casa. Es el conjunto de puntos por donde un atacante puede **meter** datos o **sacar** datos del sistema: las rutas y los puertos abiertos, los parámetros que se leen, los archivos que se procesan, las cuentas, y también las personas que pueden ser engañadas. Michael Howard, de Microsoft, la formalizó en 2003 para **comparar** dos versiones de un sistema: la que expone menos es, a igualdad de lo demás, la más segura.

La tienda del curso tiene, mirada así, **13 rutas** que se pueden agrupar en tres anillos según lo que hace falta para alcanzarlas: 6 sin sesión en el modo vulnerable (`/`, `/buscar`, `/producto/<sku>`, `/login`, `/salir` y `/descargas`), 5 más con la sesión de un cliente (`/cuenta`, `/cuenta/direccion`, `/api/pedidos/<id>`, las reseñas de `/producto/<sku>/resenas` e `/importar-imagen`), y 2 solo para el administrador (`/admin` y `/admin/exportar`). Detrás de las rutas hay **10 entradas que controla quien llama** (`q`, el `sku` de la ruta, el `texto` de una reseña, `usuario`, `clave`, `nueva`, el `id` del pedido, `archivo`, `url` y la cookie `sesion`) y **dos puertos**, el 8080 público y el 8081 interno.

*Diagrama: **La superficie de ataque de la tienda.** Tres anillos concéntricos: afuera, las 6 rutas sin sesión; en medio, las 5 rutas que piden la sesión de un cliente; adentro, las 2 del administrador. Bajo el anillo de dentro, una advertencia: la falla F8 deja falsificar la cookie y los tres anillos se vuelven uno solo. Debajo, un recuento de 10 entradas del cliente y dos puertos. A la derecha, cuatro formas de reducir la superficie: quitar lo que no se usa, cerrar por omisión, esconder lo interno y pedir menos a quien llega.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html#02-diagrama-5))

La figura enseña algo que un listado de rutas no enseña: **los anillos solo protegen si la sesión es de confiar**. Con F8, el atacante falsifica una cookie y entra a cualquier anillo; la superficie *efectiva* es la de afuera, que es la que cuenta. Por eso las defensas de superficie y las de identidad (capítulo 8) se piensan juntas.

Hay cuatro maneras de reducir la superficie, de la más fuerte a la más débil:

1. **Quitar lo que no se usa.** Una ruta que no existe no se ataca. `/descargas` sirve facturas por nombre de archivo; si las facturas se sirvieran desde la API (*application programming interface*, la puerta por la que un programa pide datos) con una comprobación de dueño, esa ruta y todas sus amenazas (F5 incluida) desaparecerían. El modo seguro conserva la ruta, pero exige sesión y que la factura sea del usuario (o del admin).
2. **Cerrar por omisión.** Lo que se deja abierto, que sea con una lista de lo permitido y no de lo prohibido: `/importar-imagen` debería aceptar solo imágenes de un origen conocido, y no cualquier URL.
3. **Esconder lo interno.** El servicio de metadatos no necesita ser alcanzable desde el proceso que atiende a Internet con la misma libertad; el panel de administración puede vivir solo en la red de administración. El capítulo 9 dibuja esas redes.
4. **Pedir menos a quien llega.** Cada parámetro es una entrada: se valida con una lista de lo permitido, se acota su tamaño, y se deja de guardar lo que no hace falta (la tarjeta completa) o de mostrar lo que no ayuda (los mensajes de error de la base).

Reducir la superficie **no arregla** la falla, solo reduce la cantidad de gente que puede alcanzarla, y por eso es barato, rápido y complementario al arreglo. Es también la defensa que mejor envejece: cada función nueva trae superficie nueva, y quien lleva la cuenta puede preguntarse, antes de agregarla, si vale su costo en seguridad.

## Los principios de Saltzer y Schroeder (1975): mínimo privilegio, mecanismo económico, falla segura, mediación completa y los demás

En 1975, Jerome Saltzer y Michael Schroeder, del MIT, publicaron en las *Proceedings of the IEEE* «The Protection of Information in Computer Systems», un artículo que sigue vigente medio siglo después: ocho **principios de diseño** que enuncian qué hace seguro a un sistema antes de saber cuál sistema es. Cada falla grave que verás en el curso es la violación de al menos uno.

*Diagrama: **Los ocho principios de Saltzer y Schroeder (1975).** Una cuadrícula de ocho tarjetas con su nombre en español e inglés y un ejemplo de la tienda: economía de mecanismo (un diseño pequeño se revisa entero), valores seguros por omisión (negar salvo permiso expreso: `/admin` da 403, `/descargas` deja pasar), mediación completa (F6 no comprueba de quién es el pedido), diseño abierto (una cookie «oculta» no es una llave), separación de privilegios (dos condiciones para exportar), mínimo privilegio (la cuenta del servidor no tiene shell), mínimo mecanismo común (clientes y administradores comparten proceso y cookie) y aceptabilidad psicológica (el bloqueo debe explicarse). Abajo, dos principios más: el factor de trabajo y el registro de compromisos.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html#02-diagrama-6))

1. **Economía de mecanismo** (*economy of mechanism*): mantén el diseño tan pequeño y simple como se pueda. Lo que se puede leer entero se puede revisar entero; la tienda cabe en un solo archivo y por eso un auditor la puede comprender.
2. **Valores seguros por omisión** (*fail-safe defaults*): la decisión por omisión es **negar**, y se permite solo lo que se autoriza de forma expresa. Una lista de lo permitido falla cerrada; una de lo prohibido falla abierta. `/admin` responde 403 a quien no es administrador, que es lo correcto; `/descargas`, en cambio, deja pasar lo que nadie prohibió.
3. **Mediación completa** (*complete mediation*): cada acceso a cada objeto se comprueba **cada vez**, sin atajos ni memorias del último permiso. F6 es la violación de manual: la API de pedidos comprueba que hay sesión, pero no si el pedido es de esa persona.
4. **Diseño abierto** (*open design*): la seguridad no debe depender del secreto del **diseño**, sino solo de las llaves. Es el principio de Kerckhoffs (1883) aplicado al software, y desmiente la «seguridad por oscuridad»: una cookie «oculta» que no es más que el número de la cuenta en otra codificación no es una llave.
5. **Separación de privilegios** (*separation of privilege*): una acción crítica debe exigir **dos** condiciones independientes (como las cajas fuertes con dos llaves). Exportar todos los pedidos podría exigir el rol de administrador *y* un segundo factor.
6. **Mínimo privilegio** (*least privilege*): cada parte del sistema (usuario, proceso, servicio) tiene solo los permisos que necesita para su tarea, y nada más. La cuenta con la que corre el servidor es `tienda`, sin shell de entrada, no `root`. F4 es el reverso: el servidor, con su acceso a lo interno, actúa en nombre de un cliente que no tiene ese acceso. Es el problema del **delegado confundido** (*confused deputy*), que Norm Hardy describió en 1988: un programa con autoridad que se pone al servicio de quien no la tiene.
7. **Mínimo mecanismo común** (*least common mechanism*): lo que se comparte entre usuarios es un canal por el que se filtra. Clientes y administradores comparten el mismo proceso y el mismo tipo de cookie; separarlos reduce lo que un fallo de uno arrastra al otro.
8. **Aceptabilidad psicológica** (*psychological acceptability*): el mecanismo de protección debe ser fácil de usar bien. Una defensa que molesta se rodea: si el bloqueo de 15 minutos de la tienda (por pareja de IP y usuario, para que un atacante no deje fuera a la clienta) no explica qué pasó ni cómo salir, la clienta llamará a soporte, y soporte tendrá una forma rápida de saltárselo.

El artículo menciona dos principios más, que aplican de forma imperfecta pero ayudan a medir: el **factor de trabajo** (*work factor*), cuánto esfuerzo cuesta vencer una defensa (las 600.000 iteraciones de PBKDF2 (una función que repite un hash muchas veces) del modo seguro son exactamente eso: encarecer cada intento de adivinar una contraseña), y el **registro de compromisos** (*compromise recording*), que cuando no se puede prevenir un ataque, al menos deje rastro (`registro-tienda.log`, si nadie puede editarlo).

Úsalos como lista de comprobación del dibujo: ante cada flecha y cada frontera, pregunta si niega por omisión, si se comprueba cada acceso y si lo que cruza lleva solo el privilegio que necesita.

## Priorizar: probabilidad, impacto y lo que cuesta corregir

Un modelo bien hecho entrega una lista larga. Y la lista siempre es más larga que el tiempo. Priorizar es decidir qué se arregla primero con tres criterios: cuán **probable** es que alguien la explote, cuánto **duele** si lo logra (el riesgo del capítulo 1) y cuánto **cuesta corregirla**. Una falla grave y barata va primero; una grave y carísima exige una decisión de negocio (mitigar de otra manera, aceptar por escrito); una leve y barata se hace cuando haya hueco.

El puntaje CVSS del capítulo 1 es una buena entrada para el impacto y la facilidad, pero no es el orden. La razón principal es una que el puntaje de una sola falla no ve: **las fallas se encadenan**. El atacante de la tienda no usa una, usa varias:

- **El camino largo.** F1 (el buscador) filtra los hashes de las 12 cuentas; F7 (MD5, una función de hash antigua y rápida, sin sal) permite romperlos en segundos (`admin123` cae casi al instante); con esa clave entra como `admin`, y desde `/admin/exportar` exporta todos los pedidos.
- **El atajo.** F8 (la sesión falsificable) da el administrador sin romper nada.
- **Dos ramas aparte.** F4 llega a las credenciales del rol `tienda-rol` en el servicio de metadatos; F5 llega al archivo de secretos y a la clave de la pasarela.

*Diagrama: **La cadena del atacante y dónde cortarla.** A la izquierda, el atacante en Internet; de él salen cuatro caminos. Arriba, el camino largo: F1 (7,5, Alta) filtra 12 hashes MD5, F7 (5,9, Media) los rompe y da la sesión de administrador. En medio, el atajo: F8 (9,1, Crítica) falsifica la cookie y lleva directo a la sesión de administrador, que lleva a la exfiltración en `/admin/exportar`. Abajo, dos ramas aparte: F4 (7,7) a las credenciales del rol `tienda-rol` y F5 (7,5) a los secretos con la clave de la pasarela. Dos insignias rojas marcan los cortes: cerrar F8 y cerrar F1 (o F7).* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/02-modelo-de-amenazas.html#02-diagrama-7))

Ahora la lectura que cambia el orden. Para llegar al panel de administración el atacante tiene **dos caminos**: F8, o F1 más F7. Cerrar solo uno **no sirve**: si cierras F1 queda el atajo, y si cierras F8 queda el camino largo. Hace falta **un corte por cada camino**: F8, más uno de los dos eslabones del camino largo. Se elige el más barato. Con estimaciones didácticas de esfuerzo (horas de una persona que conoce el código), F8 cuesta unas 6 (sesiones al azar y límite de intentos), F1 una (consultas parametrizadas) y F7 cuatro (guardar los hashes con un algoritmo lento y rehacerlos en el siguiente inicio de sesión de cada persona). El corte de menor costo es **F8 más F1: 7 horas**, contra 10 con F7. Ahí está el valor del modelo: no se priorizó por puntaje, sino por **qué cierra qué**.

La lista completa, con una regla simple (primero los cortes de la cadena al administrador; después, por puntaje, y entre dos casi iguales, la más barata primero):

| # | Falla | CVSS | Horas (estimación) | Cuándo | Por qué |
|---|---|---|---|---|---|
| 1 | F8 sesión falsificable | 9,1 | 6 | hoy | da el administrador sin romper nada |
| 2 | F1 inyección SQL | 7,5 | 1 | hoy | segundo corte del camino largo, y es barata |
| 3 | F5 recorrido de rutas | 7,5 | 1 | esta semana | lleva a la clave de la pasarela |
| 4 | F4 SSRF | 7,7 | 3 | esta semana | lleva a credenciales de la nube |
| 5 | F6 autorización rota | 6,5 | 1 | esta semana | datos de otros clientes, barata de arreglar |
| 6 | F7 hashes débiles | 5,9 | 4 | este mes | segunda capa: si los hashes se filtran, no caen |
| 7 | F2 XSS almacenado | 5,4 | 2 | este mes | requiere sesión e interacción |
| 8 | F3 CSRF | 4,3 | 1 | este mes | efecto bajo, barata |

Las 19 horas de la suma son menos de tres días de trabajo para una persona: la tienda del curso no es difícil de arreglar, es difícil de **priorizar**. Y la lección que el capítulo 14 retoma: **la falla más grave de la tienda (F8, 9,1) no es la más famosa (F1)**. Quien arregla por fama arregla el buscador y deja la puerta abierta.

## La idea clave

Se protege lo que se modeló. El **modelo de amenazas** responde cuatro preguntas (qué construimos, qué puede salir mal, qué haremos, lo hicimos bien) sobre un dibujo, el **diagrama de flujo de datos**, donde cada **frontera de confianza** marca el lugar en que un dato pasa de lo que no controlas a lo que sí y, por eso, es una lista de amenazas por revisar. **STRIDE** recorre cada flecha con seis preguntas (suplantación, alteración, repudio, divulgación, denegación, elevación); los **árboles de ataque** parten del objetivo del atacante y muestran que elige el camino más barato, a menudo uno que no toca tu código; la **superficie de ataque** se reduce quitando, cerrando, escondiendo y pidiendo menos; y los **principios de Saltzer y Schroeder** (mínimo privilegio, mediación completa, valores seguros por omisión y los demás) dicen cómo debe ser un diseño seguro. Priorizar es mirar las **cadenas**, no los puntajes sueltos: un corte por cada camino al activo importante, el más barato primero.

## Pruébate

### Pruébate

- **¿Cuáles son las cuatro preguntas del modelado de amenazas y qué herramienta responde cada una?**
  Respuesta: ¿En qué estamos trabajando? (diagrama de flujo de datos); ¿qué puede salir mal? (STRIDE, árboles de ataque); ¿qué vamos a hacer al respecto? (mitigar, eliminar, transferir o aceptar); ¿lo hicimos bien? (pruebas, revisión y auditoría).
- **¿Qué es una frontera de confianza y por qué un flujo que la cruza merece más atención?**
  Respuesta: Es el lugar donde los datos pasan de una zona a otra con distinto control o privilegio. Quien está del lado menos controlado pudo fabricar el dato, así que debe validarse al cruzar.
- **En la tienda, ¿por qué la flecha 9 (la tarjeta tecleada en la página de la pasarela) mejora la seguridad aunque no haya código nuevo?**
  Respuesta: Porque el número de tarjeta nunca pasa por la tienda: se saca a la tienda de la ruta del dato, y por eso solo se guardan los últimos cuatro dígitos. Es **eliminar** una amenaza, no vigilarla.
- **¿Qué letra de STRIDE es una cookie de sesión falsificada y qué propiedad rompe? Y un registro que el administrador puede editar?**
  Respuesta: La cookie falsificada es **S** (suplantación) y rompe la autenticidad; el registro editable es **R** (repudio) y rompe el no repudio.
- **En un árbol de ataque, ¿cómo se calcula el costo de un nodo Y con hijos de 35 y 95, y el de un nodo O con hijos de 20 y 60?**
  Respuesta: Y suma: 35 + 95 = 130. O toma el mínimo: 20.
- **¿Por qué cerrar solo F1 no impide que el atacante llegue al panel de administración?**
  Respuesta: Porque hay otro camino, el atajo de F8 (la cookie falsificable). Para cerrar el acceso al panel hay que cortar los dos caminos: F8 y uno de los dos eslabones del camino largo (F1 o F7).
- **¿Qué principio de Saltzer y Schroeder viola F6 y cuál viola F4?**
  Respuesta: F6 viola la **mediación completa** (se comprueba la sesión pero no el dueño del pedido); F4 viola el **mínimo privilegio** (el servidor actúa con una autoridad interna que el cliente no tiene), el caso del delegado confundido.
- **Una empresa dice «nuestro cifrado es secreto, por eso es seguro». ¿Qué principio contradice?**
  Respuesta: El **diseño abierto**: la seguridad debe depender de las llaves, no de ocultar el diseño.

## Para investigar

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es LINDDUN y en qué se diferencia de STRIDE como metodología de modelado de amenazas?
   Pista: busca «LINDDUN privacy threat modeling STRIDE».
2. ¿Cómo se relacionan CAPEC (*Common Attack Pattern Enumeration and Classification*), CWE y ATT&CK entre sí, y para qué usaría cada uno un auditor?
   Pista: busca «CAPEC CWE ATT&CK differences».
3. ¿Qué crítica se le hace al principio de Kerckhoffs, y qué dice el de Shannon («el enemigo conoce el sistema») sobre el mismo asunto?
   Pista: busca «Kerckhoffs principle Shannon maxim enemy knows the system».
4. ¿En qué se diferencia un grafo de ataque (*attack graph*) de un árbol de ataque, y cuándo conviene uno u otro?
   Pista: busca «attack graph versus attack tree».
5. ¿Qué crítica se hace a las matrices de riesgo de 5 por 5 y qué alternativas existen?
   Pista: busca «risk matrix criticism Cox».

## Para saber más

### Para saber más

- [Shostack: Threat Modeling: Designing for Security](https://shostack.org/books/threat-modeling-book) · el libro de referencia del oficio, en inglés
- [Manifiesto del Modelado de Amenazas](https://www.threatmodelingmanifesto.org/) · los valores y los principios del oficio, en inglés
- [OWASP: Threat Modeling Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html) · una guía breve y práctica, en inglés
- [Schneier: «Attack Trees» (1999)](https://www.schneier.com/academic/archives/1999/12/attack_trees.html) · el artículo que los popularizó, en inglés
- [Saltzer y Schroeder: «The Protection of Information in Computer Systems» (1975)](https://web.mit.edu/Saltzer/www/publications/protection/) · el artículo completo, en inglés
- [OWASP pytm](https://github.com/OWASP/pytm) · el modelo de amenazas como código de Python, en inglés
- [OWASP Threat Dragon](https://owasp.org/www-project-threat-dragon/) · una herramienta gráfica de código abierto para dibujar el DFD, en inglés
