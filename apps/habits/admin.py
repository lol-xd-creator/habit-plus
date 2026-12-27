from django.contrib import admin

from .models import Habit, HabitLog, HabitNote, HabitTemplate


@admin.register(HabitTemplate)
class HabitTemplateAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "period", "target", "unit", "is_active"]


@admin.register(Habit)
class HabitAdmin(admin.ModelAdmin):
    list_display = ["name", "user", "category", "period", "target", "archived_on"]
    list_filter = ["category", "period"]
    search_fields = ["name", "user__email"]
    raw_id_fields = ["user"]


@admin.register(HabitLog)
class HabitLogAdmin(admin.ModelAdmin):
    list_display = ["habit", "date", "count"]
    date_hierarchy = "date"
    raw_id_fields = ["habit"]


@admin.register(HabitNote)
class HabitNoteAdmin(admin.ModelAdmin):
    list_display = ["habit", "date", "__str__"]
    raw_id_fields = ["habit"]
