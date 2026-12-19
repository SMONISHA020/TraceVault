
from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'action',
        'description',
        'timestamp',
        'ip_address',
    )

    list_filter = (
        'action',
        'timestamp',
    )

    search_fields = (
        'description',
        'user__username',
        'ip_address',
    )

    ordering = ('-timestamp',)
