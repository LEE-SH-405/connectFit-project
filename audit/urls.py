# audit/urls.py

from django.urls import path
from . import views

app_name = 'audit'

urlpatterns = [
    # 화면 띄우는 주소
    path('dashboard/', views.AuditDashboardView.as_view(), name='dashboard'),
    
    # 데이터 가져오는 API 주소
    path('api/posts/', views.AuditPostListView.as_view(), name='api_posts'),
    path('api/messages/', views.AuditMessageListView.as_view(), name='api_messages'),
    path('api/export/<str:data_type>/', views.AuditDataExportView.as_view(), name='api_export'),
]