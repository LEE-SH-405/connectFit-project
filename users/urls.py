from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    # 1. 인사팀 전용: 사원 등록 API (기존 DeviceRegisterView 대체)
    path('onboarding/', views.EmployeeOnboardingView.as_view(), name='employee_onboarding'),
    
    # 2. 조직도 조회 API (Throttling 및 RBAC 적용 완료)
    path('org-chart/', views.OrgChartView.as_view(), name='org_chart'),
    
    # 나중에 프로필 뷰가 완성되면 주석을 해제하세요.
    # path('profile/', views.ProfileView.as_view(), name='profile'),
]