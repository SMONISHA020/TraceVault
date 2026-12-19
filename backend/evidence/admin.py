
from django.contrib import admin
from .models import Evidence


@admin.register(Evidence)
class EvidenceAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'case',
        'evidence_type',
        'uploaded_at',
    )

    list_filter = (
        'evidence_type',
        'uploaded_at',
    )

    search_fields = (
        'title',
        'case__case_number',
    )
