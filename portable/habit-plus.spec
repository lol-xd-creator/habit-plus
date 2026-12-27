# Receta de PyInstaller. Se usa desde portable/construir.bat
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).parent
PACKAGES = ["apps", "config", "rest_framework", "drf_spectacular", "whitenoise", "waitress"]
DJANGO_APPS = ["admin", "auth", "contenttypes", "sessions", "messages", "staticfiles"]

hidden = [m for p in PACKAGES for m in collect_submodules(p) if ".tests" not in m]
hidden += [m for a in DJANGO_APPS for m in collect_submodules(f"django.contrib.{a}")]
for package in ("django.core", "django.db.backends.sqlite3", "django.template", "django.templatetags"):
    hidden += collect_submodules(package)

datas = [(str(ROOT / name), name) for name in ("brands", "static", "templates")]
for package in ("django", "rest_framework", "drf_spectacular", "tzdata"):
    datas += collect_data_files(package)

a = Analysis(
    [str(ROOT / "lanzador.py")],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=hidden,
    excludes=["tkinter", "psycopg", "MySQLdb", "oracledb"],
)


def needed(dest):
    """Solo los idiomas que se usan: menos archivos que descomprimir al abrir."""
    parts = Path(dest).parts
    return "locale" not in parts or parts[parts.index("locale") + 1] in ("es", "en", "__init__.py")


a.datas = [entry for entry in a.datas if needed(entry[0])]
exe = EXE(
    PYZ(a.pure),
    a.scripts,
    a.binaries,
    a.datas,
    name="habit-plus",
    icon=str(ROOT / "portable" / "habit.ico"),
    console=True,
    upx=False,
)
