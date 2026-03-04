# security/admin.py 예시
from django.contrib import admin
from .models import AuditLog, ApprovalRequest

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'action', 'level', 'ip_address')
    list_filter = ('level', 'action')
    search_fields = ('user__username', 'ip_address')

@admin.register(ApprovalRequest)
class ApprovalRequestAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'maker', 'action_type', 'status', 'checker')
    list_filter = ('status',)