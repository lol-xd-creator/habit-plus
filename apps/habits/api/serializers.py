from django.conf import settings
from django.db import transaction
from rest_framework import serializers

from ..models import MAX_COUNT, Habit, HabitDefinition, HabitNote, HabitTemplate
from ..services.summaries import MONTH, WEEK

IMAGE_EXTENSIONS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp", "GIF": "gif"}
DEFINITION_FIELDS = [f.name for f in HabitDefinition._meta.get_fields()]
SUMMARY_TYPES = [(WEEK, "Semanal"), (MONTH, "Mensual")]


class HabitTemplateSerializer(serializers.ModelSerializer):
    category_label = serializers.CharField(source="get_category_display", read_only=True)

    class Meta:
        model = HabitTemplate
        fields = ["slug", *DEFINITION_FIELDS, "category_label"]


class HabitSerializer(serializers.ModelSerializer):
    """Con `template`, los campos que no se envían se toman del catálogo."""

    template = serializers.SlugRelatedField(
        slug_field="slug", queryset=HabitTemplate.objects.all(), required=False, allow_null=True
    )
    name = serializers.CharField(max_length=80, required=False)
    image = serializers.ImageField(required=False, allow_null=True)
    weekdays = serializers.ListField(
        child=serializers.IntegerField(min_value=0, max_value=6), required=False, allow_empty=False
    )
    start_date = serializers.DateField(required=False)

    class Meta:
        model = Habit
        fields = [
            "id", "template", *DEFINITION_FIELDS, "image", "weekdays",
            "start_date", "archived_on", "order", "created_at",
        ]
        read_only_fields = ["archived_on", "created_at"]

    def validate_weekdays(self, value):
        return sorted(set(value))

    def validate_start_date(self, value):
        if value > self.context["request"].user.today():
            raise serializers.ValidationError("No puede ser una fecha futura.")
        return value

    def validate_image(self, value):
        if value is None:
            return ""
        if value.size > settings.HABIT_IMAGE_MAX_BYTES:
            limit = settings.HABIT_IMAGE_MAX_BYTES // (1024 * 1024)
            raise serializers.ValidationError(f"La imagen no puede superar {limit} MB.")
        extension = IMAGE_EXTENSIONS.get(value.image.format)
        if extension is None:
            raise serializers.ValidationError("Usa una imagen JPG, PNG, WebP o GIF.")
        value.name = f"habit.{extension}"  # manda el contenido real, no el nombre recibido
        return value

    def validate(self, attrs):
        if self.instance is None:
            template = attrs.get("template")
            if template:
                for field in DEFINITION_FIELDS:
                    attrs.setdefault(field, getattr(template, field))
            if not attrs.get("name"):
                raise serializers.ValidationError({"name": "Escribe un nombre para el hábito."})
            attrs.setdefault("start_date", self.context["request"].user.today())
        return attrs

    def update(self, instance, validated_data):
        old = instance.image.name if "image" in validated_data else ""
        instance = super().update(instance, validated_data)
        if old and old != instance.image.name:
            storage = instance.image.storage
            transaction.on_commit(lambda: storage.delete(old))
        return instance


class HabitNoteSerializer(serializers.ModelSerializer):
    habit_name = serializers.CharField(source="habit.name", read_only=True)
    date = serializers.DateField(required=False)

    class Meta:
        model = HabitNote
        fields = ["id", "habit", "habit_name", "date", "text", "created_at", "updated_at"]

    def validate_habit(self, habit):
        if habit.user_id != self.context["request"].user.id:
            raise serializers.ValidationError("Hábito no encontrado.")
        return habit

    def validate_date(self, value):
        if value > self.context["request"].user.today():
            raise serializers.ValidationError("No puede ser una fecha futura.")
        return value

    def create(self, validated_data):
        validated_data.setdefault("date", self.context["request"].user.today())
        return super().create(validated_data)


class LogInputSerializer(serializers.Serializer):
    """Envía `count` (total del día) o `delta` (cuánto sumar o restar)."""

    date = serializers.DateField(required=False)
    count = serializers.IntegerField(min_value=0, max_value=MAX_COUNT, required=False)
    delta = serializers.IntegerField(min_value=-MAX_COUNT, max_value=MAX_COUNT, required=False)

    def validate(self, attrs):
        if ("count" in attrs) == ("delta" in attrs):
            raise serializers.ValidationError("Envía `count` o `delta`, solo uno de los dos.")
        return attrs


class DateQuerySerializer(serializers.Serializer):
    date = serializers.DateField(required=False)


class DayEntrySerializer(serializers.Serializer):
    habit = HabitSerializer()
    count = serializers.IntegerField()
    period_done = serializers.IntegerField()
    target = serializers.IntegerField()
    completed = serializers.BooleanField()
    scheduled = serializers.BooleanField()
    current_streak = serializers.IntegerField()
    best_streak = serializers.IntegerField()
    notes = serializers.IntegerField()


class DayRateSerializer(serializers.Serializer):
    date = serializers.DateField()
    rate = serializers.IntegerField(allow_null=True)


class DayViewSerializer(serializers.Serializer):
    date = serializers.DateField()
    today = serializers.DateField()
    rate = serializers.IntegerField(allow_null=True)
    week = DayRateSerializer(many=True)
    entries = DayEntrySerializer(many=True)


class CalendarDaySerializer(serializers.Serializer):
    date = serializers.DateField()
    count = serializers.IntegerField()


class HabitStatsSerializer(serializers.Serializer):
    current_streak = serializers.IntegerField()
    best_streak = serializers.IntegerField()
    total_count = serializers.IntegerField()
    days_logged = serializers.IntegerField()
    periods_met = serializers.IntegerField()
    periods_total = serializers.IntegerField()
    rate = serializers.IntegerField(allow_null=True)
    calendar = CalendarDaySerializer(many=True)


class SummaryDaySerializer(DayRateSerializer):
    count = serializers.IntegerField()


class SummaryHabitSerializer(serializers.Serializer):
    habit = HabitSerializer()
    count = serializers.IntegerField()
    active_days = serializers.IntegerField()
    periods_met = serializers.IntegerField()
    periods_total = serializers.IntegerField()
    rate = serializers.IntegerField(allow_null=True)
    current_streak = serializers.IntegerField()
    best_streak = serializers.IntegerField()


class SummarySerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=SUMMARY_TYPES)
    start = serializers.DateField()
    end = serializers.DateField()
    is_current = serializers.BooleanField()
    previous_date = serializers.DateField()
    next_date = serializers.DateField(allow_null=True)
    rate = serializers.IntegerField(allow_null=True)
    previous_rate = serializers.IntegerField(allow_null=True)
    delta = serializers.IntegerField(allow_null=True)
    perfect_days = serializers.IntegerField()
    active_days = serializers.IntegerField()
    elapsed_days = serializers.IntegerField()
    habits_done = serializers.IntegerField()
    habits_total = serializers.IntegerField()
    best_habit = HabitSerializer(allow_null=True)
    focus_habit = HabitSerializer(allow_null=True)
    days = SummaryDaySerializer(many=True)
    habits = SummaryHabitSerializer(many=True)
    notes = HabitNoteSerializer(many=True)


class SummaryTypeSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=SUMMARY_TYPES)


class PendingSummarySerializer(SummaryTypeSerializer):
    start = serializers.DateField()
    end = serializers.DateField()
