from rest_framework import serializers

from .models import LeadReport, Message, Session


class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = ["id", "created_at"]


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "role", "content", "created_at"]


class LeadReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeadReport
        fields = ["session", "lead_data", "summary", "created_at"]

