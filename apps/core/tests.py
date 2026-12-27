import os
import subprocess
import sys
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

SCRIPT = """
import lanzador
lanzador.prepare_environment()
import django; django.setup()
from django.conf import settings
from django.test import Client
media = settings.MEDIA_ROOT; media.mkdir(exist_ok=True); (media / "a.txt").write_text("hola")
c = Client(HTTP_HOST="localhost")
assert not settings.DEBUG
for url in ("/", "/static/js/main.js", "/static/brands/default/theme.css", "/media/a.txt"):
    assert c.get(url).status_code == 200, url
assert c.get("/media/../clave.txt").status_code == 400
assert not c.get("/").cookies["csrftoken"]["secure"]
"""


class LocalInstallTests(SimpleTestCase):
    def test_launcher_serves_app_static_and_media_without_debug(self):
        with tempfile.TemporaryDirectory() as data:
            result = subprocess.run(
                [sys.executable, "-c", SCRIPT], cwd=settings.BASE_DIR, text=True,
                env=os.environ | {"HABIT_DATOS": data}, capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((Path(data) / "clave.txt").exists())
