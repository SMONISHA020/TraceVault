
from rest_framework import serializers
from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    username = serializers.SerializerMethodField()
    case_number = serializers.CharField(source="case.case_number", read_only=True)
    evidence_title = serializers.CharField(source="evidence.title", read_only=True)
    timeline_title = serializers.CharField(source="timeline_event.title", read_only=True)

    def get_username(self, obj):
        return obj.user.username if obj.user else None

    class Meta:
        model = AuditLog
        fields = '__all__'
