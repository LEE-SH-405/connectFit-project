from django.urls import path
from . import views

app_name = 'security'

urlpatterns = [
    # 관리자용 감사 로그 조회 
    #path('audit-logs/', views.AuditLogListView.as_view(), name='audit_logs'),
    
    # 2인 승인 체계(Maker-Checker) 승인 대기 목록 
    #path('approvals/pending/', views.PendingApprovalListView.as_view(), name='pending_approvals'),
]