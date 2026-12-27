"""Registro diario: leer y modificar lo que se hizo cada día."""

from collections import defaultdict

from django.core.exceptions import ValidationError
from django.db import transaction

from ..models import MAX_COUNT, Habit, HabitLog, HabitNote, Period
from . import metrics


def load_counts(habits):
    """{habit_id: {fecha: veces}} con una sola consulta."""
    counts = defaultdict(dict)
    rows = HabitLog.objects.filter(habit__in=[h.id for h in habits])
    for habit_id, day, count in rows.values_list("habit_id", "date", "count"):
        counts[habit_id][day] = count
    return counts


def check_loggable(habit, day, today):
    if day > today:
        raise ValidationError({"date": "No puedes registrar días futuros."})
    if not metrics.is_active(habit, day):
        raise ValidationError({"date": "El hábito no estaba activo en esa fecha."})


@transaction.atomic
def record(habit, day, today, *, count=None, delta=None):
    """Fija las veces de un día (`count`) o las suma/resta (`delta`)."""
    # Bloquear el hábito pone en fila los toques simultáneos.
    habit = Habit.objects.select_for_update().get(pk=habit.pk)
    check_loggable(habit, day, today)
    log = HabitLog.objects.filter(habit=habit, date=day).first()
    if count is None:
        count = (log.count if log else 0) + delta
    count = max(0, min(count, MAX_COUNT))
    if count == 0:
        if log:
            log.delete()
    elif log:
        log.count = count
        log.save()
    else:
        HabitLog.objects.create(habit=habit, date=day, count=count)
    return count


def day_entry(habit, counts, day, today, notes=0):
    """Estado de un hábito visto desde un día concreto."""
    start, end = metrics.period_bounds(habit.period, day)
    period_done = metrics.total(counts, start, end)
    current, best = metrics.streaks(metrics.evaluate_all(habit, counts, today), today)
    return {
        "habit": habit,
        "count": counts.get(day, 0),
        "period_done": period_done,
        "target": habit.target,
        "completed": period_done >= habit.target,
        "scheduled": habit.period != Period.DAY or metrics.is_scheduled(habit, day),
        "current_streak": current,
        "best_streak": best,
        "notes": notes,
    }


def day_view(user, day):
    today = user.today()
    habits = list(user.habits.select_related("template"))
    counts = load_counts(habits)
    notes = defaultdict(int)
    for habit_id in HabitNote.objects.filter(habit__user=user, date=day).values_list(
        "habit_id", flat=True
    ):
        notes[habit_id] += 1

    week_start, week_end = metrics.week_bounds(day)
    return {
        "date": day,
        "today": today,
        "rate": metrics.day_rate(habits, counts, day),
        "week": [
            {"date": d, "rate": metrics.day_rate(habits, counts, d) if d <= today else None}
            for d in metrics.days_between(week_start, week_end)
        ],
        "entries": [
            day_entry(h, counts[h.id], day, today, notes[h.id])
            for h in habits
            if metrics.is_active(h, day)
        ],
    }


def habit_stats(habit, today, calendar_weeks=26):
    counts = load_counts([habit])[habit.id]
    results = metrics.evaluate_all(habit, counts, today)
    current, best = metrics.streaks(results, today)
    first = metrics.week_bounds(today)[0] - metrics.ONE_DAY * 7 * (calendar_weeks - 1)
    return {
        "current_streak": current,
        "best_streak": best,
        "total_count": sum(counts.values()),
        "days_logged": len(counts),
        "periods_met": sum(r.met for r in results),
        "periods_total": len(results),
        "rate": metrics.percent(r.ratio for r in results),
        "calendar": [
            {"date": d, "count": counts.get(d, 0)} for d in metrics.days_between(first, today)
        ],
    }
