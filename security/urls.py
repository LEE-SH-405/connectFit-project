from django.urls import path
from django.views.generic import TemplateView
from . import views

app_name = 'security'

urlpatterns = [
    # 관리자용 감사 로그 조회 
    path('audit-logs/', views.AuditLogListView.as_view(), name='audit_logs'),
    # 승인 대기 목록 조회 및 요청 생성
    path('approvals/', views.ApprovalRequestView.as_view(), name='approvals'),
    # 특정 요청에 대한 승인/반려 처리
    path('approvals/<int:pk>/', views.ApprovalRequestView.as_view(), name='approval_detail'),
    path('download-page/', TemplateView.as_view(template_name='security/download.html'), name='download_page'),
    path('download-logs/', views.AuditLogDownloadView.as_view(), name='download_logs'),
]