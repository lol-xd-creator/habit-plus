import uuid
from pathlib import Path

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q


class Category(models.TextChoices):
    MOVEMENT = "movement", "Movimiento"
    NUTRITION = "nutrition", "Alimentación"
    REST = "rest", "Descanso"
    MIND = "mind", "Mente"
    GROWTH = "growth", "Crecimiento"
    HOME = "home", "Hogar y vida"
    OTHER = "other", "Otros"


class Period(models.TextChoices):
    DAY = "day", "Por día"
    WEEK = "week", "Por semana"
    MONTH = "month", "Por mes"


class Color(models.TextChoices):
    """Nombres, no valores: cada marca define --habit-<color> en su theme.css."""

    CORAL = "coral", "Coral"
    AMBER = "amber", "Ámbar"
    LEAF = "leaf", "Hoja"
    TEAL = "teal", "Turquesa"
    SKY = "sky", "Cielo"
    INDIGO = "indigo", "Índigo"
    PLUM = "plum", "Ciruela"
    ROSE = "rose", "Rosa"


MAX_COUNT = 1000
ALL_WEEKDAYS = [0, 1, 2, 3, 4, 5, 6]  # lunes = 0, como date.weekday()


def all_weekdays():
    return list(ALL_WEEKDAYS)


def habit_image_path(instance, filename):
    # Nombre aleatorio: no se conserva nada del nombre que envía el usuario.
    return f"habits/{instance.user_id}/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


class HabitDefinition(models.Model):
    """Campos comunes al catálogo y a los hábitos de cada usuario."""

    name = models.CharField("nombre", max_length=80)
    description = models.CharField("descripción", max_length=240, blank=True)
    icon = models.SlugField("icono", max_length=40, default="star")
    color = models.CharField(max_length=12, choices=Color, default=Color.TEAL)
    category = models.CharField("categoría", max_length=12, choices=Category, default=Category.OTHER)
    period = models.CharField("frecuencia", max_length=5, choices=Period, default=Period.DAY)
    target = models.PositiveSmallIntegerField(
        "veces por periodo",
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(MAX_COUNT)],
    )
    unit = models.CharField("unidad", max_length=20, blank=True, help_text="vasos, páginas…")

    class Meta:
        abstract = True

    def __str__(self):
        return self.name


class HabitTemplate(HabitDefinition):
    """Hábito precargado. Su contenido vive en catalog.py."""

    slug = models.SlugField(unique=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order"]
        verbose_name = "hábito del catálogo"
        verbose_name_plural = "catálogo"


class Habit(HabitDefinition):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="habits")
    template = models.ForeignKey(HabitTemplate, models.SET_NULL, null=True, blank=True)
    image = models.ImageField("imagen propia", upload_to=habit_image_path, blank=True)
    weekdays = models.JSONField(
        "días de la semana",
        default=all_weekdays,
        blank=True,
        help_text="Solo para hábitos diarios. 0 = lunes … 6 = domingo.",
    )
    start_date = models.DateField("desde")
    archived_on = models.DateField("archivado el", null=True, blank=True)
    order = models.PositiveIntegerField("orden", default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "hábito"
        indexes = [models.Index(fields=["user", "archived_on"])]


class HabitLog(models.Model):
    """Cuántas veces se hizo un hábito en un día. Una fila por hábito y día."""

    habit = models.ForeignKey(Habit, models.CASCADE, related_name="logs")
    date = models.DateField("fecha")
    count = models.PositiveIntegerField("veces")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date"]
        verbose_name = "registro"
        constraints = [
            models.UniqueConstraint(fields=["habit", "date"], name="one_log_per_habit_and_day"),
            models.CheckConstraint(condition=Q(count__gte=1), name="log_count_positive"),
        ]

    def __str__(self):
        return f"{self.habit} · {self.date} · {self.count}"


class HabitNote(models.Model):
    habit = models.ForeignKey(Habit, models.CASCADE, related_name="notes")
    date = models.DateField("fecha")
    text = models.TextField("nota", max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-id"]
        verbose_name = "nota"
        indexes = [models.Index(fields=["habit", "date"])]

    def __str__(self):
        return self.text[:50]
