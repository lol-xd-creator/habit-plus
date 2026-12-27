from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register("templates", views.HabitTemplateViewSet, basename="template")
router.register("habits", views.HabitViewSet, basename="habit")
router.register("notes", views.HabitNoteViewSet, basename="note")
router.register("summaries", views.SummaryViewSet, basename="summary")

urlpatterns = [path("day/", views.DayView.as_view(), name="day"), *router.urls]
