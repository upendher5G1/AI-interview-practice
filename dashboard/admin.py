from django.contrib import admin

from .models import Recommendation, UserProgress


@admin.register(UserProgress)
class UserProgressAdmin(admin.ModelAdmin):
    list_display = ("user", "overall_score", "recorded_at")
    list_filter = ("recorded_at",)
    search_fields = ("user__username",)


@admin.register(Recommendation)
class RecommendationAdmin(admin.ModelAdmin):
    list_display = ("user", "text", "source", "created_at")
    list_filter = ("source",)
    search_fields = ("text", "user__username")
