from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ["actor", "action", "target_type", "target_id", "created_at"]
    list_filter = ["action", "target_type"]
    search_fields = ["actor__email", "target_id"]
    readonly_fields = ["id", "actor", "action", "target_type", "target_id", "details", "created_at"]

    def has_add_permission(self, request):
        return False  # audit logs are only ever created by the system, never manually

    def has_delete_permission(self, request, obj=None):
        return False  # audit logs must never be deleted