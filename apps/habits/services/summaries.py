"""Resúmenes semanales y mensuales."""

from ..models import HabitNote
from . import metrics
from .tracking import load_counts

WEEK, MONTH = "week", "month"
BOUNDS = {WEEK: metrics.week_bounds, MONTH: metrics.month_bounds}
SEEN_FIELD = {WEEK: "weekly_summary_seen", MONTH: "monthly_summary_seen"}


def _overlaps(habit, start, end):
    return habit.start_date <= end and (habit.archived_on is None or habit.archived_on > start)


def _habit_row(habit, counts, start, end, today):
    results = metrics.evaluate(habit, counts, start, end, today)
    current, best = metrics.streaks(metrics.evaluate_all(habit, counts, today), today)
    return {
        "habit": habit,
        "count": metrics.total(counts, start, end),
        "active_days": sum(1 for day in counts if start <= day <= end),
        "periods_met": sum(r.met for r in results),
        "periods_total": len(results),
        # None: su periodo no se puede evaluar aquí (p. ej. meta mensual en una semana).
        "rate": metrics.percent(r.ratio for r in results),
        "current_streak": current,
        "best_streak": best,
    }


def _overall_rate(rows):
    """Promedio de los hábitos: todos pesan igual, sean diarios o semanales."""
    return metrics.percent(row["rate"] / 100 for row in rows if row["rate"] is not None)


def build_summary(user, kind, day):
    today = user.today()
    start, end = BOUNDS[kind](day)
    prev_start, prev_end = BOUNDS[kind](start - metrics.ONE_DAY)

    all_habits = list(user.habits.select_related("template"))
    counts = load_counts(all_habits)
    habits = [h for h in all_habits if _overlaps(h, start, min(end, today))]
    rows = [_habit_row(h, counts[h.id], start, end, today) for h in habits]
    rows.sort(key=lambda r: -1 if r["rate"] is None else r["rate"], reverse=True)
    previous = [
        _habit_row(h, counts[h.id], prev_start, prev_end, today)
        for h in all_habits
        if _overlaps(h, prev_start, prev_end)
    ]
    rate, previous_rate = _overall_rate(rows), _overall_rate(previous)

    days = [
        {
            "date": d,
            "rate": metrics.day_rate(habits, counts, d) if d <= today else None,
            "count": sum(counts[h.id].get(d, 0) for h in habits),
        }
        for d in metrics.days_between(start, end)
    ]
    scored = [r for r in rows if r["rate"] is not None]
    weakest = scored[-1] if len(scored) > 1 and scored[-1]["rate"] < 100 else None
    return {
        "type": kind,
        "start": start,
        "end": end,
        "is_current": start <= today <= end,
        "previous_date": prev_start,
        "next_date": end + metrics.ONE_DAY if end < today else None,
        "rate": rate,
        "previous_rate": previous_rate,
        "delta": None if None in (rate, previous_rate) else rate - previous_rate,
        "perfect_days": sum(d["rate"] == 100 for d in days),
        "active_days": sum(d["count"] > 0 for d in days),
        "elapsed_days": (min(end, today) - start).days + 1,
        "habits_done": sum(r["periods_total"] > 0 and r["rate"] == 100 for r in rows),
        "habits_total": len(scored),
        "best_habit": scored[0]["habit"] if scored and scored[0]["rate"] > 0 else None,
        "focus_habit": weakest["habit"] if weakest else None,
        "days": days,
        "habits": rows,
        "notes": HabitNote.objects.filter(
            habit__user=user, date__range=(start, end)
        ).order_by("date", "id")[:50],
    }


def _last_closed(kind, today):
    start, _ = BOUNDS[kind](today)
    return BOUNDS[kind](start - metrics.ONE_DAY)


def pending_summaries(user):
    """Resúmenes de periodos recién cerrados que la persona todavía no ha visto."""
    today = user.today()
    pending = []
    for kind in (WEEK, MONTH):
        start, end = _last_closed(kind, today)
        seen = getattr(user, SEEN_FIELD[kind])
        if (seen is None or seen < start) and any(
            _overlaps(h, start, end) for h in user.habits.all()
        ):
            pending.append({"type": kind, "start": start, "end": end})
    return pending


def mark_seen(user, kind):
    field = SEEN_FIELD[kind]
    setattr(user, field, _last_closed(kind, user.today())[0])
    user.save(update_fields=[field])
