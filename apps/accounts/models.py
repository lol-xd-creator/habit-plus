import zoneinfo

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def validate_timezone(value):
    try:
        zoneinfo.ZoneInfo(value)
    except (zoneinfo.ZoneInfoNotFoundError, ValueError, OSError) as exc:
        raise ValidationError("Zona horaria desconocida.") from exc


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("El correo es obligatorio.")
        user = self.model(email=email.strip().lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        return self.create_user(email, password, **extra | {"is_staff": True, "is_superuser": True})

    def get_by_natural_key(self, email):
        return self.get(email=email.strip().lower())


class User(AbstractUser):
    """Usuario identificado por correo, con zona horaria propia.

    La zona horaria decide qué día es "hoy" para cada persona.
    """

    username = None
    email = models.EmailField("correo", unique=True)
    timezone = models.CharField(
        "zona horaria", max_length=64, default="UTC", validators=[validate_timezone]
    )
    # Inicio del último periodo cuyo resumen ya vio (ver habits.services.summaries).
    weekly_summary_seen = models.DateField(null=True, blank=True, editable=False)
    monthly_summary_seen = models.DateField(null=True, blank=True, editable=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.email

    def today(self):
        return timezone.localdate(timezone=zoneinfo.ZoneInfo(self.timezone))
