"""Catálogo de hábitos precargados.

Para añadir o cambiar uno, edita CATALOG y ejecuta `python manage.py migrate`:
la tabla se sincroniza sola. `icon` es el id de un símbolo de icons.svg.
"""

# slug/icono, nombre, descripción, color, categoría, periodo, veces, unidad
CATALOG = [
    ("gym", "Gimnasio", "Entrena fuerza o cardio", "coral", "movement", "week", 3, ""),
    ("healthy-food", "Comida sana", "Comidas caseras y equilibradas", "leaf", "nutrition", "day", 3, "comidas"),
    ("sleep", "Dormir bien", "Duerme entre 7 y 9 horas", "indigo", "rest", "day", 1, ""),
    ("water", "Tomar agua", "Mantente hidratado durante el día", "sky", "nutrition", "day", 8, "vasos"),
    ("walk", "Caminar", "Sal a dar una caminata", "teal", "movement", "day", 1, ""),
    ("run", "Correr", "A tu ritmo, sin prisa", "coral", "movement", "week", 2, ""),
    ("bike", "Bicicleta", "Pedalea por deporte o transporte", "amber", "movement", "week", 2, ""),
    ("stretch", "Estirar o yoga", "Unos minutos de movilidad", "plum", "movement", "day", 1, ""),
    ("fruit", "Frutas y verduras", "Suma porciones frescas", "rose", "nutrition", "day", 5, "porciones"),
    ("no-sugar", "Sin azúcar añadida", "Un día sin dulces ni refrescos", "amber", "nutrition", "day", 1, ""),
    ("meditate", "Meditar", "Respira y baja el ritmo", "plum", "mind", "day", 1, ""),
    ("journal", "Escribir diario", "Ordena tus ideas del día", "indigo", "mind", "day", 1, ""),
    ("less-screen", "Menos pantalla", "Deja el teléfono antes de dormir", "sky", "rest", "day", 1, ""),
    ("read", "Leer", "Avanza unas páginas", "amber", "growth", "day", 10, "páginas"),
    ("study", "Estudiar", "Un bloque de estudio con foco", "teal", "growth", "day", 1, "bloques"),
    ("language", "Practicar idiomas", "Un poco cada día", "leaf", "growth", "day", 1, ""),
    ("music", "Tocar un instrumento", "Practica una pieza o ejercicio", "rose", "growth", "week", 3, ""),
    ("medicine", "Vitaminas o medicación", "Tómalas a tu hora", "coral", "other", "day", 1, ""),
    ("teeth", "Cepillarse los dientes", "Después de cada comida", "sky", "other", "day", 3, ""),
    ("no-smoking", "No fumar", "Un día más libre de humo", "leaf", "other", "day", 1, ""),
    ("clean", "Ordenar la casa", "Deja un espacio en orden", "teal", "home", "week", 1, ""),
    ("save-money", "Ahorrar", "Aparta algo de dinero", "leaf", "home", "month", 1, ""),
    ("family", "Tiempo en familia", "Llama o comparte con los tuyos", "rose", "home", "week", 1, ""),
]


def sync_catalog(sender=None, using="default", **kwargs):
    from .models import HabitTemplate

    fields = ("name", "description", "color", "category", "period", "target", "unit")
    for order, (slug, *values) in enumerate(CATALOG):
        defaults = dict(zip(fields, values, strict=True)) | {
            "icon": slug, "order": order, "is_active": True,
        }
        HabitTemplate.objects.using(using).update_or_create(slug=slug, defaults=defaults)
    # Los que salen del catálogo se ocultan; no se borran, por si hay hábitos que los usan.
    HabitTemplate.objects.using(using).exclude(slug__in=[row[0] for row in CATALOG]).update(
        is_active=False
    )
