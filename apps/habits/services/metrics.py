"""Cálculo de cumplimiento y rachas. Funciones puras: no tocan la base de datos.

Un hábito se evalúa por periodos (días, semanas o meses según su frecuencia).
`counts` es siempre un dict {fecha: veces} con los registros de ese hábito.
"""

import calendar
import math
from dataclasses import dataclass
from datetime import date, timedelta

from ..models import Period

ONE_DAY = timedelta(days=1)


@dataclass(frozen=True)
class PeriodResult:
    start: date
    end: date
    done: int
    target: int

    @property
    def met(self):
        return self.done >= self.target

    @property
    def ratio(self):
        return min(self.done / self.target, 1)


def week_bounds(day):
    start = day - timedelta(days=day.weekday())
    return start, start + timedelta(days=6)


def month_bounds(day):
    last = calendar.monthrange(day.year, day.month)[1]
    return day.replace(day=1), day.replace(day=last)


def period_bounds(period, day):
    if period == Period.WEEK:
        return week_bounds(day)
    if period == Period.MONTH:
        return month_bounds(day)
    return day, day


def days_between(start, end):
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def total(counts, start, end):
    return sum(n for day, n in counts.items() if start <= day <= end)


def percent(ratios):
    """Promedio en porcentaje entero, o None sin datos. Solo da 100 si todo se cumplió."""
    ratios = list(ratios)
    if not ratios:
        return None
    return math.floor(100 * sum(ratios) / len(ratios) + 1e-9)


def is_active(habit, day):
    return habit.start_date <= day and (habit.archived_on is None or day < habit.archived_on)


def is_scheduled(habit, day):
    """¿Toca hacer este hábito diario en esta fecha?"""
    return habit.period == Period.DAY and is_active(habit, day) and day.weekday() in habit.weekdays


def evaluate(habit, counts, start, end, today):
    """Resultado de cada periodo del hábito que pertenece al rango y ya empezó.

    - Una semana pertenece al rango que contiene su jueves (criterio ISO), así
      cada semana cuenta en un único mes.
    - Un mes solo se evalúa en rangos que lo cubren entero.
    """
    last = today if habit.archived_on is None else min(today, habit.archived_on - ONE_DAY)
    if habit.period == Period.DAY:
        first, final = max(start, habit.start_date), min(end, last)
        return [
            PeriodResult(day, day, counts.get(day, 0), habit.target)
            for day in days_between(first, final)
            if day.weekday() in habit.weekdays
        ]

    results = []
    p_start, p_end = period_bounds(habit.period, max(start, habit.start_date))
    while p_start <= min(end, last):
        if habit.period == Period.WEEK:
            belongs = start <= p_start + timedelta(days=3) <= end
        else:
            belongs = start <= p_start and p_end <= end
        if belongs:
            results.append(
                PeriodResult(p_start, p_end, total(counts, p_start, p_end), habit.target)
            )
        p_start, p_end = period_bounds(habit.period, p_end + ONE_DAY)
    return results


def evaluate_all(habit, counts, today):
    """Todos los periodos del hábito desde que empezó."""
    return evaluate(
        habit,
        counts,
        month_bounds(habit.start_date)[0] - timedelta(days=7),
        month_bounds(today)[1] + timedelta(days=7),
        today,
    )


def streaks(results, today):
    """(racha actual, mejor racha), en periodos consecutivos cumplidos.

    El periodo en curso suma si ya se cumplió, pero no rompe la racha si aún no.
    """
    if results and results[-1].end >= today and not results[-1].met:
        results = results[:-1]
    best = run = 0
    for result in results:
        run = run + 1 if result.met else 0
        best = max(best, run)
    return run, best


def day_rate(habits, counts_by_habit, day):
    """Cumplimiento de los hábitos diarios que tocaban ese día."""
    return percent(
        min(counts_by_habit[h.id].get(day, 0) / h.target, 1)
        for h in habits
        if is_scheduled(h, day)
    )
