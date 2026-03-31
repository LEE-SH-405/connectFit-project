from django.urls import path
from . import views

app_name = 'management'

urlpatterns = [
    # 요청 작성
    path('request/', views.request_create, name='request_create'),
    # 내 요청 목록
    path('my-requests/', views.my_request_list, name='my_request_list'),
    # 요청 상세 보기
    path('request/<int:pk>/', views.request_detail, name='request_detail'),    
    # 관리자 대시보드
    path('dashboard/', views.hr_audit_dashboard, name='hr_audit_dashboard'),
]