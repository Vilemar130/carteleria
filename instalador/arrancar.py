"""Arranca Cartelería en esta PC: la pantalla y el servidor en un solo sitio, http://localhost:8000.

    pythonw arrancar.py            # lo que corre al prender la PC: arranca y queda andando
    pythonw arrancar.py --abrir    # el acceso del escritorio: arranca si no estaba, y abre el navegador

Los datos van en ..\\datos (la base, el logo y los DXF que se suben). En desarrollo la pantalla la sirve
Vite y reenvía /api al servidor; acá hace lo mismo este archivo, sin instalar Node.
"""
from __future__ import annotations

import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

PROGRAMA = Path(__file__).resolve().parent
RAIZ = PROGRAMA.parent
PUERTO = int(os.getenv("CARTELERIA_PUERTO", "8000"))
DIRECCION = f"http://localhost:{PUERTO}/"

os.environ.setdefault("CARTELERIA_DATOS", str(RAIZ / "datos"))
sys.path.insert(0, str(PROGRAMA / "backend"))


def ya_anda() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", PUERTO), timeout=1):
            return True
    except OSError:
        return False


def abrir_cuando_ande() -> None:
    for _ in range(240):
        if ya_anda():
            webbrowser.open(DIRECCION)
            return
        time.sleep(0.5)


def main() -> None:
    abrir = "--abrir" in sys.argv
    if ya_anda():
        if abrir:
            webbrowser.open(DIRECCION)
        return

    datos = Path(os.environ["CARTELERIA_DATOS"])
    datos.mkdir(parents=True, exist_ok=True)
    # Con pythonw no hay consola: lo que el servidor escribe va a un archivo, para poder mirar si algo falla.
    if sys.stdout is None or sys.stderr is None:
        salida = open(datos / "servidor.log", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = salida

    import uvicorn
    from starlette.exceptions import HTTPException
    from starlette.staticfiles import StaticFiles

    from app.api.app import app as api

    class Pantalla(StaticFiles):
        """Los archivos de la pantalla. Una dirección que no es un archivo (/trabajos/3) es una página de la
        pantalla: se contesta con index.html y la pantalla decide qué mostrar."""

        async def get_response(self, path, scope):
            try:
                return await super().get_response(path, scope)
            except HTTPException as error:
                if error.status_code != 404:
                    raise
                return await super().get_response("index.html", scope)

    pantalla = Pantalla(directory=PROGRAMA / "pantalla", html=True)

    async def sitio(scope, receive, send):
        # El arranque y el cierre (poner la base al día, etc.) son del servidor.
        if scope["type"] == "lifespan":
            await api(scope, receive, send)
            return
        ruta = scope["path"]
        if ruta == "/api" or ruta.startswith("/api/"):
            crudo = scope.get("raw_path") or ruta.encode()
            scope = {**scope, "path": ruta[4:] or "/", "raw_path": crudo[4:] or b"/"}
            await api(scope, receive, send)
            return
        await pantalla(scope, receive, send)

    if abrir:
        threading.Thread(target=abrir_cuando_ande, daemon=True).start()
    uvicorn.run(sitio, host="0.0.0.0", port=PUERTO)


if __name__ == "__main__":
    main()
