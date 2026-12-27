from django.apps import AppConfig
from django.db.models.signals import post_migrate


class HabitsConfig(AppConfig):
    name = "apps.habits"
    verbose_name = "Hábitos"

    def ready(self):
        from . import signals  # noqa: F401
        from .catalog import sync_catalog

        post_migrate.connect(sync_catalog, sender=self)
