import io
import re
import shutil
import tempfile
from datetime import date
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from PIL import Image
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.habits.catalog import CATALOG
from apps.habits.models import Color, Habit, HabitLog, HabitNote

API = "/api/v1"
TODAY = date(2026, 6, 10)  # miércoles


class BaseAPITest(APITestCase):
    def setUp(self):
        cache.clear()
        patcher = patch.object(User, "today", lambda self: TODAY)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.user = User.objects.create_user("ana@example.com", "clave-larga-1")
        self.other = User.objects.create_user("luis@example.com", "clave-larga-2")
        self.client.force_authenticate(self.user)

    def habit(self, user=None, **extra):
        extra = {"name": "Leer", "start_date": date(2026, 5, 1)} | extra
        return Habit.objects.create(user=user or self.user, **extra)


class AuthTests(BaseAPITest):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(None)

    def test_register_logs_in(self):
        response = self.client.post(
            f"{API}/auth/register/",
            {"email": "Eva@Example.com", "password": "montaña-azul-9", "timezone": "America/Bogota"},
        )
        self.assertEqual(response.status_code, 201, response.data)
        me = self.client.get(f"{API}/auth/me/")
        self.assertEqual(me.data["email"], "eva@example.com")

    def test_register_rejects_duplicates_weak_passwords_and_bad_timezones(self):
        for data in (
            {"email": "ANA@example.com", "password": "montaña-azul-9"},
            {"email": "n@example.com", "password": "123"},
            {"email": "n@example.com", "password": "montaña-azul-9", "timezone": "../etc"},
        ):
            self.assertEqual(self.client.post(f"{API}/auth/register/", data).status_code, 400)

    def test_login_logout_and_token(self):
        creds = {"email": "ANA@example.com", "password": "clave-larga-1"}
        self.assertEqual(
            self.client.post(f"{API}/auth/login/", creds | {"password": "no"}).status_code, 400
        )
        self.assertEqual(self.client.post(f"{API}/auth/login/", creds).status_code, 200)
        self.assertEqual(self.client.post(f"{API}/auth/logout/").status_code, 204)
        self.assertIn(self.client.get(f"{API}/habits/").status_code, (401, 403))
        token = self.client.post(f"{API}/auth/token/", creds).data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        self.assertEqual(self.client.get(f"{API}/habits/").status_code, 200)

    def test_login_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(f"{API}/auth/login/", {"email": "a@b.co", "password": "x"})
        self.assertEqual(response.status_code, 403)


class HabitTests(BaseAPITest):
    def test_create_from_template(self):
        response = self.client.post(f"{API}/habits/", {"template": "water"}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual((response.data["name"], response.data["target"]), ("Tomar agua", 8))
        self.assertEqual(response.data["start_date"], "2026-06-10")

    def test_validation(self):
        for data in ({}, {"name": "x", "target": 0}, {"name": "x", "weekdays": [7]},
                     {"name": "x", "weekdays": []}, {"name": "x", "start_date": "2026-06-11"}):
            response = self.client.post(f"{API}/habits/", data, format="json")
            self.assertEqual(response.status_code, 400, data)

    def test_other_users_data_is_invisible(self):
        foreign = self.habit(self.other)
        note = HabitNote.objects.create(habit=foreign, date=TODAY, text="privada")
        url = f"{API}/habits/{foreign.id}/"
        for path in (url, f"{url}stats/", f"{API}/notes/{note.id}/"):
            self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.post(f"{url}log/", {"delta": 1}).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
        response = self.client.post(f"{API}/notes/", {"habit": foreign.id, "text": "hola"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get(f"{API}/day/").data["entries"], [])
        self.assertEqual(self.client.get(f"{API}/notes/").data["count"], 0)

    def test_archive_hides_and_restores(self):
        habit = self.habit()
        self.client.post(f"{API}/habits/{habit.id}/archive/")
        self.assertEqual(self.client.get(f"{API}/habits/").data, [])
        self.assertEqual(len(self.client.get(f"{API}/habits/?archived=1").data), 1)
        self.client.post(f"{API}/habits/{habit.id}/unarchive/")
        self.assertEqual(len(self.client.get(f"{API}/habits/").data), 1)


class ImageTests(BaseAPITest):
    def setUp(self):
        super().setUp()
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        override = override_settings(MEDIA_ROOT=self.media)
        override.enable()
        self.addCleanup(override.disable)

    def png(self, name="foto.png"):
        buffer = io.BytesIO()
        Image.new("RGB", (8, 8), "red").save(buffer, "PNG")
        return SimpleUploadedFile(name, buffer.getvalue())

    def files(self):
        return [p for p in Path(self.media).rglob("*") if p.is_file()]

    def test_upload_replace_and_remove(self):
        response = self.client.post(
            f"{API}/habits/", {"name": "Surf", "image": self.png(), "weekdays": [5, 6]}
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["weekdays"], [5, 6])
        self.assertNotIn("foto", response.data["image"])
        url = f"{API}/habits/{response.data['id']}/"
        with self.captureOnCommitCallbacks(execute=True):
            self.client.patch(url, {"image": self.png()})
        self.assertEqual(len(self.files()), 1)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.patch(url, {"image": None}, format="json")
        self.assertIsNone(response.data["image"])
        self.assertEqual(self.files(), [])

    def test_rejects_non_images_and_big_files(self):
        fake = SimpleUploadedFile("x.png", b"<svg onload=alert(1)>")
        response = self.client.post(f"{API}/habits/", {"name": "x", "image": fake})
        self.assertEqual(response.status_code, 400)
        with override_settings(HABIT_IMAGE_MAX_BYTES=10):
            response = self.client.post(f"{API}/habits/", {"name": "x", "image": self.png()})
        self.assertEqual(response.status_code, 400)


class LogTests(BaseAPITest):
    def log(self, habit, **data):
        return self.client.post(f"{API}/habits/{habit.id}/log/", data, format="json")

    def test_delta_count_and_floor_at_zero(self):
        habit = self.habit(target=3)
        self.assertEqual(self.log(habit, delta=1).data["count"], 1)
        response = self.log(habit, delta=2)
        self.assertTrue(response.data["completed"])
        self.assertEqual(self.log(habit, count=1).data["count"], 1)
        self.assertEqual(self.log(habit, delta=-5).data["count"], 0)
        self.assertFalse(HabitLog.objects.exists())

    def test_weekly_goal_accumulates_across_days(self):
        habit = self.habit(period="week", target=2)
        self.log(habit, delta=1, date="2026-06-08")
        response = self.log(habit, delta=1)
        self.assertEqual((response.data["count"], response.data["period_done"]), (1, 2))
        self.assertTrue(response.data["completed"])

    def test_rejects_invalid_dates_and_bodies(self):
        habit = self.habit()
        for data in ({"delta": 1, "date": "2026-06-11"}, {"delta": 1, "date": "2026-04-30"},
                     {}, {"delta": 1, "count": 1}):
            self.assertEqual(self.log(habit, **data).status_code, 400, data)


class SummaryTests(BaseAPITest):
    def test_weekly_summary(self):
        daily = self.habit(name="Agua", target=2)
        weekly = self.habit(name="Gym", period="week", target=2)
        monthly = self.habit(name="Ahorro", period="month")
        for day, count in ((1, 2), (2, 1), (3, 2)):
            HabitLog.objects.create(habit=daily, date=date(2026, 6, day), count=count)
        HabitLog.objects.create(habit=weekly, date=date(2026, 6, 7), count=2)
        HabitNote.objects.create(habit=daily, date=date(2026, 6, 2), text="Me costó")
        data = self.client.get(f"{API}/summaries/weekly/?date=2026-06-05").data
        rows = {row["habit"]["name"]: row for row in data["habits"]}
        self.assertEqual(rows["Agua"]["rate"], 35)  # 2.5 de 7 días
        self.assertEqual(rows["Gym"]["rate"], 100)
        self.assertIsNone(rows["Ahorro"]["rate"])
        self.assertEqual((data["rate"], data["perfect_days"], data["habits_done"]), (67, 2, 1))
        self.assertEqual(data["best_habit"]["name"], "Gym")
        self.assertEqual(data["focus_habit"]["name"], "Agua")
        self.assertEqual(len(data["notes"]), 1)
        self.assertEqual(data["next_date"], "2026-06-08")
        month = self.client.get(f"{API}/summaries/monthly/").data
        self.assertEqual((len(month["days"]), month["elapsed_days"]), (30, 10))
        self.assertIsNone(month["next_date"])
        self.assertIsNotNone(monthly.id)

    def test_empty_account(self):
        data = self.client.get(f"{API}/summaries/weekly/").data
        self.assertIsNone(data["rate"])
        self.assertEqual(self.client.get(f"{API}/summaries/pending/").data, [])

    def test_pending_until_seen(self):
        self.habit()
        pending = self.client.get(f"{API}/summaries/pending/").data
        self.assertEqual([p["type"] for p in pending], ["week", "month"])
        self.assertEqual(pending[0]["start"], "2026-06-01")
        self.client.post(f"{API}/summaries/seen/", {"type": "week"})
        self.user.refresh_from_db()
        pending = self.client.get(f"{API}/summaries/pending/").data
        self.assertEqual([p["type"] for p in pending], ["month"])

    def test_query_count_does_not_grow_with_habits(self):
        for i in range(6):
            HabitLog.objects.create(habit=self.habit(name=str(i)), date=TODAY, count=1)
        with self.assertNumQueries(3):
            self.client.get(f"{API}/summaries/weekly/")
        with self.assertNumQueries(3):
            self.client.get(f"{API}/day/")


class BrandTests(TestCase):
    def test_every_brand_renders_with_name_and_theme(self):
        brands = [p.name for p in (settings.BASE_DIR / "brands").iterdir() if p.is_dir()]
        for slug in brands:
            with self.subTest(slug), override_settings(HABIT_BRAND=slug):
                self.assertContains(self.client.get("/"), "brands/default/theme.css")

    def test_default_brand_covers_catalog_icons_and_colors(self):
        folder = settings.BASE_DIR / "brands" / "default"
        icons = set(re.findall(r'<symbol id="([\w-]+)"', (folder / "icons.svg").read_text("utf-8")))
        self.assertLessEqual({row[0] for row in CATALOG}, icons)
        theme = (folder / "theme.css").read_text("utf-8")
        for color in Color.values:
            self.assertIn(f"--habit-{color}:", theme)
