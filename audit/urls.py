from django.urls import path
from . import views

app_name = 'audit'

urlpatterns = [
    # 1. 대시보드 화면
    path('dashboard/', views.AuditDashboardView.as_view(), name='dashboard'),
    
    # 2. 화면용 데이터 API
    path('api/posts/', views.AuditPostListView.as_view(), name='api_posts'),
    path('api/messages/', views.AuditMessageListView.as_view(), name='api_messages'),
    
    # 3. CSV 데이터 다운로드 API
    path('api/export/<str:data_type>/', views.AuditDataExportView.as_view(), name='api_export'),
    
    # 4. 첨부파일(복호화) 직접 다운로드 API (post/message 공용)
    path('api/download/<str:file_type>/<int:obj_id>/', views.AuditFileDownloadView.as_view(), name='api_download_file'),
]