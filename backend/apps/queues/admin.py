from django.contrib import admin

from .models import QueueEntry


@admin.register(QueueEntry)
class QueueEntryAdmin(admin.ModelAdmin):
    list_display = ["token_number", "doctor", "queue_date", "status", "is_emergency"]
    list_filter = ["status", "is_emergency", "queue_date"]
    search_fields = ["doctor__email", "appointment__patient__email"]
    readonly_fields = ["created_at", "updated_at"]