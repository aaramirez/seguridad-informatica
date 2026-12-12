---
titulo: "Qué es la seguridad informática y las reglas del juego"
curso: "Seguridad informática"
posicion: "Capítulo 01 de 14"
url: https://aaramirez.github.io/seguridad-informatica/01-que-es-la-seguridad.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Qué es la seguridad informática y las reglas del juego

*Tienda Ejemplo vende en línea a diez ciudades y acaba de contratar una auditoría de seguridad: tú eres el auditor. Antes de tocar nada hace falta un vocabulario preciso (qué se protege, qué es una falla, una amenaza, un ataque y un riesgo), un mapa de los ataques que cambiaron la disciplina, una idea de quién ataca y por qué, unas reglas claras sobre qué se puede atacar y qué no, y una forma de nombrar y puntuar cada hallazgo. Este capítulo pone todo eso en orden y presenta la tienda del curso, una copia de laboratorio con fallas a propósito que corre solo en tu computador.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/seguridad-informatica/01-que-es-la-seguridad.html.

El material de Computación está en proceso de curado: puede tener errores.

## Confidencialidad, integridad y disponibilidad (la tríada CIA), y autenticidad y no repudio

Tienda Ejemplo es una tienda en línea que vende hogar, cocina, electrónica, papelería, deportes y juguetes en diez ciudades de Latinoamérica. Su equipo contrató una auditoría de seguridad y te la encargó a ti. La primera pregunta del auditor no es «¿qué falla tiene?», sino **«¿qué quiero que siga siendo cierto?»**. La seguridad informática es el trabajo de conseguir que ciertas propiedades se mantengan aunque alguien intente romperlas a propósito. Esa última parte es lo que la distingue de la fiabilidad ordinaria: un disco falla por azar, pero un atacante elige dónde y cuándo.

> **Imagínalo así.** Piensa en la bodega de una tienda de barrio. Quieres tres cosas. Que **solo entre quien tiene la llave**: nadie ajeno ve ni se lleva lo que hay. Que **el cuaderno de inventario diga la verdad**: si salen cinco cajas, alguien lo anota, y nadie cambia las cifras a escondidas. Y que **la puerta abra por la mañana**: de nada sirve una bodega perfectamente cerrada si el dueño tampoco puede entrar a surtir los estantes. Las tres cosas se pueden romper de maneras distintas y, lo más incómodo, a veces tirar de una afloja las otras: una cerradura demasiado estricta deja al dueño fuera.

Esas tres propiedades forman la **tríada CIA** (*CIA triad*, por *confidentiality, integrity, availability*; no tiene que ver con la agencia). El estándar FIPS 199 del NIST las toma como los tres objetivos de seguridad de cualquier sistema de información.

- **Confidencialidad** (*confidentiality*): la información solo la ve quien está autorizado a verla. En la tienda: Renata Ortiz, clienta de Quito, no debe poder leer el pedido de Martina García, clienta de Lima, y los datos de las cuentas no son para el público.
- **Integridad** (*integrity*): la información y el sistema solo cambian por quien y como corresponde. En la tienda: la dirección de envío la cambia su dueña, no cualquier página que ella visite, y una reseña de producto no puede modificar la página que la muestra.
- **Disponibilidad** (*availability*): el sistema funciona cuando se le necesita. En la tienda: abierta en plena campaña, y también después de que un atacante cifre su base de datos pidiendo rescate.

Dos propiedades más aparecen en cuanto se baja a los detalles, y conviene tenerlas en el vocabulario desde ahora:

- **Autenticidad** (*authenticity*): cada participante es quien dice ser, y cada mensaje viene de quien dice que viene. Es la propiedad que rompe una sesión falsificada: si la tienda no distingue a la administradora de alguien que *dice* serlo, todo lo demás cae.
- **No repudio** (*non-repudiation*): quien hizo algo no puede negarlo después. Exige pruebas que el propio actor no pueda alterar: un registro que el atacante pueda editar no prueba nada.

*Diagrama: **Las tres propiedades de la tríada y sus dos primas.** Arriba, tres tarjetas azules: confidencialidad (¿solo lo ve quien debe?), integridad (¿es lo que debe ser?) y disponibilidad (¿está cuando se necesita?), cada una con un ejemplo de la tienda y las fallas que la rompen (F1, F5 y F6; F2 y F3; el cifrado de la base y la inundación). Abajo, autenticidad (la rompe F8) y no repudio (lo rompe un registro editable). Las ocho fallas F1 a F8 se presentan al final del capítulo.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/01-que-es-la-seguridad.html#01-diagrama-1))

Las propiedades chocan entre sí, y de ahí salen casi todas las decisiones difíciles. Cifrar todo protege la confidencialidad y complica la disponibilidad (si pierdes la llave, perdiste los datos). Bloquear una cuenta tras cinco intentos fallidos frena a quien adivina claves, y a la vez da a un atacante una forma de dejar fuera a un cliente (por eso la tienda bloquea por pareja de IP y usuario, y no solo por cuenta): la defensa se vuelve un arma contra la disponibilidad. Por eso se habla de **gestionar** la seguridad y no de «lograrla»: cada control paga algo en otra propiedad.

Para lograr estas propiedades se necesitan tres mecanismos: saber **quién** accede (autenticación, *authentication*), **qué** puede hacer (autorización, *authorization*) y **qué hizo** (registro, *accounting*). Casi toda falla del curso es una de las tres mal hecha.

## Vulnerabilidad, amenaza, explotación y riesgo: cuatro palabras que no son sinónimos

En las noticias se usan como si fueran la misma cosa. En un informe de auditoría significan cosas distintas, y confundirlas lleva a decisiones equivocadas (gastar en arreglar lo que nadie puede alcanzar, o ignorar lo que cualquiera alcanza).

> **Imagínalo así.** Una casa tiene una ventana cuyo pestillo está roto. Esa es la **vulnerabilidad**: un defecto, que existe aunque nadie lo sepa. Que haya alguien en el barrio con ganas y tiempo de entrar es la **amenaza**. Que esa persona meta un cuchillo por la rendija y levante el pestillo es la **explotación**. Y que se lleve la computadora es el **impacto**. Si la casa está en un edificio con portero, la probabilidad de que alguien llegue hasta esa ventana es baja; si es una planta baja sobre la calle, es alta. Esa combinación (qué tan probable por cuánto duele) es el **riesgo**.

- **Vulnerabilidad** (*vulnerability*): un defecto en el diseño, la implementación o la configuración que permite romper una propiedad de seguridad. Es una propiedad *del sistema*.
- **Amenaza** (*threat*): un actor o evento con capacidad e intención de aprovechar una vulnerabilidad. Es una propiedad *del entorno*.
- **Explotación** (*exploitation*) y **exploit**: el acto de aprovechar la vulnerabilidad, y el programa o la entrada que lo hace. Un **día cero** (*zero-day*) es una vulnerabilidad para la que todavía no hay corrección disponible: el fabricante tuvo «cero días» para repararla.
- **Impacto** (*impact*): el daño si la explotación tiene éxito, medido en las propiedades de la tríada y, al final, en dinero, confianza y obligaciones legales.
- **Control** o **contramedida** (*countermeasure*): lo que se hace para reducir la probabilidad o el impacto.

**Definición 1.1** (riesgo). El **riesgo** (*risk*) de una vulnerabilidad en un sistema concreto es la combinación de **cuán probable** es que alguien la explote y **cuánto daña** si lo hace. En su forma cuantitativa más simple, la **expectativa de pérdida anual** (*annualized loss expectancy*) es

$$
R = P \times I ,
$$

con $P$ la frecuencia esperada de explotaciones exitosas por año y $I$ la pérdida de cada una.

Con números inventados: si $P = 0{,}5$ al año (una vez cada dos años) y filtrar las cuentas cuesta 40.000 USD, $R = 0{,}5 \times 40.000 = 20.000$ USD al año, y arreglar la falla cuesta una tarde. Los números exactos casi nunca se conocen; lo valioso es el **orden de magnitud** y preguntar siempre «¿qué tan probable?» y «¿cuánto duele?».

El riesgo, una vez medido, se **trata** de cuatro maneras: **mitigarlo** (poner un control), **eliminarlo** (quitar la función o el dato que lo causa), **transferirlo** (un seguro, un proveedor que lo asume por contrato) o **aceptarlo** (decidirlo, por escrito, cuando cuesta más de lo que protege). Lo único que no es una opción es ignorarlo sin saberlo.

*Diagrama: **De la vulnerabilidad al riesgo.** Cinco recuadros en fila: vulnerabilidad (un defecto), amenaza (quién podría aprovecharlo), explotación (el acto concreto), impacto (el daño) y control (lo que cierra el defecto, con una flecha de vuelta a la vulnerabilidad). Debajo de cada uno, el ejemplo de la tienda con la falla F1: el buscador pega lo que escribe el cliente dentro de la consulta, un atacante en Internet con una tarde libre, una entrada hecha a mano, 12 hashes (huellas de las contraseñas) filtrados y una consulta parametrizada. Una llave bajo los cuatro primeros marca el riesgo: probabilidad por impacto.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/01-que-es-la-seguridad.html#01-diagrama-2))

Una vulnerabilidad sin amenaza o sin activo que perder pesa poco, y una amenaza sin vulnerabilidad que explotar no pasa de ruido. El auditor trabaja en la intersección.

## Historia en cinco ataques: el gusano de Morris (1988), Code Red, Stuxnet, Heartbleed y WannaCry

Casi todos los ataques famosos son una de unas pocas clases de error, y verlos en fila ayuda a reconocer el patrón.

*Diagrama: **Cinco ataques en una línea de tiempo (sin escala).** De izquierda a derecha: el gusano de Morris (2 de noviembre de 1988), Code Red (julio de 2001), Stuxnet (descubierto en junio de 2010), Heartbleed (abril de 2014) y WannaCry (12 de mayo de 2017). Cada tarjeta dice qué falla explotó, qué efecto tuvo y qué propiedad de la tríada rompió. Cuatro de los cinco son errores de memoria; los cinco tenían corrección o defensa conocida o posible.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/01-que-es-la-seguridad.html#01-diagrama-3))

**El gusano de Morris, 2 de noviembre de 1988.** Robert Tappan Morris, estudiante de Cornell, soltó un programa que se copiaba solo por la red. Usaba un **desbordamiento de búfer** (*buffer overflow*, escribir más datos de los que caben en un espacio de memoria) en `fingerd`, un modo de depuración de `sendmail` y claves adivinadas con un diccionario. Se copiaba incluso en equipos ya infectados y los saturó: unos 6.000 de unos 60.000, cifra aproximada. De ahí nació el CERT/CC. Lección: **un error de memoria tumbó una red entera**.

**Code Red, julio de 2001.** Un gusano contra IIS (el servidor web de Microsoft) que aprovechaba un desbordamiento de búfer. Microsoft había publicado la corrección (MS01-033) un mes antes; aun así infectó más de 359.000 servidores en menos de 14 horas, según CAIDA. Lección: **un parche sin instalar no protege**.

**Stuxnet, descubierto en junio de 2010.** Un gusano para sabotear controladores industriales (PLC, *programmable logic controller*, el computador que maneja una máquina de planta) de Siemens. Combinaba cuatro días cero de Windows, se propagaba por memorias USB y alteraba las centrifugadoras mientras mostraba valores normales. Lección: **aislar una red de Internet no la protege**.

**Heartbleed, abril de 2014.** La biblioteca de cifrado OpenSSL implementaba un mensaje de «latido» del protocolo TLS (*Transport Layer Security*, el cifrado de las conexiones web) que dejaba al cliente decir cuántos bytes quería de vuelta, y no comprobaba ese número. El servidor respondía con hasta 64 KB de su propia memoria por petición: claves privadas, contraseñas, sesiones. Afectaba a las versiones 1.0.1 a 1.0.1f; lo descubrió Neel Mehta, de Google, y es el CVE-2014-0160. Lección: **una sola comprobación omitida en una biblioteca compartida llega a media Internet**, y fue una *lectura* fuera de límites, no una escritura.

**WannaCry, 12 de mayo de 2017.** Un programa de secuestro de datos (*ransomware*) que cifraba archivos y pedía rescate, y que se propagaba solo con EternalBlue, un exploit contra SMBv1 (*Server Message Block*, el protocolo de Windows para compartir archivos, en su primera versión) (CVE-2017-0144) que formaba parte de unas herramientas publicadas en abril por el grupo Shadow Brokers y atribuidas a la agencia estadounidense NSA. Microsoft había corregido la falla el 14 de marzo (boletín MS17-010). Infectó más de 200.000 equipos en unos 150 países, entre ellos hospitales británicos, y se frenó en parte cuando un investigador registró un dominio que el programa consultaba (un *kill switch*). Lección: **parchear tarde es la vulnerabilidad más cara**.

| Ataque | Clase de error | Dónde lo verás en el curso |
|---|---|---|
| Morris | desbordamiento de búfer; claves débiles | capítulos 3, 4 y 8 |
| Code Red | desbordamiento de búfer | capítulos 3, 4 y 5 |
| Stuxnet | días cero, privilegios y confianza en una firma | capítulos 10 y 11 |
| Heartbleed | lectura fuera de los límites | capítulo 3 |
| WannaCry | error de memoria en el servicio SMBv1; parches tardíos | capítulos 3, 4, 9 y 12 |

Mira el patrón: hay mucho más repetición que genio. Los errores de memoria están en cuatro de cinco ataques separados por casi treinta años, y la lección de «aplica los parches» aparece en dos de ellos. Por eso este curso va por **clases de error**, no por ataques sueltos.

## El atacante y su economía

«El atacante» no es una persona: es una familia de motivos, recursos y paciencias, y la defensa correcta depende de cuál es la que te toca. La figura los ordena de menos a más recursos.

*Diagrama: **Cuatro tipos de atacante.** Cuatro tarjetas de izquierda a derecha, de menos a más recursos y paciencia, con el motivo, los recursos, la paciencia y un ejemplo de cada una. Curiosos y aprendices (curiosidad, herramientas ya hechas, poca paciencia; ejemplo, Morris en 1988). Criminales (dinero, kits y claves filtradas, paciencia media; ejemplo, el relleno de credenciales). Gente de adentro, o *insiders* (dinero, rencor o descuido, con el acceso que ya tienen). Estados (espionaje o sabotaje, con equipos y días cero; ejemplo, Stuxnet). Debajo, una flecha y la regla central: el atacante racional elige el camino más barato hacia lo que vale la pena.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/01-que-es-la-seguridad.html#01-diagrama-4))

- **Curiosos y aprendices** (*hobbyists*, *script kiddies*): prueban herramientas que otros escribieron. Encuentran la falla vistosa de un sitio sin mantenimiento.
- **Criminales** (*cybercriminals*): buscan dinero y lo organizan como un negocio: compran credenciales filtradas, alquilan kits y plataformas de *ransomware* como servicio (*ransomware-as-a-service*) y se reparten el trabajo. Prefieren lo masivo y lo repetible.
- **Gente de adentro** (*insiders*): empleados, proveedores o exempleados con acceso legítimo. Hay rencor y también descuido: mandar por error la lista de clientes a quien no es, para la tríada, un incidente igual. Ya tienen la llave.
- **Estados** (*nation-states*, *APT*, por *advanced persistent threat*, amenaza persistente avanzada): espionaje o sabotaje, con equipos permanentes, días cero propios y paciencia de años. Pocas organizaciones los tienen como adversario principal.

MITRE publica **ATT&CK**, un catálogo público de técnicas de grupos reales, con el que el capítulo 12 describirá el incidente de la tienda.

La pregunta que une todo es económica: el atacante racional compara el costo de llegar al botín con su valor, y defender es **subir el costo por encima del botín**. Él necesita *una* falla; tú debes cerrar *todas* las que importan.

## Las reglas del juego

Esta es la sección más importante del capítulo. Todo lo que aprenderás en el curso (cómo se rompe una consulta, cómo se falsifica una sesión, cómo se encadena una falla con otra) es, hecho sin permiso sobre un sistema ajeno, un **delito**. Quien entra a un sistema ajeno «solo para avisar» comete el mismo acto que quien entra a robar.

**El principio.** Solo se ataca lo que es tuyo o lo que alguien con facultades te autorizó por escrito a atacar, dentro de los límites que esa autorización fija. Nada más.

**La autorización escrita.** Un trabajo profesional de auditoría o de pruebas de penetración (*penetration testing*) empieza con un documento que dice, como mínimo:

1. **Quién autoriza**, con facultades reales sobre los sistemas (no basta un compañero de área).
2. **El alcance** (*scope*): qué sistemas, qué direcciones y dominios, qué fechas y horarios. Lo que no está en la lista está fuera, aunque parezca del mismo cliente. Si en medio de la prueba encuentras un servidor que no figura, **no lo tocas**: avisas.
3. **Las reglas de enfrentamiento** (*rules of engagement*): qué técnicas se permiten y cuáles no (por ejemplo, si se permite la ingeniería social o saturar un servicio), cómo se maneja la información que aparezca y a quién llamar si algo se rompe.
4. **Cuándo se detiene todo**: un contacto de emergencia y un criterio claro para parar.

**El laboratorio propio.** Este curso aplica una regla simple: **solo se ataca** la tienda del curso (en tu computador), las aplicaciones vulnerables a propósito que corren en tu máquina (OWASP Juice Shop y DVWA, *Damn Vulnerable Web Application*) y los retos públicos hechos para practicar (picoCTF, OverTheWire, PortSwigger Web Security Academy, pwn.college, ROP Emporium), con las reglas de cada uno. **Nunca** sistemas de terceros ni escaneos de redes ajenas. Cada exploit viene con la defensa que lo cierra.

**Las leyes.** Casi todos los países penalizan el acceso no autorizado a sistemas informáticos. Ejemplos para saber dónde buscar, no como asesoría legal: la *Computer Fraud and Abuse Act* de Estados Unidos (1986), el Convenio de Budapest (2001), la Ley 1273 de 2009 de Colombia, la Ley 26.388 de Argentina, la Ley 21.459 de Chile y el artículo 234 del COIP de Ecuador. Lee la norma vigente de tu país.

**La divulgación responsable.** Si encuentras una falla en el sistema de otro sin buscarla, **deja de probar, no copies datos y avisa** por el canal que indique el dueño (muchos publican `/.well-known/security.txt`, [RFC 9116](https://www.rfc-editor.org/rfc/rfc9116)). La práctica habitual es la **divulgación coordinada** (*coordinated vulnerability disclosure*): se da al fabricante un plazo para corregir antes de publicar.

La ética a fondo (qué se debe hacer aunque la ley no lo prohíba, y qué responsabilidad tiene quien sabe) se estudia en [Ética y sociedad de la computación](https://aaramirez.github.io/etica-de-la-computacion/temario.html).

> **En la práctica.** Un contrato real de auditoría trae, antes de la primera prueba, una hoja con el alcance (direcciones y fechas) y las reglas de enfrentamiento firmadas por quien tiene facultades. Si no la tienes en la mano, no empieces: pídela, y guárdala hasta que termine el trabajo.

## CVE, CWE y CVSS: cómo se nombra y se puntúa una vulnerabilidad

Para que dos equipos hablen de la misma falla, y para que un escáner, un proveedor y un auditor se entiendan, hay tres sistemas de nombres que se complementan.

- **CVE** (*Common Vulnerabilities and Exposures*, vulnerabilidades y exposiciones comunes): un identificador único para **una falla concreta en un producto concreto**, con el formato `CVE-año-número`, por ejemplo `CVE-2014-0160` para Heartbleed. El programa nació en 1999 y lo coordina MITRE, y lo asignan cientos de organizaciones autorizadas (las CNA, *CVE Numbering Authorities*).
- **CWE** (*Common Weakness Enumeration*, enumeración de debilidades comunes): un catálogo de **clases de error**, sin importar el producto. Heartbleed es el caso concreto (CVE) de la debilidad `CWE-125`, lectura fuera de los límites (*out-of-bounds read*, así lo registra el NVD). Otras que verás: `CWE-89` inyección SQL, `CWE-79` XSS (*cross-site scripting*, guion ajeno que corre en la página de otro), `CWE-352` CSRF (*cross-site request forgery*, una página ajena que hace pedir algo con tu sesión), `CWE-918` SSRF (*server-side request forgery*, hacer que el servidor pida una dirección que tú eliges) y `CWE-22` recorrido de rutas. MITRE publica cada año la lista de las 25 más peligrosas.
- **CVSS** (*Common Vulnerability Scoring System*, sistema de puntaje de vulnerabilidades): una escala de 0,0 a 10,0 para **la gravedad** de la falla. Lo define FIRST (el foro de equipos de respuesta a incidentes) y la Base Nacional de Vulnerabilidades (*National Vulnerability Database*, NVD) del NIST publica el puntaje de cada CVE.

*Diagrama: **Una vulnerabilidad, tres nombres (el ejemplo es Heartbleed).** Arriba, una fila de tres recuadros: CWE-125 (la clase de error, lectura fuera de los límites), CVE-2014-0160 (el caso concreto, el latido de OpenSSL) y CVSS 3.1 con 7,5, severidad Alta. Debajo, el vector de ocho métricas en tarjetas, agrupadas en explotabilidad (AV:N, AC:L, PR:N, UI:N), alcance (S:U) e impacto (C:H, I:N, A:N), cada una con su significado en palabras. Abajo, quién publica qué: MITRE mantiene CWE y CVE, el NVD publica el puntaje y FIRST define CVSS.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/01-que-es-la-seguridad.html#01-diagrama-5))

**Cómo se calcula.** El **puntaje base** (*base score*) de CVSS 3.1 sale de ocho métricas que describen la falla en abstracto, sin tu entorno. Cuatro miden qué tan fácil es explotarla: el **vector de ataque** (AV, *attack vector*: desde la red, la red adyacente, local o físico), la **complejidad** (AC: baja o alta), los **privilegios requeridos** (PR: ninguno, bajos o altos) y la **interacción del usuario** (UI: ninguna o requerida). Una dice si el daño **sale** del componente vulnerable (S, *scope*, alcance: sin cambio o cambiado). Y tres miden el impacto en **confidencialidad, integridad y disponibilidad** (C, I, A: ninguno, bajo o alto). Cada valor tiene un peso numérico fijo (por ejemplo, ataque por la red = 0,85, complejidad baja = 0,77, impacto alto = 0,56) y la fórmula combina las dos mitades:

$$
\text{ISS} = 1 - (1-C)(1-I)(1-A) \qquad \text{Explotabilidad} = 8{,}22 \times AV \times AC \times PR \times UI
$$

$$
\text{Impacto} = \begin{cases} 6{,}42 \times \text{ISS} & \text{si el alcance no cambia} \\ 7{,}52\,(\text{ISS} - 0{,}029) - 3{,}25\,(\text{ISS} - 0{,}02)^{15} & \text{si el alcance cambia} \end{cases}
$$

El puntaje base es la suma de las dos mitades, con un tope de 10 (multiplicada por 1,08 si el alcance cambia) y redondeada **hacia arriba** a un decimal con la función `Roundup` que define la especificación. Para Heartbleed: solo la confidencialidad es alta, así que $\text{ISS} = 1 - (1-0{,}56) = 0{,}56$ y el impacto es $6{,}42 \times 0{,}56 \approx 3{,}6$; la explotabilidad es $8{,}22 \times 0{,}85 \times 0{,}77 \times 0{,}85 \times 0{,}85 \approx 3{,}9$. La suma, 7,48, se redondea a **7,5**.

Los rangos de severidad son los de FIRST: **Ninguna** 0,0; **Baja** 0,1 a 3,9; **Media** 4,0 a 6,9; **Alta** 7,0 a 8,9; **Crítica** 9,0 a 10,0.

| Caso | Vector CVSS 3.1 | Puntaje | Por qué |
|---|---|---|---|
| Heartbleed, CVE-2014-0160 | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N` | 7,5 Alta | solo se pierde confidencialidad |
| Log4Shell, CVE-2021-44228 | `AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H` | 10,0 Crítica | impacto máximo y el alcance cambia |
| EternalBlue, CVE-2017-0144 | `AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H` | 8,8 Alta | impacto máximo; pide un usuario de bajos privilegios |

Log4Shell, de diciembre de 2021, es una falla en la biblioteca de registros Log4j de Apache que permitía ejecutar código en el servidor con solo lograr que el sistema registrara una cadena; casi cualquier aplicación Java la tenía dentro. Dos detalles enseñan a leer los puntajes. EternalBlue tiene `PR:L` (el NVD supone una sesión anónima o de bajo privilegio contra SMBv1) y `AC:L` (el exploit es fiable contra un equipo sin parche), y aun así vale 8,8, «Alta» y no «Crítica»: WannaCry fue una crisis mundial con una falla que ni siquiera llegó a 9,0. El puntaje no es el riesgo. Y un puntaje es un **juicio documentado**: por eso se lee el vector, no solo el número.

> **Laboratorio interactivo: Calculadora de CVSS: mueve el vector de ataque, la complejidad y el impacto y mira cómo cambia la severidad de tres fallas reales**
>
> Parte de Heartbleed (7,5, Alta). Cambia la complejidad de baja a alta y baja a 5,9. Cambia el alcance a «Cambia» y mira cómo sube. Carga Log4Shell (10,0) y EternalBlue (8,8) y compara los vectores, y recorre las ocho fallas de la tienda: F8 (9,1) es más grave que F1 (7,5). Pon C, I y A en «Ninguna» y el puntaje cae a 0,0.
>
> La calculadora usa las fórmulas de la especificación CVSS 3.1 de FIRST, con su redondeo hacia arriba a un decimal. Con los casos de partida da 7,5 (Heartbleed), 10,0 (Log4Shell) y 8,8 (EternalBlue, con el vector del NVD). CVSS 4.0 (noviembre de 2023) no usa esta fórmula: calcula con macrovectores y tablas de consulta. Los ocho puntajes de la tienda salen del mismo cálculo.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/01-que-es-la-seguridad.html#01-lab-1

**Lo que CVSS no dice.** Mide la gravedad *en abstracto*, no el riesgo para ti: una falla de 9,8 en un servicio que no usas vale cero. Por eso se acompaña de otras señales: el catálogo KEV (*Known Exploited Vulnerabilities*, vulnerabilidades explotadas activamente) de la agencia CISA y **EPSS** (*Exploit Prediction Scoring System*), de FIRST, que estima la probabilidad de explotación en 30 días. **CVSS 4.0** salió en noviembre de 2023 y calcula la gravedad con «macrovectores» y tablas de consulta en lugar de una fórmula; aquí se usa la 3.1, que es la que publican casi todos los registros.

## La tienda del curso: qué tiene, dónde corre y cómo levantarla

Tienda Ejemplo encargó la auditoría, y para que puedas atacarla sin tocar nada real, el curso trabaja sobre una **copia de laboratorio** de su tienda, con fallas a propósito. Se llama siempre **la tienda del curso**. Es un solo archivo de Python, `tienda_lab.py`, que usa **solo la biblioteca estándar** (Python 3.9 o más nuevo), guarda todo en una base SQLite (una base de datos en un solo archivo, aquí en memoria) y escucha **únicamente en `127.0.0.1`**: nadie más en tu red puede alcanzarla. No la publiques ni la expongas.

*Diagrama: **La tienda del curso.** A la izquierda, el navegador del cliente (o `curl`). En el centro, `tienda_lab.py` en `127.0.0.1:8080`, con sus rutas: inicio, `/buscar` (F1), `/producto/<sku>` (F2), `/login` (F8), `/cuenta/direccion` (F3), `/importar-imagen` (F4), `/descargas` (F5), `/api/pedidos/<id>` (F6), el panel de administración y las contraseñas de la tabla de usuarios (F7). A la derecha, la base SQLite en memoria, el servicio interno de metadatos en `127.0.0.1:8081` (que imita al de una nube) y el archivo `registro-tienda.log`.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/01-que-es-la-seguridad.html#01-diagrama-6))

**Qué tiene.** Diez productos de Tienda Ejemplo (una lámpara, relojes de pared, una cafetera, una olla, un parlante, una agenda, una mochila, unos bloques), doce cuentas (`admin`, `soporte`, Renata Ortiz, de Quito, Martina García, de Lima, y ocho clientes más) y tres pedidos: el 59521 y el 60234 de Renata y el 59530 de Martina. Cada pedido guarda solo **los últimos cuatro dígitos de la tarjeta**: el número completo vive en la Pasarela Ejemplo, un servicio de pagos aparte. Las tablas son `productos`, `usuarios`, `pedidos` y `resenas`.

**Dos modos.**

- `python tienda_lab.py` levanta el **modo vulnerable** en `http://127.0.0.1:8080`, con las ocho fallas abiertas.
- `python tienda_lab.py --segura` levanta las **mismas páginas con todas las fallas cerradas**. Compararlos es la mejor manera de ver qué hace cada defensa.

En los dos modos arranca además el **servicio interno de metadatos** en `127.0.0.1:8081`, que imita al que una nube pone a disposición de sus servidores (en AWS, por ejemplo, vive en `169.254.169.254`). Es privado por diseño: solo la tienda debería hablar con él.

**El registro.** Cada petición queda en `registro-tienda.log`, una línea por petición, con la fecha en formato ISO 8601 y la zona de Quito, la IP, el método, la ruta tal como llegó, el código de respuesta y el usuario de la sesión (o `-`):

```
2026-12-12T02:24:41-05:00 192.0.2.66 GET /buscar?q=%27%20UNION... 200 usuario=-
```

En el capítulo 12 hará de pista en un incidente. No guarda las contraseñas: el cuerpo de un `POST` no se anota.

**Las ocho fallas.** La tienda tiene ocho fallas a propósito, de ocho clases distintas. Aquí solo se nombran: cada una se explota, se mide y se cierra en su capítulo.

| Falla | Dónde | Clase de error (CWE) | Capítulo | CVSS 3.1 |
|---|---|---|---|---|
| F1 | `/buscar?q=` | inyección SQL (CWE-89) | 7 | 7,5 Alta |
| F2 | `/producto/<sku>` | XSS almacenado (CWE-79) | 7 | 5,4 Media |
| F3 | `/cuenta/direccion` | CSRF (CWE-352) | 7 | 4,3 Media |
| F4 | `/importar-imagen` | SSRF (CWE-918) | 7 | 7,7 Alta |
| F5 | `/descargas?archivo=` | recorrido de rutas (CWE-22), sobre un sistema de archivos simulado | 7 | 7,5 Alta |
| F6 | `/api/pedidos/<id>` | autorización rota por objeto, BOLA (*broken object level authorization*: pedir el objeto de otro) (CWE-639) | 13 y 14 | 6,5 Media |
| F7 | tabla `usuarios` | contraseñas con un hash rápido y sin sal (CWE-916) | 8 | 5,9 Media |
| F8 | `/login` y la cookie (la ficha de sesión que el navegador guarda y devuelve) | sin límite de intentos (CWE-307) y sesión predecible (CWE-330) | 8 | 9,1 Crítica |

Los puntajes salen de la calculadora de la sección anterior. Fíjate en el orden: **la falla más grave de la tienda, F8, no es la más famosa**. Es la que menos suena y la que más abre. El capítulo 14 vuelve sobre esa sorpresa.

Todo el curso usa a las mismas personas: el **atacante**, el **auditor** (tú), el **equipo de la tienda** y el **operador de guardia**. Todo lo que hagas es sobre esta tienda, en tu computador.

Antes de levantarla, recórrela aquí mismo: una réplica en la página, con un panel que muestra lo que ve el servidor.

> **Laboratorio interactivo: Recorre la tienda del curso con el panel de seguridad abierto: cada petición, cada cookie y cada consulta a la base, a la vista**
>
> Pulsa «Abrir el inicio»: una petición, una consulta y una línea en el registro. Busca «reloj» y mira cómo la tienda arma el SQL. Entra como renata.ortiz y mira la cookie y el código 303. Pide «Mi pedido 59521» y fíjate en «**** 4242». Luego cambia el modo a «segura» y repite todo: cambian las cabeceras, las banderas de la cookie y la forma de la consulta. Nada de lo que escribes se ejecuta.
>
> Es una réplica en la página de `tienda_lab.py`: mismas rutas, mismas consultas y mismas respuestas, pero no hace ninguna petición de red y nada de lo que escribes se ejecuta: el texto se dibuja como texto. La tienda real corre en tu computador (práctica de esta sección) y escribe estas mismas líneas en `registro-tienda.log`.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/01-que-es-la-seguridad.html#01-lab-2

Ahora hazlo de verdad, con la tienda real.

### Práctica (en la terminal): Descarga tienda_lab.py, levántala y recórrela mirando el registro

Vas a correr, en tu propio computador, el servidor de la tienda del curso y a mirar qué queda anotado de cada clic. Necesitas Python 3.9 o más nuevo y dos terminales. Primero crea la carpeta de práctica `seguridad` con un entorno virtual y descarga el archivo (en Windows, si PowerShell no deja activar el script, ejecuta antes `Set-ExecutionPolicy -Scope Process RemoteSigned`). `curl.exe` es el `curl` de Windows 10 y 11.

```
# Windows (PowerShell)
New-Item -ItemType Directory -Force $HOME\seguridad | Out-Null
Set-Location $HOME\seguridad
python -m venv .venv
.venv\Scripts\Activate.ps1
curl.exe -O https://aaramirez.github.io/seguridad-informatica/codigo/tienda_lab.py

# macOS y Linux
mkdir -p ~/seguridad
cd ~/seguridad
python3 -m venv .venv
source .venv/bin/activate
curl -O https://aaramirez.github.io/seguridad-informatica/codigo/tienda_lab.py
```

Levanta la tienda (déjala corriendo en esta terminal; se detiene con Ctrl+C):

```
python tienda_lab.py
```

1. Abre `http://127.0.0.1:8080` en el navegador. Busca «reloj», abre un producto y entra con el usuario `renata.ortiz` y la clave `clave-de-ejemplo`. Mira «Tu cuenta».
2. Abre una segunda terminal en la misma carpeta y sigue el registro en vivo, mientras haces más clics:

```
# Windows (PowerShell)
Get-Content registro-tienda.log -Wait

# macOS y Linux
tail -f registro-tienda.log
```

3. Desde esa terminal (o una tercera), mira las cabeceras de la respuesta y la cookie que entrega el inicio de sesión:

```
# Windows (PowerShell)
curl.exe -i http://127.0.0.1:8080/
curl.exe -i -d "usuario=renata.ortiz&clave=clave-de-ejemplo" http://127.0.0.1:8080/login

# macOS y Linux
curl -i http://127.0.0.1:8080/
curl -i -d "usuario=renata.ortiz&clave=clave-de-ejemplo" http://127.0.0.1:8080/login
```

4. Detén la tienda con Ctrl+C y vuelve a levantarla en modo seguro (tarda unos segundos al arrancar porque calcula doce hashes lentos y uno más de señuelo). Repite el paso 3.

```
python tienda_lab.py --segura
```

**Qué observar:** que todo corre en tu máquina (el mensaje de arranque dice `127.0.0.1`, y el servicio de metadatos escucha en el 8081); que cada clic deja una línea en el registro; que la cookie de sesión llega en la cabecera `Set-Cookie`; y que el modo seguro tarda unos segundos más en arrancar.

La tienda del curso no es la única aplicación hecha para ser atacada. **OWASP Juice Shop** es una tienda de zumos en Node.js con más de cien retos de seguridad, de dificultad creciente, y un tablero que lleva la cuenta de los que resuelves. Corre en tu máquina y no hace falta Docker. La usarás en capítulos posteriores como segundo laboratorio, sobre otra tecnología y otros errores.

### Práctica (en la terminal): Levanta OWASP Juice Shop sin Docker y abre su tablero de retos

Vas a descargar la distribución empaquetada de Juice Shop, que trae todo menos Node.js. Necesitas Node.js de 64 bits, en una de las versiones que Juice Shop soporta (en esta versión, 22, 24 o 26; el README del proyecto tiene la tabla). Mira la tuya con `node --version` y baja de [la página de versiones](https://github.com/juice-shop/juice-shop/releases/latest) el archivo cuyo nombre lleva ese mismo número: por ejemplo `juice-shop-20.5.0_node24_win32_x64.zip` (Windows), `juice-shop-20.5.0_node24_linux_x64.tgz` (Linux) o `juice-shop-20.5.0_node24_darwin_arm64.zip` (Mac con Apple Silicon). Si tu sistema no tiene uno empaquetado, el README explica cómo correrlo desde el código fuente con `npm install` y `npm start`. Ponlo en la carpeta `seguridad`.

```
# Windows (PowerShell)
node --version
Expand-Archive juice-shop-20.5.0_node24_win32_x64.zip -DestinationPath .
Set-Location juice-shop_20.5.0
npm start

# macOS
node --version
unzip juice-shop-20.5.0_node24_darwin_arm64.zip
cd juice-shop_20.5.0
npm start

# Linux
node --version
tar -xzf juice-shop-20.5.0_node24_linux_x64.tgz
cd juice-shop_20.5.0
npm start
```

Tarda un minuto en arrancar y termina con el mensaje `Server listening on port 3000`. Abre `http://localhost:3000` y, después, el tablero de retos en `http://localhost:3000/#/score-board`. Detén con Ctrl+C.

**Qué observar:** que el tablero lista más de cien retos (118 en la versión 20.5.0) con su categoría y su dificultad en estrellas, y que **la propia aplicación lleva la cuenta** de lo que resuelves, arriba, en un porcentaje. Juice Shop esconde el tablero a propósito: encontrarlo es el primer reto. Fíjate en las categorías (inyección, autenticación rota, control de acceso, XSS): son las mismas clases de error de la tabla de las ocho fallas, en otro producto. Si ves avisos amarillos al arrancar sobre un servicio de modelos o una clave de Alchemy, son retos que necesitan configuración extra y no afectan al resto.

Quien ataca la tienda y quien la defiende miran el mismo `registro-tienda.log`, buscando cosas distintas.

## La idea clave

La **seguridad informática** no es un estado, es una gestión: conseguir que la **confidencialidad**, la **integridad** y la **disponibilidad** (con la autenticidad y el no repudio) sigan siendo ciertas frente a alguien que intenta romperlas. Una **vulnerabilidad** es un defecto del sistema, una **amenaza** es quien podría aprovecharlo, la **explotación** es el acto y el **riesgo** es cuán probable por cuánto duele; casi todos los ataques famosos (Morris, Code Red, Stuxnet, Heartbleed, WannaCry) son pocas clases de error repetidas. Cada falla se nombra con un **CVE** (el caso), un **CWE** (la clase) y un **CVSS** (la gravedad, con un vector que hay que leer), sabiendo que el puntaje no es el riesgo. Y la regla que gobierna todo el curso: **solo se ataca lo que es tuyo o lo que alguien con facultades te autorizó por escrito**, dentro del alcance acordado.

## Pruébate

### Pruébate

- **¿Qué propiedad rompe un atacante que cifra la base de datos de la tienda pidiendo rescate, y cuál si copia la lista de clientes?**
  Respuesta: Cifrar la base rompe la **disponibilidad** (los datos siguen ahí, pero nadie puede usarlos); copiar la lista rompe la **confidencialidad**.
- **Bloquear una cuenta 15 minutos tras cinco intentos fallidos protege contra quien adivina claves. ¿Qué propiedad pone en riesgo y cómo?**
  Respuesta: La **disponibilidad**: con un bloqueo solo por cuenta, un atacante puede equivocarse a propósito con la cuenta de una clienta para dejarla fuera. La tienda en modo seguro bloquea por pareja (IP, usuario): quien falla cinco veces desde su IP no deja fuera a la clienta que entra desde otra, a costa de que un atacante con muchas IP no se frene. Un control paga algo en otra propiedad.
- **Un servidor tiene una falla conocida y ninguna conexión desde fuera lo alcanza. ¿Hay vulnerabilidad, amenaza, riesgo?**
  Respuesta: Hay **vulnerabilidad**; la amenaza y el riesgo dependen de si alguien puede llegar a explotarla. Si nadie puede alcanzarla, el riesgo es bajo, pero no cero (la red puede cambiar).
- **Con $P = 0{,}2$ explotaciones al año y una pérdida de 30.000 USD por explotación, ¿cuánto vale $R$?**
  Respuesta: $R = 0{,}2 \times 30.000 = 6.000$ USD al año.
- **¿Qué diferencia hay entre CVE, CWE y CVSS?**
  Respuesta: El **CVE** nombra una falla concreta en un producto; el **CWE** nombra la clase de error; el **CVSS** puntúa su gravedad de 0,0 a 10,0.
- **Una falla tiene vector `AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:N`. ¿Cuánto vale el puntaje base y por qué?**
  Respuesta: **0,0**: sin impacto en confidencialidad, integridad ni disponibilidad no hay nada que perder, por muy fácil que sea explotarla.

## Para investigar

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es el «hexágono parkeriano» y qué tres propiedades agrega a la tríada CIA?
   Pista: busca «Parkerian hexad possession authenticity utility».
2. ¿Cómo se calcula la función `Roundup` de CVSS 3.1 y por qué la especificación no usa un simple `ceil`?
   Pista: busca «CVSS 3.1 specification Roundup floating point».
3. ¿Cómo se pide un CVE para una falla que descubriste y quién decide si se asigna?
   Pista: busca «CVE Numbering Authority request a CVE ID».
4. ¿Cómo entra una falla al catálogo KEV de CISA y qué obliga a hacer a las agencias federales de Estados Unidos?
   Pista: busca «CISA KEV catalog BOD 22-01».
5. ¿Qué cambia en CVSS 4.0 respecto de 3.1 y qué son las métricas «suplementarias»?
   Pista: busca «CVSS v4.0 specification supplemental metrics».

## Para saber más

### Para saber más

- [Spafford: «The Internet Worm Program: An Analysis» (1988)](https://spaf.cerias.purdue.edu/tech-reps/823.pdf) · el análisis técnico del gusano de Morris, en inglés
- [CAIDA: Code-Red, un estudio de caso](https://www.caida.org/catalog/papers/2002_codered/) · cómo se propagó el gusano, medido, en inglés
- [Heartbleed.com](https://heartbleed.com/) · la explicación pública del equipo que lo descubrió, en inglés
- [Microsoft: boletín MS17-010](https://learn.microsoft.com/en-us/security-updates/securitybulletins/2017/ms17-010) · la corrección que habría detenido a WannaCry, en inglés
- [FIRST: especificación de CVSS 3.1](https://www.first.org/cvss/v3-1/specification-document) · la fórmula completa y sus tablas, en inglés
- [FIRST: calculadora de CVSS 3.1](https://www.first.org/cvss/calculator/3-1) · para comprobar tus vectores contra la oficial, en inglés
- [Anderson: página de economía y seguridad](https://www.cl.cam.ac.uk/~rja14/econsec.html) · por qué la seguridad es también un problema de incentivos, en inglés
- [OWASP Juice Shop](https://owasp.org/www-project-juice-shop/) · la aplicación vulnerable de la segunda práctica y su guía de retos, en inglés
