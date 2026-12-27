from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import Habit, HabitNote, HabitTemplate
from ..services import summaries, tracking
from . import serializers as s


def requested_day(request):
    query = s.DateQuerySerializer(data=request.query_params)
    query.is_valid(raise_exception=True)
    today = request.user.today()
    day = query.validated_data.get("date", today)
    if day > today:
        raise ValidationError({"date": "No puede ser una fecha futura."})
    if day.year < 2000:
        raise ValidationError({"date": "Fecha demasiado antigua."})
    return day


class HabitTemplateViewSet(viewsets.ReadOnlyModelViewSet):
    """Catálogo de hábitos precargados."""

    queryset = HabitTemplate.objects.filter(is_active=True)
    serializer_class = s.HabitTemplateSerializer
    lookup_field = "slug"


@extend_schema(
    parameters=[OpenApiParameter("archived", bool, description="Ver los archivados")]
)
class HabitViewSet(viewsets.ModelViewSet):
    queryset = Habit.objects.none()
    serializer_class = s.HabitSerializer

    def get_queryset(self):
        habits = Habit.objects.filter(user=self.request.user).select_related("template")
        if self.action == "list":
            archived = self.request.query_params.get("archived") in ("1", "true")
            habits = habits.filter(archived_on__isnull=not archived)
        return habits

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @extend_schema(request=None, responses=s.HabitSerializer)
    @action(detail=True, methods=["post"])
    def archive(self, request, pk=None):
        habit = self.get_object()
        if habit.archived_on is None:
            habit.archived_on = request.user.today()
            habit.save(update_fields=["archived_on", "updated_at"])
        return Response(self.get_serializer(habit).data)

    @extend_schema(request=None, responses=s.HabitSerializer)
    @action(detail=True, methods=["post"])
    def unarchive(self, request, pk=None):
        habit = self.get_object()
        habit.archived_on = None
        habit.save(update_fields=["archived_on", "updated_at"])
        return Response(self.get_serializer(habit).data)

    @extend_schema(request=s.LogInputSerializer, responses=s.DayEntrySerializer)
    @action(detail=True, methods=["post"])
    def log(self, request, pk=None):
        """Registra cuántas veces se hizo el hábito en un día."""
        habit = self.get_object()
        data = s.LogInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = dict(data.validated_data)
        today = request.user.today()
        day = values.pop("date", today)
        try:
            tracking.record(habit, day, today, **values)
        except DjangoValidationError as exc:
            raise ValidationError(exc.message_dict) from exc
        entry = tracking.day_entry(
            habit,
            tracking.load_counts([habit])[habit.id],
            day,
            today,
            habit.notes.filter(date=day).count(),
        )
        return Response(s.DayEntrySerializer(entry, context=self.get_serializer_context()).data)

    @extend_schema(responses=s.HabitStatsSerializer)
    @action(detail=True)
    def stats(self, request, pk=None):
        stats = tracking.habit_stats(self.get_object(), request.user.today())
        return Response(s.HabitStatsSerializer(stats).data)


class NotePagination(PageNumberPagination):
    page_size = 30


@extend_schema(parameters=[OpenApiParameter("habit", int), OpenApiParameter("date", str)])
class HabitNoteViewSet(viewsets.ModelViewSet):
    queryset = HabitNote.objects.none()
    serializer_class = s.HabitNoteSerializer
    pagination_class = NotePagination

    def get_queryset(self):
        notes = HabitNote.objects.filter(habit__user=self.request.user).select_related("habit")
        if self.action == "list":
            habit = self.request.query_params.get("habit")
            if habit:
                if not habit.isdecimal():
                    raise ValidationError({"habit": "Debe ser un número."})
                notes = notes.filter(habit_id=habit)
            if "date" in self.request.query_params:
                notes = notes.filter(date=requested_day(self.request))
        return notes


class DayView(APIView):
    @extend_schema(parameters=[s.DateQuerySerializer], responses=s.DayViewSerializer)
    def get(self, request):
        """Los hábitos de un día con su avance (hoy, si no se indica fecha)."""
        data = tracking.day_view(request.user, requested_day(request))
        return Response(s.DayViewSerializer(data, context={"request": request}).data)


class SummaryViewSet(viewsets.ViewSet):
    def _summary(self, request, kind):
        data = summaries.build_summary(request.user, kind, requested_day(request))
        return Response(s.SummarySerializer(data, context={"request": request}).data)

    @extend_schema(parameters=[s.DateQuerySerializer], responses=s.SummarySerializer)
    @action(detail=False)
    def weekly(self, request):
        return self._summary(request, summaries.WEEK)

    @extend_schema(parameters=[s.DateQuerySerializer], responses=s.SummarySerializer)
    @action(detail=False)
    def monthly(self, request):
        return self._summary(request, summaries.MONTH)

    @extend_schema(responses=s.PendingSummarySerializer(many=True))
    @action(detail=False)
    def pending(self, request):
        """Resúmenes ya cerrados que toca mostrar."""
        data = summaries.pending_summaries(request.user)
        return Response(s.PendingSummarySerializer(data, many=True).data)

    @extend_schema(request=s.SummaryTypeSerializer, responses={204: None})
    @action(detail=False, methods=["post"])
    def seen(self, request):
        data = s.SummaryTypeSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        summaries.mark_seen(request.user, data.validated_data["type"])
        return Response(status=status.HTTP_204_NO_CONTENT)
