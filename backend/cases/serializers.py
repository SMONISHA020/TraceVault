
from rest_framework import serializers
from .models import Case


class CaseSerializer(serializers.ModelSerializer):
    investigator_users = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    viewer_users = serializers.PrimaryKeyRelatedField(many=True, read_only=True)

    class Meta:
        model = Case
        fields = '__all__'
