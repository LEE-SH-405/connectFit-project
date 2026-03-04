from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    # 기기 등록 및 바인딩 프로세스 [cite: 8]
    path('devices/register/', views.DeviceRegisterView.as_view(), name='device_register'),
    
    # 조직도 조회 (Rate Limiting 적용 예정) [cite: 4]
    #path('org-chart/', views.OrgChartView.as_view(), name='org_chart'),
    
    # 사용자 프로필 및 권한 확인
    #path('profile/', views.ProfileView.as_view(), name='profile'),
]