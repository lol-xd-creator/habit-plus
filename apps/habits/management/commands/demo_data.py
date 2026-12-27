import random
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import User
from apps.habits.models import Habit, HabitLog, HabitNote, HabitTemplate

EMAIL, PASSWORD = "demo@example.com", "habit-demo-2026"
# hábito del catálogo -> probabilidad de cumplirlo cada día
HABITS = {
    "water": 0.8, "healthy-food": 0.7, "sleep": 0.75, "read": 0.5, "gym": 0.45,
    "clean": 0.15, "save-money": 0.05,
}


class Command(BaseCommand):
    help = "Crea (o reinicia) una cuenta de demostración con 4 meses de historial."

    def handle(self, **options):
        if not settings.DEBUG:
            raise CommandError("Solo disponible en desarrollo (DJANGO_DEBUG=1).")
        User.objects.filter(email=EMAIL).delete()
        user = User.objects.create_user(EMAIL, PASSWORD, first_name="Demo")
        rng, today = random.Random(7), user.today()
        for slug, chance in HABITS.items():
            t = HabitTemplate.objects.get(slug=slug)
            habit = Habit.objects.create(
                user=user, template=t, name=t.name, description=t.description, icon=t.icon,
                color=t.color, category=t.category, period=t.period, target=t.target,
                unit=t.unit, start_date=today - timedelta(days=120),
            )
            logs = []
            for offset in range(1, 121):
                full = t.target if t.period == "day" else 1
                count = full if rng.random() < chance else rng.randint(0, full - 1)
                if count:
                    logs.append(
                        HabitLog(habit=habit, date=today - timedelta(days=offset), count=count)
                    )
            HabitLog.objects.bulk_create(logs)
            if slug in ("gym", "read"):
                HabitNote.objects.create(
                    habit=habit, date=today - timedelta(days=2), text="Me costó empezar, pero valió la pena."
                )
        self.stdout.write(f"Cuenta lista: {EMAIL} / {PASSWORD}")
