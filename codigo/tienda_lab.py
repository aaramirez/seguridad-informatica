"""La tienda del curso «Seguridad informática»: una copia de laboratorio de Tienda Ejemplo,
vulnerable a propósito, que corre solo en tu computador (127.0.0.1).

    python tienda_lab.py            # modo vulnerable, en http://127.0.0.1:8080
    python tienda_lab.py --segura   # las mismas páginas con todas las fallas cerradas

Solo usa la biblioteca estándar de Python (3.9 o más nuevo). No la publiques en una red:
escucha únicamente en 127.0.0.1. También levanta, en 127.0.0.1:8081, un servicio interno
que imita al de metadatos de una nube (el objetivo de la falla SSRF).

Fallas del modo vulnerable (capítulo que las explota):
  F1  /buscar?q=            inyección SQL (consulta armada con texto)              cap. 7
  F2  /producto/<sku>       XSS almacenado en las reseñas; cookie sin HttpOnly       cap. 7
  F3  /cuenta/direccion     CSRF: cambia la dirección con un GET y sin token         cap. 7
  F4  /importar-imagen      SSRF: el servidor pide cualquier URL                     cap. 7
  F5  /descargas?archivo=   recorrido de rutas (sistema de archivos simulado)        cap. 7
  F6  /api/pedidos/<id>     autorización rota por objeto (BOLA o IDOR)              caps. 13 y 14
  F7  usuarios              contraseñas en MD5 sin sal                              cap. 8
  F8  /login                sin límite de intentos; sesión = base64 del id          cap. 8
Cada petición queda en registro-tienda.log (formato del cap. 12).
"""
import argparse
import base64
import hashlib
import html
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PUERTO, PUERTO_INTERNO = 8080, 8081
QUITO = timezone(timedelta(hours=-5))
ITERACIONES = 600_000  # PBKDF2-HMAC-SHA256, recomendación de OWASP (2023)

PRODUCTOS = [  # sku, nombre, categoría, precio (los de Tienda Ejemplo)
    ("SKU-00001", "Lámpara de mesa modelo A", "Hogar", 37.90),
    ("SKU-00005", "Reloj de pared modelo A", "Hogar", 47.90),
    ("SKU-00017", "Reloj de pared modelo C", "Hogar", 13.90),
    ("SKU-00023", "Reloj de pared modelo D", "Hogar", 17.90),
    ("SKU-00040", "Cafetera modelo A", "Cocina", 22.90),
    ("SKU-00061", "Olla modelo E", "Cocina", 67.90),
    ("SKU-00088", "Parlante modelo D", "Electrónica", 79.90),
    ("SKU-00104", "Agenda modelo A", "Papelería", 7.90),
    ("SKU-00140", "Mochila modelo A", "Deportes", 13.90),
    ("SKU-00175", "Bloques modelo B", "Juguetes", 48.90),
]
USUARIOS = [  # id, usuario, clave, rol, dirección
    (1, "admin", "admin123", "admin", "Oficina central, Quito"),
    (2, "soporte", "soporte1", "atencion", "Oficina central, Quito"),
    (1042, "renata.ortiz", "clave-de-ejemplo", "cliente", "Av. Amazonas 1042, Quito"),
    (2318, "martina.garcia", "bloques2026", "cliente", "Jr. de la Unión 2318, Lima"),
    (3001, "cliente.3001", "123456", "cliente", "Calle 1, Bogotá"),
    (3002, "cliente.3002", "password", "cliente", "Calle 2, Medellín"),
    (3003, "cliente.3003", "qwerty", "cliente", "Calle 3, Cali"),
    (3004, "cliente.3004", "iloveyou", "cliente", "Calle 4, Guayaquil"),
    (3005, "cliente.3005", "dragon", "cliente", "Calle 5, Cuenca"),
    (3006, "cliente.3006", "tienda2026", "cliente", "Calle 6, Arequipa"),
    (3007, "cliente.3007", "Verano2025!", "cliente", "Calle 7, La Paz"),
    (3008, "cliente.3008", "k7#Qp2v!xZ9m", "cliente", "Calle 8, Santiago"),
]
PEDIDOS = [  # id, cliente, estado, total, productos, tarjeta (últimos 4)
    (59521, 1042, "entregado", 173.70, "1 Reloj de pared modelo C, 2 Parlante modelo D", "4242"),
    (59530, 2318, "pagado", 48.90, "1 Bloques modelo B", "1881"),
    (60234, 1042, "pagado", 90.80, "1 Cafetera modelo A, 1 Olla modelo E", "4242"),
]
RESENAS = [("SKU-00088", "renata.ortiz", "Suena muy bien, llegó en tres días.")]
ARCHIVOS = {  # el sistema de archivos SIMULADO de F5: nunca se lee el disco del lector
    "/srv/tienda/descargas/factura-59521.txt": "Factura del pedido 59521 · Renata Ortiz · 173,70 USD\n",
    "/srv/tienda/descargas/factura-59530.txt": "Factura del pedido 59530 · Martina García · 48,90 USD\n",
    "/srv/tienda/config/secretos.env": "PASARELA_CLAVE=pe_test_0000ejemplo0000falso0000\nBD_CLAVE=secreto-de-ejemplo-no-usar-en-produccion\n",
    "/etc/passwd": "root:x:0:0:root:/root:/bin/bash\ntienda:x:1001:1001::/srv/tienda:/usr/sbin/nologin\n",
}
METADATOS = {  # lo que responde el servicio interno en 127.0.0.1:8081 (imita 169.254.169.254)
    "/latest/meta-data/": "iam/\nhostname\n",
    "/latest/meta-data/hostname": "tienda-web-1.interno\n",
    "/latest/meta-data/iam/security-credentials/": "tienda-rol\n",
    "/latest/meta-data/iam/security-credentials/tienda-rol": json.dumps({
        "AccessKeyId": "AKIAEJEMPLO0000FALSO", "SecretAccessKey": "secreto-de-ejemplo-no-usar-en-produccion",
        "Token": "token-de-ejemplo", "Expiration": "2026-12-31T23:59:59Z"}, indent=2) + "\n",
}

SEGURA = False
BD = None
BD_CERROJO = threading.Lock()
SESIONES = {}       # token -> id de usuario (modo seguro)
FALLOS = {}         # (ip, usuario) -> [marcas de tiempo] (modo seguro)
REGISTRO = "registro-tienda.log"
HASH_SEÑUELO = ""


def hash_clave(clave, sal=None):
    if not SEGURA:
        return hashlib.md5(clave.encode()).hexdigest()          # F7: rápido y sin sal
    sal = sal or os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", clave.encode(), sal, ITERACIONES)
    return f"pbkdf2_sha256${ITERACIONES}${sal.hex()}${h.hex()}"


def clave_correcta(clave, guardado):
    if not SEGURA:
        return hash_clave(clave) == guardado
    _, it, sal, h = guardado.split("$")
    calc = hashlib.pbkdf2_hmac("sha256", clave.encode(), bytes.fromhex(sal), int(it))
    return secrets.compare_digest(calc.hex(), h)


def crear_base():
    bd = sqlite3.connect(":memory:", check_same_thread=False)
    bd.executescript("""
        CREATE TABLE productos (sku TEXT PRIMARY KEY, nombre TEXT, categoria TEXT, precio REAL);
        CREATE TABLE usuarios (id INTEGER PRIMARY KEY, usuario TEXT UNIQUE, hash TEXT, rol TEXT, direccion TEXT);
        CREATE TABLE pedidos (id INTEGER PRIMARY KEY, cliente_id INTEGER, estado TEXT, total REAL,
                              productos TEXT, tarjeta TEXT);
        CREATE TABLE resenas (id INTEGER PRIMARY KEY, sku TEXT, autor TEXT, texto TEXT);
    """)
    bd.executemany("INSERT INTO productos VALUES (?,?,?,?)", PRODUCTOS)
    bd.executemany("INSERT INTO usuarios VALUES (?,?,?,?,?)",
                   [(i, u, hash_clave(c), r, d) for i, u, c, r, d in USUARIOS])
    bd.executemany("INSERT INTO pedidos VALUES (?,?,?,?,?,?)", PEDIDOS)
    bd.executemany("INSERT INTO resenas (sku, autor, texto) VALUES (?,?,?)", RESENAS)
    bd.commit()
    return bd


def consultar(sql, params=()):
    with BD_CERROJO:
        return BD.execute(sql, params).fetchall()


def escribir(sql, params=()):
    with BD_CERROJO:
        BD.execute(sql, params)
        BD.commit()


def esc(texto):
    """En modo vulnerable no codifica nada (F2): así se cuela el XSS."""
    return html.escape(str(texto)) if SEGURA else str(texto)


def pagina(titulo, cuerpo, usuario=None):
    menu = ('<a href="/">Inicio</a> · <a href="/buscar?q=">Buscar</a> · ' +
            (f'<a href="/cuenta">{html.escape(usuario[1])}</a> · <a href="/salir">Salir</a>'
             if usuario else '<a href="/login">Entrar</a>'))
    modo = "segura" if SEGURA else "VULNERABLE"
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<title>{html.escape(titulo)} · Tienda Ejemplo (laboratorio)</title>
<style>body{{font-family:system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem}}
.aviso{{background:#fde68a;padding:.4rem .7rem;border-radius:6px}}table{{border-collapse:collapse}}
td,th{{border:1px solid #ccc;padding:.25rem .5rem}}</style></head><body>
<p class="aviso">Tienda Ejemplo · copia de laboratorio del curso · modo <b>{modo}</b> · solo en 127.0.0.1</p>
<nav>{menu}</nav><h1>{html.escape(titulo)}</h1>{cuerpo}</body></html>"""


def leer_archivo_simulado(nombre):
    if SEGURA:  # F5 cerrada: solo un nombre simple de la lista de facturas
        if not re.fullmatch(r"factura-\d{5}\.txt", nombre):
            return None
        return ARCHIVOS.get("/srv/tienda/descargas/" + nombre)
    ruta = os.path.normpath("/srv/tienda/descargas/" + nombre).replace("\\", "/")  # F5: no valida
    return ARCHIVOS.get(ruta)


class Tienda(BaseHTTPRequestHandler):
    server_version = "TiendaLab/1.0"
    sys_version = ""

    # ----- utilidades -----
    def usuario_actual(self):
        galleta = self.headers.get("Cookie", "")
        m = re.search(r"sesion=([^;]+)", galleta)
        if not m:
            return None
        if SEGURA:
            uid = SESIONES.get(m.group(1))
        else:
            try:  # F8: la sesión es el id en base64; cualquiera la falsifica
                uid = int(base64.b64decode(m.group(1)).decode())
            except Exception:
                return None
        filas = consultar("SELECT id, usuario, rol, direccion FROM usuarios WHERE id = ?", (uid,))
        return filas[0] if filas else None

    def responder(self, codigo, cuerpo, tipo="text/html; charset=utf-8", cabeceras=()):
        datos = cuerpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        if SEGURA:
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'none'")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
        for k, v in cabeceras:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(datos)
        self.anotar(codigo)

    def redirigir(self, destino, cabeceras=()):
        self.send_response(303)
        self.send_header("Location", destino)
        for k, v in cabeceras:
            self.send_header(k, v)
        self.end_headers()
        self.anotar(303)

    def anotar(self, codigo):
        u = getattr(self, "_usuario", None)
        linea = (f"{datetime.now(QUITO).isoformat(timespec='seconds')} {self.client_address[0]} "
                 f"{self.command} {self.path} {codigo} usuario={u[1] if u else '-'}\n")
        with open(REGISTRO, "a", encoding="utf-8") as f:
            f.write(linea)

    def log_message(self, *args):  # la consola queda limpia; el registro va al archivo
        pass

    def formulario(self):
        largo = int(self.headers.get("Content-Length", 0) or 0)
        return dict(urllib.parse.parse_qsl(self.rfile.read(largo).decode("utf-8")))

    def token_csrf(self):
        m = re.search(r"sesion=([^;]+)", self.headers.get("Cookie", ""))
        return hashlib.sha256(("csrf" + (m.group(1) if m else "")).encode()).hexdigest()[:32]

    # ----- rutas -----
    def do_GET(self):
        self._usuario = self.usuario_actual()
        url = urllib.parse.urlparse(self.path)
        q = dict(urllib.parse.parse_qsl(url.query))
        try:
            ruta = url.path
            if ruta == "/":
                return self.inicio()
            if ruta == "/buscar":
                return self.buscar(q.get("q", ""))
            if ruta.startswith("/producto/"):
                return self.producto(ruta.split("/")[2])
            if ruta == "/login":
                return self.responder(200, pagina("Entrar", FORM_LOGIN, self._usuario))
            if ruta == "/salir":
                if SEGURA:  # el servidor olvida el token: una copia robada deja de servir
                    m = re.search(r"sesion=([^;]+)", self.headers.get("Cookie", ""))
                    if m:
                        SESIONES.pop(m.group(1), None)
                return self.redirigir("/", [("Set-Cookie", "sesion=; Max-Age=0; Path=/")])
            if ruta == "/cuenta":
                return self.cuenta()
            if ruta == "/cuenta/direccion" and not SEGURA:  # F3: un GET que cambia el estado
                return self.cambiar_direccion(q.get("nueva", ""))
            if ruta.startswith("/api/pedidos/"):
                return self.api_pedido(ruta.rsplit("/", 1)[1])
            if ruta == "/descargas":
                if SEGURA:  # además del nombre, la factura tiene que ser de un pedido tuyo
                    m = re.fullmatch(r"factura-(\d{5})\.txt", q.get("archivo", ""))
                    dueno = consultar("SELECT cliente_id FROM pedidos WHERE id = ?", (int(m.group(1)),)) if m else []
                    if not self._usuario or not dueno or (dueno[0][0] != self._usuario[0] and self._usuario[2] != "admin"):
                        return self.responder(404, "No existe", "text/plain; charset=utf-8")
                contenido = leer_archivo_simulado(q.get("archivo", ""))
                if contenido is None:
                    return self.responder(404, "No existe", "text/plain; charset=utf-8")
                return self.responder(200, contenido, "text/plain; charset=utf-8")
            if ruta == "/admin":
                return self.admin()
            if ruta == "/admin/exportar":
                return self.exportar()
            return self.responder(404, pagina("No encontrado", "<p>Esa página no existe.</p>", self._usuario))
        except sqlite3.Error as e:  # en modo vulnerable el error se muestra entero (ayuda al atacante)
            detalle = html.escape(str(e)) if not SEGURA else "Algo salió mal."
            return self.responder(500, pagina("Error", f"<pre>{detalle}</pre>", self._usuario))

    def do_POST(self):
        self._usuario = self.usuario_actual()
        ruta = urllib.parse.urlparse(self.path).path
        datos = self.formulario()
        if ruta == "/login":
            return self.entrar(datos.get("usuario", ""), datos.get("clave", ""))
        if ruta.startswith("/producto/") and ruta.endswith("/resenas"):
            return self.agregar_resena(ruta.split("/")[2], datos.get("texto", ""))
        if ruta == "/cuenta/direccion" and SEGURA:
            if datos.get("csrf") != self.token_csrf():
                return self.responder(403, pagina("Prohibido", "<p>Falta el token CSRF.</p>", self._usuario))
            return self.cambiar_direccion(datos.get("nueva", ""))
        if ruta == "/importar-imagen":
            return self.importar_imagen(datos.get("url", ""))
        return self.responder(404, pagina("No encontrado", "", self._usuario))

    def inicio(self):
        filas = consultar("SELECT sku, nombre, precio FROM productos ORDER BY sku")
        lista = "".join(f'<li><a href="/producto/{s}">{html.escape(n)}</a> · {p:.2f} USD</li>' for s, n, p in filas)
        cuerpo = (f'<form action="/buscar"><input name="q" placeholder="Buscar"> <button>Buscar</button></form>'
                  f'<ul>{lista}</ul><form method="post" action="/importar-imagen">Importar imagen desde una URL: '
                  f'<input name="url" size="40"> <button>Importar</button></form>')
        self.responder(200, pagina("Tienda Ejemplo", cuerpo, self._usuario))

    def buscar(self, texto):
        if SEGURA:
            filas = consultar("SELECT sku, nombre, precio FROM productos WHERE nombre LIKE ?", (f"%{texto}%",))
        else:  # F1: la entrada se pega dentro de la consulta
            filas = consultar(f"SELECT sku, nombre, precio FROM productos WHERE nombre LIKE '%{texto}%'")
        tabla = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td></tr>" for a, b, c in filas)
        cuerpo = (f'<form><input name="q" value="{html.escape(texto)}"> <button>Buscar</button></form>'
                  f"<p>Resultados para: {esc(texto)}</p><table>{tabla}</table>")
        self.responder(200, pagina("Buscar", cuerpo, self._usuario))

    def producto(self, sku):
        p = consultar("SELECT nombre, precio FROM productos WHERE sku = ?", (sku,))
        if not p:
            return self.responder(404, pagina("No encontrado", "", self._usuario))
        resenas = consultar("SELECT autor, texto FROM resenas WHERE sku = ? ORDER BY id", (sku,))
        lista = "".join(f"<li><b>{html.escape(a)}</b>: {esc(t)}</li>" for a, t in resenas)
        form = (f'<form method="post" action="/producto/{sku}/resenas"><textarea name="texto"></textarea>'
                f'<button>Publicar reseña</button></form>' if self._usuario else "<p>Entra para opinar.</p>")
        self.responder(200, pagina(p[0][0], f"<p>{p[0][1]:.2f} USD</p><h2>Reseñas</h2><ul>{lista}</ul>{form}",
                                   self._usuario))

    def agregar_resena(self, sku, texto):
        if not self._usuario:
            return self.redirigir("/login")
        escribir("INSERT INTO resenas (sku, autor, texto) VALUES (?,?,?)", (sku, self._usuario[1], texto))
        self.redirigir(f"/producto/{sku}")

    def entrar(self, usuario, clave):
        ip = self.client_address[0]
        if SEGURA:  # F8 cerrada: 5 fallos en 15 minutos bloquean ese usuario desde esa IP
            ahora = time.time()
            recientes = [t for t in FALLOS.get((ip, usuario), []) if ahora - t < 900]
            FALLOS[(ip, usuario)] = recientes
            if len(recientes) >= 5:
                return self.responder(429, pagina("Demasiados intentos", "<p>Espera 15 minutos.</p>"),
                                      cabeceras=[("Retry-After", "900")])
        fila = consultar("SELECT id, hash FROM usuarios WHERE usuario = ?", (usuario,))
        if SEGURA and not fila:  # mismo trabajo para un usuario que no existe: el tiempo no lo delata
            clave_correcta(clave, HASH_SEÑUELO)
        if not fila or not clave_correcta(clave, fila[0][1]):
            if SEGURA:
                FALLOS.setdefault((ip, usuario), []).append(time.time())
            return self.responder(401, pagina("Entrar", "<p>Usuario o clave incorrectos.</p>" + FORM_LOGIN))
        uid = fila[0][0]
        if SEGURA:
            token = secrets.token_urlsafe(32)
            SESIONES[token] = uid
            galleta = f"sesion={token}; HttpOnly; SameSite=Strict; Path=/"
        else:
            galleta = f"sesion={base64.b64encode(str(uid).encode()).decode()}; Path=/"  # F2 y F8
        self._usuario = (uid, usuario, None, None)
        self.redirigir("/cuenta", [("Set-Cookie", galleta)])

    def cuenta(self):
        u = self._usuario
        if not u:
            return self.redirigir("/login")
        pedidos = consultar("SELECT id, estado, total FROM pedidos WHERE cliente_id = ?", (u[0],))
        lista = "".join(f'<li><a href="/api/pedidos/{i}">Pedido {i}</a> · {e} · {t:.2f} USD · '
                        f'<a href="/descargas?archivo=factura-{i}.txt">factura</a></li>' for i, e, t in pedidos)
        if SEGURA:
            form = (f'<form method="post" action="/cuenta/direccion"><input type="hidden" name="csrf" '
                    f'value="{self.token_csrf()}"><input name="nueva"> <button>Cambiar</button></form>')
        else:
            form = '<form action="/cuenta/direccion"><input name="nueva"> <button>Cambiar</button></form>'
        cuerpo = (f"<p>Rol: {u[2]} · Dirección de envío: {esc(u[3])}</p>{form}<h2>Tus pedidos</h2><ul>{lista}</ul>")
        self.responder(200, pagina("Tu cuenta", cuerpo, u))

    def cambiar_direccion(self, nueva):
        if not self._usuario:
            return self.redirigir("/login")
        escribir("UPDATE usuarios SET direccion = ? WHERE id = ?", (nueva, self._usuario[0]))
        self.redirigir("/cuenta")

    def api_pedido(self, ident):
        u = self._usuario
        if not u:
            return self.responder(401, json.dumps({"error": {"codigo": "no-autenticado"}}), "application/json")
        filas = consultar("SELECT id, cliente_id, estado, total, productos, tarjeta FROM pedidos WHERE id = ?",
                          (ident,))
        if not filas or (SEGURA and filas[0][1] != u[0] and u[2] != "admin"):  # F6: sin esta condición
            return self.responder(404, json.dumps({"error": {"codigo": "pedido-no-encontrado"}}),
                                  "application/json")
        i, c, e, t, p, tj = filas[0]
        datos = {"pedidoId": i, "clienteId": c, "estado": e, "total": f"{t:.2f}", "productos": p,
                 "tarjeta": f"**** {tj}"}
        self.responder(200, json.dumps({"data": datos}, ensure_ascii=False), "application/json; charset=utf-8")

    def importar_imagen(self, url):
        if not self._usuario:
            return self.redirigir("/login")
        partes = urllib.parse.urlparse(url)
        if SEGURA and not (partes.scheme == "https" and partes.hostname == "imagenes.tienda.ejemplo.com"):
            return self.responder(400, pagina("Importar imagen", "<p>Solo se aceptan imágenes de "
                                              "https://imagenes.tienda.ejemplo.com.</p>", self._usuario))
        if partes.scheme not in ("http", "https"):
            return self.responder(400, pagina("Importar imagen", "<p>URL no válida.</p>", self._usuario))
        try:  # F4: pide cualquier URL, también las internas, y muestra la respuesta
            with urllib.request.urlopen(url, timeout=3) as r:
                contenido = r.read(2000).decode("utf-8", "replace")
            cuerpo = f"<p>Descargado de {html.escape(url)}:</p><pre>{html.escape(contenido)}</pre>"
        except Exception as e:
            cuerpo = f"<p>No se pudo descargar: {html.escape(str(e))}</p>"
        self.responder(200, pagina("Importar imagen", cuerpo, self._usuario))

    def admin(self):
        u = self._usuario
        if not u or u[2] != "admin":
            return self.responder(403, pagina("Prohibido", "<p>Solo administradores.</p>", u))
        filas = consultar("SELECT id, usuario, rol FROM usuarios ORDER BY id")
        tabla = "".join(f"<tr><td>{i}</td><td>{html.escape(n)}</td><td>{r}</td></tr>" for i, n, r in filas)
        self.responder(200, pagina("Administración", f'<table>{tabla}</table>'
                                   f'<p><a href="/admin/exportar?tabla=pedidos">Exportar pedidos (CSV)</a></p>', u))

    def exportar(self):
        u = self._usuario
        if not u or u[2] != "admin":
            return self.responder(403, pagina("Prohibido", "", u))
        filas = consultar("SELECT id, cliente_id, estado, total, productos, tarjeta FROM pedidos ORDER BY id")
        csv = "id,cliente_id,estado,total,productos,tarjeta\n" + "".join(
            f'{i},{c},{e},{t:.2f},"{p}",{tj}\n' for i, c, e, t, p, tj in filas)
        self.responder(200, csv, "text/csv; charset=utf-8")


FORM_LOGIN = ('<form method="post" action="/login"><p><input name="usuario" placeholder="usuario"></p>'
              '<p><input name="clave" type="password" placeholder="clave"></p><button>Entrar</button></form>')


class Metadatos(BaseHTTPRequestHandler):
    """El servicio interno: solo debería hablar con la tienda, nunca con el público."""
    def do_GET(self):
        cuerpo = METADATOS.get(self.path)
        datos = (cuerpo or "404\n").encode()
        self.send_response(200 if cuerpo else 404)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def log_message(self, *args):
        pass


def main():
    global SEGURA, BD
    p = argparse.ArgumentParser(description="La tienda vulnerable del curso Seguridad informática")
    p.add_argument("--segura", action="store_true", help="cierra todas las fallas")
    p.add_argument("--puerto", type=int, default=PUERTO)
    a = p.parse_args()
    SEGURA = a.segura
    BD = crear_base()
    global HASH_SEÑUELO
    HASH_SEÑUELO = hash_clave("señuelo") if SEGURA else ""
    interno = ThreadingHTTPServer(("127.0.0.1", PUERTO_INTERNO), Metadatos)
    threading.Thread(target=interno.serve_forever, daemon=True).start()
    servidor = ThreadingHTTPServer(("127.0.0.1", a.puerto), Tienda)
    print(f"Tienda Ejemplo (laboratorio), modo {'seguro' if SEGURA else 'VULNERABLE'}: http://127.0.0.1:{a.puerto}")
    print(f"Servicio interno de metadatos: http://127.0.0.1:{PUERTO_INTERNO} · registro: {REGISTRO}")
    print("Ctrl+C para detener.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nTienda detenida.")


if __name__ == "__main__":
    main()
