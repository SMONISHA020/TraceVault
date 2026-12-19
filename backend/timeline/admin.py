
from django.contrib import admin
from .models import TimelineEvent


@admin.register(TimelineEvent)
class TimelineEventAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'case',
        'evidence',
        'event_timestamp',
        'source',
    )

    list_filter = (
        'event_timestamp',
        'source',
    )

    search_fields = (
        'title',
        'description',
        'case__case_number',
    )

    ordering = ('event_timestamp',)
