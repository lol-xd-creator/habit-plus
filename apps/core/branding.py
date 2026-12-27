"""Marca activa. Cada marca es una carpeta en brands/<nombre>/ con:

    brand.json   nombre, eslogan y color de la barra del navegador
    theme.css    tokens de diseño (colores, tipografía, radios, sombras)
    logo.svg     logotipo
    icons.svg    sprite de iconos de hábitos (opcional)

Lo que una marca no define se toma de brands/default.
"""

import json
import re

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.templatetags.static import static

BRANDS_DIR = settings.BASE_DIR / "brands"


def _asset(slug, filename):
    owner = slug if (BRANDS_DIR / slug / filename).exists() else "default"
    return static(f"brands/{owner}/{filename}")


def get_brand():
    slug = settings.HABIT_BRAND
    if not re.fullmatch(r"[\w-]+", slug) or not (BRANDS_DIR / slug).is_dir():
        raise ImproperlyConfigured(f"HABIT_BRAND={slug!r}: no existe esa carpeta en brands/.")
    data = {}
    for owner in ("default", slug):
        path = BRANDS_DIR / owner / "brand.json"
        if path.exists():
            data |= json.loads(path.read_text(encoding="utf-8"))
    return data | {
        "slug": slug,
        # El tema base va siempre primero; la marca solo redefine lo que cambia.
        "base_theme": static("brands/default/theme.css"),
        "theme": None if slug == "default" else _asset(slug, "theme.css"),
        "logo": _asset(slug, "logo.svg"),
        "icons": _asset(slug, "icons.svg"),
    }


def context_processor(request):
    return {"brand": get_brand()}
