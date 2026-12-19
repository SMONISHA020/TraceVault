
from rest_framework import serializers
from .models import TimelineEvent


class TimelineEventSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        case = attrs.get("case", getattr(self.instance, "case", None))
        evidence = attrs.get("evidence", getattr(self.instance, "evidence", None))
        if evidence is not None and evidence.case_id != case.id:
            raise serializers.ValidationError({
                "evidence": "Selected evidence does not belong to the selected case."
            })
        return attrs

    class Meta:
        model = TimelineEvent
        fields = '__all__'
        read_only_fields = ('created_at',)
