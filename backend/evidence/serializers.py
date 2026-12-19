
from rest_framework import serializers
from .models import Evidence


class EvidenceSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True, required=False, allow_null=True)
    uploaded_by_name = serializers.SerializerMethodField()
    case_number = serializers.CharField(source="case.case_number", read_only=True)

    def get_uploaded_by_name(self, obj):
        if not obj.uploaded_by:
            return None
        return obj.uploaded_by.get_full_name() or obj.uploaded_by.username

    class Meta:
        model = Evidence
        fields = '__all__'
        read_only_fields = (
            'file_hash', 'uploaded_at', 'original_filename', 'file_size',
            'uploaded_by', 'integrity_status',
        )
