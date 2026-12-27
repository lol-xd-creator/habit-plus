from datetime import date

from django.test import SimpleTestCase

from apps.habits.models import Habit, Period
from apps.habits.services import metrics

# 2026-06-01 es lunes.
JUN = lambda d: date(2026, 6, d)  # noqa: E731


def habit(period=Period.DAY, target=1, start=JUN(1), **extra):
    return Habit(name="x", period=period, target=target, start_date=start, **extra)


class EvaluateTests(SimpleTestCase):
    def test_daily_counts_only_elapsed_days(self):
        results = metrics.evaluate(habit(), {JUN(1): 1}, JUN(1), JUN(7), today=JUN(3))
        self.assertEqual([r.met for r in results], [True, False, False])

    def test_daily_respects_weekdays(self):
        h = habit(weekdays=[0, 2])
        results = metrics.evaluate(h, {}, JUN(1), JUN(7), today=JUN(30))
        self.assertEqual([r.start for r in results], [JUN(1), JUN(3)])

    def test_partial_progress_gives_partial_rate_and_extra_does_not_compensate(self):
        h = habit(target=4)
        results = metrics.evaluate(h, {JUN(1): 2, JUN(2): 40}, JUN(1), JUN(2), today=JUN(2))
        self.assertEqual(metrics.percent(r.ratio for r in results), 75)

    def test_weekly_adds_the_whole_week(self):
        h = habit(Period.WEEK, target=3)
        counts = {JUN(1): 1, JUN(4): 1, JUN(7): 1, JUN(8): 1}
        results = metrics.evaluate(h, counts, JUN(1), JUN(7), today=JUN(9))
        self.assertEqual([(r.done, r.met) for r in results], [(3, True)])

    def test_each_week_belongs_to_exactly_one_month(self):
        h = habit(Period.WEEK, start=date(2026, 1, 1))
        today = date(2026, 12, 31)
        starts = []
        for month in range(1, 13):
            bounds = metrics.month_bounds(date(2026, month, 1))
            starts += [r.start for r in metrics.evaluate(h, {}, *bounds, today)]
        self.assertEqual(len(starts), 53)
        self.assertEqual(len(set(starts)), 53)

    def test_monthly_goal_is_not_judged_in_a_week(self):
        h = habit(Period.MONTH)
        self.assertEqual(metrics.evaluate(h, {}, JUN(1), JUN(7), JUN(30)), [])
        self.assertEqual(len(metrics.evaluate(h, {}, JUN(1), JUN(30), JUN(30))), 1)

    def test_archived_habit_stops_counting(self):
        h = habit(archived_on=JUN(3))
        self.assertEqual(len(metrics.evaluate(h, {}, JUN(1), JUN(7), JUN(30))), 2)

    def test_percent_never_rounds_up_to_100(self):
        self.assertEqual(metrics.percent([1] * 299 + [0]), 99)
        self.assertIsNone(metrics.percent([]))


class StreakTests(SimpleTestCase):
    def streaks(self, h, days, today):
        return metrics.streaks(
            metrics.evaluate_all(h, {JUN(d): 1 for d in days}, today), today
        )

    def test_today_pending_does_not_break_streak(self):
        self.assertEqual(self.streaks(habit(), [1, 2, 3], JUN(4)), (3, 3))

    def test_missing_yesterday_breaks_it(self):
        self.assertEqual(self.streaks(habit(), [1, 2, 3], JUN(5)), (0, 3))

    def test_unscheduled_days_are_skipped(self):
        # Lunes a viernes: el fin de semana no corta la racha.
        h = habit(weekdays=[0, 1, 2, 3, 4])
        self.assertEqual(self.streaks(h, [4, 5, 8], JUN(8))[0], 3)

    def test_weekly_and_monthly_streaks(self):
        self.assertEqual(self.streaks(habit(Period.WEEK), [2, 10], JUN(16)), (2, 2))
        h = habit(Period.MONTH, start=date(2026, 5, 20))
        counts = {date(2026, 5, 21): 1, JUN(5): 1}
        today = JUN(10)
        self.assertEqual(metrics.streaks(metrics.evaluate_all(h, counts, today), today), (2, 2))
