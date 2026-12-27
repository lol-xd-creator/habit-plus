"""habit+ portable: el programa que se convierte en habit-plus.exe.

Los datos (base de datos, imágenes y clave) se guardan en la carpeta "datos",
junto al .exe, así que se puede mover todo junto o cambiar el .exe por uno más
nuevo sin perder nada.

    habit-plus.exe                               inicia la app y abre el navegador
    habit-plus.exe changepassword correo@x.com   ejecuta un comando de Django
"""

import os
import secrets
import shutil
import socket
import sys
import threading
import traceback
import urllib.request
import webbrowser
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)  # True dentro del .exe
APP = Path(__file__).resolve().parent
HOME = Path(sys.executable).resolve().parent if FROZEN else APP
DATA = Path(os.environ.get("HABIT_DATOS", HOME / "datos")).resolve()
PORTS = range(8765, 8775)


def prepare_environment():
    DATA.mkdir(parents=True, exist_ok=True)
    key_file = DATA / "clave.txt"
    if not key_file.exists():
        key_file.write_text(secrets.token_urlsafe(60), encoding="utf-8")
    os.environ |= {
        "DJANGO_SETTINGS_MODULE": "config.settings",
        "DJANGO_DEBUG": "0",
        "DJANGO_SECRET_KEY": key_file.read_text(encoding="utf-8").strip(),
        "HABIT_LOCAL": "1",
        "DB_NAME": str(DATA / "db.sqlite3"),
        "MEDIA_ROOT": str(DATA / "media"),
    }
    sys.path.insert(0, str(APP))


def is_habit(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2) as response:
            return b'<script id="brand"' in response.read()
    except (OSError, ValueError):
        return False


def is_free(port):
    # Se intenta ocupar el puerto en vez de conectarse a él: en Windows, conectar
    # con un puerto cerrado tarda unos 2 segundos.
    with socket.socket() as probe:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
        return True


def open_browser(port):
    if os.environ.get("HABIT_SIN_NAVEGADOR") != "1":
        webbrowser.open(f"http://localhost:{port}")


def update_database():
    import django
    from django.core.management import call_command

    django.setup()
    database = DATA / "db.sqlite3"
    if database.exists():
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor

        executor = MigrationExecutor(connection)
        if executor.migration_plan(executor.loader.graph.leaf_nodes()):
            connection.close()
            shutil.copy2(database, DATA / "db.copia-antes-de-actualizar.sqlite3")
    call_command("migrate", verbosity=0, interactive=False)


def main():
    print("Abriendo habit+…", flush=True)
    prepare_environment()
    if len(sys.argv) > 1:
        from django.core.management import execute_from_command_line

        return execute_from_command_line(sys.argv)

    port = None
    for candidate in PORTS:
        if is_free(candidate):
            port = port or candidate
        elif is_habit(candidate):
            print("habit+ ya estaba abierta.")
            return open_browser(candidate)
    if port is None:
        sys.exit("No hay un puerto libre para habit+. Cierra otros programas e inténtalo de nuevo.")

    update_database()
    from waitress import create_server

    from config.wsgi import application

    server = create_server(application, host="127.0.0.1", port=port, threads=8)
    print(f"habit+ está abierta en http://localhost:{port}")
    print("Deja esta ventana abierta mientras la uses. Para salir, ciérrala.", flush=True)
    threading.Timer(0.5, open_browser, [port]).start()
    try:
        server.run()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if os.name == "nt":
        os.system("title habit+")
    try:
        main()
    except PermissionError:
        print(f"No se puede escribir en {DATA}. Mueve habit+ a otra carpeta, como Documentos.")
        input("Pulsa Enter para salir.")
        sys.exit(1)
    except Exception:
        traceback.print_exc()
        input("habit+ no pudo abrirse. Pulsa Enter para salir.")
        sys.exit(1)
