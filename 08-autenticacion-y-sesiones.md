---
titulo: "Atacar la autenticación y las sesiones"
curso: "Seguridad informática"
posicion: "Capítulo 08 de 14"
url: https://aaramirez.github.io/seguridad-informatica/08-autenticacion-y-sesiones.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Atacar la autenticación y las sesiones

*El capítulo anterior filtró doce hashes de contraseñas con una inyección SQL. Este empieza donde ese terminó: qué hace un atacante con esos hashes, por qué una base de datos filtrada en otro sitio sirve para entrar aquí, y por qué la falla más grave de la tienda del curso (F8, con un CVSS de 9,1) no es la inyección SQL sino el inicio de sesión mismo. Rompes contraseñas de verdad en tu navegador, falsificas una sesión con una calculadora, representas un phishing en tiempo real y ves por qué una llave de acceso lo resiste.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/seguridad-informatica/08-autenticacion-y-sesiones.html.

El material de Computación está en proceso de curado: puede tener errores.

## Cómo se roban credenciales: *phishing*, filtraciones y relleno de credenciales

**Autenticar** (*authenticate*) es responder a una pregunta muy concreta: ¿esta persona es quien dice ser? Es distinta de **autorizar** (*authorize*), que pregunta qué puede hacer una vez dentro (el capítulo 13 trata esa frontera con la F6 de la tienda). Este capítulo es sobre la primera pregunta, y sobre su objeto favorito: la cuenta de otra persona.

> **Imagínalo así.** Piensa en la llave de tu casa. Puede perderse (alguien la encuentra en la calle: una filtración), puede copiarse sin que lo notes (alguien te la pide prestada con una excusa: *phishing*), o alguien puede probar la misma llave en cien puertas distintas porque la gente repite cerradura (relleno de credenciales). Ninguna de las tres rompe la cerradura: rompen la costumbre de usar la misma llave en todas partes.

Hay tres caminos para llegar al formulario `POST /login` de la tienda con una credencial ajena, y conviene distinguirlos porque cada uno pide una defensa distinta.

El **phishing** (suplantación por correo o mensaje) engaña a la persona para que escriba su clave en un sitio falso. El **robo de datos** o **filtración** (*data breach*) expone contraseñas que otra empresa guardó mal; esas bases circulan y alimentan el **relleno de credenciales** (*credential stuffing*): probar pares de usuario y clave robados **en otro sitio** contra el que interesa, apostando a que la persona reutilizó la misma clave. Es distinto de la **fuerza bruta**, que prueba muchas claves contra **un** usuario. El relleno es más eficaz porque no adivina nada: usa pares que ya fueron correctos en algún lado alguna vez.

*Diagrama: **Tres caminos hacia un inicio de sesión válido.** Phishing, relleno de credenciales (con las cifras del incidente del capítulo 12: 1.240 intentos, dos cuentas entran) y ruptura sin conexión de hashes filtrados por F1. Los tres terminan en el mismo `POST /login`, que no puede distinguir a quien lo envía.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/08-autenticacion-y-sesiones.html#08-diagrama-1))

El incidente que reconstruye el capítulo 12 empieza así: entre las 02:14:30 y las 02:19:58, el atacante prueba 1.240 pares usuario-clave contra `/login`; 1.238 fallan con 401 y dos entran (`cliente.3001` y `cliente.3003`, cuyas claves, `123456` y `qwerty`, están entre las más repetidas del mundo). El catálogo ATT&CK de MITRE (*Adversarial Tactics, Techniques, and Common Knowledge*) lo registra como la [técnica T1110.004](https://attack.mitre.org/techniques/T1110/004/) (*Credential Stuffing*), y la defensa de fondo no es técnica: es que nadie reutilice contraseñas, lo que lleva a los gestores de contraseñas y a la autenticación multifactor de las siguientes secciones.

*Diagrama: **El relleno de credenciales, paso a paso.** Participantes: el atacante con su lista de pares robados, la tienda con su `POST /login` y el registro con la detección. (1) El atacante prueba un par. (2) La tienda responde 401 casi siempre y 303 con una cookie cuando el par era válido. (3) Cada petición queda anotada con su código y su usuario. (4) La ráfaga de 401 desde una misma IP genera una alerta. El modo seguro corta antes con un 429 tras cinco fallos del mismo par (IP, usuario), pero no frena a una IP que prueba una clave en cada cuenta.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/08-autenticacion-y-sesiones.html#08-diagrama-6))

## Romper contraseñas: diccionario, reglas, tablas arcoíris y por qué la sal y el hash lento importan

F1 filtró los doce hashes de la tabla `usuarios` de la tienda. Son MD5 sin sal (F7): `hashlib.md5(clave.encode()).hexdigest()`, sin ningún valor aleatorio mezclado. Que sean «sin sal» importa tanto como que sean MD5, y conviene separar las dos cosas.

Una **tabla arcoíris** (*rainbow table*) es una estructura precalculada que invierte un hash sin sal mucho más rápido que probar candidato por candidato, a cambio de espacio en disco; la idea original es de Philippe Oechslin (2003), sobre un compromiso tiempo-memoria publicado antes por Martin Hellman (1980). Contra MD5 sin sal, con doce hashes a la vista, una tabla ya calculada para claves comunes los resuelve en el acto. La **sal** (*salt*), un valor al azar por usuario que se guarda junto al hash, no hace el hash más lento: hace que **cada hash haya que atacarlo por separado** y vuelve inútiles las tablas precalculadas, porque la tabla tendría que cubrir cada sal posible. Eso es lo primero que arregla `tienda_lab.py --segura`: `os.urandom(16)` por usuario.

Lo segundo es la **velocidad**. MD5 fue diseñado para ser rápido, que es justo lo que no quieres en un hash de contraseñas: cuanto más rápido, más candidatos por segundo prueba el atacante. Un **hash lento** (*key derivation function*) repite el cálculo miles de veces (PBKDF2, *Password-Based Key Derivation Function 2*) o exige memoria (Argon2id, scrypt) para que cada intento cueste caro **tanto al atacante como al servidor**, que solo verifica uno por inicio de sesión. `tienda_lab.py --segura` usa PBKDF2 con HMAC (un código de autenticación calculado con un hash) y SHA-256, con 600.000 iteraciones y sal de 16 bytes, la cifra que recomendaba en 2023 para ese algoritmo OWASP (*Open Worldwide Application Security Project*); la [hoja de la OWASP sobre almacenamiento de contraseñas](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) prefiere hoy **Argon2id** (memoria mínima de 19 MiB, 2 iteraciones, un hilo) cuando se puede elegir, y deja PBKDF2 para cuando hace falta cumplir FIPS (*Federal Information Processing Standards*, la norma de EE. UU.) 140 para módulos criptográficos; bcrypt, con un factor de costo de al menos 10, sigue siendo aceptable en sistemas antiguos, pero trunca la contraseña a 72 bytes.

*Diagrama: **Cuánto tarda romper las 12 contraseñas de la tienda, en una sola tarjeta gráfica.** Diccionario de 14,3 millones de palabras (el tamaño de la lista pública RockYou) y el mismo diccionario con 72 variantes por palabra, contra MD5 sin sal, SHA-256 con sal, bcrypt de costo 12 y PBKDF2 de 600.000 iteraciones con sal. Las velocidades son de un [benchmark público de hashcat 6.2.6 en una RTX 4090](https://gist.github.com/Chick3nman/32e662a5bb63bc4f51b847bb422222fd): MD5 164,1 GH/s (miles de millones de hashes por segundo), SHA-256 21,98 GH/s, bcrypt (costo 5, escalado a 12 para la tabla) 184,0 kH/s (miles) y PBKDF2-HMAC-SHA256 (999 iteraciones, escalado a 600.000) 8,87 MH/s (millones).* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/08-autenticacion-y-sesiones.html#08-diagrama-2))

El propio curso te deja comprobarlo en tu navegador, con las contraseñas reales de la tienda:

> **Laboratorio interactivo: Rompe contraseñas filtradas de la tienda: compara MD5, SHA-256, bcrypt y PBKDF2, con sal y sin ella, y mira cuántas caen por segundo con cada una**
>
> El laboratorio corre MD5 de verdad sobre un diccionario corto (unas 40 palabras con sus variantes) directamente en tu navegador, y lo compara contra los doce hashes reales de `tienda_lab.py`. Con MD5 sin sal, pulsa los tres pasos: caen `admin123`, `123456`, `password`, `qwerty`, `iloveyou` y `dragon` con el diccionario simple; con reglas (mayúscula inicial, un dígito, un año o un `!` al final) caen además `soporte1`, `bloques2026`, `tienda2026` y `Verano2025!`. Resisten `clave-de-ejemplo` (una frase larga, no es una palabra de la lista) y `k7#Qp2v!xZ9m` (al azar). A la derecha, cambia el algoritmo y la sal: la misma lista completa, escalada al tamaño real (14,3 millones de palabras, y con reglas 1.030 millones), tarda menos de un segundo con MD5 y, con PBKDF2 de 600.000 iteraciones, 0,8 días sin sal y más de nueve (9,7) con una sal por cada uno de los doce usuarios.
>
> Los hashes MD5 de la tabla son los de `tienda_lab.py`, y el laboratorio los rompe de verdad en tu navegador con su propia implementación de MD5 (el hash de `admin123` es `0192023a7bbd73250516f069df18b500`). Las velocidades salen del benchmark público de hashcat 6.2.6 en una RTX 4090: MD5 164,1 GH/s, SHA-256 21,98 GH/s, bcrypt costo 5 (184 kH/s, que aquí se escala a costo 12) y PBKDF2-HMAC-SHA256 con 999 vueltas (8,87 MH/s, que se escala a 600.000). La lista de verdad es de 14,3 millones de claves (tamaño de RockYou) y el laboratorio usa una muestra de 40 para que corra al instante.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/08-autenticacion-y-sesiones.html#08-lab-1

Fíjate en el patrón de los seis que caen con el diccionario simple y los cuatro más con reglas: diez de doce son palabras de diccionario con, cuando mucho, una regla predecible encima. Las dos que resisten no son más «secretas»: son más **largas y sin estructura adivinable**. Eso es justo lo que pide la guía vigente del NIST (*National Institute of Standards and Technology*, de EE. UU.) sobre identidad digital, [SP 800-63B-4 (julio de 2025)](https://doi.org/10.6028/NIST.SP.800-63b-4), en su sección 3.1.1: un mínimo de **15 caracteres** para una contraseña que sea el único factor (8 si va acompañada de otro factor), sin exigir mayúsculas, símbolos ni dígitos obligatorios, sin forzar el cambio periódico salvo evidencia de compromiso, y comprobando cada contraseña nueva contra una lista de las más usadas y de las ya filtradas (el servicio [Have I Been Pwned Passwords](https://haveibeenpwned.com/API/v3#PwnedPasswords) ofrece esa lista por *k*-anonimato, sin enviar la contraseña completa). Es un giro respecto de la norma de hace una década: la longitud y la verificación contra listas conocidas valen más que la complejidad forzada, que la gente rodea con `Verano2025!`.

### Práctica (en la terminal): Con `hashcat` rompe en tu computador tres hashes MD5 de ejemplo, primero con diccionario y después con reglas

Vas a instalar `hashcat` (gratuita y de código abierto) y a romper tres contraseñas cuyos hashes calculas tú mismo, sin tocar ningún dato ajeno. Una advertencia: `hashcat` trabaja con la tarjeta gráfica y necesita un runtime OpenCL, CUDA (de NVIDIA) o HIP (de AMD); en un computador sin una tarjeta compatible no arranca, y para ese caso hay una alternativa en Python al final. Trabaja en tu carpeta `seguridad`.

```
# Windows (PowerShell)
New-Item -ItemType Directory -Force seguridad | Out-Null
Set-Location seguridad
curl.exe -L -o hashcat.7z https://hashcat.net/files/hashcat-6.2.6.7z

# macOS
mkdir -p seguridad
cd seguridad
brew install hashcat
curl -O https://raw.githubusercontent.com/hashcat/hashcat/v6.2.6/example.dict
mkdir -p rules
curl -o rules/best64.rule https://raw.githubusercontent.com/hashcat/hashcat/v6.2.6/rules/best64.rule

# Linux (Debian y Ubuntu)
mkdir -p seguridad
cd seguridad
sudo apt install hashcat
curl -O https://raw.githubusercontent.com/hashcat/hashcat/v6.2.6/example.dict
mkdir -p rules
curl -o rules/best64.rule https://raw.githubusercontent.com/hashcat/hashcat/v6.2.6/rules/best64.rule
```

En Windows, descomprime `hashcat.7z` con 7-Zip: crea la carpeta `hashcat-6.2.6`, con `hashcat.exe`, el diccionario `example.dict` y las reglas en `rules\best64.rule`. Entra en ella con `Set-Location hashcat-6.2.6` y trabaja desde ahí. Con `brew` y `apt` el diccionario y las reglas no vienen en el paquete, por eso se bajan del repositorio de `hashcat`.

Guarda este programa como `calcular.py` en esa carpeta. Calcula los hashes de tres contraseñas del propio capítulo (sin sal, como F7): `dragon`, que está en el diccionario; `verano123`, que es una palabra del diccionario más `123`; y `Verano2025!`, que no sale de ninguna de las dos.

```
import hashlib
import sys

algoritmo, salida = sys.argv[1], sys.argv[2]   # md5 o sha256, y el archivo que se escribe
claves = ["dragon", "verano123", "Verano2025!"]
with open(salida, "w") as f:
    for clave in claves:
        f.write(hashlib.new(algoritmo, clave.encode()).hexdigest() + "\n")
```

Con MD5 el archivo `hashes.txt` queda con `8621ffdbc5698829397d97767ac13db3`, `1a1256c5cbf102ccd93eaf2639be687b` y `24abb82024c1a54c613cb0829c0d6988`. Primero con el diccionario solo y después con una regla (`best64` prueba cada palabra con unas 77 variantes: mayúscula inicial, dígitos al final, letras cambiadas por números):

```
# Windows (PowerShell), dentro de hashcat-6.2.6
python calcular.py md5 hashes.txt
.\hashcat.exe -m 0 -a 0 --potfile-disable -o crack-dic.txt hashes.txt example.dict
.\hashcat.exe -m 0 -a 0 --potfile-disable -o crack-reglas.txt -r rules\best64.rule hashes.txt example.dict
Get-Content crack-dic.txt
Get-Content crack-reglas.txt

# macOS y Linux
python3 calcular.py md5 hashes.txt
hashcat -m 0 -a 0 --potfile-disable -o crack-dic.txt hashes.txt example.dict
hashcat -m 0 -a 0 --potfile-disable -o crack-reglas.txt -r rules/best64.rule hashes.txt example.dict
cat crack-dic.txt
cat crack-reglas.txt
```

Para repetir con SHA-256 sin sal (`-m 1400`), recalcula los hashes con `python calcular.py sha256 hashes-sha256.txt` (`python3` en macOS y Linux), y usa `-m 1400` y ese archivo en lugar de `-m 0` y `hashes.txt`. Si tu computador no tiene una tarjeta compatible, guarda este programa como `romper.py`: hace en la CPU, el procesador, lo mismo que `hashcat` con el diccionario y con una sola regla (añadir `123`), y lo corres con `python romper.py hashes.txt example.dict`.

```
import hashlib
import sys

objetivos = set(open(sys.argv[1]).read().split())
palabras = open(sys.argv[2], encoding="utf-8", errors="ignore").read().splitlines()
for sufijo in ("", "123"):          # sin regla, y con la regla de añadir 123 al final
    for palabra in palabras:
        candidata = palabra + sufijo
        if hashlib.md5(candidata.encode()).hexdigest() in objetivos:
            print(f"sufijo '{sufijo}': {candidata}")
```

**Qué observar:** con el diccionario solo, `crack-dic.txt` tiene una línea, la de `dragon` (`hashcat` informa «Recovered: 1/3»). Con las reglas, `crack-reglas.txt` suma `verano123`, porque la regla `$1 $2 $3` añade `123` al final de `verano`, que sí está en el diccionario. `Verano2025!` no cae con ninguna de las dos: es una palabra más un año y un signo, y `best64` no tiene reglas de ese tipo (las del laboratorio de este capítulo sí, y por eso allí caen los hashes de la tienda). También `hashcat` muestra la velocidad de cada corrida; con SHA-256 sale casi igual que con MD5, porque las dos son rápidas, y la diferencia grande solo aparece con bcrypt o PBKDF2, que esta práctica no usa pero la tabla del capítulo sí. Con `romper.py` caen las mismas dos contraseñas: `dragon` sin regla y `verano123` con ella.

## Fuerza bruta en línea, bloqueo y limitación

Mientras las secciones anteriores atacan hashes robados **sin conexión** (*offline*, en la propia máquina del atacante, a la velocidad de su hardware), la fuerza bruta **en línea** (*online*) prueba contra el propio `POST /login`, a la velocidad que el servidor deje. F8 no limita nada: cualquier número de intentos, desde cualquier IP, contra cualquier usuario. El modo seguro de la tienda cierra exactamente eso: cuenta los fallos por par (IP, usuario) en los últimos 900 segundos y, al llegar a cinco, responde `429 Too Many Requests` con `Retry-After: 900`; en una prueba contra la tienda en este computador, el sexto intento ya llegaba bloqueado y en milisegundos, sin ni siquiera calcular el hash.

El NIST (SP 800-63B-4, §3.2.2) pide algo parecido pero más permisivo de fábrica: limitar los intentos fallidos consecutivos sobre un mismo autenticador a no más de 100 antes de deshabilitarlo, dejando a cada organización bajar ese número. Cinco es una elección razonable para una tienda pequeña; cien, para un servicio con mucho tráfico legítimo de gente que teclea mal. Lo que no cambia es la idea: **sin límite, no hay defensa**, porque un hash rápido o uno lento dan igual si el atacante puede intentarlo indefinidamente.

El bloqueo tiene su propio punto ciego. El de la tienda segura cuenta por par (IP, usuario), así que quien escribe desde otra IP no puede dejar fuera a una persona a propósito (con un bloqueo solo por cuenta sí podría: una denegación de servicio dirigida). Pero deja pasar el **rociado de contraseñas** (*password spraying*, una variante distribuida del relleno): una misma IP prueba una clave común en cada cuenta, un intento por cuenta, y no llega al umbral de ninguna. Por eso conviene vigilar el patrón además del conteo; es el trabajo del capítulo 12.

El **tiempo de respuesta** es una fuga más sutil. Si el servidor solo calcula el hash cuando el usuario existe, uno que no existe responde en milisegundos y uno que existe tarda el costo completo del hash, aunque el mensaje y el código sean los mismos: esa diferencia revela **qué usuarios existen** sin romper ninguna clave. Es la enumeración de usuarios, que [PortSwigger documenta con un laboratorio dedicado](https://portswigger.net/web-security/authentication/password-based/lab-username-enumeration-via-different-responses) para el caso de los mensajes distintos. El modo seguro de la tienda la cierra calculando un **hash señuelo** cuando el usuario no existe: en una prueba, 0,58 s con un usuario inexistente y entre 0,67 y 0,71 s con uno existente, una diferencia de décimas que el ruido de la red tapa.

## Sesiones: fijación, robo y expiración

Una vez que la clave (o su ausencia) decidió el ingreso, el servidor necesita recordar quién eres en cada petición siguiente sin pedirla de nuevo: eso es la **sesión**. F8 la resuelve de la peor forma posible: la cookie `sesion` es el id del usuario, codificado en base64, sin firma ni secreto de por medio. `renata.ortiz`, con id 1042, tiene la cookie `MTA0Mg==`; el administrador, con id 1, tiene `MQ==`. Base64 no es cifrado: es una codificación pública y reversible en una línea de código, así que cualquiera que **adivine o calcule** ese valor entra como esa persona sin haber iniciado sesión nunca.

*Diagrama: **La cookie de sesión en los dos modos.** Vulnerable: la cookie es `base64(id)`, sin firma; el atacante escribe `sesion=MQ==` y entra como administrador. Segura: un token de 256 bits al azar que el servidor guarda en una tabla de sesiones, con `HttpOnly` y `SameSite=Strict`.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/08-autenticacion-y-sesiones.html#08-diagrama-3))

La corrección no es «cifrar el id»: es que el valor de la cookie **no contenga información**, sino que sea un identificador opaco e impredecible que el servidor relaciona con el usuario en su propia memoria (o base). `tienda_lab.py --segura` usa `secrets.token_urlsafe(32)`, 256 bits al azar, y guarda `SESIONES[token] = id` en el servidor. El NIST (SP 800-63B-4, §5.1) pide que el secreto de sesión tenga **al menos 64 bits de entropía**; 256 es sobrado. La misma sección pide cookies con `Secure` (solo por HTTPS), que `HttpOnly` sea la norma, el prefijo `__Host-` cuando aplique, y que el vencimiento de la sesión **no dependa de la expiración de la cookie**: el servidor debe poder invalidarla aunque el navegador aún la conserve.

Cerrar sesión es otra defensa de la tienda segura: `/salir` borra la cookie en el navegador (`Set-Cookie: sesion=; Max-Age=0`) y además retira el token de `SESIONES` en el servidor, con `SESIONES.pop`. Lo segundo es lo que importa: una copia robada de la cookie deja de servir en cuanto la persona sale. El NIST (SP 800-63B-4, §5.1) pide justo eso, que el secreto de sesión se borre o se invalide al cerrar sesión; un servidor que solo borrara la cookie del navegador dejaría vivo el token.

Hay dos ataques clásicos más sobre la sesión misma. La **fijación de sesión** (*session fixation*) ocurre cuando el servidor acepta un identificador de sesión que el atacante fijó de antemano (por ejemplo, en la URL) y no genera uno nuevo al iniciar sesión: la víctima «inicia sesión» dentro de la sesión que el atacante ya conocía. La defensa es regenerar el identificador **en cada cambio de privilegio**, sobre todo al autenticarse; es lo que hace `tienda_lab.py --segura`, que crea un token nuevo en cada `POST /login` exitoso. El **robo de sesión** (*session hijacking*) es más simple: alguien consigue el valor de la cookie por cualquier otro camino (XSS, *cross-site scripting*, sin `HttpOnly`, como en el capítulo 7; una red sin cifrar; un registro que la guardó por error) y la usa directamente, sin pasar por el login. `HttpOnly`, `Secure` y nunca registrar las cookies cierran esos caminos.

## Segundo factor y sus ataques: SIM *swapping*, fatiga de notificaciones y *phishing* en tiempo real

Un **segundo factor** (*multi-factor authentication*, MFA) exige, además de la clave, algo que la persona tiene o es: un código enviado por mensaje de texto, una app de códigos temporales, una notificación para aprobar, una llave física. La idea es que robar la clave sola ya no baste. El NIST (SP 800-63B-4, §2.2) exige que al menos una opción de segundo factor sea **resistente al phishing** para los sistemas de más riesgo, y antes que eso, conviene saber que no todos los segundos factores son igual de fuertes contra un atacante activo.

El **SMS como segundo factor** (*PSTN out-of-band*, por la red telefónica pública, *public switched telephone network*) está clasificado por el NIST como **restringido** (SP 800-63B-4, §3.1.3.3): se permite, pero con condiciones, porque el número de teléfono se puede secuestrar sin tocar el teléfono físico. El **SIM *swapping*** (cambio de SIM, la tarjeta *subscriber identity module* del móvil) consiste en convencer al operador móvil, con datos robados o con ingeniería social, de pasar el número de la víctima a una tarjeta que controla el atacante; desde ahí recibe los códigos por SMS como si fuera ella.

> **Un caso real.** En agosto de 2019, la cuenta de Twitter del entonces director de la empresa, Jack Dorsey, publicó una serie de mensajes ofensivos. Twitter confirmó que el número de teléfono asociado a la cuenta había sido comprometido, lo que apunta a un SIM *swapping*; algunos reportes atribuyeron el hecho a un grupo que usaba esa técnica con frecuencia contra cuentas de redes sociales. El episodio se volvió el ejemplo de referencia de por qué un segundo factor atado al número de teléfono puede fallar sin que la contraseña se haya filtrado.

La **fatiga de notificaciones** (*MFA fatigue* o *MFA bombing*) ataca al segundo factor de «aprobar en el teléfono»: el atacante, que ya tiene la clave, dispara solicitudes de aprobación una tras otra hasta que la víctima, cansada o confundida, aprueba una por error, a veces ayudado por un mensaje que se hace pasar por soporte técnico pidiéndole que acepte.

> **Un caso real.** En septiembre de 2022, Uber confirmó una intrusión en la que el atacante, tras obtener la clave de un contratista externo (según reportes, mediante malware que robaba credenciales), disparó repetidas solicitudes de segundo factor y luego contactó a esa persona por mensajería haciéndose pasar por soporte técnico, pidiéndole que aprobara una. Una vez dentro, el atacante llegó a herramientas internas de la empresa. El grupo se identificó como Lapsus$.

El **phishing en tiempo real** (*real-time phishing*, también llamado *adversary-in-the-middle*) es el más general de los tres: un sitio falso que, en el momento en que la víctima escribe, reenvía todo a la tienda real y le devuelve lo que esta pide, incluido el segundo factor.

*Diagrama: **Phishing en tiempo real contra un código de un solo uso.** El sitio falso `www.tienda-ejemplo.example` (un dominio reservado para ejemplos por el [RFC 2606](https://www.rfc-editor.org/rfc/rfc2606)) pide a la víctima su usuario y clave y los reenvía a la tienda real al instante; cuando la tienda real pide el código de un solo uso, el sitio falso se lo pide a la víctima y lo reenvía antes de que venza. El código era legítimo: el segundo factor no lo detuvo, porque nada en él comprueba a qué sitio se está entregando.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/08-autenticacion-y-sesiones.html#08-diagrama-4))

> **Laboratorio interactivo: Un *phishing* en tiempo real contra la tienda: mira por qué el código de un solo uso no lo detiene y la llave de acceso sí**
>
> Elige el sitio (el falso o la tienda real) y el método de verificación, y avanza paso a paso. Con «clave + código», el sitio falso reenvía usuario, clave y el código de un solo uso dentro de sus 30 segundos de validez: el atacante entra, aunque el código fuera correcto. Con «clave + llave de acceso», en el paso donde el navegador debería firmar, no lo hace: no existe ninguna llave registrada para el origen `www.tienda-ejemplo.example`, solo para la tienda real. Activa «respaldo con código» y mira cómo el atacante elige el eslabón más débil que encuentre.
>
> Simulación guionada: no hay red ni se pide ninguna clave real. El código de un solo uso es `482913` y vale 30 segundos, como el de una app de TOTP (RFC 6238). Cambia el sitio, el método y el respaldo, y avanza con «Paso» hasta el final.
>
> Se usa en la página: https://aaramirez.github.io/seguridad-informatica/08-autenticacion-y-sesiones.html#08-lab-2

Un código de un solo uso (*TOTP*, *time-based one-time password*, [RFC 6238](https://www.rfc-editor.org/rfc/rfc6238)) o un mensaje de SMS son secretos que la persona **puede leer y volver a escribir en cualquier sitio**: el sitio falso no necesita romper nada, solo retransmitirlos a tiempo. El NIST llama a esto, correctamente, no resistente al *phishing* (SP 800-63B-4, §3.2.5): ningún autenticador que dependa de que la persona teclee algo manualmente lo es.

## Llaves de acceso (*passkeys*) y WebAuthn: autenticación resistente al *phishing*

**WebAuthn** (*Web Authentication*), la especificación del W3C (*World Wide Web Consortium*) para autenticación web con llaves públicas, y el protocolo que la acompaña, **CTAP** (*Client to Authenticator Protocol*, de la alianza FIDO, *Fast IDentity Online*), definen un mecanismo distinto: en vez de un secreto que viaja y se compara, el navegador y un **autenticador** (una llave física, el gestor de contraseñas del sistema, el teléfono) generan un par de llaves **por sitio**, y el sitio solo guarda la pública.

*Diagrama: **Por qué WebAuthn resiste el phishing.** Al registrarse, el navegador crea un par de llaves ligado al identificador de la parte confiable (*Relying Party ID*, el dominio real de la tienda). Al iniciar sesión, la tienda manda un desafío al azar; el navegador —no la persona— añade el origen real de la página antes de pedirle al autenticador que firme, y la tienda comprueba la firma, el desafío y el origen. En el sitio falso, el navegador ve otro origen y el autenticador no tiene ninguna llave para él: no firma nada, por más que el atacante reenvíe el desafío.* ([ver el diagrama](https://aaramirez.github.io/seguridad-informatica/08-autenticacion-y-sesiones.html#08-diagrama-5))

La clave está en quién comprueba el origen: **el navegador**, no la persona. Nada en el flujo pide escribir ni aprobar un valor que se pueda reenviar a mano: la firma está ligada criptográficamente al origen exacto que la pidió. El NIST (SP 800-63B-4, §3.2.5) llama a esto enlace del nombre del verificador (*verifier name binding*) y, junto con el enlace de canal (*channel binding*), lo pide para que un autenticador cuente como resistente al *phishing*. WebAuthn lo cumple porque es el navegador quien pone el origen en lo que se firma.

Una **llave de acceso** (*passkey*) es una credencial de WebAuthn pensada para sincronizarse entre los dispositivos de una persona (a través del gestor de contraseñas de su sistema o navegador) en vez de quedar atada a un único aparato: así no se pierde el acceso si se pierde el teléfono. El NIST, en el apéndice B de la misma guía, llama a esto un autenticador **sincronizable** y, precisamente porque la llave privada puede exportarse entre dispositivos del usuario, no lo permite en el nivel más alto de garantía del autenticador (*authenticator assurance level*, AAL3), reservado a llaves que nunca salen de un dispositivo físico; para el uso normal de una tienda, el nivel AAL2 es el objetivo, y ahí las llaves de acceso son la opción recomendada. La especificación completa de la API está en [WebAuthn Level 3 (W3C)](https://www.w3.org/TR/webauthn-3/) y una introducción sin tecnicismos en [passkeys.dev](https://passkeys.dev/) y [webauthn.guide](https://webauthn.guide/).

Conviene cerrar con la advertencia que el propio laboratorio deja ver: una llave de acceso resiste el phishing solo si **no hay un respaldo débil a su lado**. Si el sitio ofrece «¿no tienes tu llave? usa un código por SMS», el atacante simplemente pide ese camino. La resistencia al phishing es una propiedad del **método más débil disponible**, no del más fuerte.

> **En la práctica.** Cuando una empresa migra de SMS a llaves de acceso no suele hacerlo de golpe: primero las ofrece como opción adicional, después las exige para las cuentas de más riesgo (administradores, finanzas) y solo al final retira el SMS como respaldo, una vez que la mayoría de las cuentas activas ya registraron una llave. Retirar el respaldo demasiado pronto bloquea a gente real; dejarlo para siempre mantiene abierta la puerta que este capítulo explica.

## Implementar sesiones, JWT y OAuth está en Backend y APIs; las contraseñas para todos, en Protección de datos

Este capítulo explica el lado del atacante y la defensa conceptual; construir el mecanismo de sesiones de una aplicación real, con JWT (*JSON Web Token*), cookies firmadas y OAuth para iniciar sesión con terceros, está en [Backend y APIs](https://aaramirez.github.io/backend/11-autenticacion.html). Lo que le toca a cualquier persona, no solo a quien programa (elegir un gestor de contraseñas, activar un segundo factor, reconocer un intento de phishing), es terreno del curso de Protección de datos, [aún en preparación](https://aaramirez.github.io/proteccion-de-datos/temario.html).

## La idea clave

La autenticación fuerte está **atada al origen**: lo que una persona puede escribir, aprobar o reenviar manualmente en un sitio falso, el atacante lo puede reenviar igual a tiempo al sitio real, y por eso un código de un solo uso o un SMS no resisten el *phishing* en tiempo real. F7 muestra que un hash rápido y sin sal convierte una filtración en las claves mismas: la sal obliga a atacar cada cuenta por separado y el hash lento sube el costo de cada intento. F8 muestra que una sesión sin identificador opaco ni límite de intentos se falsifica o se fuerza sin esfuerzo. Lo que de verdad frena el phishing en tiempo real no es un secreto más largo, sino que el propio navegador compruebe el origen antes de firmar: eso es lo que hace WebAuthn, y por eso una llave de acceso resiste donde un código no puede.

## Pruébate

### Pruébate

- **¿Qué diferencia hay entre fuerza bruta y relleno de credenciales?**
  Respuesta: La fuerza bruta prueba muchas claves contra un usuario; el relleno de credenciales prueba pares usuario-clave ya filtrados en otro sitio, apostando a que se reutilizó la contraseña.
- **Dos hashes MD5 idénticos en una tabla de usuarios revelan que dos personas tienen la misma clave. ¿Qué lo evita y por qué no basta con cambiar de algoritmo?**
  Respuesta: Una sal distinta por usuario: con sal, dos claves iguales producen hashes distintos. Cambiar de algoritmo sin sal no lo evita, porque el problema es la falta de un valor aleatorio por cuenta, no la velocidad del hash.
- **La cookie de sesión vulnerable de la tienda es `base64(id)`. ¿Por qué no basta con cifrarla en vez de hacerla opaca y firmada?**
  Respuesta: Porque lo importante no es ocultar el id sino que el valor no sea algo que el atacante pueda calcular o adivinar; un identificador al azar que el servidor relaciona con el usuario no depende de mantener una clave de cifrado a salvo en el cliente.
- **Un atacante con la clave de alguien activa fatiga de notificaciones. ¿Qué está atacando y qué lo frena?**
  Respuesta: Ataca la paciencia de la persona que debe aprobar la notificación del segundo factor. Lo frena exigir un código que se muestra en el propio dispositivo que aprueba (no solo un botón «aprobar»), limitar cuántas solicitudes seguidas se permiten y alertar al equipo de seguridad ante una ráfaga.
- **¿Por qué un código de un solo uso de 30 segundos no detiene un sitio de *phishing* en tiempo real?**
  Respuesta: Porque el sitio falso lo reenvía a la tienda real dentro de esos 30 segundos: el código era válido, solo que se lo entregó la víctima al atacante en vez de a la tienda.
- **¿Qué comprueba el navegador antes de firmar con una llave de acceso, y por qué eso no depende de que la persona note la URL?**
  Respuesta: Comprueba el origen de la página contra el identificador de la parte confiable con el que se registró la llave; es una comprobación automática del navegador, no algo que la persona deba notar o verificar a simple vista.

## Para investigar

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es el enlace de canal (*channel binding*) de TLS (*Transport Layer Security*) y en qué se diferencia del enlace del nombre del verificador como forma de resistir el *phishing*?
   Pista: busca «[RFC 9266](https://www.rfc-editor.org/rfc/rfc9266) channel bindings TLS 1.3».
2. ¿Cómo calcula un código TOTP su valor a partir de la hora y el secreto compartido, y por qué un pequeño desfase de reloj entre el servidor y el teléfono todavía funciona?
   Pista: busca «[RFC 6238](https://www.rfc-editor.org/rfc/rfc6238) TOTP ventana de tiempo».
3. ¿Qué es una pimienta (*pepper*) en el almacenamiento de contraseñas y en qué se diferencia de la sal?
   Pista: busca «OWASP password storage pepper».
4. Si una persona pierde el dispositivo con su llave de acceso, ¿cómo se recupera la cuenta sin abrir una puerta tan débil como una contraseña?
   Pista: busca «passkeys account recovery best practices».
5. ¿Cómo evitan los gestores de contraseñas que una herramienta de *phishing* en tiempo real capture el relleno automático, y qué papel juega el origen al autocompletar?
   Pista: busca «password manager origin-bound autofill phishing».

## Para saber más

### Para saber más

- [NIST SP 800-63B-4: Digital Identity Guidelines, Authentication and Authenticator Management (julio de 2025)](https://doi.org/10.6028/NIST.SP.800-63b-4) · la guía vigente sobre contraseñas, sesiones y niveles de garantía, en inglés
- [Web Authentication (WebAuthn) Level 3 — W3C Recommendation](https://www.w3.org/TR/webauthn-3/) · la especificación completa del protocolo, en inglés
- [passkeys.dev](https://passkeys.dev/) · guía práctica de llaves de acceso para quien va a implementarlas, en inglés
- [Hoja de la OWASP sobre almacenamiento de contraseñas](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) · parámetros recomendados para Argon2id, scrypt, bcrypt y PBKDF2, en inglés
- [Hoja de la OWASP sobre prevención del relleno de credenciales](https://cheatsheetseries.owasp.org/cheatsheets/Credential_Stuffing_Prevention_Cheat_Sheet.html) · defensas en capas contra este ataque, en inglés
- [Benchmark público de hashcat 6.2.6 en una RTX 4090](https://gist.github.com/Chick3nman/32e662a5bb63bc4f51b847bb422222fd) · las velocidades usadas en este capítulo, en inglés
