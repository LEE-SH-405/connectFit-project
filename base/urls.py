# base/urls.py

from django.urls import path
from . import views

# ✨ (중요) 앱의 이름표를 'base'라고 붙여줍니다. 
app_name = 'base'

urlpatterns = [
    path('', views.landing, name='landing'),      # 주소창이 비어있을 때 (랜딩 페이지)
    path('main/', views.main, name='main'),       # /main/ 주소로 들어올 때 (대시보드)
    path('login/', views.login_page, name='login'), # 로그인
    path('logout/', views.logout_user, name='logout'), # 로그아웃
    
    # ✨ (기존) 조직도 화면 접속 주소
    path('organization/', views.organization_chart, name='organization'), 

    # ==============================================================================
    # ✨ (기존 유지) 인사팀 행정 요청 페이지 주소
    # ==============================================================================
    path('hr-request/', views.hr_request_list, name='hr_request_list'),

    # ==============================================================================
    # ✨ (관리자용) 사원들 업무 요청 승인/반려 관리
    # ==============================================================================
    path('admin-hr-request/', views.admin_request_manage, name='admin_request_manage'),

    # ==============================================================================
    # ✨ (기존) 근태 관리(출퇴근) 주소 + 기록 보기 주소
    # ==============================================================================
    path('check-in/', views.check_in, name='check_in'),
    path('check-out/', views.check_out, name='check_out'),
    path('attendance-history/', views.attendance_history, name='attendance_history'),
    
    # ==============================================================================
    # ✨ (기존) 관리자 전용 근태 관리 주소 + (추가) 엑셀 다운로드
    # ==============================================================================
    path('admin-attendance/', views.admin_attendance_manage, name='admin_attendance_manage'),
    path('export-attendance/', views.export_attendance_excel, name='export_attendance_excel'),
]