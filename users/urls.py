# users/urls.py (현재 코드 유지)

from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    # GET 요청 시 페이지를 보여주고, POST 요청 시 데이터를 처리합니다.
    path('onboarding/', views.EmployeeOnboardingView.as_view(), name='employee_onboarding'),
    
    path('org-chart/', views.OrgChartView.as_view(), name='org_chart'),
]