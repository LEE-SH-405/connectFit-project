from rest_framework import serializers
from .models import AuditLog, ApprovalRequest

class AuditLogSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = AuditLog
        fields = ['id', 'user_name', 'action', 'level', 'ip_address', 'device_id', 'details', 'created_at']

class ApprovalRequestSerializer(serializers.ModelSerializer):
    maker_name = serializers.CharField(source='maker.username', read_only=True)

    class Meta:
        model = ApprovalRequest
        fields = ['id', 'maker_name', 'action_type', 'payload', 'status', 'created_at']